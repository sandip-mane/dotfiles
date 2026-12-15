# The creative brief

Write this before cutting anything and save it as `BRIEF.md` in the project. It's the prompt you hold the edit to, and the "done when" list is what the final review checks against.

## How to find the idea

- **One idea, one sentence**, built on something real in the footage:
  - a number off the dash, like top speed or max lean
  - a moment: an overtake, knee down, a wheelie, a near-miss save, the first ride on a new bike
- Numbers beat adjectives: "274 km/h, then 44° of lean" works, "an epic track day" doesn't.
- **The hook is the payoff, shown early**, or a promise of it ("wait for the lean angle"). By the 1-second mark it must be obvious that this is a motorcycle at speed.
- **Signature look:** the one visual thing people remember, like a gyro-cam level horizon, a footpeg view inches off the tarmac, or a HUD that pops at the peak.
- **Story on the song's own structure.** Find its drop, dip, second drop and groove with `music.py`, then put the payoff where the song hits hardest. The quiet dip suits braking: engine heard almost alone, rider sitting up.

## Template

```markdown
# Reel brief: "<title>" - @leanangle.lab

**Make** a <N>-second vertical reel (1080x1920, <fps> fps to match the footage) from <ride>,
cut to "<song>" (<artist>, <bpm> BPM), starting on the song's first drop. Cinematic, catchy, punchy.

**One idea:** <one sentence, real numbers>.

**Signature look:** <one thing>.

**Story on the song's own structure**
| Reel | Song | Picture |
|---|---|---|
| 0-2 s | Drop | Hook: ... obviously a motorcycle from frame 1 |
| ... | ... | ... |
| last 2 s | ... | Leads back into the first frame (loop) |

**Rules**
- Cuts on beats. No shot under 1 s, no straight riding without a reason. Punch from speed ramps and push-ins.
- Alternate angles; match lean direction across cuts where possible.
- No fake slow motion unless the footage is 100/120 fps. Add real motion blur.
- Grade: deep blacks, warm skin and kerbs, cool sky, bike colour pops.
- Real engine sound under the music, loudest in the dip. No added boom on the drop.
- Upper third clear for text (0-5 s). No fade in or out, so it loops.

**Done when:** <the numbers> readable at phone size, horizon steady within ~2°, every cut on the beat,
no edge smear or black corners, no glitches, the loop is smooth, and each shot earns its place on a full review.
```

## Example: reel 2, "274 to 44°" (BIC track day, Dec 2026)

```markdown
# Reel brief: "274 to 44°" - @leanangle.lab

**Make** a 20-second vertical reel (1080x1920, 25 fps to match the footage) from one track day on a BMW,
cut to "MONTAGEM COMA" (Andromeda & elysian, 120 BPM), starting on the song's first drop.
Cinematic, catchy, punchy.

**One idea:** 274 km/h on the straight, then 44° of lean in the corner. Both numbers are real and readable on the dash.

**Signature look:** gyro cam. In corners the horizon stays level and the bike leans inside the frame, like MotoGP.

**Story on the song's own structure**
| Reel | Song | Picture |
|---|---|---|
| 0-2 s | Drop | Hook: rider tipping into a deep lean. Obviously a motorcycle from frame 1 |
| 2-6 s | Full beat | Where we are: grandstand straight, other bikes, fast corners |
| 6-8 s | Full beat | Back straight: dash climbs to 274 km/h |
| 8-10 s | Song dips | Brakes: speed falls, rider sits up, engine heard almost alone |
| 10-14 s | Second drop | Climax: tip in, dash climbs to 44°, level horizon |
| 14-20 s | Groove | Corner flow, both angles, chasing a bike; last frame leads back to the first |

**Rules**
- Cuts on beats. No shot under 1 s, no straight riding without a reason. Punch from speed ramps and small push-ins, not frantic cutting.
- Alternate rider view and cockpit view; match lean direction across cuts where possible.
- No fake slow motion (footage is 25 fps). Add real motion blur: the shutter was ~1/2000 s, so it looks choppy raw.
- Grade: deep blacks, warm skin and kerbs, cool sky, red bike pops. Footage is flat, so it needs contrast.
- Real engine sound under the music, loudest in the dip. No added boom on the drop, so a slightly late song can't expose it.
- Upper third clear for text. No fade in or out, so it loops.

**Done when:** both numbers are readable at phone size, horizon is steady within ~2°, every cut is on the beat,
no black corners, no glitches, the loop is smooth, and each shot earns its place on a full review.
```

The shots that realised it are in `scripts/project.py`:
1. Hook: the rider passing mid-lean.
2. Grandstand straight, ramped 2.5×→4.5×.
3. Green bike alongside.
4. 274 km/h: 3.1× into the peak, then 1× so the number reads.
5. Braking sit-up in the dip.
6. Climax: 3 s, levelled, dash climbing to 44° with the MAX LEAN pop.
7. Eyes through the corner.
8. Chasing a bike on a right lean.
9. Loop: tip-in, which leads back to the hook.

## Earlier lessons (reel 1, ghat roads, footpeg cam)

- **Weak opening:** mostly boot sole in the first second. Show road or bike first.
- **Song placement:** set 2 s late in the app, it broke the baked-in drop hit.
- **Response:** good reach (about 2k views) but almost no interaction. Captions should end in a question, and the hook should make a claim or ask something.
