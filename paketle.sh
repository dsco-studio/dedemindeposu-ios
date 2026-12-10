#!/bin/bash
# Xcode projesini (C:\Dedemin Deposu\Build\iOS) GitHub'a sigacak 90 MB'lik parcalara boler -> ios-ci/xcode/
# Claude'un Linux VM'inde calisir (device_bash; her adim < 3 dk). Kullanim: bash paketle.sh [01|02|03|04]  (bos = hepsi)
# ONCE eski parcalar silinmeli: rm -f xcode/*.tgz.part-*
set -e
SRC="$HOME/mnt/Dedemin Deposu/Build/iOS"; X="$HOME/mnt/Dedemin Deposu/ios-ci/xcode"; mkdir -p "$X"; cd "$SRC"
pk() { tar "${@:2}" | gzip -1 | split -b 90m -d -a 2 - "$X/$1.tgz.part-"; echo "$1 tamam"; }
case "${1:-all}" in
  01|all) pk 01_source -cf - Il2CppOutputProject/Source ;;&
  02|all) pk 02_il2cpp -cf - Il2CppOutputProject/IL2CPP ;;&
  03|all) pk 03_frameworks -cf - Frameworks ;;&
  04|all) pk 04_rest --exclude=./Il2CppOutputProject/Source --exclude=./Il2CppOutputProject/IL2CPP --exclude=./Frameworks -cf - . ;;
esac
ls -la "$X"
