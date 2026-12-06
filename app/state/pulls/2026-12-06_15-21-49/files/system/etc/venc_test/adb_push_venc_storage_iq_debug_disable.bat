adb remount
adb shell "setenforce 0"
adb shell "rm /system/etc/venc_iq_debug_static.cfg -rf"
adb shell "rm /system/etc/venc_storage_iq_debug_enable -rf"
adb shell "touch /system/etc/venc_storage_iq_debug_disable"
