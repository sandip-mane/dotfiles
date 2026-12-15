---
name: moto-reel
description: Turns long action-cam riding footage (DJI Osmo Action, GoPro, Insta360; track days, ghat or twisty-road rides; footpeg, cockpit, chest or rider-facing mounts) into a cinematic, punchy, beat-synced vertical Instagram reel. It picks the leans, corner entries and exits, gear changes and top-speed moments, and gives a gyro-cam level horizon with the bike leaning in frame. It adds real motion blur and a grade, plus a HUD fed only by numbers read off the bike's dash. Engine sound sits under trending music cut to the drop, and it finishes with QA and a posting kit. Use it whenever the user shares riding or action-camera clips and wants a reel, short, edit, montage or TikTok, even if they never say "reel". Also use it when they ask to make a riding video more cinematic, catchy or engaging, or want another @leanangle.lab post.
argument-hint: "<clip paths> [length in seconds]"
---

# Moto reel

This skill turns 10–20 minutes of raw riding footage into a 15–25 s vertical reel that feels like broadcast MotoGP: level horizon, the bike leaning hard inside the frame, real speed and lean numbers, cuts on the beat, and engine sound under the song. It was distilled from the @leanangle.lab reels (Dec 2026). The bundled scripts rendered reel 2, "274 to 44°", and `${CLAUDE_SKILL_DIR}/scripts/project.py` holds that reel's full config as a worked example.

## House style (the user's standing preferences)

- **The user wants Claude to drive.** Do every step yourself, show results, and keep improving until the cut passes its own review. Stop only for real decisions such as which story, or a song they might dislike. Their words: "review it, and work on it until its perfect".
- **What to show:** leans, corner entries and exits, gear changes, overtakes, bikes alongside, braking. No shots of plain straight riding unless the speed is the point.
- **Cutting:** no shot under 1 s, since fast flicker cuts add nothing. Punch comes from speed ramps, push-ins and beat-matched cuts.
- **Opening:** the first second must read as a motorcycle (road or whole bike, not boot sole).
- **Engine sound:** always keep it, loudest where the song dips.
- **Music:** phonk, montagem or Brazilian-funk energy. The user rejected an Indian track, and RAVE and MONTAGEM COMA both worked. Start the reel on the song's drop, so all the user has to do in the app is start the song there.
- **On-screen text:** the user adds it in the Instagram app. Keep the upper third clear for the hook during 0–5 s, and don't burn text in.
- **Length:** about 20 s unless the user says otherwise. The ending must loop back into the start, with no fades.
- **Framing:** the user preferred the original framing with the phone holder visible over a tighter crop that hid it. Ask before reframing just to hide something.
- **Newer preferences:** memory `moto-reel-checklist` may hold newer ones, and those win.

## Workflow

### 1. Set up next to the footage

Keep the project (scripts, drafts, caches) in a folder beside the clips, not in a scratchpad; reel 1's scripts were lost that way. Finished files go to `~/Downloads/Reels/Reel N/`: `setup.sh` reserves the next free N and records it as `OUT_DIR` in `project.py`, so every re-export of this reel lands in the same folder.

```bash
P="<footage folder>/reel_project"; mkdir -p "$P" && cp "${CLAUDE_SKILL_DIR}"/scripts/* "$P/" && cd "$P" && ./setup.sh
```

1. In `project.py`, replace `SOURCES` with the new clips. Give each one:
   - its path
   - its width and height as displayed (after any rotation tag)
   - a proxy name
   - a horizon mask
   - a bike patch for stabilisation
2. Run `.venv/bin/python probe.py`. It lists resolution, rotation, fps, bit depth and any telemetry, and flags mismatches with the config. Fix them before anything else.
3. Run `.venv/bin/python proxy.py` in the background. It makes 640 px proxies, which every analysis step reads.

DJI Osmo Action 5 Pro files carry no IMU data, so the horizon comes from the image. If `probe.py` shows IMU or GPS for a GoPro or Insta360, it is a better source for angle and speed. Check it first.

### 2. Find the material

- `overview.py <src> 10` makes timestamped contact sheets of a whole clip in `frames/`. Read them to learn the ride.
- `horizon.py scan <src>` lists the deepest leans, with their times and directions.
- `horizon.py debug <src> <sec> ...` draws the detected horizon on frames. Use it to tune a source's mask until the line sits on the real horizon. Masks must exclude the windscreen rim, the bike and the rider.
- **Dash numbers:**
  1. If the dash is in shot, find a crop by grabbing one frame with `drawgrid`.
  2. Run `./dash_extract.sh <video> w:h:x:y`. On macOS it uses Vision OCR.
  3. Set `DASH_OCR` regions by reading a few `dash.tsv` lines, then run `dash_parse.py`. It prints top speeds and deepest leans with their times.
  4. Check every number you plan to show on the frame itself. The HUD may only show real readings.
- Shortlist 15–25 moments. Look at short dense strips around each, using `overview.py <src> 0.5 t0 t1`.

### 3. Write the brief

Use the template and the reel-2 example in `${CLAUDE_SKILL_DIR}/references/brief.md`. A brief has:
- one idea built on a real number or a real moment
- the structure mapped onto the song's own sections
- the rules
- a "done when" list

Save it as `BRIEF.md`. Tell the user the idea and the song in two or three lines, then carry on.

### 4. Music

1. Search the web for currently trending phonk or montagem reel audio.
2. List candidates as `artist|title` lines in `songs.txt`.
3. Run `music.py songs.txt`. It downloads each 30 s store preview, which is used only for timing and the reference mix. For each song it reports BPM, an estimate of the first drop, and a bass-energy strip where drops and dips are visible.
4. Set `MUSIC`, then map song sections to reel seconds: drop → hook, dip → braking, second drop → climax.
5. Cut only on beats. Frames per beat = FPS × 60 / BPM. At 25 fps and 120 BPM that's 12.5, so cut on multiples of 25 frames.
6. The drop estimate lands within about 0.1 s. Fine-tune it on the preview mix. Reel 2 used 3.150 s where the estimate said 3.07.

### 5. Edit list and drafts

Shots live in `SHOTS` in `project.py`; frame counts must add up to `LENGTH × FPS`. For framing, levelling, ramps, punch-ins, grade and HUD, read `${CLAUDE_SKILL_DIR}/references/look.md` before editing.

Draft at half size (about 4× faster) and look at every shot:
```bash
.venv/bin/python go.py 2 segs/draft hud            # all shots; add e.g. 3,5 to redo only those
.venv/bin/python review.py segs/draft/joined.mp4 frames/draft.jpg 4
```
Read the sheet and fix what's wrong, then redraft only the changed shots. Typical fixes:
- a helmet or bike cut off
- streaks at the frame edges
- the dash or a HUD number cut off at its peak
- overdone saturation
- a horizon that drifts

### 6. Sound

Fill in `ENGINE` with real-time engine segments per shot (on ramped shots, align them where the shot plays at 1×), add `WHOOSH` risers into the big cuts, then run `sound.py segs/draft`. It prints music and engine levels per second. Aim for engine about 10–14 dB under the music, rising to roughly level with it in the dip. Details are in `${CLAUDE_SKILL_DIR}/references/sound.md`.

### 7. Final render, QA, iterate

```bash
.venv/bin/python go.py 1 segs/full hud && .venv/bin/python sound.py segs/full
.venv/bin/python export.py segs/full              # writes to OUT_DIR
OUT=$(.venv/bin/python -c "import project; print(project.OUT_DIR)")
.venv/bin/python check.py "$OUT/<OUT_NAME>_for_instagram.mp4"
.venv/bin/python review.py "$OUT/<OUT_NAME>_for_instagram.mp4" frames/final.jpg 2
```

`check.py` tests:
- frame count, repeated frames, cuts where the edit list puts them, cuts on the beat
- no shot under 1 s
- how well the loop joins
- edge smear, near-black corners
- horizon error on levelled shots (aim for under 2°)
- true peak

Fix every FAIL. Look at each WARN; dark content under the vignette is fine. Then do a full watch-through against the brief's "done when" list, reading the sheets at phone size. Ask whether each shot earns its place, and iterate until all of it holds.

### 8. Deliver

The files are in `~/Downloads/Reels/Reel N/` (`OUT_DIR`):
- `<name>_for_instagram.mp4` has engine and whooshes only. The song is added in the app, so Instagram credits and links it.
- `<name>_PREVIEW_with_music.mp4` is for checking only. Never upload it: a baked-in song gets muted or goes uncredited.
- `cover.jpg`.

Write `POSTING.md` into the same folder, so everything needed to post sits together, and tell the user the song, the start point and the hook options. When they call the cut final, give them the next-steps list in `${CLAUDE_SKILL_DIR}/references/posting.md`. Posting, scheduling, or changing anything on their Instagram account needs their explicit yes each time.

## Gotchas that cost a round on earlier reels

- **Late song:** a song placed even 2 s late in the app split a baked-in boom from the drop. Never bake a hit onto the drop; start the reel on the drop instead.
- **Hashtag cap:** Instagram allows 5 hashtags. Search each one first, since #pegcam was dead.
- **10-bit HEVC 4K:** decode with VideoToolbox into 16-bit (`bgr48le`) for grading headroom. Cockpit clips are often stored landscape with a −90 rotation tag, so configure the displayed size.
- **Fast shutter:** a shutter around 1/2000 s makes raw footage look choppy. The flow-based motion blur (`shutter` .6) fixes it. 25 fps footage can't do real slow motion, so ask the user to shoot 100/120 fps next time.
- **Python quirks:** numpy 2 with `cv2.remap` needs plain floats (`.tolist()`). Process pools can't pickle lambdas, so pass shot indices.
- **Broken ffmpeg:** a missing `libx265` dylib means run `brew upgrade ffmpeg`.
- **Windscreen dirt** could not be removed cleanly in post: halos and smears showed on fast parallax. Say so rather than shipping a half-fix.
