"""Final files into OUT_DIR (~/Downloads/Reels/Reel N).  python export.py <render dir with joined.mp4, stem.wav, mix.wav>"""
import os, subprocess, sys
import project as P

seg = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else P.OUT_DIR; base = getattr(P, "OUT_NAME", "reel")
if not out:
    sys.exit("OUT_DIR is not set: run reel_dir.py (setup.sh does) first")
os.makedirs(out, exist_ok=True)
ENC = ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-maxrate", "25M", "-bufsize", "50M", "-profile:v", "high",
       "-pix_fmt", "yuv420p", "-r", str(P.FPS), "-g", str(P.FPS), "-colorspace", "bt709", "-color_primaries", "bt709",
       "-color_trc", "bt709", "-movflags", "+faststart", "-map_metadata", "-1", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
       "-t", str(P.LENGTH)]
ff = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
for wav, name in (("stem.wav", f"{base}_for_instagram.mp4"), ("mix.wav", f"{base}_PREVIEW_with_music.mp4")):
    subprocess.run([*ff, "-i", f"{seg}/joined.mp4", "-i", f"{seg}/{wav}", "-map", "0:v", "-map", "1:a", *ENC, f"{out}/{name}"], check=True)
subprocess.run([*ff, "-ss", str(getattr(P, "COVER", 1.0)), "-i", f"{seg}/joined.mp4", "-frames:v", "1", "-q:v", "2", f"{out}/cover.jpg"], check=True)
for f in sorted(os.listdir(out)):
    print(f"{os.path.getsize(f'{out}/{f}'):>11,}  {out}/{f}")
