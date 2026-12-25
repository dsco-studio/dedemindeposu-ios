#!/bin/bash
# emulatorde: kur, ac, goruntu al, dokun, hata kaydi. Emulatorun 64 bit ceviricisi Unity 6'yi calistiramiyor (SEVL komutu) -> 32 bit kitaplik kurulur.
rm -rf cik; mkdir -p cik; adb shell getprop ro.product.cpu.abilist | tee cik/abi.txt; adb install --abi armeabi-v7a -r universal.apk || { echo KURULAMADI > cik/sonuc.txt; exit 0; }
adb shell wm size 540x1200; adb shell wm density 210; sleep 3; adb shell settings put global window_animation_scale 0; adb logcat -c
EK=""; [ "$API" = gl ] && EK='-e unity -force-gles30'
AK=$(adb shell cmd package resolve-activity --brief $PAKET | tail -1 | tr -d '\r'); echo "acilis $AK" >> cik/sonuc.txt; T0=$(date +%s%N); adb shell am start -n "$AK" $EK | tee -a cik/sonuc.txt
cek(){ local t=$(( ($(date +%s%N)-T0)/1000000 )); adb exec-out screencap -p > cik/$1.png; echo "$1 $t ms pid $(adb shell pidof $PAKET)" >> cik/sonuc.txt; }
if [ "$API" = gl ]; then sleep 9; adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1; if adb shell cat /sdcard/u.xml 2>/dev/null | grep -q 'hardware requirements'; then echo UYARI >> cik/sonuc.txt; adb shell input tap 430 660; fi; fi
for i in $(seq -w 1 34); do cek h$i; done   # acilis: araliksiz
for i in 1 2 3 4 5 6; do sleep 8; cek a$i; done
W=$(adb shell wm size | grep -oE '[0-9]+x[0-9]+' | tail -1); X=${W%x*}; Y=${W#*x}; echo "boy $W" >> cik/sonuc.txt
t(){ adb shell input tap $((X*$1/1000)) $((Y*$2/1000)); sleep ${4:-7}; [ -n "$3" ] && cek $3; }
s(){ adb shell input swipe $((X*$1/1000)) $((Y*$2/1000)) $((X*$3/1000)) $((Y*$4/1000)) ${5:-1400}; }
geri(){ adb shell input keyevent 4; sleep ${2:-4}; cek $1; }
case $OYUN in
 cay)  # Bolum 1: 1->3, 2->1, 3->2
  t 228 560 b1 3; t 760 560 b2 9; t 492 560 b3 3; t 228 560 b4 9; t 760 560 b5 3; t 492 560 b6 14; sleep 8; cek b7; geri g1 6; geri g2 5; geri g3 3; geri g4 4;;
 hali)
  for y in 330 370 410 450 490 530 570; do s 200 $y 800 $((y+20)); s 800 $((y+20)) 200 $((y+38)); done; sleep 4; cek b1
  for y in 330 370 410 450 490 530 570; do s 200 $y 800 $((y+20)); s 800 $((y+20)) 200 $((y+38)); done; sleep 12; cek b2; sleep 10; cek b3; geri g1 6; geri g2 5; geri g3 3; geri g4 4;;
esac
adb logcat -d > cik/log.txt; grep -E "Unity|AndroidRuntime|DEBUG|FATAL|libc|Vulkan" cik/log.txt | head -400 > cik/unity.txt; adb shell dumpsys meminfo $PAKET | head -40 > cik/bellek.txt; gzip -9 cik/log.txt; exit 0
