"""Shared helpers. Every script imports project.py from the folder it runs in."""
import functools, os, re, subprocess, sys, tempfile
import numpy as np
import project as P
from timing import ease, keys, ramp, rt  # noqa: F401

HW = ["-hwaccel", "videotoolbox"] if sys.platform == "darwin" else []


def src(key):
    return P.SOURCES[key]


def src_fps(key):
    return src(key).get("fps", P.FPS)


def analysis_size(key, long=192):
    s = src(key)
    return (long, round(long * s["h"] / s["w"])) if s["w"] >= s["h"] else (round(long * s["w"] / s["h"]), long)


def frames(path, w, h, fps=None, ss=None, t=None):
    """8-bit BGR frames scaled to w x h, for analysis."""
    vf = (f"fps={fps}," if fps else "") + f"scale={w}:{h}"
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error"] + (["-ss", str(ss)] if ss is not None else []) \
        + (["-t", str(t)] if t else []) + ["-i", path, "-map", "0:v:0", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        while True:
            b = p.stdout.read(w * h * 3)
            if len(b) < w * h * 3:
                break
            yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    finally:
        p.kill()


def source(key, t0, n, scale):
    """16-bit BGR source frames at 1/scale resolution, for rendering."""
    s = src(key); W, H = s["w"] // scale, s["h"] // scale
    vf = (f"scale={W}:{H}:flags=area," if scale > 1 else "") + "format=bgr48le"
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", *HW, "-ss", f"{t0:.4f}", "-i", s["path"], "-map", "0:v:0",
           "-frames:v", str(n), "-vf", vf, "-f", "rawvideo", "-"]
    q = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=W * H * 6)
    try:
        for _ in range(n):
            b = q.stdout.read(W * H * 6)
            if len(b) < W * H * 6:
                break
            yield np.frombuffer(b, np.uint16).reshape(H, W, 3)
    finally:
        q.kill()


@functools.lru_cache(None)
def dash(key):
    """Dash readings for a source: rows of [source second, speed, lean, max left, max right] (NaN = unread)."""
    f = src(key).get("dash")
    return np.load(f) if f and os.path.exists(f) else None


def dashval(key, t, col):
    D = dash(key); k = np.isfinite(D[:, col]) & (np.abs(D[:, 0] - t) < 1.2)
    return float(np.interp(t, D[k, 0], D[k, col]))


def shot_frames(shot):
    """Reel times, source times, read start and source frame index of every output frame of a shot."""
    fps = src_fps(shot["src"]); tau = np.arange(shot["n"]) / P.FPS
    st = np.array([shot["map"](x) for x in tau]); t0 = st[0] - 2 / fps
    return tau, st, t0, np.round((st - t0) * fps).astype(int)


def lufs(a, sr):
    import soundfile as sf
    with tempfile.NamedTemporaryFile(suffix=".wav") as f:
        sf.write(f.name, a.astype(np.float32), sr)
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f.name, "-af", "ebur128=peak=true", "-f", "null", "-"],
                           capture_output=True, text=True).stderr.split("Summary")[-1]
    return float(re.search(r"I:\s+(-?[\d.]+)", r)[1])


def decode_audio(path, s, t, sr=48000):
    b = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{s:.4f}", "-t", f"{t:.4f}", "-i", path,
                        "-map", "0:a:0", "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(b, np.float32).reshape(-1, 2).astype(float); n = int(round(t * sr))
    return np.pad(a, ((0, max(0, n - len(a))), (0, 0)))[:n]
