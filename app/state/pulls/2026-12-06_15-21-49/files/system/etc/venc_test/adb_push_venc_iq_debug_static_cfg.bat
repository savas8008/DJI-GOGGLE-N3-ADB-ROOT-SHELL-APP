adb remount
adb shell "setenforce 0"
adb shell "rm /system/etc/venc_wl_iq_debug_enable -rf"
adb shell "rm /system/etc/venc_wl_iq_debug_disable -rf"
adb shell "rm /system/etc/venc_storage_iq_debug_enable -rf"
adb shell "rm /system/etc/venc_storage_iq_debug_disable -rf"

adb push venc_iq_debug_static.cfg /system/etc/
