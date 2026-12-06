"""Pull every Sparrow2 modem firmware image off the goggles (read-only) and
run a local, non-destructive characterization pass over each file: size,
Shannon entropy, printable-byte ratio, and a hex dump of the first/last 32
bytes. This does NOT decrypt anything -- it only tells you whether a file
looks like high-entropy (encrypted/compressed) data, low-entropy plaintext,
or something with a recognizable header, which is the groundwork `docs/
RESOURCE.md` / `docs/SPARROW2.md` call for before any further analysis.

Read-only, same guarantees as pull_all_files.py (which this reuses):
  - adb pull only, no push, no remount, no /system or /vendor write.
  - No OTP/RPMB/fuse/bootloader/SPI access.
  - No firmware decryption, signing bypass, or key extraction attempted.

Usage (from the app/ directory, after Connection -> Enable ADB):

    py -3.12 app\\tools\\pull_sparrow2_firmware.py

Output goes to app/state/pulls/<timestamp>/files/vendor/modem_firmware/
sparrow2/... (all variants: the base set plus wa020/wa520/wa521/wa530/
za530_lite/za530_pro), plus sparrow2_entropy_report.txt in that same
app/state/pulls/<timestamp>/ folder.
"""
from __future__ import annotations

import math
import os
import sys
import time

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, APP_DIR)
import n3ctl           # noqa: E402
import pull_all_files as pull  # noqa: E402

ROOT = "/vendor/modem_firmware/sparrow2"

# Common magic numbers, for the (unlikely but cheap-to-check) case a file
# turns out to be plain/standard rather than a proprietary encrypted blob.
MAGIC = {
    b"\x7fELF": "ELF executable",
    b"PK\x03\x04": "ZIP/JAR",
    b"\x1f\x8b": "gzip",
    b"ANDROID!": "Android boot image",
    b"\x02\x21\x4c\x18": "LZ4 frame",
    b"BZh": "bzip2",
    b"\xfd7zXZ": "xz",
    b"\x89PNG": "PNG (unexpected here)",
}


def shannon_entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts = [0] * 256
    for b in data:
        counts[b] += 1
    n = len(data)
    ent = 0.0
    for c in counts:
        if c:
            p = c / n
            ent -= p * math.log2(p)
    return ent  # bits/byte, 0.0 (constant) .. 8.0 (uniform/random-looking)


def printable_ratio(data: bytes) -> float:
    if not data:
        return 0.0
    printable = sum(1 for b in data if 32 <= b < 127)
    return printable / len(data)


def sniff_magic(data: bytes) -> str:
    for sig, name in MAGIC.items():
        if data.startswith(sig):
            return name
    return "unrecognized / likely proprietary or encrypted"


def analyze_file(path: str) -> dict:
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        head = f.read(4096)
        f.seek(max(0, size - 32))
        tail = f.read(32)
    # Whole-file entropy for files under ~64 MB; for bigger ones, sample
    # head+middle+tail blocks instead of reading the whole thing twice.
    if size <= 64 * 1024 * 1024:
        with open(path, "rb") as f:
            whole = f.read()
        ent = shannon_entropy(whole)
    else:
        with open(path, "rb") as f:
            mid_off = size // 2
            f.seek(mid_off)
            mid = f.read(4096)
        ent = shannon_entropy(head + mid + tail)
    return {
        "size": size,
        "entropy_bits_per_byte": round(ent, 3),
        "printable_ratio_head": round(printable_ratio(head), 3),
        "magic": sniff_magic(head),
        "head_hex": head[:32].hex(),
        "tail_hex": tail.hex(),
    }


def verdict(ent: float) -> str:
    if ent >= 7.9:
        return "HIGH entropy -- consistent with encrypted or compressed data"
    if ent >= 7.0:
        return "moderately high entropy -- compressed, or encrypted+padding"
    if ent <= 5.0:
        return "LOW entropy -- likely plaintext/structured data, worth reading directly"
    return "mixed entropy -- partially structured (e.g. header + packed payload)"


def main():
    def log(msg):
        print(msg, flush=True)

    adb = n3ctl.find_adb()
    if not adb:
        raise SystemExit("adb.exe not found. Install platform-tools / set PATH.")
    devs = n3ctl.adb_devices(adb)
    if not devs:
        raise SystemExit("No adb device. Run Connection -> Enable ADB first.")
    log("adb device: %s (%s)" % devs[0])

    if not n3ctl.is_root():
        if not n3ctl.start_root(log=log):
            raise SystemExit("Root shell is not available.")

    ts = time.strftime("%Y-%m-%d_%H-%M-%S")
    out_base = os.path.join(APP_DIR, "state", "pulls", ts)
    files_dir = os.path.join(out_base, "files")
    os.makedirs(files_dir, exist_ok=True)
    log("output: %s" % out_base)

    log("Listing %s (read-only find) ..." % ROOT)
    manifest = pull.build_manifest([ROOT], log)
    log("%d files, %.1f MB total" % (len(manifest), sum(s for _, s in manifest) / 1e6))

    results = {"ok": [], "skipped-exists": [], "timeout": [], "error": []}
    for device_path, size in manifest:
        local_path = os.path.join(files_dir, device_path.lstrip("/").replace("/", os.sep))
        status = pull.pull_one(adb, device_path, local_path, size, log)
        results.setdefault(status, []).append(device_path)
        log("  %-7s %s (%.1f MB)" % (status, device_path, size / 1e6))

    n3ctl.stop_root(log=log)

    report_lines = []
    report_lines.append("Sparrow2 firmware pull + entropy characterization")
    report_lines.append("Run: %s" % ts)
    report_lines.append("Root: %s" % ROOT)
    report_lines.append("")
    for device_path, _size in manifest:
        local_path = os.path.join(files_dir, device_path.lstrip("/").replace("/", os.sep))
        if not os.path.exists(local_path):
            report_lines.append("%s: NOT PULLED (see log above)" % device_path)
            continue
        info = analyze_file(local_path)
        report_lines.append(device_path)
        report_lines.append("  size:           %d bytes" % info["size"])
        report_lines.append("  entropy:        %.3f bits/byte -- %s"
                             % (info["entropy_bits_per_byte"],
                                verdict(info["entropy_bits_per_byte"])))
        report_lines.append("  printable head: %.1f%%" % (info["printable_ratio_head"] * 100))
        report_lines.append("  magic:          %s" % info["magic"])
        report_lines.append("  head (32B):     %s" % info["head_hex"])
        report_lines.append("  tail (32B):     %s" % info["tail_hex"])
        report_lines.append("")

    report_path = os.path.join(out_base, "sparrow2_entropy_report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines) + "\n")

    log("")
    log("Done. %d ok, %d skipped, %d timeout, %d error."
        % (len(results["ok"]), len(results["skipped-exists"]),
           len(results["timeout"]), len(results["error"])))
    log("Files:  %s" % files_dir)
    log("Report: %s" % report_path)


if __name__ == "__main__":
    main()
