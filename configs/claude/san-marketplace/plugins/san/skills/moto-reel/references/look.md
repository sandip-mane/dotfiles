# The look: framing, gyro cam, motion, grade, HUD

All of this lives in `render.py`, driven by each shot's dict in `project.py`. Defaults reproduce reel 2.

## Contents
- Framing a shot
- Gyro cam (levelling)
- Time: real time, ramps, frame rates
- Punch, shake, stabilisation
- Motion blur
- Grade
- HUD
- Hiding things in frame

## Framing a shot

- **Crop width and centre.**
  - `w` is the crop width in **source pixels**. The output is 1080 wide, so output px per source px = 1080 / `w`, and the crop height is `w`×16/9.
  - `cx` and `cy` give the crop centre, in source pixels of the original frame. The sky padding offset is added internally.
- **Keyframes.** Each is a list of `(shot second, value)` keyframes, eased with smoothstep, e.g. `w=[(0,1500),(2,1400)]`.
  - Slowly shrinking `w` gives a creeping push-in.
  - Moving `cx` and `cy` gives a pan that follows the action. The green-bike shot pans from the rider to the passing bike.
- **Sharpness.** At 4K, keep `w` ≥ about 1100 so the result stays sharp. Reel 2 ran from 1100 (climax) to 2140 (wide straight).
  - A vertical cockpit clip (2160 wide) can go up to its full width.
  - A rider-facing landscape clip (3840×2160) is tall-limited. `w` 1500 gives a crop 2667 tall, which only fits because the sky padding extends the top.
- **Sky padding.** `LOOK.pad` (0.66 × height) extends the sky upward by repeating a blurred top row. Rotated or tall crops then never run out of image at the top, and the graded sky hides the seam.
- **Edges.** The bottom and sides have no padding. If a crop runs past them, edge pixels smear into streaks. `check.py` flags this. Fix it with `cy`/`cx` or a larger `w`.
- **Overlays.** Keep the bike and rider's helmet whole. Keep any dash number you overlay inside the frame at its peak (reel 2's climax needed `cx` 1055 for that).

## Gyro cam (levelling)

`lv` is how much of the measured horizon angle to cancel:
- **`lv=1`:** horizon level, the bike leans in the frame like a MotoGP onboard. This is the signature look on cockpit shots.
- **`lv≈.35`:** partial. Use it on rider-facing shots, where full levelling looks odd and costs too much crop.
- **No `lv`:** the camera's own tilt.

Angles come from `horizon.py`, cached in `segs/ang_*.npy` per shot. Delete the cache after changing a mask. How it works:
1. Score a brightness step (sky above, ground below) along lines at every angle, inside a mask.
2. If the source has dash readings, use the dash lean as a prior: the horizon angle should be close to the lean.
3. Run Viterbi over frames for a smooth path, plus Savitzky-Golay smoothing.

Masks must exclude straight edges that aren't the horizon: the windscreen rim, the bike, the rider, the HUD. Check with `horizon.py debug`. `check.py` reports the error on fully levelled shots; reel 2 had a median of 0.5° and 90th percentile of 1.0°.

## Time: real time, ramps, frame rates

- `map=rt(s0)` plays at real time from source second `s0`. `rt(s0, v)` plays at a constant speed `v`.
- `map=ramp(s0, [(t, speed), ...])` is a speed ramp: speed keyframes over shot time, integrated to source time.
  - Ramp fast through boring approach, then drop to 1× where the payoff must be read. The 274 shot ran 3.1× until 1.2 s, then 1× from 1.5 s on.
  - The grandstand straight ran 2.5×→4.5× to make speed feel violent.
- Above 1×, the renderer blends the source frames between output frames, plus flow blur, so ramps look like real motion blur, not stutter.
- **No fake slow motion** below 1× on 25/30 fps footage: it judders. With 100/120 fps footage, set `SOURCES[...]["fps"]` and output 25/30, and 0.25–0.5× becomes available.
- Set `FPS` to the footage rate or a divisor of it. 25 fps footage → 25 fps reel.

## Punch, shake, stabilisation

- **`punch=[(t, amount)]`:** a quick push-in that decays in about 0.1 s. Put one on the cut (t=0) and on beats inside long shots.
  - Typical amounts are .04–.07. Use .09 for the climax.
  - Use 0 where the moment should breathe, like the braking dip.
- **`shake=.8`:** a short impact shake at the start of a shot. Used once, on the second-drop climax.
- **`bike=(x0,x1,y0,y1)`:** fractions of the frame covering a rigid bit of bike. Each frame is phase-correlated to the first on that patch, which cancels engine and road vibration that the camera's own stabilisation leaves in. It's needed whenever a shot is sped up, because vibration gets worse with speed.

## Motion blur

The DJI shot at about 1/2000 s, so every frame is razor-sharp, and in motion that looks choppy and cheap. `vblur` smears each frame along dense optical flow (DIS) toward the next frame, with `shutter` .6, which is like a 216° shutter.
- Raise it to .8 for more speed feel on straights.
- Lower it to .3 on 100/120 fps sources, where frame blending already adds blur.

## Grade

The grade expects flat footage from the camera's normal colour profile. Knobs live in `LOOK`, per source (`sat`), and per shot (`g=dict(...)`):

| Knob | Default | Notes |
|---|---|---|
| Black point `bk` | .07 | |
| White point `wh` | .80 | |
| Gamma `gm` | 1.0 | Rider shots in harsh sun used 1.0 explicitly |
| Local contrast `local` | .16 | Large-radius unsharp mask on luma |
| Soft highlight shoulder | above .8 | |
| S-curve `contrast` | .62 | |
| Saturation `sat` | 1.27 rider, 1.40 cockpit | Both were toned down after review, so don't push higher |
| Split tone | | Cool shadows, warm light |
| Graduated teal sky `sky` | .42 | Top 46% of the frame |
| Vignette | | |
| Sharpen | | |
| Dither noise | | Prevents banding in skies |

## HUD

`hud=("speed"|"lean", from, to)` shows a big readout in reel seconds within the shot. Rules:
- **Fed only by real readings.** Values are interpolated from `dash.npy` at each frame's source time. Never invent or round up a number: the reel's credibility is the point.
- **Lean sign** comes from the measured horizon direction, so the bar fills left or right.
- **`peak=(t, value)`** pins the verified maximum from time t. The readout turns amber with a short pop, and lean switches its label to MAX LEAN. Use it only for a value you checked by eye on the dash frame.
- **Settings:** `HUD.y` (575) places it in the upper-middle. Keep the HUD out of 0–5 s, where the user's hook text goes. `speed_range` sets the bar's scale; end it at the reel's real top speed. `lean_full` is the lean that fills half the bar.
- **Font:** Avenir Next Condensed Heavy Italic, from macOS.

## Hiding things in frame

- **Phone holder on the tank:** reframing (zoom about 1.1× plus a shift up) hid it completely. The user preferred the original framing with the holder visible. Offer it as an option and keep the original unless they choose it.
- **Windscreen dirt:** clean-plate inpainting left halos and smears on fast parallax. It isn't worth it, so suggest wiping the screen before the next ride.
