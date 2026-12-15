"""Engine stem (goes to Instagram, the song is added in the app) and a reference mix with the song.
Reel 0:00 is the song's drop.   python sound.py <outdir>"""
import sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
import project as P
from kit import decode_audio, lufs, src

SR = 48000; N = int(round(P.LENGTH * SR)); OUT = sys.argv[1]
S = {"engine_lufs": -16, "stem_lufs": -15, "music_lufs": -13, "mix_lufs": -13, "stem_in_mix_db": 1.0, "ceiling": .80,
     **getattr(P, "SOUND", {})}
db = lambda x: 10 ** (x / 20)


def soft(a, c=None):
    c = c or S["ceiling"]; k = .7 * c; m = np.abs(a); return np.where(m > k, np.sign(a) * (k + (c - k) * np.tanh((m - k) / (c - k))), a)


def engine():
    X = int(.03 * SR); eng = np.zeros((N + 2 * X, 2))
    for s, d, key, t, g in P.ENGINE:
        a = decode_audio(src(key)["path"], t - .03, d + .06, SR)
        a = sosfilt(butter(2, 70, "highpass", fs=SR, output="sos"), a, 0)
        a -= .45 * sosfilt(butter(2, [2200, 5200], "bandpass", fs=SR, output="sos"), a, 0)
        a *= db(S["engine_lufs"] - lufs(a[X:-X], SR)) * db(g)
        e = np.ones(len(a)); e[:2 * X] = np.sin(np.linspace(0, np.pi / 2, 2 * X)); e[-2 * X:] = np.cos(np.linspace(0, np.pi / 2, 2 * X))
        i = int(s * SR); j = min(len(eng), i + len(a)); eng[i:j] += (a * e[:, None])[:j - i]
    return eng[X:X + N]


def whoosh(fx, peak, rise, g, seed):
    """Filtered-noise riser into a cut."""
    n = int((rise + .16) * SR); t = np.arange(n) / SR; z = np.random.default_rng(seed).standard_normal((n, 2)); o = np.zeros_like(z); zi = None
    for b in range(0, n, 240):
        fc = 350 + 4200 * min(1, t[b] / rise) ** 2; so = butter(2, [fc * .45, fc * 1.6], "bandpass", fs=SR, output="sos")
        zi = np.zeros((so.shape[0], 2, 2)) if zi is None else zi; o[b:b + 240], zi = sosfilt(so, z[b:b + 240], 0, zi=zi)
    e = np.where(t < rise, (t / rise) ** 2.6, np.exp(-(t - rise) / .045)); i = int((peak - rise) * SR); j = min(N, i + n)
    fx[i:j] += (o * e[:, None])[:j - i] * db(g)


fx = np.zeros((N, 2))
for k, (peak, rise, g) in enumerate(getattr(P, "WHOOSH", []), 1):
    whoosh(fx, peak, rise, g, k)
stem = engine() + fx; e = int(.012 * SR); stem[:e] *= np.linspace(0, 1, e)[:, None]; stem[-e:] *= np.linspace(1, 0, e)[:, None]
sf.write(f"{OUT}/stem.wav", soft(stem * db(S["stem_lufs"] - lufs(stem, SR))).astype(np.float32), SR, subtype="PCM_24")
M = getattr(P, "MUSIC", None); mus = np.zeros_like(stem)
if M and M.get("file"):
    mus = decode_audio(M["file"], M["drop"], P.LENGTH, SR); mus *= db(S["music_lufs"] - lufs(mus, SR))
mix = mus + stem * db(S["stem_in_mix_db"])
sf.write(f"{OUT}/mix.wav", soft(mix * db(S["mix_lufs"] - lufs(mix, SR))).astype(np.float32), SR, subtype="PCM_24")
r = lambda a, s: 20 * np.log10(np.sqrt((a[int(s * SR):int((s + 1) * SR)] ** 2).mean()) + 1e-9)
secs = range(int(P.LENGTH))
print("sec    ", " ".join(f"{s:4d}" for s in secs))
print("music  ", " ".join(f"{r(mus, s):4.0f}" for s in secs))
print("engine ", " ".join(f"{r(stem, s):4.0f}" for s in secs))
