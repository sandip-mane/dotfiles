# Sound: song, sync, engine, levels

## How the audio ships

- The Instagram file carries **only the engine stem and whooshes**. The user adds the song in the Instagram app, which licenses it and links the audio page, a real source of discovery.
- The preview file has the song baked in, for judging the edit. It's never uploaded, because a baked-in song gets muted or goes uncredited.
- **Reel 0:00 is the song's first drop.** The user just starts the song on its first big bass hit and everything lines up. Never put a boom or impact on the drop in the stem: in reel 1 the user placed the song 2 s late and the baked hit landed on nothing.

## Picking the song

1. Search the web for what's trending in reels now. Phonk, montagem and Brazilian funk suit riding.
   - Proven on this account: "RAVE" by Dxrk ダーク (reel 1) and "MONTAGEM COMA" by Andromeda & elysian (reel 2).
   - The user disliked the Indian track tried on reel 1.
2. Check that the song is in Instagram's music library. On Business accounts it may not be, so the account is a Creator account.
3. Put candidates in `songs.txt` as `artist|title`, then run `music.py songs.txt [country]`. For each match it prints:
   - store-preview duration and release date
   - **BPM** and beat jitter (under 20 ms means a steady grid that's easy to cut to)
   - an **estimate of the first drop** in seconds into the preview
   - a bass-energy strip, one character per 0.5 s, from ` ` (silence) to `@` (max). A drop is where it jumps to `#%@`; a dip is where it falls to `.:`.
4. The drop estimate is within about 0.1 s of a usable start (MONTAGEM COMA: estimate 3.07 s, used 3.150 s; RAVE: estimate 15.98 s, used 16.032 s). Refine it by rendering the preview mix and watching the first cut against the hit.
5. **Convert the drop to the full song's time before telling the user.** `music.py` times are seconds into the store preview, which is cut from the middle of the song, but Instagram's picker shows the full song. MONTAGEM COMA's preview starts at exactly 0:30, so its 3.15 s drop is **0:33** in Instagram. The user couldn't find it from "the first big bass hit" alone. To find the offset, match the preview against the full song: play the artist's official YouTube upload silently in Chrome through a WebAudio analyser (120 Hz low-pass, RMS every 20 ms, not connected to the speakers), then cross-correlate it with the preview's bass envelope. The true offset stands out clearly (0.98 against 0.60 for the next best). Give the user the start as the picker shows it, the landmark just before it (for reel 2, a short quiet gap at 0:32), and a self-check later in the reel.
6. A 30 s preview covers a 20 s reel only if the drop comes in its first ~10 s. Otherwise shorten the reel, or tell the user the reel's song section runs past the preview so the timing is untested there.

## Mapping song to picture

- **Grid:** frames per beat = FPS × 60 / BPM, and every cut goes on the grid (`check.py` verifies). At 25 fps and 120 BPM a beat is 12.5 frames. Two-beat (1 s) and four-beat (2 s) shots fit the no-cuts-under-1-s rule.
- **Sections** (read them off the bass strip):
  - drop → hook (0–2 s)
  - full groove → build and context
  - **dip → braking or a breath**, with the engine heard almost alone
  - **second drop → climax**
  - outro groove → flow, then loop
- **Loop:** the last shot should lead into the first, for example a tip-in that cuts to the hook's lean.

## Engine stem (`sound.py`)

- **`ENGINE` rows:** `(reel start, length, source, source second at reel start, gain dB)`. This is real-time audio from each shot's own clip, 30 ms equal-power crossfades between rows.
  - On a ramped shot, align the row to where the picture plays at 1×. For the 274 shot that's source 878.62 at reel 6.0, which matches the post-ramp section.
  - Sped-up audio sounds wrong, so never ramp the audio.
- **Processing per row:**
  - 70 Hz high-pass, to cut wind rumble
  - −45% dip at 2.2–5.2 kHz, to tame wind hiss and helmet whistle
  - normalise each row to −16 LUFS, then apply the row's gain
- **Gains used in reel 2:** about −8/−9 dB under full groove, −4/−5 on the payoff shots, 0 dB in the dip. The printed per-second table should show:
  - music around −13 dB
  - engine around −23 to −27 under the groove
  - engine around −18/−19 in the dip, roughly level with the music there
- **`WHOOSH`:** `(peak second, rise, gain dB)`, filtered-noise risers peaking exactly on a cut. Reel 2 had four: 1.12, 3.78, 10.0 (the long one into the climax, −10 dB) and 12.5. Keep them under the engine (−10 to −16 dB).

## Levels

| | Target |
|---|---|
| Stem | −15 LUFS integrated |
| Preview mix | −13 LUFS |

A soft limiter keeps peaks under `SOUND.ceiling` (default .80). After AAC encoding the true peak lands around −0.9 dBTP, and `check.py` wants ≤ −0.5. Reel 2 shipped at .92 and −0.2 dBTP: not audible, but Instagram's own transcode can clip, so prefer the lower ceiling.
