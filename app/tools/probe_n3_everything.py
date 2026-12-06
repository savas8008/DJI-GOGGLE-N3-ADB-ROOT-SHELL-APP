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

# Consolidated read-only re-run of every probe_n3_*.py script this project has
# that had not yet been executed against this unit, so the whole remaining
# backlog can be pulled in a single connect-and-run session instead of many
# separate ones. Each source script's own `cmds` dict is reproduced here
# verbatim (same shell commands, same intent); only the output filenames gain
# a "<source>__" prefix to keep them from colliding with each other or with
# files already written by the scripts in docs/EVIDENCE-CAPTURE.md.
#
# Deliberately NOT included (see docs/RADIO-PROBE.md for why each is closed):
#   probe_n3_factory_console.py - writes /data/dji/cfg/in_factory and restarts
#       dji.amt_service (a real state change, not read-only); already run once
#       with a fully negative, documented result ("Factory-mode attempt").
#   probe_n3_bulk_console.py - pushes a custom route-table JSON to the device
#       and enables a disabled route via `dji_mb_ctrl -J`; its own docstring
#       calls it "experimental and untested on hardware"; already tried once
#       (-1007). Not a plain read.
#   probe_n3_sdr_console.py .. probe_n3_sdr_console5.py (5 files) - all five
#       just re-query the same factory-fixture-only sdr_shell host that
#       RADIO-PROBE.md already documents as unreachable (-1007) from every
#       angle tried; re-running them adds no new question, just noise.
#   probe_n3_radio.py / probe_n3_commands.py / probe_n3_factory_scripts.py /
#   probe_n3_factory_scripts2.py / probe_n3_cali_keys.py - already run this
#       session; see docs/EVIDENCE-CAPTURE.md for their order.

CMDS = {}

CMDS['dump'] = {
 "dump_strings": "strings -n 4 /system/bin/dji_sdrs_agent 2>/dev/null | grep -Ei 'dump|autotest|test|channel|active|parse|ack|pm_' | head -220",
 "dump_refs": "grep -R -a -l 'sdrs_dump_channel_active\\|sdr_dump\\|dump_v1\\|dump_v0' /system/bin /system/lib64 /vendor/lib64 2>/dev/null | head -80",
 "engpc_strings": "strings -n 4 /system/bin/dji_engpc 2>/dev/null | grep -Ei 'dump|sdr|test|autotest|channel|modem|diag|iq|adc' | head -160",
 "amt_strings2": "strings -n 4 /system/bin/dji_amt 2>/dev/null | grep -Ei 'dump|sdr|test|autotest|channel|modem|diag|measure|antenna' | head -160",
 "dump_log": "logcat -d -b all 2>/dev/null | grep -Ei 'autotest|sdr_dump|dump channel|dump_v|sdrs_dump' | tail -120",
 "dump_cfg": "grep -a -n -i -B 3 -A 8 'dump_v0\\|dump_v1\\|autotest\\|sdr_dump' /system/etc/dji_bb_dls.json /system/etc/dji.json 2>/dev/null | head -180",
}
pat_c5 = "iq|adc|fft|spectrum|analog|demod|tuner|raw|sample|sdr_dump|test_mode|factory|fm_|fm |video_in|vtx|plane"
CMDS['c5'] = {
 "c5_interfaces": "for i in /sys/bus/usb/devices/2-1:*; do [ -e $i ] || continue; echo \"$i class=$(cat $i/bInterfaceClass 2>/dev/null) sub=$(cat $i/bInterfaceSubClass 2>/dev/null) proto=$(cat $i/bInterfaceProtocol 2>/dev/null) eps=$(cat $i/bNumEndpoints 2>/dev/null) driver=$(basename $(readlink $i/driver 2>/dev/null) 2>/dev/null)\"; done",
 "c5_usb_debug": "grep -A 12 -B 2 '2ca3:1020\\|C5' /sys/kernel/debug/usb/devices 2>/dev/null | head -180",
 "sdr_agent_strings": "grep -a -i -o -E '.{0,45}(%s).{0,45}' /system/bin/dji_sdrs_agent 2>/dev/null | head -200" % pat_c5,
 "wlm_strings": "grep -a -i -o -E '.{0,45}(%s).{0,45}' /system/bin/dji_wlm 2>/dev/null | head -200" % pat_c5,
 "gfsk_strings": "grep -a -i -o -E '.{0,45}(%s).{0,45}' /system/bin/dji_gfsk_agent 2>/dev/null | head -200" % pat_c5,
 "mb_ctrl_strings2": "grep -a -i -o -E '.{0,45}(%s).{0,45}' /system/bin/dji_mb_ctrl 2>/dev/null | head -200" % pat_c5,
 "amt_test_strings": "grep -a -i -o -E '.{0,45}(%s).{0,45}' /system/bin/amt_test_cmd 2>/dev/null | head -200" % pat_c5,
 "libs": "ls /system/lib64 /vendor/lib64 2>/dev/null | grep -Ei 'duml|sdr|wlm|gfsk|modem|vcodec|media|vop|disp' | head -160",
 "wlm_cfg_hits": "grep -a -i -E 'iq|adc|fft|spectrum|analog|demod|tuner|raw|sdr|dump|link_mode|video' /system/etc/wlm_cfg.json 2>/dev/null | head -220",
 "gfsk_cfg_hits": "grep -a -i -E 'iq|adc|fft|spectrum|analog|demod|tuner|raw|sdr|dump|link_mode|video' /system/etc/gfsk_agent_cfg.json 2>/dev/null | head -160",
 "bb_dls_hits": "grep -a -i -E 'iq|adc|fft|spectrum|analog|demod|tuner|raw|sdr|dump|video' /system/etc/dji_bb_dls.json 2>/dev/null | head -220",
 "dji_json_sdr": "grep -a -i -E 'sdr_dump|sdr_raw|iq|adc|fft|spectrum|analog|demod|tuner|video_in|vtx|plane|raw' /system/etc/dji.json 2>/dev/null | head -250",
 "dt_rf": "find /proc/device-tree -maxdepth 4 \\( -iname '*sdr*' -o -iname '*c5*' -o -iname '*modem*' -o -iname '*rf*' -o -iname '*vtx*' -o -iname '*video*' \\) 2>/dev/null | head -120",
 "modules_rf": "ls /sys/module | grep -Ei 'dji|sdr|modem|nrf|video|vop|disp|rf|adc' | head -120",
 "video_in_params": "find /sys/module/dji_video_in /sys/module/dji_vtx -maxdepth 3 -type f 2>/dev/null | head -60; for f in /sys/module/dji_video_in/parameters/* /sys/module/dji_vtx/parameters/*; do [ -e $f ] && echo \"$f=$(cat $f 2>/dev/null)\"; done",
 "sdruart_tail": "ls -t /blackbox/flight*/sdrs/SDRUART-*.log 2>/dev/null | head -1 | xargs -r tail -n 120",
 "dji_json_video": "grep -a -i -E 'video_in|vtx|plane|disp|media_service|uvc|hdmi|dp_in|simulator|workmode' /system/etc/dji.json 2>/dev/null | head -250",
}
CMDS['video'] = {
 "proc_misc": "cat /proc/misc",
 "proc_devices": "cat /proc/devices",
 "test_disp_strings": "grep -a -o -E '.{0,45}(usage|argb|nv12|plane|video|setparam|dump|frame|dispc|display).{0,45}' /system/bin/test_disp 2>/dev/null | head -160",
 "mb_ctrl_strings": "grep -a -o -E '.{0,45}(usage|video|plane|h264|h265|jpeg|uvc|display|frame|simulator|mb_ctrl).{0,45}' /system/bin/dji_mb_ctrl 2>/dev/null | head -200",
 "test_disp_init": "cat /system/bin/test_disp_init.sh 2>/dev/null",
 "media_service_json": "cat /system/etc/dji_media_service.json 2>/dev/null",
 "media_cfg_hits": "grep -a -i -E 'uvc|video_in|plane|h264|h265|jpeg|simulator|mb_ctrl|work_mode' /system/etc/dji_media_service.json /system/etc/media_file2.json /system/etc/media_file2_setting.json 2>/dev/null | head -160",
 "video_in_sysfs": "find /sys -maxdepth 6 \\( -iname '*video_in*' -o -iname '*dji_vtx*' -o -iname '*disp_consumer*' -o -iname '*dji_display*' \\) 2>/dev/null | head -120",
 "v4l_names": "for v in /sys/class/video4linux/video*; do echo -n \"$v \"; cat $v/name 2>/dev/null; done",
 "dmesg_video": "dmesg | grep -Ei 'dji_video_in|video_in|dji_vtx|dji_display|dji_mb_ctrl|test_disp|uvc' | tail -160",
 "logcat_video": "logcat -d -b all 2>/dev/null | grep -Ei 'test_disp|dji_mb_ctrl|video_in|uvc|work_mode|plane 4' | tail -160",
 "misc_names": "for m in /sys/class/misc/*; do [ -e $m ] || continue; echo \"$m $(cat $m/dev 2>/dev/null) $(cat $m/name 2>/dev/null)\"; done 2>/dev/null | head -120",
 "display_feature": "cat /proc/display/feature 2>/dev/null; echo; cat /proc/display/status 2>/dev/null; echo; cat /proc/display/timing 2>/dev/null",
}
CMDS['all_ipc'] = {
 "all_fds": "for p in /proc/[0-9]*; do pid=${p##*/}; cmd=$(tr '\\0' ' ' < $p/cmdline 2>/dev/null); [ -z \"$cmd\" ] && continue; hits=$(ls -l $p/fd 2>/dev/null | grep -E 'ttyS|dji_|bulk|usb-ffs|/dev/bus/usb|socket'); [ -z \"$hits\" ] && continue; echo \"===== PID $pid $cmd\"; echo \"$hits\"; done",
 "dev_nodes": "ls -l /dev | grep -E 'dji|bulk|ttyS|usb|sdr|modem'; echo '--- misc ---'; cat /proc/misc",
 "misc_class": "ls -l /sys/class/misc 2>/dev/null",
 "hardlink_sys": "find /sys -maxdepth 6 \\( -iname '*hardlink*' -o -iname '*sdrs*' -o -iname '*modem*' -o -iname '*sparrow*' -o -iname '*usbpri*' \\) 2>/dev/null | head -200",
 "hardlink_dmesg": "dmesg | grep -i -E 'hardlink|usbpri|sdrs|sparrow|modem|c5' | tail -200",
 "proc_nodes": "ls /proc | grep -Ei 'dji|sdr|modem|sparrow|usbpri|hardlink'",
 "debug_nodes": "ls /sys/kernel/debug 2>/dev/null | grep -Ei 'dji|sdr|modem|usb|iio|hardlink'; find /sys/kernel/debug -maxdepth 3 \\( -iname '*sdr*' -o -iname '*modem*' -o -iname '*hardlink*' \\) 2>/dev/null | head -120",
 "hardlink_cfg": "grep -a -i -E 'hardlink|usbpri|sdrs|sparrow|modem' /system/etc/dji.json 2>/dev/null | head -250",
 "hardlink_libs": "ls /system/lib64 /vendor/lib64 2>/dev/null | grep -Ei 'hardlink|usbpri|sdr|modem|sparrow'; for f in /system/lib64/libhardlink* /vendor/lib64/libhardlink* /system/lib64/libusbpri* /vendor/lib64/libusbpri*; do [ -e $f ] || continue; echo \"===== $f\"; strings -n 5 $f 2>/dev/null | grep -Ei 'sdr|iq|adc|test|dump|raw|hardlink|usbpri|modem' | head -80; done",
 "sdrs_fds_full": "p=$(ps -A | grep dji_sdrs_agent | tr -s ' ' | cut -d' ' -f2 | head -1); [ -z \"$p\" ] && exit 0; echo PID=$p; ls -l /proc/$p/fd; echo '--- maps ---'; grep -Ei 'usbpri|duss|sdr|modem|hardlink|libdji' /proc/$p/maps | head -80",
 "unix_sockets": "cat /proc/net/unix 2>/dev/null",
}
CMDS['amt'] = {
 "init_rcs": "ls -l /system/etc/init | grep -Ei 'dji|amt|sys|sdr|wlm'; echo '--- amt.rc ---'; cat /system/etc/init/dji_amt.rc 2>/dev/null; echo '--- system.rc ---'; cat /system/etc/init/dji_system.rc 2>/dev/null",
 "amt_fds": "p=$(ps -A | grep ' dji_amt$' | tr -s ' ' | cut -d' ' -f2 | head -1); echo PID=$p; [ -n \"$p\" ] && ls -l /proc/$p/fd 2>/dev/null; [ -n \"$p\" ] && echo '--- maps ---' && grep -Ei 'usb|duss|dji|amt|sec|crypto' /proc/$p/maps 2>/dev/null | head -60",
 "amt_strings": "strings -n 4 /system/bin/dji_amt 2>/dev/null | grep -Ei 'factory|amt|ma channel|measure|antenna|rf|test|calib|rpmb|key|usb|duss|cmd|mode' | head -200",
 "factory_cfg": "grep -R -a -i -E 'start_factory|stop_factory|factory|AMT|MA Channel|measure|antenna|calib' /system/etc/init /system/etc/dji.json 2>/dev/null | head -240",
 "sys_factory_json": "grep -a -n -i -E 'start_factory|stop_factory|factory|perf_test|dji_amt|amt_service' /system/etc/dji.json 2>/dev/null | head -120",
}
CMDS['amt_proto'] = {
 "duss_err_decode": "for f in /system/lib64/libduml_frwk.so /system/lib64/libduml_util.so /system/lib64/libduml_osal.so; do echo \"== $f\"; strings -n 4 $f 2>/dev/null | grep -Ei 'DUSS|1007|1002|route|no.*ack|not.*(register|found|exist)|timeout|send.*fail|host' | head -50; done",
 "amt_proto": "echo '== dji_amt =='; strings -n 4 /system/bin/dji_amt 2>/dev/null | grep -Ei 'AMT|magic|header|factory|cmd|0x[0-9a-fA-F]{2,8}|req|ack|usb|bulk|frame|packet|id' | head -160; echo '== libamt_util =='; strings -n 4 /system/lib64/libamt_util.so 2>/dev/null | grep -Ei 'AMT|magic|header|factory|cmd|0x[0-9a-fA-F]{2,8}|req|ack|usb|bulk|frame|packet|id|sign' | head -120",
 "bulk_cfg": "grep -a -n -B 6 -A 25 'bulk' /system/etc/dji.json 2>/dev/null | head -220",
 "usb_gadget": "ls -l /config/usb_gadget/g1/functions 2>/dev/null; echo '--- strings ---'; for f in /config/usb_gadget/g1/functions/*/; do echo $f; done 2>/dev/null; echo '--- pc svc json ---'; python3 -c \"import json;d=json.load(open('/system/etc/dji.json'));print(json.dumps(d.get('pc_service') or d.get('process',{}).get('pc'),indent=1)[:2000])\" 2>/dev/null",
 "sysmode_service": "service list 2>/dev/null | grep -Ei 'sys|mode|dji' ; echo '--- props ---'; getprop | grep -Ei 'dji\\.|sysmode' | head -60",
}
CMDS['dji_sys'] = {
 "dji_sys_fds": "p=$(ps -A | grep ' dji_sys$' | tr -s ' ' | cut -d' ' -f2 | head -1); echo PID=$p; ls -l /proc/$p/fd 2>/dev/null; echo '--- maps ---'; grep -Ei 'usbpri|usbfs|duss|dji|amt|sec|crypto|usb' /proc/$p/maps 2>/dev/null | head -80",
 "dji_sys_strings": "strings -n 4 /system/bin/dji_sys 2>/dev/null | grep -Ei 'MA Channel|AMT|antenna|measure|rf|test|factory|rpmb|key|calib|sdr|iq|adc|spectrum|raw|dump|usbpri|usbfs|bulk|interface' | head -220",
 "dji_sys_cfg": "grep -a -i -E 'dji_sys|MA Channel|AMT|antenna|measure|factory|test|rpmb|calib' /system/etc/dji.json /system/etc/commands.json 2>/dev/null | head -240",
 "dji_sys_log": "logcat -d -b all 2>/dev/null | grep -Ei 'dji_sys|AMT|MA Channel|antenna|measure|factory' | tail -160",
 "dji_sys_dmesg": "dmesg | grep -Ei 'MA Channel|AMT|dji_sys|antenna|measure' | tail -120",
 "iface3": "cat /sys/bus/usb/devices/2-1:1.3/interface 2>/dev/null; cat /sys/bus/usb/devices/2-1:1.3/bInterfaceNumber 2>/dev/null; cat /sys/bus/usb/devices/2-1:1.3/driver/uevent 2>/dev/null; ls -l /sys/bus/usb/devices/2-1:1.3/",
}
CMDS['engpc'] = {
 "engpc_strings": "strings -n 4 /system/bin/dji_engpc 2>/dev/null | grep -Ei 'usage|/dev|tty|COM|port|baud|diag|process|test|rf|sdr|iq|adc|wcn|modem|host|eng_|callback' | head -260",
 "engpc_cfg": "grep -R -a -i -E 'engpc|COM_CP_DIAG|COM_DIAG|DATA_DIAG|DATA_WCN_DIAG|eng_diag' /system/etc/init /system/etc/dji.json /vendor/etc/init 2>/dev/null | head -200",
 "engpc_props": "getprop | grep -Ei 'engpc|eng_diag|diag|factory|amt'; echo '--- tty ---'; ls -l /dev/ttyS* /dev/ttyACM* /dev/ttyUSB* /dev/wwan* 2>/dev/null; echo '--- drivers ---'; cat /proc/tty/drivers 2>/dev/null",
 "engpc_log": "logcat -d -b all 2>/dev/null | grep -Ei 'engpc|eng_diag|COM_DIAG|CP_DIAG|processDiag' | tail -120; dmesg | grep -Ei 'engpc|eng_diag|diag' | tail -80",
 "amt_factory_strings": "strings -n 4 /system/bin/dji_amt 2>/dev/null | grep -Ei 'FactoryTest|factory|rf|sdr|antenna|wifi|bt|iq|adc|calib|test|cmd' | head -260",
 "amt_cfg2": "grep -a -n -i -B 3 -A 12 'amt_service\\|dji_amt\\|factory' /system/etc/dji.json 2>/dev/null | head -220",
 "init_engpc": "ls -l /system/etc/init | grep -Ei 'engpc|agent|amt|factory'; cat /system/etc/init/dji_agent.rc 2>/dev/null; cat /system/etc/init/dji_amt.rc 2>/dev/null",
}
CMDS['engpc2'] = {
 "engpc_dev": "ls -l /vendor/etc/engpc 2>/dev/null; echo '--- dev ---'; cat /vendor/etc/engpc/dev 2>/dev/null; echo '--- other ---'; for f in /vendor/etc/engpc/*; do [ -f $f ] && echo \"===== $f\" && cat $f; done 2>/dev/null",
 "engpc_strings2": "strings -n 4 /system/bin/dji_engpc 2>/dev/null | grep -Ei 'COM_|/dev|tty|baud|diag|open|host|port|modem|wcn|usb|acm|read|write|process|callback|test' | head -300",
 "amt_factory2": "strings -n 4 /system/bin/dji_amt 2>/dev/null | grep -Ei 'factory_debug|factory cmd|cmd is|rf|sdr|antenna|wifi|bt|calib|ssd|board|audio|speaker|test|factory' | head -300",
 "amt_all_cmds": "strings -n 3 /system/bin/dji_amt 2>/dev/null | grep -E '^[a-z_]{3,40}$' | head -300",
 "tty_info": "cat /proc/tty/drivers 2>/dev/null; echo '--- acm ---'; ls -l /dev/ttyACM* /dev/ttyGS* /dev/ttyHS* 2>/dev/null; echo '--- usb acm ---'; ls /sys/class/tty 2>/dev/null | head -80",
 "engpc_bin": "ls -l /system/bin/dji_engpc /system/bin/dji_amt; strings -n 4 /system/bin/dji_engpc 2>/dev/null | grep -Ei 'PC|host|usb|acm|diag' | head -120",
}
CMDS['engpc3'] = {
 "engpc_files": "find /vendor/etc/engpc -maxdepth 3 -type f 2>/dev/null | while read f; do echo \"===== $f\"; cat \"$f\"; done; echo '--- dirs ---'; ls -l /vendor/etc/engpc/dev /vendor/etc/engpc/chnl 2>/dev/null",
 "engpc_lib": "find /system /vendor -name 'libengpc_adapt.so' 2>/dev/null; for f in $(find /system /vendor -name 'libengpc_adapt.so' 2>/dev/null); do echo \"===== $f\"; strings -n 4 $f 2>/dev/null | grep -Ei 'diag|rf|sdr|iq|adc|test|cmd|port|tty|wcn|calib|factory|usb' | head -160; done",
 "agent_fds": "p=$(ps -A | grep ' dji_agent$' | tr -s ' ' | cut -d' ' -f2 | head -1); echo PID=$p; [ -n \"$p\" ] && ls -l /proc/$p/fd 2>/dev/null; [ -n \"$p\" ] && echo '--- maps ---' && grep -Ei 'usb|duss|engpc|amt|dji|acm' /proc/$p/maps 2>/dev/null | head -60",
 "agent_strings": "strings -n 4 /system/bin/dji_agent 2>/dev/null | grep -Ei 'factory|amt|engpc|diag|usb|acm|cmd|test|serial|port|pc' | head -200",
 "usb_config": "getprop | grep -Ei 'usb|acm|serial|engpc|factory'; echo '--- configfs ---'; ls -l /config/usb_gadget/g1 2>/dev/null; cat /config/usb_gadget/g1/configs/b.1/strings/0x409/configuration 2>/dev/null",
 "engpc_init": "grep -R -a -i 'engpc\\|libengpc_adapt' /system/etc/init /vendor/etc/init 2>/dev/null | head -120",
}
CMDS['engpc4'] = {
 "engpc_dev_dir": "ls -laR /vendor/etc/engpc 2>/dev/null | head -200; echo '--- files ---'; find /vendor/etc/engpc -maxdepth 3 \\( -type f -o -type l \\) -print -exec cat {} \\; 2>/dev/null | head -260",
 "engpc_strings3": "strings -n 4 /system/bin/dji_engpc 2>/dev/null | grep -Ei 'usage|autotest|vser|acm|tty|com_|config|argv|mode|diag|channel|chnl|start|stop|pc|host' | head -260",
 "engpc_lib2": "strings -n 4 /system/lib64/libengpc_adapt.so 2>/dev/null | grep -Ei 'diag|rf|sdr|iq|adc|test|cmd|port|tty|wcn|calib|factory|usb|vser|autotest' | head -220",
 "amt_factory3": "strings -n 4 /system/bin/dji_amt 2>/dev/null | grep -Ei 'factory_debug|factory|cmd|test|audio|ssd|board|rf|sdr|calib|antenna|wifi|bt|sec_|nonce|auth' | head -300",
 "factory_files": "ls -l /factory_data /data/dji/cfg 2>/dev/null | head -80; cat /data/dji/cfg/in_factory 2>/dev/null; cat /factory_data/board_id.txt 2>/dev/null",
 "engpc_help": "dji_engpc -h 2>&1 | head -60",
}
CMDS['factory_entry'] = {
 "amt_rc": "echo '=== dji_amt.rc ==='; cat /system/etc/init/dji_amt.rc 2>/dev/null; echo '=== dji_system.rc ==='; cat /system/etc/init/dji_system.rc 2>/dev/null; echo '=== dji_blackbox.rc ==='; cat /system/etc/init/dji_blackbox.rc 2>/dev/null",
 "service_list": "service list 2>/dev/null | grep -Ei 'sysmode|test|amt|duss|mode' ; echo '--- dumpsys ---'; dumpsys -l 2>/dev/null | grep -Ei 'sysmode|test|amt'",
 "test_domain_cfg": "grep -a -n -B 25 -A 10 'client_domain' /system/etc/dji.json 2>/dev/null | head -80",
 "amt_test_strings": "strings -n 3 /system/bin/dji_amt 2>/dev/null | grep -Ei 'test|diag|1e0|1e7|0x1e|client|domain|role|socket|listen|usb|amt' | head -120",
 "sysmode_binder": "strings -n 5 /system/lib64/libsysmode*.so /system/lib64/libdji_sysmode*.so 2>/dev/null | grep -Ei 'factory|scene|start_factory|ISysMode|set.*mode' | head -80; echo '--- libs ---'; ls /system/lib64 /vendor/lib64 2>/dev/null | grep -Ei 'sysmode|mode' | head -20",
}
CMDS['factory_precheck'] = {
 "factory_state_files": "ls -la /data/dji/cfg 2>/dev/null; echo '--- sysmode ---'; ls -la /data/sysmode_factory /data/sysmode 2>/dev/null; echo '--- top.cfg ---'; cat /data/dji/cfg/top.cfg 2>/dev/null; echo; echo '--- us.db ---'; ls -l /data/us.db /data/us_factory.db /data/us-bak.db 2>/dev/null; md5sum /data/us.db 2>/dev/null",
 "factory_props_cmdline": "getprop | grep -Ei 'factory|sysmode|boot.mode|usb.config' ; echo '--- cmdline ---'; cat /proc/cmdline",
 "factory_log": "logcat -d -b all 2>/dev/null | grep -Ei 'factory_debug|sys_amt_factory|factory_mode|in_factory|sysmode_factory|start_factory' | tail -80",
 "amt_proc": "p=$(pgrep -f 'dji_amt' | head -1); echo PID=$p; cat /proc/$p/cmdline 2>/dev/null | tr '\\0' ' '; echo; ls -l /proc/$p/fd 2>/dev/null | grep -Ei 'factory|sysmode|us.db|cfg' ; echo '--- threads ---'; ls /proc/$p/task 2>/dev/null | wc -l",
}
CMDS['ipc'] = {
 "proc_fds": "for p in $(ps -A | grep -E 'dji_sdrs_agent|dji_wlm|dji_gfsk_agent|dji_mb_ctrl|dji_glasses|dji_media' | tr -s ' ' | cut -d' ' -f2); do echo \"===== PID $p\"; tr '\\0' ' ' < /proc/$p/cmdline; echo; ls -l /proc/$p/fd 2>/dev/null | head -50; done",
 "sockets": "cat /proc/net/unix 2>/dev/null | head -120; echo '--- tcp ---'; cat /proc/net/tcp 2>/dev/null | head -60; echo '--- tcp6 ---'; cat /proc/net/tcp6 2>/dev/null | head -30; echo '--- netstat ---'; netstat -tlnp 2>/dev/null | head -60",
 "mb_ctrl_safe_full": "cat /system/bin/dji_mb_ctrl_safe.sh 2>/dev/null",
 "sdr_agent_strings": "strings -n 4 /system/bin/dji_sdrs_agent 2>/dev/null | grep -Ei 'sdr|iq|adc|test|dump|raw|cmd|msg|host|port|socket|sparrow|pigeon|uart|bulk' | head -200",
 "mb_ctrl_strings": "strings -n 4 /system/bin/dji_mb_ctrl 2>/dev/null | grep -Ei 'sdr|iq|adc|test|dump|raw|cmd|msg|host|port|socket|video|plane' | head -200",
 "amt_strings": "strings -n 4 /system/bin/amt_test_cmd 2>/dev/null | grep -Ei 'sdr|iq|adc|test|dump|raw|cmd|msg|rf|ant|mode' | head -200",
 "engpc_strings": "strings -n 4 /system/bin/dji_engpc 2>/dev/null | grep -Ei 'sdr|iq|adc|test|dump|raw|cmd|msg|rf|ant|mode' | head -200",
 "libs": "ls /system/lib64 /vendor/lib64 2>/dev/null | grep -Ei 'duml|duss|sdr|wlm|gfsk|modem|sparrow|dji' | head -160",
 "lib_strings": "for f in /system/lib64/libduml* /system/lib64/libduss* /system/lib64/libsdrs* /system/lib64/libwlm* /vendor/lib64/libsdrs* /vendor/lib64/libwlm*; do [ -e $f ] || continue; echo \"===== $f\"; strings -n 5 $f 2>/dev/null | grep -Ei 'sdr|iq|adc|test|dump|raw|spectrum|analog|demod|tuner' | head -80; done",
 "logcat_sdr": "logcat -d -b all 2>/dev/null | grep -Ei 'sdrs_agent|s2_|sparrow|duss|sdr_' | tail -200",
 "sdruart_cmds": "grep -R -a -i -m 60 -E 'help|shell|cmd|test|iq|adc|spectrum|analog|demod' /blackbox/flight*/sdrs 2>/dev/null | head -120",
 "dji_json_procs": "grep -a -i -E 'dji_sdrs_agent|dji_mb_ctrl|dji_wlm|vt_gnd|sdrs_agent' /system/etc/dji.json 2>/dev/null | head -200",
}
CMDS['mb'] = {
 "mb_ctrl_help": "dji_mb_ctrl -h 2>&1 | head -120",
 "mb_ctrl_all_strings": "strings -n 4 /system/bin/dji_mb_ctrl 2>/dev/null | head -600",
 "duss_libs": "ls /system/lib64 /vendor/lib64 2>/dev/null | grep -Ei 'duss|duml|mb|dji' | head -200",
 "etc_mb": "ls -l /system/etc /vendor/etc 2>/dev/null | grep -Ei 'mb|cmd|duss|service|json' | head -120",
 "dji_json_mb": "grep -a -i -E 'mb_ctrl|cmd_set|cmd_id|service_in_json|vt_gnd|sdrs_agent|duss' /system/etc/dji.json 2>/dev/null | head -300",
 "mb_json_files": "find /system/etc /vendor/etc -maxdepth 2 -type f \\( -iname '*mb*' -o -iname '*cmd*' -o -iname '*duss*' -o -iname '*service*' \\) 2>/dev/null | head -120",
}
CMDS['mb_info'] = {
 "mb_info": "dji_mb_ctrl -i 2>&1 | head -120; echo EXIT=$?",
 "duml_err_strings": "for f in $(find /system/lib64 /vendor/lib64 -name 'libduml*' 2>/dev/null); do echo \"== $f\"; strings -n 4 $f | grep -Ei 'duss|1002|error|timeout|route|no ack|not.*(found|exist)|unreach|denied|permission' | head -40; done",
 "console_raw_slow": "dji_mb_ctrl -S test -R diag -o 8000000 -g 14 -t 0 -s 9 -c 0x55 0064001868656c700d 2>&1 | tail -12; echo EXIT=$?",
 "mb_diag_json": "python3 -c \"import json;d=json.load(open('/system/etc/dji.json'));print(json.dumps(d.get('mb_diagnosis'),indent=1)[:3000])\" 2>/dev/null || grep -a -n -A 30 'mb_diagnosis' /system/etc/dji.json | head -60",
}
CMDS['memory_amt'] = {
 "mem_nodes": "id; getenforce; ls -l /dev/mem /dev/kmem /dev/port /proc/kcore 2>/dev/null",
 "mem_sysctls": "for f in /proc/sys/kernel/kptr_restrict /proc/sys/kernel/dmesg_restrict /proc/sys/kernel/perf_event_paranoid /proc/sys/kernel/yama/ptrace_scope; do echo -n \"$f=\"; cat $f 2>/dev/null; done",
 "partitions": "ls -l /dev/block/by-name 2>/dev/null | grep -Ei 'rpmb|otp|key|modem|persist|nv|env|boot|secure' ; echo '--- all count ---'; ls /dev/block/by-name 2>/dev/null | wc -l",
 "amt_bins": "ls -l /system/bin/dji_amt /system/bin/dji_sec /system/bin/amt_test_cmd 2>/dev/null",
 "amt_strings": "strings -n 4 /system/bin/dji_amt 2>/dev/null | grep -Ei 'key|rpmb|otp|amt|secure|test|cmd|mode|read|write|auth' | head -160",
 "amt_cfg": "grep -a -i -E 'amt|rpmb|otp|key|secure' /system/etc/dji.json 2>/dev/null | head -160",
 "iomem_reserved": "grep -Ei 'ram|reserved|secure|modem|trust' /proc/iomem 2>/dev/null | head -120",
 "securityfs": "ls -l /sys/kernel/security 2>/dev/null | head -40",
}
CMDS['sparrow_diag'] = {
 "diag_bin_strings": "for f in /system/bin/dji_sdrs_agent /system/bin/dji_sys /system/bin/dji_amt /system/bin/dji_engpc /system/bin/dji_mb_ctrl /system/bin/dji_wlm; do echo \"===== $f\"; strings -n 4 $f 2>/dev/null | grep -Ei 'modem_diag|bitscramb|scramb|sdr_dump|sdr_test|iq|adc|dma|diag|dump|test|ma channel|measure' | head -120; done",
 "diag_cfg_hits": "grep -R -a -i -E 'modem_diag|bitscramb|scramb|sdr_dump|sdr_test|iq|adc|dma|diag' /system/etc/dji.json /system/etc/dji_bb_dls.json /system/etc/commands.json /system/etc/wlm_cfg.json /system/etc/gfsk_agent_cfg.json 2>/dev/null | head -250",
 "diag_logs": "grep -R -a -i -m 80 -E 'modem_diag|bitscramb|scramb|sdr_dump|sdr_test|iq|adc|diag' /blackbox/flight*/sdrs 2>/dev/null | head -160",
 "diag_libs": "ls /system/lib64 /vendor/lib64 2>/dev/null | grep -Ei 'diag|sdr|modem|dsp|rf|dma|adc'; for f in /system/lib64/lib*diag* /vendor/lib64/lib*diag* /system/lib64/lib*sdr* /vendor/lib64/lib*sdr*; do [ -e $f ] || continue; echo \"===== $f\"; strings -n 5 $f 2>/dev/null | grep -Ei 'modem_diag|bitscramb|scramb|iq|adc|dma|sdr|dump|test' | head -80; done",
 "sdr_dump_cfg": "grep -a -n -i -A 25 -B 5 'sdr_dump' /system/etc/dji.json 2>/dev/null | head -160",
 "ma_channel_hits": "grep -R -a -i -m 50 -E 'MA Channel|ma_channel|manufactur|antenna|measure' /system/bin /system/etc 2>/dev/null | head -120",
}
CMDS['uart_console'] = {
 "uart_console_scan": "f=$(ls -t /blackbox/flight*/sdrs/SDRUART-*.log 2>/dev/null | head -1); echo FILE=$f; wc -l \"$f\"; grep -a -Ei 'shell|console|prompt|usage|unknown|invalid|sdr>|cmd list|command' \"$f\" 2>/dev/null | tail -60",
 "uart_iq_scan": "for f in $(ls -t /blackbox/flight*/sdrs/SDRUART-*.log 2>/dev/null | head -6); do echo \"== $f\"; grep -a -Ei 'adc|\\biq\\b|spectrum|fft|sample|raw data|dump' \"$f\" 2>/dev/null | tail -12; done",
 "amt_logs": "ls -la /data/dji/log 2>/dev/null | head -40; echo '--- any factory/debug logs ---'; find /data/dji -maxdepth 3 -type f 2>/dev/null | head -60",
 "wlm_sdr_strings": "for f in $(find /system/lib64 /vendor/lib64 -name 'libwlm*' 2>/dev/null); do echo \"== $f\"; strings -n 5 $f | grep -Ei 'sdr_shell|0x55|cmdset|cmd_id|diag|console|adc|iq|sample|raw|dump|rf' | head -60; done",
}
CMDS['usbmon'] = {
 "usbmon_avail": "ls -l /sys/kernel/debug/usb/usbmon 2>/dev/null; command -v timeout; command -v lsusb",
 "iface_strings": "for i in /sys/bus/usb/devices/2-1:1.*; do echo -n \"$i num=\"; cat $i/bInterfaceNumber 2>/dev/null; echo -n \" iface=\"; cat $i/interface 2>/dev/null; echo; done",
 "lsusb": "lsusb 2>/dev/null | head -40; lsusb -v -d 2ca3:1020 2>/dev/null | head -200",
 "usbmon_capture": "rm -f /data/local/tmp/usbmon_c5.txt; (timeout 2 cat /sys/kernel/debug/usb/usbmon/2u > /data/local/tmp/usbmon_c5.txt 2>/dev/null || head -4000 /sys/kernel/debug/usb/usbmon/2u > /data/local/tmp/usbmon_c5.txt 2>/dev/null); wc -l /data/local/tmp/usbmon_c5.txt; head -40 /data/local/tmp/usbmon_c5.txt; echo '--- endpoints/lengths ---'; awk '{print $3, $4, $5, $6, $7}' /data/local/tmp/usbmon_c5.txt | head -60",
 "usbmon_cleanup": "rm -f /data/local/tmp/usbmon_c5.txt; echo cleaned",
}
CMDS['wifi'] = {
 "wifi_dmesg": "dmesg | grep -i -E 'wlan|wifi|wcn|umw|rtl|bcm|qca|sdio|mmc|bluetooth|bt' | tail -250",
 "wifi_buses": "ls -l /sys/bus/sdio/devices /sys/bus/pci/devices /sys/class/net /sys/class/bluetooth /sys/class/ieee80211 2>/dev/null",
 "wifi_state": "cat /proc/net/wireless 2>/dev/null; rfkill list 2>/dev/null; cat /proc/modules 2>/dev/null | grep -Ei 'wlan|wifi|bt|bluetooth|cfg80211|mac80211'",
 "wifi_sysfs": "find /sys -maxdepth 6 \\( -iname '*wlan*' -o -iname '*wifi*' -o -iname '*sdio*' -o -iname '*bluetooth*' \\) 2>/dev/null | head -160",
 "wifi_cfg": "ls /vendor/etc/wifi /system/etc/wifi /vendor/firmware /vendor/lib64/modules 2>/dev/null | head -120",
 "wifi_props": "getprop | grep -i -E 'wifi|wlan|bt|bluetooth'",
 "wifi_bins": "ls /system/bin | grep -Ei 'wifi|wlan|bt|bluetooth|wpa'",
 "wifi_cli_strings": "grep -a -o -E '[ -~]{5,}' /system/bin/dji_wifi_cli 2>/dev/null | head -160",
 "net_dev": "cat /proc/net/dev",
 "mmc": "ls -l /sys/class/mmc_host 2>/dev/null; for d in /sys/class/mmc_host/*; do [ -e $d ] && echo $d $(cat $d/device/name 2>/dev/null); done",
 "pci": "ls -l /sys/bus/pci/devices 2>/dev/null; for d in /sys/bus/pci/devices/*; do [ -e $d ] && echo \"$d $(cat $d/vendor 2>/dev/null):$(cat $d/device 2>/dev/null) $(cat $d/class 2>/dev/null)\"; done | head -80",
 "sdio": "for d in /sys/bus/sdio/devices/*; do [ -e $d ] && echo \"$d $(cat $d/vendor 2>/dev/null):$(cat $d/device 2>/dev/null) $(cat $d/class 2>/dev/null)\"; done",
 "wifi_debugfs": "ls -l /sys/kernel/debug/ieee80211 2>/dev/null; find /sys/kernel/debug/ieee80211 -maxdepth 3 2>/dev/null | head -80",
}


TIMEOUTS = {'dump': 40, 'c5': 30, 'video': 25, 'all_ipc': 35, 'amt': 35, 'amt_proto': 45, 'dji_sys': 35, 'engpc': 40, 'engpc2': 40, 'engpc3': 40, 'engpc4': 30, 'factory_entry': 40, 'factory_precheck': 40, 'ipc': 35, 'mb': 30, 'mb_info': 45, 'memory_amt': 30, 'sparrow_diag': 40, 'uart_console': 45, 'usbmon': 30, 'wifi': 30}

if not n3ctl.start_root(log=print):
    raise SystemExit("no root")

index_lines = []
total = sum(len(v) for v in CMDS.values())
done = 0
for prefix, cmds in CMDS.items():
    to = TIMEOUTS.get(prefix, 30)
    for name, cmd in cmds.items():
        done += 1
        fname = "%s__%s.txt" % (prefix, name)
        print("===== [%d/%d] %s" % (done, total, fname))
        try:
            txt = n3ctl.run_root(cmd, timeout=to, retries=1)
        except Exception as exc:
            txt = "ERROR: %s" % exc
        open(os.path.join(out, fname), "w", encoding="utf-8", errors="replace").write(txt)
        index_lines.append(fname)
        for line in [x for x in txt.splitlines() if x.strip()][:8]:
            print("  ", line[:190])

n3ctl.stop_root(log=print)
open(os.path.join(out, "EVERYTHING_INDEX.txt"), "w", encoding="utf-8").write("\n".join(index_lines) + "\n")
print("saved", total, "files")
