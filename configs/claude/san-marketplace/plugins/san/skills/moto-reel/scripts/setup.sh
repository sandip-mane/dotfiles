#!/bin/bash
# One-time project setup, run inside <footage folder>/reel_project after copying the scripts there.
set -euo pipefail
if ! ffprobe -version >/dev/null 2>&1; then echo "ffprobe broken or missing: brew install ffmpeg (or brew upgrade ffmpeg)"; exit 1; fi
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q numpy scipy librosa soundfile pillow opencv-python-headless telemetry-parser
.venv/bin/python -c "import cv2, librosa, numpy; print('venv ok: numpy', numpy.__version__, 'cv2', cv2.__version__)"
mkdir -p proxy segs frames music
python3 reel_dir.py
