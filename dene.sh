#!/bin/bash
# emulatorde: kur, ac, goruntu al, dokun, hata kaydi. Emulatorun 64 bit ceviricisi Unity 6'yi calistiramiyor (SEVL komutu) -> 32 bit kitaplik kurulur.
rm -rf cik; mkdir -p cik; adb shell getprop ro.product.cpu.abilist | tee cik/abi.txt; adb install --abi armeabi-v7a -r universal.apk || { echo KURULAMADI > cik/sonuc.txt; exit 0; }
adb shell wm size 540x1200; adb shell wm density 210; sleep 3; adb shell settings put global window_animation_scale 0; adb logcat -c
EK=""; [ "$API" = gl ] && EK='-e unity -force-gles30'
AK=$(adb shell cmd package resolve-activity --brief $PAKET | tail -1 | tr -d '\r'); echo "acilis $AK" >> cik/sonuc.txt; T0=$(date +%s%N); adb shell am start -n "$AK" $EK | tee -a cik/sonuc.txt
cek(){ local t=$(( ($(date +%s%N)-T0)/1000000 )); adb exec-out screencap -p > cik/$1.png; echo "$1 $t ms pid $(adb shell pidof $PAKET)" >> cik/sonuc.txt; }
if [ "$API" = gl ]; then sleep 9; adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1; if adb shell cat /sdcard/u.xml 2>/dev/null | grep -q 'hardware requirements'; then echo UYARI >> cik/sonuc.txt; adb shell input tap 430 660; fi; fi
for i in $(seq -w 1 34); do cek h$i; done   # acilis: araliksiz
# ana sayfa gelene kadar bekle (oyun gunlugu: ACILIS|ana sayfa|sn), en cok 7 dk
for i in $(seq -w 1 42); do sleep 8; cek a$i; adb logcat -d -s Unity | grep -q 'ACILIS|ana sayfa' && break; done; adb logcat -d -s Unity | grep -o 'ACILIS|.*' | tee -a cik/sonuc.txt; sleep 12; cek ev
W=$(adb shell wm size | grep -oE '[0-9]+x[0-9]+' | tail -1); X=${W%x*}; Y=${W#*x}; echo "boy $W" >> cik/sonuc.txt
t(){ adb shell input tap $((X*$1/1000)) $((Y*$2/1000)); sleep ${4:-7}; [ -n "$3" ] && cek $3; }
s(){ adb shell input swipe $((X*$1/1000)) $((Y*$2/1000)) $((X*$3/1000)) $((Y*$4/1000)) ${5:-1400}; }
geri(){ adb shell input keyevent 4; sleep ${2:-4}; cek $1; }
case $OYUN in
 cay)  # ana sayfa -> OYNA -> Bolum 1: 1->3, 2->1, 3->2 -> kazandin -> sonraki bolum -> geri (ev) -> geri (sorar) -> geri (cikar)
  t 500 630 o1 14; cek o2
  t 228 560 b1 4; t 760 560 b2 10; t 492 560 b3 4; t 228 560 b4 10; t 760 560 b5 4; t 492 560 b6 12; sleep 8; cek b7; sleep 8; cek b8; geri g0 14; t 500 630 c1 16; cek c2; geri g1 10; geri g2 3; sleep 5; adb shell 'input keyevent 4; sleep 1; input keyevent 4'; sleep 5; cek g5; adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | tee -a cik/sonuc.txt;;
 hali)
  t 820 845 o1 16; cek o2; sleep 8; cek o3
  for k in 1 2 3; do for y in 232 268 304 340 376 412 448 484 520 556 592 628 664; do s 70 $y 930 $((y+12)) 800; s 930 $((y+12)) 70 $((y+24)) 800; done; sleep 3; cek b$k; done; sleep 14; cek b4; sleep 14; cek b5; sleep 14; cek b6; geri g0 16; geri g1 10; geri g2 3; sleep 5; adb shell 'input keyevent 4; sleep 1; input keyevent 4'; sleep 5; cek g5; adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | tee -a cik/sonuc.txt;;
 uu)   # ana sayfa -> OYNA -> 1. bolum: tahtaya satir satir dokun (uclu olur) -> geri (ev) -> geri (sorar) -> geri (cikar)
  t 500 743 o1 14; cek o2; k=0; for y in 300 390 480 560 640; do for x in 140 370 610 850; do t $x $y '' 1.2; done; k=$((k+1)); cek b$k; done; sleep 8; cek b6; sleep 6; cek b7; geri g0 14; geri g1 10; geri g2 3; sleep 5; adb shell 'input keyevent 4; sleep 1; input keyevent 4'; sleep 5; cek g5; adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | tee -a cik/sonuc.txt;;
 vz)   # ana sayfa -> BOLUM 1 -> WOLF, FORT (Ingilizce) -> kazandin -> geri (ev) -> geri (sorar) -> geri (cikar)
  yol(){ local C="input motionevent DOWN $((X*$1/1000)) $((Y*$2/1000)); sleep .4"; shift 2; while [ -n "$1" ]; do C="$C; input motionevent MOVE $((X*$1/1000)) $((Y*$2/1000)); sleep .4"; SX=$((X*$1/1000)); SY=$((Y*$2/1000)); shift 2; done; adb shell "$C"; cek $AD; adb shell "input motionevent UP $SX $SY"; }
  t 500 850 o1 14; cek o2; AD=y1 yol 518 465 457 525 634 525 720 600; sleep 7; cek b1; geri k1 6; AD=y2 yol 720 600 545 600 365 610 280 525; sleep 7; cek b2; sleep 6; cek b3; geri g0 14; cek g0b; geri g1 10; geri g2 3; sleep 5; adb shell 'input keyevent 4; sleep 1; input keyevent 4'; sleep 5; cek g5; adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | tee -a cik/sonuc.txt;;
 pt)   # ilk acilis dogrudan 1. bolum: kirmizi vapur, mavi vapur -> kazandin -> geri (ev) -> geri (sorar) -> geri (cikar)
  cek o1; t 377 606 b1 10; t 622 606 b2 10; t 500 606 b3 8; t 377 606 b4 8; sleep 8; cek b5; geri g0 14; cek g0b; geri g1 10; geri g2 3; sleep 5; adb shell 'input keyevent 4; sleep 1; input keyevent 4'; sleep 5; cek g5; adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | tee -a cik/sonuc.txt;;
esac
adb logcat -d > cik/log.txt; grep -E "Unity|AndroidRuntime|DEBUG|FATAL|libc|Vulkan" cik/log.txt | head -400 > cik/unity.txt; adb shell dumpsys meminfo $PAKET | head -40 > cik/bellek.txt; gzip -9 cik/log.txt; exit 0
