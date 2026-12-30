# CLASS-14: Basic Pitch gate on the leaping class rewrite

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted.

Score: `passed-studio.json` after `join_leap_helper`, 1197 notes. Class 117/148. Bass 87/148. Real leaps 14. Clash 4.5. Held-out frames baseline 94.05.

The ungated two-part class rewrite of a leaping downbeat was rejected on the 15-leap score. Re-run after the join-helper promotion: held-out frames 94.05 to 94.01, song leaps 14 to 11, class 117/148 to 120/148. Report: `CLASS-15.md`.

On the 14-leap score, 18 legal leap-dropping class rewrites remain. None keeps Basic Pitch on both moved notes. None keeps Basic Pitch on the leaping note. Four keep Basic Pitch on the part that receives the sung class:

| Beat | Leap rewrite | Leap BP | Class rewrite | Class BP | Leaps |
|---:|---|---|---|---|---:|
| 117 | Tenor G#3 to E4 | 0.307 to 0.108 | Bass E2 to B2 | 0.201 to 0.262 | 14 to 13 |
| 170 | Baritone B2 to C#3 | 0.285 to 0.103 | Lead B3 to G#3 | 0.151 to 0.238 | 14 to 13 |
| 170 | Baritone B2 to D#3 | 0.285 to 0.103 | Lead B3 to G#3 | 0.151 to 0.238 | 14 to 13 |
| 170 | Baritone B2 to E3 | 0.285 to 0.111 | Lead B3 to G#3 | 0.151 to 0.238 | 14 to 13 |

Beat 117 pyin is 47.18, class B. Written Bass E2 does not match that pitch. Beat 170 whole-beat pyin is 44.38, class G#, while the downbeat half-beat earlier measured 46.98, class B. The class score uses the whole-beat median.

The rejected Lily of the Valley fire moved Tenor F4 to G4. That Tenor Basic Pitch fell 0.425 to 0.390, so a class-part Basic Pitch gate does not take that hymn fire. Hymn scoring still has to show whether any other hymn fires.

## Frozen repair

Same rule as `CLASS-15.md`, plus one gate: the part rewritten onto the sung class must have beat-window Basic Pitch at least as high as its written pitch. The leaping partner may lose Basic Pitch. Both notes stay in SATB order and a legal chord, neither rewrite creates a new real leap on that part, the sung class enters the downbeat chord, and the real-leap count falls. Prefer the largest leap drop, then the smallest total semitone movement, then the earlier beat.

Gates: held-out frames >= 94.05, clash <= 4.5, leaps below 14, Bass >= 87/148, class >= 117/148. Hymn decode is `rank3_cover_probe.decode_current`. Hymn pyin is `rank3_cover_probe.load_pyin`. Hymn Basic Pitch is the cached activation from `dev_leap_check.activations`. Song Basic Pitch is `v2-cache.npz`.

Probe: `class14_bp_probe.py`. Frozen before scoring.

## Result

Scored after the freeze. Re-run matched.

| | Before | After |
|---|---:|---:|
| Held-out frames | 94.05 | 94.05 |
| Held-out part F1 | 90.31 | 90.31 |
| Song clash | 4.5 | 4.5 |
| Song real leaps | 14 | 12 |
| Song Bass | 87/148 | 88/148 |
| Song sung class | 117/148 | 119/148 |
| Hymn notes moved | | 0 |
| Song fires | | 2 |

Song fires: beat 170 Baritone B2 to C#3 and Lead B3 to G#3; beat 117 Tenor G#3 to E4 and Bass E2 to B2.

```
HOLDOUT frames 94.05->94.05 part 90.31->90.31 clash 2.60->2.60 leaps 2.75->2.75 moved 0
SONG clash 4.5->4.5 leaps 14->12 Bass 87/148->88/148 class 117/148->119/148 moved 2 notes 1197->1197
  beat 170 Baritone B2->C#3; Lead B3->G#3 leaps 14->13 move 8
  beat 117 Tenor G#3->E4; Bass E2->B2 leaps 13->12 move 82
GATES frames 94.05 clash 4.5 leaps 12 bass 88 class 119 leaps_fall True ADOPT=True
```

## Verdict

**NOT ADOPTED.** The frozen gates passed, and hymns did not move. Both song fires write a class the downbeat half-beat did not hear. Beat 117 whole-beat pyin is 47.18, class B, but the downbeat half is 52.18, class E, and E is already written. Beat 170 whole-beat pyin is 44.38, class G#, but the downbeat half is 46.98, class B, and B is already written. The class score uses the whole-beat median, so the metric would rise while the downbeat moved away from the pitch heard at that attack. Engine not edited. MP3 not reconverted.
