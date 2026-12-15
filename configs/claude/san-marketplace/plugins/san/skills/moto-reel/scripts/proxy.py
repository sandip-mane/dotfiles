"""Small proxies of every source (640 px long side) for fast analysis.   python proxy.py"""
import os, subprocess, sys
import project as P
from kit import HW

os.makedirs("proxy", exist_ok=True); jobs = []
enc = ["-c:v", "h264_videotoolbox", "-b:v", "1500k"] if sys.platform == "darwin" else ["-c:v", "libx264", "-crf", "23", "-preset", "veryfast"]
for key, s in P.SOURCES.items():
    if os.path.exists(s["proxy"]):
        continue
    w, h = (640, round(640 * s["h"] / s["w"])) if s["w"] >= s["h"] else (round(640 * s["w"] / s["h"]), 640)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *HW, "-i", s["path"], "-map", "0:v:0", "-map", "0:a:0?",
           "-vf", f"scale={w // 2 * 2}:{h // 2 * 2}", *enc, "-c:a", "aac", "-b:a", "160k", s["proxy"]]
    jobs.append(subprocess.Popen(cmd))
for j in jobs:
    j.wait()
for key, s in P.SOURCES.items():
    print(key, s["proxy"], os.path.exists(s["proxy"]))
