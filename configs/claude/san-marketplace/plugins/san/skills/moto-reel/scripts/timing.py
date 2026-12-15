"""Keyframe easing and source-time maps for the edit list (no project import, so project.py can use it)."""
import numpy as np


def keys(k, x):
    k = np.array(k, float); return float(np.interp(x, k[:, 0], k[:, 1]))


def ease(k, x):
    """Smoothstep between (time, value) keyframes."""
    k = np.array(k, float)
    if x <= k[0, 0]:
        return k[0, 1]
    for (a, u), (b, v) in zip(k[:-1], k[1:]):
        if x <= b:
            s = (x - a) / (b - a); s = s * s * (3 - 2 * s); return u + (v - u) * s
    return k[-1, 1]


def rt(s0, v=1.0):
    """Constant speed: reel second x shows source second s0 + v*x."""
    return lambda x: s0 + v * x


def ramp(s0, pts):
    """Speed ramp: pts = [(reel second, playback speed), ...], integrated to source time."""
    X = np.linspace(0, 30, 6001); V = np.interp(X, [p[0] for p in pts], [p[1] for p in pts])
    C = np.r_[0, np.cumsum((V[1:] + V[:-1]) / 2 * np.diff(X))]
    return lambda x: s0 + float(np.interp(x, X, C))
