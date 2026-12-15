"""Contact sheet of a rendered video.   python review.py <video> <out.jpg> [frames per second=2] [cols=10] [tile width=190] [t0] [t1]"""
import sys
import cv2, numpy as np

a = sys.argv; v, out = a[1], a[2]; fps = float(a[3]) if len(a) > 3 else 2; cols = int(a[4]) if len(a) > 4 else 10
tw = int(a[5]) if len(a) > 5 else 190; t0 = float(a[6]) if len(a) > 6 else 0; t1 = float(a[7]) if len(a) > 7 else 1e9
c = cv2.VideoCapture(v); R = c.get(5); T = []; i = 0
while True:
    ok, f = c.read()
    if not ok:
        break
    t = i / R; i += 1
    if t < t0 or t >= t1 or (int((t - t0) * fps + 1e-6) == int((t - t0 - 1 / R) * fps + 1e-6) and t > t0):
        continue
    f = cv2.resize(f, (tw, round(f.shape[0] * tw / f.shape[1])), interpolation=cv2.INTER_AREA)
    cv2.putText(f, f"{t:.2f}", (4, 14), 0, .42, (0, 255, 255), 1); T.append(f)
while len(T) % cols:
    T.append(np.zeros_like(T[0]))
cv2.imwrite(out, np.vstack([np.hstack(T[k:k + cols]) for k in range(0, len(T), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
print(len(T), "tiles ->", out)
