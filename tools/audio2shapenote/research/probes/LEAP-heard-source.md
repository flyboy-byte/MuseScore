# Heard-source leap repair on the 82.4% score

Date: 2026-12-24 22:02. Independent re-check. Engine not edited. MP3 not reconverted. Hymns not scored.

Score: `passed-studio.json` after `follow_heard_bass_class`. 1199 notes. Whole-beat class 122/148. Bass 90/148. Real leaps 14. Clash 4.5. Listen class 82.4%. Beat 39 writes `F#4 C#4 A3 D2`.

The frozen rule in `LEAP-14-bass.md` was diagnosed on the 81.8% score. Its gates were Bass >= 89 and class >= 121. This check used the current gates: Bass >= 90, class >= 122, clash <= 4.5, real leaps fall. A rewrite is a match only when the half-beat audio does not still prefer the written pitch.

## Recount

Whole-beat class misses: 26. Real downbeat misses: 9, beats 7, 43, 68, 85, 93, 107, 150, 154, 178. Beat 39 is no longer a miss. The 14 leaps are unchanged.

## Song application

The rule still fires twice.

| Dest beat | Previous | Source | Dest stays | Prev half pyin | Src half pyin |
|---:|---|---|---|---:|---:|
| 146 | Baritone A3 to A2 | Baritone G#3 to B2 | B2 | 45.13 | 47.28 |
| 170 | Baritone A3 to A2 | Baritone G#3 to B2 | B2 | 44.98 | 47.28 |

After both fires: leaps 14 to 12, clash 4.5, Bass 90/148, class 122/148.

## Why this is not a match

On the previous half-beats, Basic Pitch and vocal CQT still prefer the written A3.

| Half | Written | Rewrite | BP written | BP rewrite | CQT written | CQT rewrite |
|---:|---|---|---:|---:|---:|---:|
| 145 | A3 | A2 | 0.422 | 0.178 | 0.768 | 0.363 |
| 169 | A3 | A2 | 0.407 | 0.188 | 0.759 | 0.354 |

Pyin on those halves is 45.13 and 44.98, within 1.5 of A2, because the tracker follows the Bass. Bass already writes A2 there. Moving Baritone from A3 to A2 follows the Bass tracker and leaves the pitch Basic Pitch and CQT hear.

On the source half-beats, Basic Pitch still prefers the written G#3, by a small margin. Vocal CQT is louder at B2, and Bass already writes B2.

| Half | Written | Rewrite | BP written | BP rewrite | CQT written | CQT rewrite |
|---:|---|---|---:|---:|---:|---:|
| 145.5 | G#3 | B2 | 0.593 | 0.588 | 2.211 | 3.106 |
| 169.5 | G#3 | B2 | 0.607 | 0.600 | 2.217 | 3.126 |

Bass beats 77.5 and 192 still fail the chord or order guard.

Probe: `leap_heard_source_verify.py`.

## Verdict

**NOT ADOPTED.** Song leaps would fall 14 to 12 and the current numeric gates would hold. The previous-note rewrite moves Baritone off A3 while Basic Pitch and CQT still hear A3. The source rewrite moves Baritone off G#3 while Basic Pitch still prefers G#3. A leap-count drop that leaves the heard pitch is not a match. `v2.py` was not edited.
