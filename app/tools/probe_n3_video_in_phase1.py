"""Phase 1 of docs/RESOURCE.md's analog-video-in investigation.

Read-only. Answers the open question in docs/RESOURCE.md section 4/5/7:
is /dev/dji_video_in an analog CVBS/PAL/NTSC capture path, or an internal
frame-transport node for the digital O4 downlink into the display
compositor? This script only reads sysfs/procfs/device-tree and lists
open file descriptors; it sends no ioctl, writes nothing to the device,
and changes no driver/module/kernel state (see docs/RESOURCE.md section 6,
"Guvenlik sinirlari" / docs/SAFETY.md).

Run after probe_n3_radio.py (it reuses its evidence directory), same as
probe_n3_video.py:

    py -3.12 app/tools/probe_n3_video_in_phase1.py

Findings go to app/state/evidence/<timestamp>/video_in_phase1__*.txt and
should be folded back into docs/RESOURCE.md section 2/4/7 once reviewed.
"""
import os
import sys

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, APP)
import n3ctl  # noqa: E402

base = os.path.join(APP, "state", "evidence")
if not os.path.isdir(base) or not os.listdir(base):
    raise SystemExit("run probe_n3_radio.py first")
d = sorted([x for x in os.listdir(base) if os.path.isdir(os.path.join(base, x))])[-1]
out = os.path.join(base, d)
print("evidence:", out)

# Exactly the commands from docs/RESOURCE.md section 5, "Asama 1", split
# into named, individually-saved steps (read-only: ls/cat/readlink/grep/find).
cmds = {
    "driver_dir": "ls -l /sys/bus/platform/drivers/dji_video_in/ 2>&1",
    "driver_link": "readlink -f /sys/devices/platform/dji_video_in.0/driver 2>&1",
    "device_node": "ls -l /dev/dji_video_in 2>&1",
    "device_uevent": "cat /sys/devices/platform/dji_video_in.0/uevent 2>&1",
    "device_modalias": "cat /sys/devices/platform/dji_video_in.0/modalias 2>&1",
    "devicetree_video_nodes":
        "find /sys/firmware/devicetree/base -iname '*video*' 2>&1 | head -200",
    # device-tree 'compatible' strings for any matching node (RESOURCE.md
    # 5.2 step 1) -- read-only string dump, not a write.
    "devicetree_compatible":
        "for n in $(find /sys/firmware/devicetree/base -iname '*video*' "
        "2>/dev/null); do "
        "[ -f \"$n/compatible\" ] && echo \"$n: $(tr -d '\\0' < $n/compatible)\"; "
        "done 2>&1 | head -200",
    "open_fds_dji_video_in":
        "for p in /proc/[0-9]*; do "
        "m=$(ls -l \"$p/fd\" 2>/dev/null | grep dji_video_in); "
        "[ -n \"$m\" ] && echo \"$p ($(cat $p/comm 2>/dev/null)): $m\"; "
        "done 2>&1",
    "proc_modules_video_in": "grep -i video_in /proc/modules 2>&1",
    # Which other DJI char/misc devices exist alongside it, for the
    # dji_vtx/dji_display/dji_disp_consumer link question (RESOURCE.md
    # open question 4).
    "related_dji_devices":
        "ls -l /dev/dji_vtx /dev/dji_display /dev/dji_disp_consumer 2>&1",
    # duss_hal_attach_video_in: which binary/lib actually defines/calls it
    # (RESOURCE.md open question 3/question "hangi kutuphane/binary").
    "duss_hal_attach_symbol_hits":
        "grep -arl 'duss_hal_attach_video_in' /system/lib* /system/bin "
        "/vendor/lib* /vendor/bin 2>/dev/null | head -40",
}

if not n3ctl.start_root(log=print):
    raise SystemExit("no root")
for name, cmd in cmds.items():
    print("=====", name)
    try:
        txt = n3ctl.run_root(cmd, timeout=25, retries=1)
    except Exception as exc:  # noqa: BLE001
        txt = "ERROR: %s" % exc
    path = os.path.join(out, "video_in_phase1__%s.txt" % name)
    open(path, "w", encoding="utf-8", errors="replace").write(txt or "")
    for line in [x for x in (txt or "").splitlines() if x.strip()][:8]:
        print("  ", line[:180])
n3ctl.stop_root(log=print)
print("saved under", out)
print()
print("Next: fold these results into docs/RESOURCE.md sections 2.2, 4 and 7 "
      "-- in particular whether a device-tree 'compatible' string names an "
      "analog decoder part (e.g. a TVP/ADV7-series chip name), and which "
      "process holds the open fd on /dev/dji_video_in.")
