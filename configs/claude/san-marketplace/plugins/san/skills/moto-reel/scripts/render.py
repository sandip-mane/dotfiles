"""Renders one shot of the edit list: crop, gyro levelling, stabilise on the bike, flow motion blur, grade, HUD."""
import os, subprocess
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import project as P
from horizon import angles
from kit import dashval, ease, shot_frames, source, src, src_fps

FPS, OW, OH = P.FPS, P.OW, P.OH
LOOK = {"pad": .66, "shutter": .6, "sat": 1.35, **getattr(P, "LOOK", {})}
HUD = {"y": 575, "speed_range": (100, 300), "lean_full": 46, "font": "/System/Library/Fonts/Avenir Next Condensed.ttc",
       "font_index": 9, **getattr(P, "HUD", {})}


def padsky(im, pad):
    """Extends the sky above the frame so a levelled, tall crop never shows black corners."""
    H, W = im.shape[:2]; Pp = int(H * pad)
    if Pp == 0:
        return im, 0
    row = im[:max(4, H // 150)].astype(np.float32).mean(0, keepdims=True); k = int(W * .05) | 1
    row = cv2.blur(cv2.copyMakeBorder(row, 0, 0, k, k, cv2.BORDER_REPLICATE), (k, 1))[:, k:-k]; top = np.repeat(row, Pp, 0)
    f = H // 40; blend = np.linspace(1, 0, f)[:, None, None]; o = np.vstack([top.astype(np.uint16), im])
    o[Pp:Pp + f] = (row * blend + im[:f] * (1 - blend)).astype(np.uint16); return o, Pp


def warp(im, ang, cx, cy, w, ow, oh):
    s = ow / w; M = cv2.getRotationMatrix2D((cx, cy), ang, s); M[0, 2] += ow / 2 - cx; M[1, 2] += oh / 2 - cy
    if s < .75:
        im = cv2.GaussianBlur(im, (0, 0), .35 / s)
    return cv2.warpAffine(im, M, (ow, oh), flags=cv2.INTER_CUBIC if s > .75 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


DIS = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)


def g8(x, d):
    return cv2.resize((np.clip(x / 65535, 0, 1) ** .8 * 255).astype(np.uint8), None, fx=1 / d, fy=1 / d,
                      interpolation=cv2.INTER_AREA) @ np.array([.114, .587, .299])


def vblur(a, b, shutter, n=9):
    """Motion blur along the optical flow a->b; the camera's very fast shutter makes raw footage look choppy."""
    d = max(1, a.shape[1] // 270); f = DIS.calc(g8(a, d).astype(np.uint8), g8(b, d).astype(np.uint8), None)
    f = cv2.GaussianBlur(f, (0, 0), 2); f = cv2.resize(f, (a.shape[1], a.shape[0])) * d
    m = np.linalg.norm(f, axis=2, keepdims=True); f *= np.minimum(1, 110 / np.maximum(m, 1e-3))
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32); acc = np.zeros_like(a)
    for k in (np.linspace(-.5, .5, n) * shutter).tolist():
        acc += cv2.remap(a, xx + f[..., 0] * k, yy + f[..., 1] * k, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return acc / n


def grade(x, g):
    x = np.clip(x / 65535, 0, 1).astype(np.float32)
    x = np.clip((x - g.get("bk", .07)) / (g.get("wh", .80) - g.get("bk", .07)), 0, 1.25) ** g.get("gm", 1.0)
    L = (x @ np.array([.0722, .7152, .2126], np.float32))[..., None]
    bl = cv2.GaussianBlur(cv2.resize(L, None, fx=.125, fy=.125), (0, 0), x.shape[1] / 8 / 22)
    bl = cv2.resize(bl, (x.shape[1], x.shape[0]))[..., None]
    x = x * (1 + g.get("local", .16) * (L - bl) / np.maximum(L, .15))
    x = np.clip(x, 0, 1.2); x = np.where(x > .8, .8 + .2 * np.tanh((x - .8) / .2), x)
    c = g.get("contrast", .62); x = x * (1 - c) + c * (x * x * (3 - 2 * x))
    L = (x @ np.array([.0722, .7152, .2126], np.float32))[..., None]; x = L + (x - L) * g.get("sat", 1.42)
    sh = (1 - L) ** 2.2; hi = np.clip(L * (1 - L) * 2.6, 0, 1)
    x += sh * np.array([.030, .004, -.016], np.float32) + hi * np.array([-.030, .004, .026], np.float32)
    h, w = x.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    gr = np.clip(1 - yy / h / .46, 0, 1)[..., None] ** 1.15 * g.get("sky", .42)
    x = x * (1 - gr) * (1 + gr * np.array([.26, .05, -.20], np.float32))
    r = ((xx / w - .5) ** 2 * 1.1 + (yy / h - .5) ** 2 * .9)[..., None]; x *= 1 - .55 * np.maximum(0, r - .10)
    s = cv2.GaussianBlur(x, (0, 0), w / 1080 * 1.3); x = x + .35 * (x - s); return np.clip(x, 0, 1)


def font(sz):
    return ImageFont.truetype(HUD["font"], sz, index=HUD["font_index"])


def hud(kind, val, alpha, hit=None):
    """Speed or lean readout, fed only with values read off the bike's dash. hit = seconds since the peak."""
    im = Image.new("RGBA", (OW, OH), (0, 0, 0, 0)); d = ImageDraw.Draw(im); cx, y = OW // 2, HUD["y"]
    cy = (112, 226, 255, 255); wt = (255, 255, 255, 255); hot = (255, 196, 60, 255)
    pop = 0 if hit is None else .16 * np.exp(-hit / .13); ac = cy if hit is None else hot; nc = wt if hit is None else hot
    f = font(int(236 * (1 + pop))); bw = 470; by = y + 34
    if kind == "speed":
        lo, hi_ = HUD["speed_range"]; d.text((cx, y), f"{int(round(val))}", font=f, fill=nc, anchor="ms")
        d.text((cx, y - 196 * (1 + pop)), "KM/H", font=font(60), fill=wt, anchor="ms")
        fr = np.clip((val - lo) / (hi_ - lo), 0, 1); a, b = cx - bw / 2, cx - bw / 2 + bw * fr
    else:
        v = f"{int(round(abs(val)))}"; w = d.textlength(v, font=f); d.text((cx, y), v, font=f, fill=nc, anchor="ms")
        r = 19 * (1 + pop); ox, oy = cx + w / 2 + 30, y - 150 * (1 + pop)
        d.ellipse([ox - r, oy - r, ox + r, oy + r], outline=nc, width=int(10 * (1 + pop)))
        d.text((cx, y - 196 * (1 + pop)), "LEAN" if hit is None else "MAX LEAN", font=font(60), fill=wt, anchor="ms")
        e = cx + np.clip(val / HUD["lean_full"], -1, 1) * bw / 2; a, b = sorted((cx, e))
    d.rounded_rectangle([cx - bw / 2, by, cx + bw / 2, by + 14], 7, fill=(255, 255, 255, 90))
    if b - a > 3:
        d.rounded_rectangle([a, by, b, by + 14], 7, fill=ac)
    if kind != "speed":
        d.rectangle([cx - 3, by - 9, cx + 3, by + 23], fill=wt)
    A = np.asarray(im).astype(np.float32) / 255; al = A[..., 3:] * alpha
    sh = np.clip(cv2.GaussianBlur(al[..., 0], (0, 0), 22) * 1.5, 0, 1)[..., None] * .50; return A[..., 2::-1], al, sh


def punch(tau, shot):
    """Quick push-in that decays in ~0.1 s, for hits on the beat."""
    return sum(a * np.exp(-(tau - b) / .11) for b, a in shot.get("punch", [(0, .05)]) if tau >= b - 1e-6)


def render(i, shot, scale, outdir, hudon=True):
    kind = shot["src"]; s = src(kind); sfps = src_fps(kind); n = shot["n"]
    tau, st, t0, idx = shot_frames(shot); need = idx[-1] + 6
    W, H = s["w"] // scale, s["h"] // scale; ow, oh = OW // scale, OH // scale
    wants_angle = "lv" in shot or shot.get("hud", ("",))[0] == "lean"
    ang = angles(kind, t0, t0 + need / sfps, shot["name"]) if wants_angle else np.zeros(need)
    os.makedirs(outdir, exist_ok=True); out = f"{outdir}/{i:02d}_{shot['name']}.mp4"
    enc = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                            "-s", f"{ow}x{oh}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "11",
                            "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", out],
                           stdin=subprocess.PIPE)
    rng = np.random.default_rng(i); buf = {}; reg = {}; ref = None; R0 = s.get("bike"); pad = s.get("pad", LOOK["pad"])

    def patch(f):
        q = f[int(R0[2] * H):int(R0[3] * H), int(R0[0] * W):int(R0[1] * W)]
        return np.sqrt(cv2.resize(q, None, fx=scale / 4, fy=scale / 4, interpolation=cv2.INTER_AREA)[..., 1].astype(np.float32))

    G = source(kind, t0, need, scale); pos = -1; win = None
    for k in range(n):
        j0 = idx[k]; step = max(1, (idx[min(k + 1, n - 1)] - idx[max(k - 1, 0)]) // (2 if 0 < k < n - 1 else 1))
        js = list(range(j0, j0 + step)); hi = js[-1] + 1
        while pos < hi:
            f = next(G, None)
            if f is None:
                break
            pos += 1; buf[pos] = padsky(f, pad)
            if R0 is None:
                reg[pos] = (0, 0); continue
            p = patch(f)
            if ref is None:
                ref = p; win = cv2.createHanningWindow(p.shape[::-1], cv2.CV_32F)
            (dx, dy), rs = cv2.phaseCorrelate(ref, p, win)
            reg[pos] = (dx * 4, dy * 4) if rs > .08 and abs(dx) < 30 and abs(dy) < 30 else reg.get(pos - 1, (0, 0))
        for q in [q for q in buf if q < j0 - 1]:
            del buf[q]
        x = tau[k]; a = float(ang[min(j0, len(ang) - 1)]); lv = ease(shot["lv"], x) if "lv" in shot else 0
        w = ease(shot["w"], x) * (1 - punch(x, shot)); cx = ease(shot["cx"], x); cy = ease(shot["cy"], x)
        sh = shot.get("shake", 0) * np.exp(-x / .16); cx += sh * np.sin(x * 95) * 14; cy += sh * np.cos(x * 83) * 14
        Pp = buf[min(j0, pos)][1]

        def A(q):
            q2 = min(q, pos)
            return warp(buf[q2][0], float(ang[min(q, len(ang) - 1)]) * lv, (cx + reg[q2][0]) / scale,
                        (cy + reg[q2][1]) / scale + Pp, w / scale, ow, oh).astype(np.float32)

        fr = [A(q) for q in js]; nx = A(js[-1] + 1)
        y = sum(vblur(u, v, shot.get("shutter", LOOK["shutter"])) for u, v in zip(fr, fr[1:] + [nx])) / len(fr)
        y = grade(y, {**LOOK, "sat": s.get("sat", LOOK["sat"]), **shot.get("g", {})})
        if hudon and "hud" in shot:
            hk, h0, h1 = shot["hud"]; al = np.clip((x - h0) / .16, 0, 1) * np.clip((h1 - x) / .16 + 1e-6, 0, 1)
            if al > 0:
                v = dashval(kind, st[k], 1 if hk == "speed" else 2)
                if hk == "lean":
                    v *= np.sign(a) if abs(a) > 2 else 0 if v < 2 else np.sign(a or 1)
                pk = shot.get("peak"); hit = None
                if pk and x >= pk[0]:
                    hit = x - pk[0]; v = np.sign(v) * pk[1]
                c, m, sd = hud(hk, v, al, hit)
                if scale > 1:
                    c, m, sd = [cv2.resize(z, (ow, oh), interpolation=cv2.INTER_AREA) for z in (c, m, sd)]
                    m = m.reshape(oh, ow, 1); sd = sd.reshape(oh, ow, 1)
                y = y * (1 - sd); y = y * (1 - m) + c * m
        y = y * 255 + rng.normal(0, 1.5, y.shape[:2])[..., None] + rng.uniform(-.5, .5, y.shape)
        enc.stdin.write(np.clip(y, 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait(); G.close()
    print(f"{shot['name']}: {n}f  src {st[0]:.2f}-{st[-1]:.2f}  angle {ang[idx].min():.0f}..{ang[idx].max():.0f}")
    return out
