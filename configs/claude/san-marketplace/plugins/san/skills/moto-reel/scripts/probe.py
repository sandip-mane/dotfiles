"""Facts about the footage, checked against project.py.   python probe.py [video ...]  (no args: the project's sources)"""
import json, os, subprocess, sys


def facts(path):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                                  capture_output=True, text=True, check=True).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video"); rot = 0
    for sd in v.get("side_data_list", []):
        rot = int(sd.get("rotation", rot))
    rot = int(v.get("tags", {}).get("rotate", rot)); w, h = v["width"], v["height"]
    if abs(rot) % 180 == 90:
        w, h = h, w
    num, den = map(int, v["r_frame_rate"].split("/"))
    return dict(w=w, h=h, rotation=rot, fps=round(num / den, 3), codec=v["codec_name"], pix_fmt=v.get("pix_fmt"),
                seconds=round(float(j["format"]["duration"]), 1), audio=any(s["codec_type"] == "audio" for s in j["streams"]),
                data_streams=sum(s["codec_type"] == "data" for s in j["streams"]))


def telemetry(path):
    try:
        import telemetry_parser as t
        p = t.Parser(path); imu = p.normalized_imu(); keys = set()
        for g in p.telemetry()[:50]:
            keys |= set(g)
        return f"{p.camera} {p.model}; IMU samples {len(imu)}; groups {sorted(keys)}"
    except Exception as e:
        return f"none readable ({type(e).__name__})"


if len(sys.argv) > 1:
    items = [(os.path.basename(f), f, None) for f in sys.argv[1:]]
else:
    import project as P
    items = [(k, s["path"], s) for k, s in P.SOURCES.items()]
for name, path, cfg in items:
    f = facts(path); print(f"{name}: {path}\n  {f}\n  telemetry: {telemetry(path)}")
    if cfg:
        if (cfg["w"], cfg["h"]) != (f["w"], f["h"]):
            print(f"  MISMATCH: project says {cfg['w']}x{cfg['h']}, file displays as {f['w']}x{f['h']}")
        sf = cfg.get("fps", None)
        if sf and abs(sf - f["fps"]) > .01:
            print(f"  MISMATCH: project fps {sf}, file {f['fps']}")
