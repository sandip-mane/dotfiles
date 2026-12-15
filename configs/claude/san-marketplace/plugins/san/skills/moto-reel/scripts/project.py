"""Reel project config. This copy holds the BIC track-day reel ("274 to 44°", Dec 2026) as a worked example:
replace sources, shots, sound and music for each new reel. Run every script from this folder."""
import numpy as np
from timing import ramp, rt

OUT_NAME = "track_reel"
OUT_DIR = None                # setup.sh sets it to ~/Downloads/Reels/Reel N, the next free number
FPS = 25                      # output fps: the footage's own rate, or a divisor of it (100 fps footage -> 25)
OW, OH = 1080, 1920
LENGTH = 20.0                 # seconds; shot frame counts must add up to LENGTH * FPS
COVER = 1.4                   # reel second used for cover.jpg


def mask_rider(w, h):
    """Rider-facing cam: horizon visible at both sides, above the bike and rider."""
    m = np.zeros((h, w), np.float32); m[:int(.80 * h), :int(.27 * w)] = 1; m[:int(.70 * h), int(.74 * w):] = 1; return m


def mask_cockpit(w, h):
    """Vertical cockpit cam: upper half, minus the windscreen rim (its edge looks like a horizon)."""
    m = np.zeros((h, w), np.float32); m[int(.04 * h):int(.47 * h), :] = 1
    yy, xx = np.mgrid[0:h, 0:w]; m[np.abs(((xx / w - .46) / .50) ** 2 + ((yy / h - .50) / .215) ** 2 - 1) < .16] = 0
    return m


# w, h: frame size as displayed (after the file's rotation tag). bike: (x0, x1, y0, y1) fractions of a patch of the
# bike used to cancel vibration (None = off). sat: base saturation. dash: dash.npy from dash_parse.py, if read.
SOURCES = {
    "rider": dict(path="../DJI_20260919152241_0139_D.MP4", w=3840, h=2160, proxy="proxy/rider.mp4",
                  mask=mask_rider, bike=(.36, .64, .80, .95), sat=1.27),
    "cockpit": dict(path="../DJI_20260919180452_0141_D.MP4", w=2160, h=3840, proxy="proxy/cockpit.mp4",
                    mask=mask_cockpit, bike=(.15, .85, .61, .86), sat=1.40, dash="dash.npy"),
}

LOOK = dict(pad=.66, shutter=.6, sky=.42)
HUD = dict(y=575, speed_range=(100, 274), lean_full=46)

# Where each number sits in the OCR crop (x, y as fractions of the crop) and what it looks like. BMW S1000RR TFT.
DASH_OCR = dict(fps=5,
                speed=dict(x=(.20, .36), y=(-1, .32), re=r"^(\d{2,3})", jump=14, max=320),
                lean=dict(x=(.45, .51), y=(.48, .68), re=r"^(\d\d)[°º*]?$", jump=15, max=60),
                maxlean=dict(re=r"(\d\d)?.{0,3}M[AА][XХ]\s*(\d\d)"))

MUSIC = dict(file="music/montagemcoma.m4a", drop=3.150, bpm=120, title="MONTAGEM COMA", artist="Andromeda & elysian")

# Edit list. n: frames. map: reel second -> source second (rt = real time, ramp = speed ramp).
# w, cx, cy: crop width and centre in source px, as (shot second, value) keyframes, eased.
# lv: how much of the horizon angle to cancel (1 = gyro cam, bike leans in a level world). punch: (second, push-in).
# shake: impact shake at the start. hud: (speed|lean, from, to). peak: (shot second, value) pins the verified max.
# g: grade overrides (bk, wh, gm, sat, sky, local, contrast).
R, C = "rider", "cockpit"
SHOTS = [
    dict(name="hook_passed_midlean", src=R, n=50, map=rt(847.96), w=[(0, 1500), (2, 1400)], cx=[(0, 2420), (1.0, 2560), (2, 2480)],
         cy=[(0, 745), (2, 790)], punch=[(0, .07), (1, .04)], g=dict(gm=1.0)),
    dict(name="grandstand_straight", src=C, n=50, map=ramp(668.2, [(0, 2.5), (1.2, 3.5), (2, 4.5)]), w=[(0, 2140), (2, 1960)],
         cx=[(0, 1080), (2, 1080)], cy=[(0, 1905), (2, 1800)], punch=[(0, .05), (1, .04)]),
    dict(name="green_bike_alongside", src=R, n=50, map=rt(302.56), w=[(0, 1900), (.9, 1900), (1.9, 1560)],
         cx=[(0, 1180), (.7, 1180), (1.9, 1780)], cy=[(0, 440), (.9, 440), (1.9, 740)], punch=[(0, .05), (1, .035)]),
    dict(name="274_kmh", src=C, n=50, map=ramp(876.12, [(0, 3.1), (1.2, 3.1), (1.5, 1), (2, 1)]), w=[(0, 2080), (1.5, 1330), (2, 1290)],
         cx=[(0, 1080), (1.5, 1030), (2, 1030)], cy=[(0, 1860), (1.5, 1880), (2, 1880)], punch=[(0, .05), (1.5, .06)],
         hud=("speed", -.2, 2.4), peak=(1.5, 274)),
    dict(name="brake_sit_up", src=R, n=50, map=rt(145.5), w=[(0, 1330), (2, 1560)], cx=[(0, 1960), (2, 1930)], cy=[(0, 900), (2, 720)],
         punch=[(0, .0)]),
    dict(name="climax_44_deg", src=C, n=75, map=rt(764.72), w=[(0, 1480), (1.2, 1480), (2.4, 1130), (3, 1100)],
         cx=[(0, 1080), (1.0, 1080), (2.0, 1055), (3, 1055)], cy=[(0, 1800), (2, 1800), (3, 1800)], lv=[(0, 1), (3, 1)],
         punch=[(0, .09), (1, .04), (2.5, .06)], shake=.8, hud=("lean", -.2, 3.4), peak=(2.48, 44)),
    dict(name="eyes_through_corner", src=R, n=50, map=rt(687.9), w=[(0, 1480), (2, 1360)], cx=[(0, 2330), (2, 2400)],
         cy=[(0, 790), (2, 830)], lv=[(0, .35), (2, .35)], punch=[(0, .05), (1, .04)], g=dict(gm=1.0)),
    dict(name="chase_right_lean", src=C, n=75, map=rt(935.0), w=[(0, 1400), (1.5, 1200), (3, 1120)], cx=[(0, 1140), (3, 1150)],
         cy=[(0, 1780), (3, 1780)], lv=[(0, 1), (3, 1)], punch=[(0, .05), (1, .04), (2, .04)], hud=("lean", -.2, 3.4)),
    dict(name="loop_tip_in", src=R, n=50, map=rt(845.96), w=[(0, 1600), (2, 1500)], cx=[(0, 2180), (2, 2420)], cy=[(0, 700), (2, 745)],
         punch=[(0, .05), (1, .04)], g=dict(gm=1.0)),
]

# Engine sound, real time: (reel start, length, source, source second at reel start, gain dB). Loudest where the song dips.
ENGINE = [(0, 2, R, 847.96, -9), (2, 2, C, 669.0, -8), (4, 2, R, 302.56, -9), (6, 2, C, 878.62, -4), (8, 2, R, 145.50, 0),
          (10, 3, C, 764.72, -5), (13, 2, R, 687.90, -8), (15, 3, C, 935.0, -8), (18, 2, R, 845.96, -9)]
WHOOSH = [(1.12, .45, -13), (3.78, .5, -12), (10.0, .9, -10), (12.5, .45, -16)]   # (peak second, rise, gain dB)
SOUND = dict(engine_lufs=-16, stem_lufs=-15, music_lufs=-13, mix_lufs=-13, stem_in_mix_db=1.0)
