#!/bin/bash
# Reads the bike's dash with macOS Vision OCR.  usage: dash_extract.sh <video> <crop w:h:x:y in source px> [fps=5]
# Writes dash/%05d.jpg and dash.tsv ("frame<TAB>text@x,y|text@x,y..."); then run dash_parse.py.
set -euo pipefail
V="$1"; CROP="$2"; FPS="${3:-5}"; HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p dash
[ -x ./ocr ] || swiftc -O "$HERE/dash_ocr.swift" -o ocr
ffmpeg -hide_banner -loglevel error -y -hwaccel videotoolbox -i "$V" -map 0:v:0 \
  -vf "fps=$FPS,crop=$CROP,eq=contrast=1.5:brightness=0.03" -q:v 4 dash/%05d.jpg
./ocr dash > dash.tsv
echo "$(ls dash | wc -l) crops read -> dash.tsv"
