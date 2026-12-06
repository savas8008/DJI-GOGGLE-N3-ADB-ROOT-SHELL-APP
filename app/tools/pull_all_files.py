"""Reliably pull every readable regular file from the goggles to a local
folder, over ADB (root), with safety guards against virtual filesystems
and partial/hanging transfers.

This is READ-ONLY: it never writes to the device. It uses `find`/`stat`/
`sha256sum` through the existing root shell (n3ctl.run_root) to build a
manifest, then `adb pull` (per file, with a timeout) to copy bytes, then
verifies each file's SHA-256 against the device. Nothing here pushes a
file, remounts a partition, or changes a setting -- see docs/SAFETY.md.

Why per-file instead of one big `adb pull /`:
  - Virtual filesystems (/proc, /sys, /dev, /acct, /config) contain
    special files that can block forever on read, or regenerate
    endlessly. These are always excluded, even if you pass a root that
    contains them.
  - A single `adb pull` of a huge tree has no built-in integrity check
    and aborts the whole batch on one bad file. Doing it file-by-file
    with its own timeout means one stuck/unreadable file is skipped and
    logged, not something that blocks or silently corrupts the rest.
  - It's resumable: a file whose local copy already matches the
    device's reported size is skipped on a re-run.

Usage (from app/, after Connection -> Enable ADB in the app, or
n3ctl.enable_adb()):

    py -3.12 app\\tools\\pull_all_files.py
    py -3.12 app\\tools\\pull_all_files.py --roots /vendor /data/dji
    py -3.12 app\\tools\\pull_all_files.py --max-size-mb 200
    py -3.12 app\\tools\\pull_all_files.py --no-verify   # skip sha256 (faster)

Output goes to app/state/pulls/<timestamp>/files/<device path>, plus
manifest.json and report.txt summarizing what was pulled, skipped, or
failed, in that same folder.

Heads-up on what you're about to copy to your PC: a broad pull (e.g. the
default roots, or /data/dji) will include this device's own logs and
flight/pairing records. Review report.txt and the files under
/blackbox before sharing this folder with anyone.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, APP_DIR)
import n3ctl  # noqa: E402

# Roots worth pulling by default: persistent, mostly-regular-file storage.
# Deliberately NOT "/" -- see module docstring.
DEFAULT_ROOTS = ["/vendor", "/system/etc", "/data/dji", "/data/local/tmp",
                 "/sdcard", "/blackbox"]

# Always excluded, no matter what roots are requested: virtual/special
# filesystems where a "file" can hang forever on read or isn't a file at
# all (proc, sysfs, devices, cgroup/config, debugfs, device-tree).
ALWAYS_DENY_PREFIXES = (
    "/proc", "/sys", "/dev", "/acct", "/config", "/d", "/debug_ramdisk",
)

# Per-file pull timeout: generous flat floor plus a size-scaled component,
# so a multi-hundred-MB firmware image still gets a fair chance but a
# wedged/special file doesn't hang the whole run.
MIN_TIMEOUT_S = 20.0
BYTES_PER_TIMEOUT_SECOND = 300_000  # ~300 KB/s floor assumption


def _denied(path: str) -> bool:
    return any(path == p or path.startswith(p + "/") for p in ALWAYS_DENY_PREFIXES)


def build_manifest(roots, log):
    """Ask the device (read-only) for every regular file under `roots`,
    with its size where available, skipping anything under
    ALWAYS_DENY_PREFIXES. Returns a list of (path, size_bytes).

    Two separate passes on purpose: Android's `find` is usually toybox or
    busybox, neither of which reliably supports GNU's `-printf` (it fails
    silently here since stderr is discarded, which is exactly how this
    came up: the plain listing pass below is the one thing every `find`
    build supports, so it's the authoritative file list; sizes are a
    best-effort second pass and default to 0 if it doesn't work either.
    """
    entries = []
    for root in roots:
        if _denied(root):
            log("skip root (virtual fs): %s" % root)
            continue
        log("listing %s ..." % root)
        try:
            out = n3ctl.run_root(
                "find '%s' -xdev -type f 2>/dev/null" % root,
                timeout=90, retries=1)
        except Exception as exc:  # noqa: BLE001
            log("  find failed on %s: %s" % (root, exc))
            continue
        paths = [p.strip() for p in (out or "").splitlines()
                 if p.strip().startswith("/") and not _denied(p.strip())]
        log("  %d files" % len(paths))
        if not paths:
            continue

        sizes = {}
        try:
            size_out = n3ctl.run_root(
                "find '%s' -xdev -type f -exec wc -c {} + 2>/dev/null"
                % root, timeout=120, retries=1)
        except Exception as exc:  # noqa: BLE001
            size_out = ""
            log("  size pass failed on %s: %s (sizes will default to 0)"
                % (root, exc))
        for line in (size_out or "").splitlines():
            parts = line.strip().split(None, 1)
            if len(parts) != 2:
                continue
            size_s, path = parts
            if path == "total":  # GNU wc's summary line for >1 file
                continue
            try:
                sizes[path] = int(size_s)
            except ValueError:
                continue
        if paths and not sizes:
            log("  (size pass returned nothing -- sizes will default to 0;"
                " resume-skip and per-file timeouts degrade but files are"
                " still pulled correctly)")

        entries.extend((p, sizes.get(p, 0)) for p in paths)
    return entries


def sha256_remote(path: str) -> str:
    out = n3ctl.run_root("sha256sum '%s' 2>/dev/null" % path, timeout=30, retries=1)
    parts = (out or "").strip().split()
    return parts[0] if parts else ""


def sha256_local(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def pull_one(adb, device_path: str, local_path: str, size: int, log) -> str:
    """Returns 'ok', 'skipped-exists', 'timeout', or 'error'."""
    if os.path.exists(local_path) and os.path.getsize(local_path) == size and size > 0:
        return "skipped-exists"
    os.makedirs(os.path.dirname(local_path), exist_ok=True)
    timeout = max(MIN_TIMEOUT_S, size / BYTES_PER_TIMEOUT_SECOND)
    tmp_path = local_path + ".part"
    try:
        r = subprocess.run([adb, "pull", device_path, tmp_path],
                          capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        log("  TIMEOUT (%.0fs) %s -- likely a special/blocking file, skipped"
            % (timeout, device_path))
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        return "timeout"
    if r.returncode != 0 or not os.path.exists(tmp_path):
        log("  ERROR %s: %s" % (device_path, (r.stderr or r.stdout).strip()[:200]))
        return "error"
    os.replace(tmp_path, local_path)
    return "ok"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--roots", nargs="*", default=DEFAULT_ROOTS,
                    help="Device directories to pull (default: %s)"
                    % " ".join(DEFAULT_ROOTS))
    ap.add_argument("--max-size-mb", type=float, default=0,
                    help="Skip files larger than this many MB (0 = no limit)")
    ap.add_argument("--no-verify", action="store_true",
                    help="Skip the per-file SHA-256 check (faster, less safe)")
    args = ap.parse_args()

    def log(msg):
        print(msg, flush=True)

    roots = [r for r in args.roots if not _denied(r)]
    denied_requested = [r for r in args.roots if _denied(r)]
    for r in denied_requested:
        log("Refusing root (virtual filesystem, always excluded): %s" % r)
    if not roots:
        raise SystemExit("No usable roots left after filtering.")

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

    log("Building file manifest (read-only find, excludes proc/sys/dev/...)...")
    manifest = build_manifest(roots, log)
    if args.max_size_mb > 0:
        cap = int(args.max_size_mb * 1024 * 1024)
        before = len(manifest)
        manifest = [(p, s) for p, s in manifest if s <= cap]
        log("size cap %.1f MB: %d -> %d files" % (args.max_size_mb, before, len(manifest)))
    total_bytes = sum(s for _, s in manifest)
    log("%d files, %.1f MB total" % (len(manifest), total_bytes / 1e6))

    results = {"ok": [], "skipped-exists": [], "timeout": [], "error": [],
              "hash-mismatch": []}
    t0 = time.time()
    for i, (device_path, size) in enumerate(manifest, 1):
        local_path = os.path.join(files_dir, device_path.lstrip("/").replace("/", os.sep))
        status = pull_one(adb, device_path, local_path, size, log)
        if status == "ok" and not args.no_verify and size > 0:
            remote_hash = sha256_remote(device_path)
            if remote_hash:
                local_hash = sha256_local(local_path)
                if local_hash != remote_hash:
                    log("  HASH MISMATCH %s (local %s != device %s)"
                        % (device_path, local_hash[:12], remote_hash[:12]))
                    status = "hash-mismatch"
                    # Delete it: the skip-if-exists check only compares
                    # size, so a same-size/wrong-content file would
                    # otherwise be skipped forever on a re-run.
                    try:
                        os.remove(local_path)
                    except OSError:
                        pass
        results[status].append(device_path)
        if i % 25 == 0 or i == len(manifest):
            log("[%d/%d] ok=%d skipped=%d timeout=%d error=%d mismatch=%d"
                % (i, len(manifest), len(results["ok"]), len(results["skipped-exists"]),
                   len(results["timeout"]), len(results["error"]),
                   len(results["hash-mismatch"])))

    n3ctl.stop_root(log=log)

    manifest_path = os.path.join(out_base, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump({"roots": roots, "denied_requested": denied_requested,
                  "verify": not args.no_verify, "results": results,
                  "elapsed_s": round(time.time() - t0, 1)}, f, indent=2)

    report_path = os.path.join(out_base, "report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("Pull run %s\n" % ts)
        f.write("Roots: %s\n" % roots)
        if denied_requested:
            f.write("Refused (virtual fs): %s\n" % denied_requested)
        f.write("Verify sha256: %s\n" % (not args.no_verify))
        f.write("Elapsed: %.1fs\n\n" % (time.time() - t0))
        for status, paths in results.items():
            f.write("== %s (%d) ==\n" % (status, len(paths)))
            for p in paths:
                f.write("  %s\n" % p)
            f.write("\n")

    log("")
    log("Done. %d ok, %d already present, %d timed out, %d errored, %d hash mismatches."
        % (len(results["ok"]), len(results["skipped-exists"]), len(results["timeout"]),
           len(results["error"]), len(results["hash-mismatch"])))
    log("Files:    %s" % files_dir)
    log("Manifest: %s" % manifest_path)
    log("Report:   %s" % report_path)
    if results["timeout"] or results["error"]:
        log("")
        log("Note: timeouts/errors are usually permission-denied or a path that")
        log("looked like a regular file but wasn't -- see report.txt for the list.")
    log("")
    log("Before sharing this folder: review report.txt and anything under")
    log("files/blackbox -- it can contain this device's own flight/pairing logs.")


if __name__ == "__main__":
    main()
