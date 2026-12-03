#!/bin/sh
# Switch the USB gadget to ADB (19d2:0581) and start adbd. B01–B04 通用。
# Gadget 路径随固件不同（B01–B03 为 /sys/class/android_usb/android0，
# B04 为 /sys/devices/virtual/android_usb/android0），脚本内自动探测。
# ECM 网卡仅在固件支持 ecm 函数时出现；出现则加入 br0，主机会经设备 DHCP
# 取得 192.168.0.2，可通过 USB 打开 http://192.168.0.1/。
# Run on device via AT+shell=sh /tmp/usb_dbg.sh
# 注意：AT 行写入会丢弃含 ; < 的行，保持一行一命令，不要用 && ; | 等写法。
trap "" HUP
exec >/tmp/usb_dbg.log
exec 2>/dev/null
D=/sys/devices/virtual/android_usb/android0
if [ -d /sys/class/android_usb/android0 ]
then
D=/sys/class/android_usb/android0
fi
echo 0 > $D/enable
sleep 1
echo ecm > $D/functions
grep -q ecm $D/functions
if [ $? -ne 0 ]
then
echo adb,serial,diag > $D/functions
else
echo ecm,adb,serial,diag > $D/functions
fi
echo 19d2 > $D/idVendor
echo 0581 > $D/idProduct
echo 1 > $D/enable
sleep 5
if [ -d /sys/class/net/usblan0 ]
then
ifconfig usblan0 up
brctl addif br0 usblan0
fi
/bin/adbd &
echo end
