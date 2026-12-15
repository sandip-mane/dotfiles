"""Render shots in parallel and join them.  python go.py <scale 1|2> <outdir> [hud|nohud] [shot indices, e.g. 0,5]"""
import concurrent.futures as cf, os, subprocess, sys
import project as P
from render import render


def job(a):
    i, scale, out, hud = a
    return render(i, P.SHOTS[i], scale, out, hud)


if __name__ == "__main__":
    scale = int(sys.argv[1]); out = sys.argv[2]; hud = (sys.argv[3] if len(sys.argv) > 3 else "hud") == "hud"
    pick = [int(x) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else range(len(P.SHOTS))
    total = sum(s["n"] for s in P.SHOTS)
    if total != round(P.LENGTH * P.FPS):
        print(f"warning: shots add up to {total} frames, LENGTH is {P.LENGTH * P.FPS:.0f}")
    with cf.ProcessPoolExecutor(3 if scale == 1 else 5) as ex:
        for _ in ex.map(job, [(i, scale, out, hud) for i in pick]):
            pass
    fs = sorted(f for f in os.listdir(out) if f[:2].isdigit() and f.endswith(".mp4"))
    open(f"{out}/list.txt", "w").write("".join(f"file '{f}'\n" for f in fs))
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{out}/list.txt",
                    "-c", "copy", f"{out}/joined.mp4"], check=True)
    print(f"{out}/joined.mp4")
