rem 分析sdcard的格式化问题, log文件是system.log
python .\auto_analysis.py -t format -l system.log -a sdcard0
rem 分析eMMC media分区的挂载问题,出错时间点是4-2 15:59
python .\auto_analysis.py -t mount -l system.log -a emulated --time "4-2 15:59"
