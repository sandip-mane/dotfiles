"""Song shortlist: downloads the 30 s store preview of each "artist|title" line, measures BPM and the bass profile,
and estimates where the drop is.   python music.py <songs.txt> [store country=in]   -> music/<title>.m4a
Previews are only for timing the edit and the reference mix; the song itself is added in the Instagram app."""
import json, os, re, subprocess, sys, urllib.parse, urllib.request, warnings
import numpy as np, librosa

warnings.filterwarnings("ignore")
country = sys.argv[2] if len(sys.argv) > 2 else "in"; os.makedirs("music", exist_ok=True)
norm = lambda s: re.sub(r"\W", "", s.lower())
for artist, title in [l.strip().split("|") for l in open(sys.argv[1]) if l.strip() and "|" in l]:
    u = "https://itunes.apple.com/search?" + urllib.parse.urlencode(dict(term=f"{artist} {title}", entity="song", country=country, limit=15))
    try:
        R = json.load(urllib.request.urlopen(u, timeout=20))["results"]
    except Exception as e:
        print("ERR", title, e); continue
    R = [r for r in R if norm(artist) in norm(r["artistName"]) and norm(r["trackName"]).startswith(norm(title)) and r.get("previewUrl")]
    R.sort(key=lambda r: len(r["trackName"]))
    if not R:
        print(f"-- not found: {artist} - {title}"); continue
    r = R[0]; fn = f"music/{norm(title)}.m4a"; urllib.request.urlretrieve(r["previewUrl"], fn)
    wav = fn[:-3] + "wav"; subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", fn, "-ac", "1", "-ar", "44100", wav])
    y, sr = librosa.load(wav, sr=44100); o = librosa.onset.onset_strength(y=y, sr=sr, hop_length=128)
    _, b = librosa.beat.beat_track(onset_envelope=o, sr=sr, hop_length=128, units="time", tightness=400)
    n = np.arange(len(b)); a, c = np.polyfit(n, b, 1); res = np.std(b - (a * n + c)) * 1000
    S = np.abs(librosa.stft(y, n_fft=4096, hop_length=441)); f = librosa.fft_frequencies(sr=sr, n_fft=4096)
    lo = S[f < 120].sum(0); t = np.arange(len(lo)) * .01
    e = np.array([lo[(t >= s) & (t < s + .5)].mean() for s in np.arange(0, 29.5, .5)]); e /= e.max()
    sm = np.convolve(lo, np.ones(25) / 25, "same"); sm /= np.percentile(sm, 98)
    before = np.r_[np.full(50, np.inf), [sm[i - 50:i].min() for i in range(50, len(sm))]]
    after = np.array([sm[i:i + 50].mean() for i in range(len(sm))]); c = np.where((after - before > .45) & (after > .6))[0]
    if len(c):
        k = c[0]; on = max(0, k - 40) + int(np.argmax(np.diff(sm[max(0, k - 40):k + 40]))); t0 = on * .01
        drop = f"{float(b[np.argmin(np.abs(b - t0))]) if len(b) else t0:5.2f}s"
    else:
        drop = "  none"
    print(f"{r['artistName'][:26]:26} {r['trackName'][:34]:34} {r['trackTimeMillis'] // 1000:3}s rel {r['releaseDate'][:10]} "
          f"bpm {60 / a:6.2f} beat jitter {res:4.1f}ms first drop~{drop} |" + "".join(" .:-=+*#%@"[int(9 * v)] for v in e) + "|  " + fn)
