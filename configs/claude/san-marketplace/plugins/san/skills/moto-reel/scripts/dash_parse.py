"""dash.tsv (OCR text with positions) -> dash.npy rows of [source second, speed, lean, max left, max right].
Where each number sits on the screen is set in project.DASH_OCR; tune it by looking at a few dash.tsv lines."""
import re
import numpy as np
import project as P

C = P.DASH_OCR; fps = C.get("fps", 5); t, sp, ln, ml, mr = [], [], [], [], []
inside = lambda x, y, r: r["x"][0] < x < r["x"][1] and r["y"][0] < y < r["y"][1]
for row in open("dash.tsv"):
    f, _, s = row.rstrip("\n").partition("\t"); a = b = c = d = np.nan
    for txt, pos in [x.rsplit("@", 1) for x in s.split("|") if "@" in x]:
        x, y = map(float, pos.split(",")); txt = txt.strip()
        if "speed" in C and inside(x, y, C["speed"]) and (m := re.match(C["speed"]["re"], txt)):
            a = int(m[1])
        if "lean" in C and inside(x, y, C["lean"]) and (m := re.match(C["lean"]["re"], txt)):
            b = int(m[1])
        if "maxlean" in C and (m := re.search(C["maxlean"]["re"], txt)):
            c = float(m[1]) if m[1] else np.nan; d = float(m[2])
    t.append((int(f.split(".")[0]) - 1) / fps); sp.append(a); ln.append(b); ml.append(c); mr.append(d)
D = np.array([t, sp, ln, ml, mr], float).T
for k, key in ((1, "speed"), (2, "lean")):
    if key not in C:
        continue
    v = D[:, k]; jump = C[key].get("jump", 15)
    for i in range(len(v)):
        w = v[max(0, i - 4):i + 5]; m = np.nanmedian(w) if np.isfinite(w).any() else np.nan
        if abs(v[i] - m) > jump:
            v[i] = np.nan
    v[v > C[key].get("max", 1e9)] = np.nan
np.save("dash.npy", D); print("read rate: speed %.0f%%, lean %.0f%%" % (100 * np.isfinite(D[:, 1]).mean(), 100 * np.isfinite(D[:, 2]).mean()))


def peaks(k, n, gap, lo):
    v = D[:, k].copy(); out = []
    while len(out) < n and np.isfinite(v).any():
        i = np.nanargmax(v)
        if v[i] < lo:
            break
        out.append((D[i, 0], v[i], D[i, 3 - k])); v[(D[:, 0] > D[i, 0] - gap) & (D[:, 0] < D[i, 0] + gap)] = np.nan
    return out


print("top speeds (source s, km/h):", [(int(round(a)), int(b)) for a, b, _ in peaks(1, 12, 12, 0)])
print("deepest leans (source s, deg, km/h):", [(float(round(a, 1)), int(b), None if np.isnan(c) else int(c)) for a, b, c in peaks(2, 20, 6, 0)])
if np.isfinite(D[:, 3]).any() or np.isfinite(D[:, 4]).any():
    mx = lambda v: float(np.nanmax(v[v < 60])) if np.isfinite(v).any() else "-"
    print("dash max-lean memory L/R:", mx(D[:, 3]), mx(D[:, 4]))
print("verify the winners by eye on the frames before using them (frames/ crops or overview.py)")
