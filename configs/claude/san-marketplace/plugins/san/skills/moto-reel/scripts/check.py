"""QA of a finished reel against the brief's "done when".   python check.py <reel.mp4>"""
import re, subprocess, sys
import cv2, numpy as np
import project as P
from horizon import angles, score
from kit import analysis_size, frames, shot_frames, src, src_fps

video = sys.argv[1]; FPS = P.FPS; tw, th = P.OW // 8, P.OH // 8
ok = lambda c: "PASS" if c else "FAIL"
F = []; c = cv2.VideoCapture(video)
while True:
    good, f = c.read()
    if not good:
        break
    F.append(cv2.resize(f, (tw, th), interpolation=cv2.INTER_AREA).astype(np.float32))
F = np.array(F); d = np.abs(np.diff(F, axis=0)).mean((1, 2, 3)); want = round(P.LENGTH * FPS)
print(f"{ok(len(F) == want)}  frames {len(F)} (want {want})")
print(f"{ok((d < .25).sum() == 0)}  repeated frames: {int((d < .25).sum())}")
cuts = np.cumsum([s["n"] for s in P.SHOTS])[:-1]; found = np.where(d > 28)[0] + 1
miss = [int(k) for k in cuts if not np.any(np.abs(found - k) <= 1)]; extra = [int(k) for k in found if not np.any(np.abs(cuts - k) <= 1)]
print(f"{'PASS' if not miss else 'WARN'}  cuts expected at s {[float(round(k / FPS, 2)) for k in cuts]}; not detected: {[float(round(k / FPS, 2)) for k in miss]}"
      f"; jumps inside shots: {[float(round(k / FPS, 2)) for k in extra]}")
short = [s["name"] for s in P.SHOTS if s["n"] < FPS]
print(f"{ok(not short)}  shots under 1 s: {short}")
M = getattr(P, "MUSIC", {}) or {}
if M.get("bpm"):
    fpb = FPS * 60 / M["bpm"]; off = [float(round((k / fpb - round(k / fpb)) * fpb, 1)) for k in cuts]
    print(f"{ok(all(abs(o) <= .5 for o in off))}  cuts on the beat ({fpb:g} frames per beat), off by frames: {off}")
loop = np.abs(F[-1] - F[0]).mean(); medcut = np.median([d[k - 1] for k in cuts])
print(f"{'PASS' if loop < .6 * medcut else 'WARN'}  loop: last->first diff {loop:.1f} vs median cut {medcut:.1f} (lower = smoother loop)")
Fu = F.astype(np.float32); bright = F.mean((1, 2, 3))
strips = {"bottom": (Fu[:, -1], Fu[:, -4]), "left": (Fu[:, :, 0], Fu[:, :, 3]), "right": (Fu[:, :, -1], Fu[:, :, -4])}
smear = {k: [float(round(i / FPS, 2)) for i in np.where(np.abs(a - b).mean((1, 2)) < .6)[0]] for k, (a, b) in strips.items()}
smear = {k: v for k, v in smear.items() if v}
print(f"{'PASS' if not smear else 'WARN'}  edge smear at bottom/sides (crop ran past the frame): {smear or 'none'}")
dark = [float(round(i / FPS, 2)) for i in np.where(F[:, [0, 0, -1, -1], [0, -1, 0, -1]].max(-1).min(1) < 2)[0]]
print(f"{'PASS' if not dark else 'WARN'}  near-black corners at s {dark[:12]} (fine if it is dark content under the vignette; look)"
      f"; frame brightness {bright.min():.0f}..{bright.max():.0f}")
for sh in P.SHOTS:
    if "lv" not in sh or min(v for _, v in sh["lv"]) < .9:
        continue
    key = sh["src"]; fps = src_fps(key); tau, st, t0, idx = shot_frames(sh); need = idx[-1] + 6
    A = angles(key, t0, t0 + need / fps, sh["name"]); w, h = analysis_size(key, 384); m = src(key)["mask"](w, h); fine = []
    for i, im in enumerate(frames(src(key)["proxy"], w, h, fps, ss=t0, t=need / fps)):
        if i >= len(A):
            break
        g = A[i] + np.arange(-6, 6.1, .5); fine.append(g[score(im, m, g).max(1).argmax()] - A[i])
    r = np.abs(np.array(fine)[idx]) if len(fine) > idx[-1] else np.abs(np.array(fine))
    print(f"{ok(np.percentile(r, 90) <= 2)}  horizon {sh['name']}: median {np.median(r):.1f}, 90th pct {np.percentile(r, 90):.1f} deg")
s = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", video, "-af", "ebur128=peak=true", "-f", "null", "-"],
                   capture_output=True, text=True).stderr.split("Summary")[-1]
I = float(re.search(r"I:\s+(-?[\d.]+)", s)[1]); pk = float(re.search(r"Peak:\s+(-?[\d.]+)", s)[1])
print(f"{'FAIL' if pk > 0 else 'WARN' if pk > -.5 else 'PASS'}  audio {I:.1f} LUFS, true peak {pk:.1f} dBTP (aim <= -0.5; lower SOUND ceiling if not)")
