#!/bin/bash
# emulatorde: kur, ac, goruntu al, dokun, hata kaydi. Emulatorun 64 bit ceviricisi Unity 6'yi calistiramiyor (SEVL komutu) -> 32 bit kitaplik kurulur.
rm -rf cik; mkdir -p cik; adb shell getprop ro.product.cpu.abilist | tee cik/abi.txt; adb install --abi armeabi-v7a -r universal.apk || { echo KURULAMADI > cik/sonuc.txt; exit 0; }
adb(){ timeout 90 "$(command -v /usr/local/lib/android/sdk/platform-tools/adb || type -P adb)" "$@"; }   # sanal telefon cokerse adb sonsuza dek beklemesin (31 Ara 2026)
( "$(type -P adb)" logcat -v time > cik/canli.txt 2>&1 & )
( while true; do echo "$(date +%T) $(free -m | awk 'NR==2{print "bos",$7,"kullanilan",$3}') $(ps -eo rss,comm --sort=-rss | awk 'NR==2{print int($1/1024),$2}')"; sleep 2; done > cik/ev_bellek.txt 2>&1 & )      # bulut makinesinin bellegi: sanal telefon bellek yetmedigi icin mi kapaniyor      # canli gunluk: cokmeden onceki son satirlar kalir
adb shell wm size 540x1200; adb shell wm density 210; sleep 3; adb shell settings put global window_animation_scale 0; adb logcat -c
EK=""; case $API in gl|ag) EK='-e unity -force-gles30';; esac
[ "$API" = ag ] && { adb shell svc wifi disable; adb shell svc data disable; sleep 4; echo "ag kapali: $(adb shell ping -c1 -W2 8.8.8.8 2>&1 | tail -1)" >> cik/sonuc.txt; }
AK=$(adb shell cmd package resolve-activity --brief $PAKET | tail -1 | tr -d '\r'); echo "acilis $AK" >> cik/sonuc.txt; T0=$(date +%s%N); adb shell am start -n "$AK" $EK | tee -a cik/sonuc.txt
cek(){ local t=$(( ($(date +%s%N)-T0)/1000000 )); adb exec-out screencap -p > cik/$1.png; echo "$1 $t ms pid $(adb shell pidof $PAKET)" >> cik/sonuc.txt; }
if [ "$API" = gl ] || [ "$API" = ag ]; then sleep 9; adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1; if adb shell cat /sdcard/u.xml 2>/dev/null | grep -q 'hardware requirements'; then echo UYARI >> cik/sonuc.txt; adb shell input tap 430 660; fi; fi
if [ "$API" = ag ]; then   # 2 Oca 2027: internetsiz ilk acilis: reklam/onay baslayamaz; internet gelince kendiliginden baslamali. Sonra gun ileri alinir: oyun one gelince ana sayfa yenilenip gunun hediyesi acilmali.
  bekle(){ for i in $(seq 1 60); do [ "$(adb get-state 2>/dev/null | tr -d '\r')" = device ] || { echo "SANAL TELEFON COKTU" >> cik/sonuc.txt; gzip -9 -f cik/canli.txt; exit 0; }; adb logcat -d -s Unity | grep -q 'ACILIS|ana sayfa' && break; sleep 5; done; sleep ${1:-12}; }
  say(){ adb logcat -d > l.txt; echo "SAY $1 | onay $(grep -c 'UserMessagingPlatform' l.txt) | reklam istegi $(grep -c 'sent from a test device' l.txt) | UMP uyari $(grep -c 'UMP' l.txt) | cokme $(grep -cE 'FATAL EXCEPTION|signal 11|signal 6' l.txt)" | tee -a cik/sonuc.txt; }
  case $OYUN in hali) OK=ph2_;; cay) OK=co1_;; esac
  bekle 25; cek ilk; say ilk_internetsiz; adb root | tee -a cik/sonuc.txt; sleep 5; adb wait-for-device; adb shell am force-stop $PAKET; sleep 3
  F=/data/data/$PAKET/shared_prefs/$PAKET.v2.playerprefs.xml; adb pull $F p.xml; cp p.xml cik/once.xml
  OK=$OK python3 - <<'P'
import re,os
o=os.environ['OK']; s=open('p.xml',encoding='utf-8').read()
for k,v in {o+'level':6,o+'tut':0x7fffffff}.items():
    s=re.sub(r'\s*<int name="%s" value="[^"]*" ?/>'%k,'',s); s=s.replace('</map>','    <int name="%s" value="%d" />\n</map>'%(k,v))
open('p.xml','w',encoding='utf-8').write(s)
P
  U=$(adb shell stat -c %u:%g $F | tr -d '\r'); adb push p.xml $F; adb shell chown $U $F; adb shell chmod 660 $F; adb shell restorecon $F
  adb logcat -c; adb shell am start -n "$AK" -e unity -force-gles30; bekle 25; cek ev1; say ev_internetsiz; adb shell input keyevent 4; sleep 4; cek ev2; sleep 20; say ev_internetsiz2
  adb shell svc wifi enable; adb shell svc data enable; echo "AG ACILDI $(( ($(date +%s%N)-T0)/1000000 )) ms" >> cik/sonuc.txt; for i in 1 2 3 4 5 6 7 8 9 10; do sleep 9; say agli$i; done; cek ev3
  adb shell input keyevent 3; sleep 4; cek arka; G=$(adb shell date +%s | tr -d '\r'); adb shell settings put global auto_time 0; adb shell date @$((G+86400)) | tee -a cik/sonuc.txt
  adb shell monkey -p $PAKET -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; for i in 1 2 3 4 5; do sleep 3; cek ertesi$i; done; adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | tee -a cik/sonuc.txt; say ertesi
  adb logcat -d > cik/log.txt; grep -E " Ads |Unity|UserMessaging|AndroidRuntime|FATAL" cik/log.txt | tail -500 > cik/unity.txt; gzip -9 cik/log.txt; exit 0
fi
if [ "$API" = reklam2 ]; then   # Pati: reklam acikken ana ekrana cikilip oyuna simgeden donulurse perde takiliyor mu; ikinci turda reklami kapatma denemesi
  bekle(){ for i in $(seq 1 60); do adb logcat -d -s Unity | grep -q 'ACILIS|ana sayfa' && break; sleep 5; done; sleep ${1:-12}; }
  D(){ adb shell input tap $((540*$1/1000)) $((1200*$2/1000)); }
  ON(){ adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | grep -oE '[A-Za-z.0-9]+/[A-Za-z.0-9_]+' | sed "s/^/$1 /" >> cik/sonuc.txt; }
  bekle 25; cek ilk; adb root | tee -a cik/sonuc.txt; sleep 5; adb wait-for-device; adb shell am force-stop $PAKET; sleep 3
  F=/data/data/$PAKET/shared_prefs/$PAKET.v2.playerprefs.xml; adb pull $F p.xml
  python3 - <<'P'
import re
s=open('p.xml',encoding='utf-8').read()
for k,v in {'pv1_bolum':13,'pv1_ogretici':0x7fffffff}.items():
    s=re.sub(r'\s*<int name="%s" value="[^"]*" ?/>'%k,'',s); s=s.replace('</map>','    <int name="%s" value="%d" />\n</map>'%(k,v))
open('p.xml','w',encoding='utf-8').write(s)
P
  U=$(adb shell stat -c %u:%g $F | tr -d '\r'); adb push p.xml $F; adb shell chown $U $F; adb shell chmod 660 $F; adb shell restorecon $F
  adb logcat -c; adb shell am start -n "$AK"; bekle 20; cek ev; D 500 930; sleep 16
  kaybet(){ for i in $(seq 1 11); do case $((i%3)) in 1) D 256 733;; 2) D 500 733;; 0) D 745 733;; esac; sleep 3.6; done; sleep 5; cek $1; }
  uctur(){ for tur in 1 2 3; do kaybet $1k$tur; [ $tur != 3 ] && { D 565 643; sleep 14; }; done; D 565 643; echo "$1 YENIDEN $(( ($(date +%s%N)-T0)/1000000 )) ms" >> cik/sonuc.txt; for i in $(seq -w 1 12); do cek $1p$i; done; sleep 18; cek $1reklam; ON $1reklam; }
  uctur A
  adb shell input keyevent 3; sleep 5; cek Aev; ON Aev                                  # reklam acikken ana ekrana cik
  adb shell monkey -p $PAKET -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; for i in $(seq -w 1 12); do cek Ad$i; done; ON Adon   # simgeye bas
  sleep 6; cek Abekle; D 500 500; sleep 5; cek Adokun; sleep 8; cek Ayeni; ON Ayeni      # perde duruyorsa dokununca oyun surmeli
  uctur B
  adb shell input keyevent 4; sleep 4; cek Bgeri; ON Bgeri
  for p in "50 30" "950 30" "50 50" "950 50"; do adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | grep -q AdActivity || break; D $p; sleep 4; cek "Bx${p/ /_}"; done; ON Bkapat
  if adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | grep -q AdActivity; then adb shell am start -n "$AK" --activity-clear-top --activity-single-top >/dev/null; echo "B: reklam ustten kapatildi" >> cik/sonuc.txt; fi
  for i in $(seq -w 1 8); do cek Bs$i; done; sleep 6; cek Bbekle; D 500 500; sleep 5; cek Bdokun; ON Bson; D 256 733; sleep 6; cek Bson
  adb logcat -d > cik/log.txt; grep -E " Ads |Unity|AndroidRuntime|FATAL|inter_ad|AdActivity" cik/log.txt | tail -400 > cik/unity.txt; gzip -9 cik/log.txt; exit 0
fi
if [ "$API" = reklam ]; then   # Pati: gercek (emulatorde test) gecis reklami + reklam perdesi. Kayit 13. bolume alinir, uc kez kaybedilip "Yeniden"e basilir.
  bekle(){ for i in $(seq 1 60); do adb logcat -d -s Unity | grep -q 'ACILIS|ana sayfa' && break; sleep 5; done; sleep ${1:-12}; }
  D(){ adb shell input tap $((540*$1/1000)) $((1200*$2/1000)); }
  bekle 25; cek ilk; adb root | tee -a cik/sonuc.txt; sleep 5; adb wait-for-device; adb shell am force-stop $PAKET; sleep 3
  F=/data/data/$PAKET/shared_prefs/$PAKET.v2.playerprefs.xml; adb shell ls -la /data/data/$PAKET/shared_prefs | tee -a cik/sonuc.txt; adb pull $F p.xml; cp p.xml cik/once.xml
  python3 - <<'P'
import re
s=open('p.xml',encoding='utf-8').read()
for k,v in {'pv1_bolum':13,'pv1_ogretici':0x7fffffff}.items():
    s=re.sub(r'\s*<int name="%s" value="[^"]*" ?/>'%k,'',s); s=s.replace('</map>','    <int name="%s" value="%d" />\n</map>'%(k,v))
open('p.xml','w',encoding='utf-8').write(s)
P
  U=$(adb shell stat -c %u:%g $F | tr -d '\r'); adb push p.xml $F; adb shell chown $U $F; adb shell chmod 660 $F; adb shell restorecon $F; adb shell ls -la $F | tee -a cik/sonuc.txt
  adb logcat -c; adb shell am start -n "$AK"; bekle 20; cek ev; D 500 930; sleep 16; cek oyun
  for tur in 1 2 3; do
    for i in $(seq 1 16); do case $((i%3)) in 1) D 256 733;; 2) D 500 733;; 0) D 745 733;; esac; sleep 4; done; sleep 4; cek k$tur
    if [ $tur != 3 ]; then D 565 643; sleep 16; cek r$tur; fi
  done
  echo "REKLAM $(( ($(date +%s%N)-T0)/1000000 )) ms" >> cik/sonuc.txt; for i in 1 2 3 4 5 6; do D 565 643; done   # sabirsiz oyuncu: art arda basar
  for i in $(seq -w 1 26); do cek p$i; done; adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | tee -a cik/sonuc.txt
  sleep 25; cek reklam1; adb shell input keyevent 4; for i in $(seq -w 1 10); do cek q$i; done; adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | tee -a cik/sonuc.txt
  if adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | grep -q AdActivity; then for p in "60 45" "940 45" "60 60" "940 60"; do D $p; sleep 3; cek "x${p/ /_}"; adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | grep -q AdActivity || break; done; adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | tee -a cik/sonuc.txt; fi
  sleep 10; cek son1; D 256 733; sleep 8; cek son2      # perde kalkti mi, yeni oyun dokunmaya yanit veriyor mu
  adb logcat -d > cik/log.txt; grep -E " Ads |Unity|AndroidRuntime|FATAL|inter_ad" cik/log.txt | tail -300 > cik/unity.txt; gzip -9 cik/log.txt; exit 0
fi
for i in $(seq -w 1 34); do cek h$i; done   # acilis: araliksiz
# ana sayfa gelene kadar bekle (oyun gunlugu: ACILIS|ana sayfa|sn), en cok 7 dk
N=42; [ $OYUN = lk ] && N=22   # Lokum gunluge "ana sayfa" yazmaz
for i in $(seq -w 1 $N); do sleep 8; [ "$(adb get-state 2>/dev/null | tr -d '\r')" = device ] || { echo "SANAL TELEFON COKTU a$i" >> cik/sonuc.txt; tail -c 400000 cik/canli.txt > cik/son.txt; gzip -9 -f cik/canli.txt; exit 0; }; cek a$i; adb logcat -d -s Unity | grep -q 'ACILIS|ana sayfa' && break; done; adb logcat -d -s Unity | grep -o 'ACILIS|.*' | tee -a cik/sonuc.txt; sleep 12; cek ev
W=$(adb shell wm size | grep -oE '[0-9]+x[0-9]+' | tail -1); X=${W%x*}; Y=${W#*x}; echo "boy $W" >> cik/sonuc.txt
t(){ adb shell input tap $((X*$1/1000)) $((Y*$2/1000)); sleep ${4:-7}; [ -n "$3" ] && cek $3; }
s(){ adb shell input swipe $((X*$1/1000)) $((Y*$2/1000)) $((X*$3/1000)) $((Y*$4/1000)) ${5:-1400}; }
geri(){ adb shell input keyevent 4; sleep ${2:-4}; cek $1; }
case $OYUN in
 lk)   # Lokum Ustasi: ilk acilis; sonra kayit 150. bolume alinir (serbet + sandik): ev -> yol -> baslangic karti -> tahta -> yan yana yer degistirmeler
  cek o1; t 500 754 o2 7; t 500 722 o3 9; adb root | tee -a cik/sonuc.txt; sleep 5; adb wait-for-device; adb shell am force-stop $PAKET; sleep 3
  F=/data/data/$PAKET/shared_prefs/$PAKET.v2.playerprefs.xml; adb pull $F p.xml; cp p.xml cik/once.xml
  python3 - <<'P'
import re
s=open('p.xml',encoding='utf-8').read()
for k,v in {'lu1_level':149,'lu1_map':149,'lu1_tips':-1}.items():
    s=re.sub(r'\s*<int name="%s" value="[^"]*" ?/>'%k,'',s); s=s.replace('</map>','    <int name="%s" value="%d" />\n</map>'%(k,v))
open('p.xml','w',encoding='utf-8').write(s)
P
  U=$(adb shell stat -c %u:%g $F | tr -d '\r'); adb push p.xml $F; adb shell chown $U $F; adb shell chmod 660 $F; adb shell restorecon $F
  adb shell am start -n "$AK" $EK; for i in $(seq -w 1 24); do sleep 8; cek r$i; done; cek e0; t 944 160 e1 6; t 500 754 e2 8; t 500 944 e3 6; t 500 722 e4 14; cek e5      # e1: gunluk hediye penceresi kapanir
  adb shell input keyevent 4; sleep 4; cek e6; adb shell input keyevent 4; sleep 4; cek e7      # mola acilir, kapanir
  n=0; for r in 0 1 2 3 4 5 6 7 8; do for c in 0 2 4 6; do s $(( (60+53*c)*1000/540 )) $(( (405+53*r)*1000/1200 )) $(( (113+53*c)*1000/540 )) $(( (405+53*r)*1000/1200 )) 220; sleep 1.7; n=$((n+1)); [ $((n%4)) = 0 ] && cek k$(printf %02d $n); done; done; sleep 5; cek son;;
 mg)   # Misafir Geliyor: 1. bolum acik: yigindaki noktalara dokun (serbest esyalar toplanir) -> geri (mola) -> ev
  cek o1; for p in "440 560" "560 560" "350 480" "500 480" "650 480" "400 420" "600 420" "500 560" "440 500" "560 440"; do t $p '' 2.2; done; cek b1; for p in "350 420" "650 560" "350 560" "500 420" "430 460" "570 500" "500 520" "620 460" "380 520" "500 600"; do t $p '' 2.2; done; cek b2; sleep 8; cek b3; geri g0 6; geri g1 6; cek g2;;
 tt)   # Tikir Tikir: dogrudan 1. bolum: iki vida asagidaki iki delige -> plaka duser -> fis -> siradaki -> geri (mola) -> geri...
  cek o1; t 322 525 b1 4; t 322 683 b2 7; t 678 525 b3 4; t 322 525 b4 5; sleep 3; cek b5; sleep 6; cek b6; sleep 6; cek b7; t 580 731 n1 14; cek n2; geri g0 8; t 500 625 g1 12; cek g2; geri g3 1; sleep 6; cek g4; adb shell "input keyevent 4; sleep 1; input keyevent 4"; sleep 5; cek g5; adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | tee -a cik/sonuc.txt;;
 cay)  # dogrudan Bolum 1: 1->3, 2->1, 3->2 -> kazandin -> sonraki bolum -> geri (ev) -> geri (sorar) -> geri (cikar)
  cek o1; t 228 560 b1 4; t 760 560 b2 10; t 492 560 b3 4; t 228 560 b4 10; t 760 560 b5 4; t 492 560 b6 12; sleep 8; cek b7; t 500 741 n1 14; cek n2; geri g0 14; geri g1 10; geri g2 3; sleep 5; adb shell 'input keyevent 4; sleep 1; input keyevent 4'; sleep 5; cek g5; adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | tee -a cik/sonuc.txt;;
 hali)
  cek o1; for k in 1 2 3; do for y in 232 268 304 340 376 412 448 484 520 556 592 628 664 700; do s 70 $y 930 $((y+12)) 800; s 930 $((y+12)) 70 $((y+24)) 800; done; sleep 3; cek b$k; done; sleep 14; cek b4; sleep 10; cek b5; t 500 938 n1 16; cek n2; geri g0 14; geri g1 10; geri g2 3; sleep 5; adb shell 'input keyevent 4; sleep 1; input keyevent 4'; sleep 5; cek g5; adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | tee -a cik/sonuc.txt;;
 uu)   # dogrudan 1. bolum: 3x3 tahta, uc uclu -> kazandin -> sonraki -> geri...
  cek o1; for p in "274 365" "500 469" "731 577" "500 364" "728 468" "270 577" "726 364" "274 468" "500 575"; do t $p '' 1.6; done; cek b1; sleep 8; cek b2; t 500 725 n1 14; cek n2; geri g0 14; geri g1 10; geri g2 3; sleep 5; adb shell 'input keyevent 4; sleep 1; input keyevent 4'; sleep 5; cek g5; adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | tee -a cik/sonuc.txt;;
 vz)   # dogrudan 1. bolum: BEE, EAT (Ingilizce) -> kazandin -> geri (ev) -> geri (sorar) -> geri (cikar)
  yol(){ local C="input motionevent DOWN $((X*$1/1000)) $((Y*$2/1000)); sleep .4"; shift 2; while [ -n "$1" ]; do C="$C; input motionevent MOVE $((X*$1/1000)) $((Y*$2/1000)); sleep .4"; SX=$((X*$1/1000)); SY=$((Y*$2/1000)); shift 2; done; adb shell "$C"; cek $AD; adb shell "input motionevent UP $SX $SY"; }
  cek o1; AD=y1 yol 742 659 665 743 445 738; sleep 7; cek b1; AD=y2 yol 445 738 334 650 223 566; sleep 9; cek b2; t 500 635 n1 14; cek n2; geri g0 14; cek g0b; geri g1 10; geri g2 3; sleep 5; adb shell 'input keyevent 4; sleep 1; input keyevent 4'; sleep 5; cek g5; adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | tee -a cik/sonuc.txt;;
 pt)   # ilk acilis dogrudan 1. bolum: kirmizi vapur, mavi vapur -> kazandin -> geri (ev) -> geri (sorar) -> geri (cikar)
  cek o1; t 377 606 b1 10; t 622 606 b2 10; t 500 606 b3 8; t 377 606 b4 8; sleep 8; cek b5; t 430 640 n1 12; cek n2; geri g0 14; cek g0b; geri g1 10; geri g2 3; sleep 5; adb shell 'input keyevent 4; sleep 1; input keyevent 4'; sleep 5; cek g5; adb shell dumpsys activity activities | grep -m1 -i mResumedActivity | tee -a cik/sonuc.txt;;
esac
adb logcat -d > cik/log.txt; grep -E "Unity|AndroidRuntime|DEBUG|FATAL|libc|Vulkan" cik/log.txt | head -400 > cik/unity.txt; adb shell dumpsys meminfo $PAKET | head -40 > cik/bellek.txt; gzip -9 cik/log.txt; exit 0
