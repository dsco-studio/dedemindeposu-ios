#!/bin/bash
# emulatorde: kur, ac, goruntu al, dokun, hata kaydi
mkdir -p cik; adb shell getprop ro.product.cpu.abilist | tee cik/abi.txt; adb install -r universal.apk || { echo KURULAMADI > cik/sonuc.txt; exit 0; }
adb shell settings put global window_animation_scale 0; adb logcat -c
EK=""; [ "$API" = gl ] && EK='-e unity -force-gles31'
AK=$(adb shell cmd package resolve-activity --brief $PAKET | tail -1 | tr -d '\r'); echo "acilis $AK" >> cik/sonuc.txt; adb shell am start -n "$AK" $EK | tee -a cik/sonuc.txt
cek(){ adb exec-out screencap -p > cik/$1.png; echo "$1 $(adb shell pidof $PAKET)" >> cik/sonuc.txt; }
for i in 1 2 3 4 5 6; do sleep 12; cek a$i; done
# izin/riza pencereleri icin ortadaki ve alttaki dugmelere dokun
W=$(adb shell wm size | grep -oE '[0-9]+x[0-9]+' | tail -1); X=${W%x*}; Y=${W#*x}; echo "boy $W" >> cik/sonuc.txt
t(){ adb shell input tap $((X*$1/1000)) $((Y*$2/1000)); sleep 9; cek $3; }
t 500 640 b1; t 830 830 b2; t 500 640 b3; adb shell input swipe $((X*400/1000)) $((Y*450/1000)) $((X*700/1000)) $((Y*600/1000)) 1500; sleep 6; cek b4
adb shell input keyevent 4; sleep 5; cek g1; adb shell input keyevent 4; sleep 5; cek g2
adb logcat -d > cik/log.txt; grep -E "Unity|AndroidRuntime|DEBUG|FATAL|libc|Vulkan" cik/log.txt | head -400 > cik/unity.txt; adb shell dumpsys meminfo $PAKET | head -40 > cik/bellek.txt; gzip -9 cik/log.txt; exit 0
