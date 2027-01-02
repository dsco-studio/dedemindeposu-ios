#!/bin/bash
# al.sh <is...> : film-<is> dalindaki kaydi /home/claude/gece/kisa_film/h/<is> klasorune alir
mkdir -p /home/claude/gece/kisa_film/h; for i in "$@"; do K=/home/claude/gece/kisa_film/h/$i; [ -d $K ] && rm -rf /home/claude/gece/kisa_film/h/$i; git clone -q --depth 1 -b film-$i https://github.com/dsco-studio/dedemindeposu-ios.git $K 2>&1 | grep -v remote; rm -rf /home/claude/gece/kisa_film/h/$i/.git; echo "$i $(ls $K | tr '\n' ' ') $(ffprobe -v error -show_entries stream=width,height,nb_frames -of csv=p=0 $K/k.mp4)"; done
