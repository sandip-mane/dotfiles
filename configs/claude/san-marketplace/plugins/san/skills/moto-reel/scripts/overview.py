"""Contact sheets of a whole source clip, from its proxy, with dash speed/lean when known.
python overview.py <src> [every seconds=10] [t0] [t1] [cols=8]  ->  frames/ov_<src>_<page>.jpg"""
import os, sys
import cv2, numpy as np
from kit import analysis_size, dash, frames, src

a = sys.argv; key = a[1]; every = float(a[2]) if len(a) > 2 else 10; t0 = float(a[3]) if len(a) > 3 else 0
t1 = float(a[4]) if len(a) > 4 else None; cols = int(a[5]) if len(a) > 5 else 8
w, h = analysis_size(key, 320); D = dash(key); rows = 6 if w > h else 3; per = cols * rows; tiles = []
for i, f in enumerate(frames(src(key)["proxy"], w, h, f"1/{every:g}", ss=t0, t=(t1 - t0) if t1 else None)):
    f = f.copy(); t = t0 + i * every; label = f"{t:.0f}s"
    if D is not None:
        m = np.abs(D[:, 0] - t) < .5
        if np.isfinite(D[m, 1]).any():
            label += f" {np.nanmedian(D[m, 1]):.0f}kmh"
        if np.isfinite(D[m, 2]).any():
            label += f" {np.nanmedian(D[m, 2]):.0f}deg"
    cv2.rectangle(f, (0, 0), (len(label) * 9 + 6, 18), (0, 0, 0), -1); cv2.putText(f, label, (3, 13), 0, .45, (0, 255, 255), 1)
    tiles.append(f)
os.makedirs("frames", exist_ok=True)
for p in range(0, len(tiles), per):
    T = tiles[p:p + per]
    while len(T) % cols:
        T.append(np.zeros_like(T[0]))
    out = f"frames/ov_{key}_{p // per}.jpg"
    cv2.imwrite(out, np.vstack([np.hstack(T[k:k + cols]) for k in range(0, len(T), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 85]); print(out)
