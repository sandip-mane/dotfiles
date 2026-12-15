"""Horizon angle from the image (no IMU needed).

  python horizon.py scan <src> [fps]        coarse angle over the whole clip, lists the deepest leans
  python horizon.py debug <src> <sec> ...   draws the detected horizon on frames -> frames/horizon_<src>.jpg
"""
import os, sys
import cv2, numpy as np
from scipy.signal import savgol_filter
import project as P
from kit import analysis_size, dash, frames, src, src_fps

ANG = np.arange(-52, 53, 2.)


def score(img, mask, angs):
    """Brightness-step strength for every (angle, row): sky above, ground below."""
    h, w = mask.shape; g = cv2.GaussianBlur(img, (3, 3), 0).astype(np.float32); g = g @ np.array([.25, .35, .40], np.float32)
    D = int(np.hypot(w, h)); out = np.full((len(angs), D), -1e9, np.float32)
    for i, a in enumerate(angs):
        M = cv2.getRotationMatrix2D((w / 2, h / 2), a, 1); M[0, 2] += (D - w) / 2; M[1, 2] += (D - h) / 2
        R = cv2.warpAffine(g * mask, M, (D, D)); K = cv2.warpAffine(mask, M, (D, D))
        s = R.sum(1); k = K.sum(1); b = max(4, D // 22)
        cs = np.r_[0, np.cumsum(s)]; ck = np.r_[0, np.cumsum(k)]
        for y in range(b, D - b):
            ka, kb = ck[y] - ck[y - b], ck[y + b] - ck[y]
            if ka < b * w * .10 or kb < b * w * .10:
                continue
            out[i, y] = ((cs[y] - cs[y - b]) / ka - (cs[y + b] - cs[y]) / kb) * min(1, min(ka, kb) / (b * w * .35)) ** .5
    return out


def angles(key, t0, t1, name):
    """Smooth horizon angle per source frame from t0 to t1 (Viterbi over angle scores), cached in segs/."""
    os.makedirs("segs", exist_ok=True)
    fn = f"segs/ang_{key}_{name}_{t0:.2f}_{t1:.2f}.npy"
    if os.path.exists(fn):
        return np.load(fn)
    s = src(key); w, h = analysis_size(key); m = s["mask"](w, h); D = dash(key); fps = src_fps(key); S = []
    for i, im in enumerate(frames(s["proxy"], w, h, fps, ss=t0, t=t1 - t0 + .1)):
        sc = score(im, m, ANG).max(1); sc = (sc - sc.mean()) / (sc.std() + 1e-6)
        if D is not None:
            t = t0 + i / fps; k = np.isfinite(D[:, 2]) & (np.abs(D[:, 0] - t) < .5)
            if k.any():
                sc -= .10 * np.maximum(0, np.abs(np.abs(ANG) - np.interp(t, D[k, 0], D[k, 2])) - 5)
        S.append(sc)
    S = np.array(S); n, A = S.shape; C = .02 * (ANG[:, None] - ANG[None]) ** 2; V = S[0].copy(); B = np.zeros((n, A), int)
    for i in range(1, n):
        X = V[None] - C; B[i] = X.argmax(1); V = X.max(1) + S[i]
    p = [V.argmax()]
    for i in range(n - 1, 0, -1):
        p.append(B[i][p[-1]])
    a = ANG[np.array(p[::-1])]; k = min(15, (n // 2) * 2 - 1); a = savgol_filter(a, k, 2) if k >= 5 else a
    np.save(fn, a); return a


def line(img, mask, angs):
    """Best horizon in img as two end points, plus its angle."""
    h, w = mask.shape; s = score(img, mask, angs); i, y = np.unravel_index(s.argmax(), s.shape); D = s.shape[1]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), angs[i], 1); M[0, 2] += (D - w) / 2; M[1, 2] += (D - h) / 2
    Mi = cv2.invertAffineTransform(M); pts = (Mi @ np.array([[0, y, 1], [D, y, 1]], float).T).T
    return pts, angs[i]


def scan(key, fps=2.0):
    s = src(key); w, h = analysis_size(key, 128); m = s["mask"](w, h); angs = np.arange(-56, 57, 4.); rows = []
    for i, im in enumerate(frames(s["proxy"], w, h, fps)):
        sc = score(im, m, angs); a, _ = np.unravel_index(sc.argmax(), sc.shape); rows.append((i / fps, angs[a], sc.max()))
    r = np.array(rows); os.makedirs("segs", exist_ok=True); np.save(f"segs/scan_{key}.npy", r)
    print(key, len(r), "samples; angle pct 5/50/95:", np.percentile(r[:, 1], [5, 50, 95]))
    good = r[r[:, 2] > np.percentile(r[:, 2], 30)]; out = []
    for t, a, _ in sorted(good, key=lambda x: -abs(x[1])):
        if all(abs(t - u) > 6 for u, _ in out):
            out.append((t, a))
        if len(out) == 25:
            break
    print("deepest leans (source second, angle; sign = direction):", [(float(round(t, 1)), int(a)) for t, a in sorted(out)])


def debug(key, times):
    s = src(key); W, H = analysis_size(key, 640); w, h = analysis_size(key); m = s["mask"](w, h); tiles = []
    for t in times:
        im = next(frames(s["proxy"], W, H, src_fps(key), ss=t, t=.2)).copy()
        pts, a = line(cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA), m, np.arange(-50, 51, 2.))
        p = pts * W / w; d = (p[1] - p[0]) / np.linalg.norm(p[1] - p[0]); c = p.mean(0)
        cv2.line(im, tuple(np.int32(c - d * 2000)), tuple(np.int32(c + d * 2000)), (0, 255, 0), 2)
        tint = cv2.resize(m, (W, H))[..., None]; im = (im * (.55 + .45 * tint)).astype(np.uint8)
        cv2.putText(im, f"{t}s  {a:.0f} deg", (6, 22), 0, .6, (0, 255, 255), 2); tiles.append(im)
    cols = 4 if W > H else 6
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    os.makedirs("frames", exist_ok=True); out = f"frames/horizon_{key}.jpg"
    cv2.imwrite(out, np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)])); print(out)


if __name__ == "__main__":
    if sys.argv[1] == "scan":
        scan(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 2.0)
    else:
        debug(sys.argv[2], [float(x) for x in sys.argv[3:]])
