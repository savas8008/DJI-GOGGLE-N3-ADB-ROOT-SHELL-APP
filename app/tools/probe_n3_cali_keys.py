import os, sys
APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, APP)
import n3ctl

base = os.path.join(APP, "state", "evidence")
if not os.path.isdir(base) or not os.listdir(base):
    raise SystemExit("run probe_n3_radio.py first")
d = sorted([x for x in os.listdir(base) if os.path.isdir(os.path.join(base, x))])[-1]
out = os.path.join(base, d)
print("evidence:", out)

new_scripts = ["test_pair_key.sh", "test_keys.sh", "test_pigeon_reset.sh", "test_audio_calibrate.sh"]

cmds = {
 "cali_dir": "ls -la /cali 2>/dev/null; echo '--- sdr ---'; ls -la /cali/sdr 2>/dev/null; echo '--- nvram ---'; ls -la /cali/sdr/nvram 2>/dev/null",
 "cali_nvram_meta": "for f in /cali/sdr/nvram/*.bin; do [ -e \"$f\" ] || continue; echo \"== $f\"; ls -l \"$f\"; done",
 "cali_nvram_hex_head": "for f in /cali/sdr/nvram/*.bin; do [ -e \"$f\" ] || continue; echo \"== $f (first 256 bytes)\"; od -An -tx1 \"$f\" 2>/dev/null | head -20; done",
 "cali_nvram_ascii": "for f in /cali/sdr/nvram/*.bin; do [ -e \"$f\" ] || continue; echo \"== $f (printable runs >=5 chars)\"; grep -a -o -E '[ -~]{5,}' \"$f\" 2>/dev/null | head -25; done",
 "cali_vs_vendor_size": "for f in /cali/sdr/nvram/*.bin; do [ -e \"$f\" ] || continue; n=$(basename \"$f\"); v=/vendor/modem_firmware/sparrow2/$n; echo \"$n: cali=$(wc -c < \"$f\" 2>/dev/null) vendor=$(wc -c < \"$v\" 2>/dev/null)\"; done",
}

if not n3ctl.start_root(log=print):
    raise SystemExit("no root")

for name, cmd in cmds.items():
    print("=====", name)
    try:
        txt = n3ctl.run_root(cmd, timeout=30, retries=1)
    except Exception as exc:
        txt = "ERROR: %s" % exc
    open(os.path.join(out, name + ".txt"), "w", encoding="utf-8", errors="replace").write(txt)
    for line in [x for x in txt.splitlines() if x.strip()][:20]:
        print("  ", line[:190])

blob = []
for s in new_scripts:
    t = n3ctl.run_root("echo '##### %s'; cat /system/bin/%s 2>&1" % (s, s), timeout=20, retries=1)
    blob.append(t)
    print("=====", s)
    for line in [x for x in t.splitlines() if x.strip()][:40]:
        print("  ", line[:190])
open(os.path.join(out, "new_scripts_cat.txt"), "w", encoding="utf-8", errors="replace").write("\n".join(blob))

n3ctl.stop_root(log=print)
print("saved")
