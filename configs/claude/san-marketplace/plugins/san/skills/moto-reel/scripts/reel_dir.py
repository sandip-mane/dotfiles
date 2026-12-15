"""Reserves the next free ~/Downloads/Reels/Reel N folder for this reel's finished files and records it in project.py
as OUT_DIR, so every export of the same reel lands in the same folder. An OUT_DIR already set is left alone."""
import os, re

ROOT = os.path.expanduser("~/Downloads/Reels")
s = open("project.py").read()
if re.search(r"^OUT_DIR = None", s, re.M):
    os.makedirs(ROOT, exist_ok=True)
    taken = [int(m[1]) for d in os.listdir(ROOT) if (m := re.fullmatch(r"Reel (\d+)", d))]
    out = os.path.join(ROOT, f"Reel {max(taken, default=0) + 1}"); os.makedirs(out)
    s = re.sub(r"^OUT_DIR = None.*$", f"OUT_DIR = {out!r}", s, count=1, flags=re.M); open("project.py", "w").write(s)
print("finished reel goes to:", re.search(r"^OUT_DIR = (.*?)\s*(#.*)?$", s, re.M)[1])
