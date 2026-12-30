# CQT-loud cover: missing class only when it is the loudest vocal class

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted.

Probe: `cqt_loud_cover_probe.py`  
Score: `passed-studio.json`, 19:40, 1197 notes. Class 116/148.

## Why this gate

On the 32 class misses, the loudest vocal CQT class is already written on 13. On only 6 misses is the loudest class the same class pyin tracked. Those 6 are beats 31, 44, 59, 130, 145, and 169, all in E major. Beats 59, 145, and 169 are the repeated chorus figure: page F#4 C#4 A3 A2, loudest class B.

Beat 91 is not in that set. A2 is about 22 times louder than F#2, and the loudest class is C#, which the page already writes.

## Repair, frozen before scoring

On the first half-beat of a heard beat, if the sung class is in key, missing from the chord, and equal to the loudest class in the beat-window vocal CQT, place that class on one part. SATB order, `is_chord`, and no new leap of a sixth or wider are required. A silent part may take it. This is not chroma top 4, not rank 2-3 cover, and not a hole fill.

## Result

| | Before | After |
|---|---:|---:|
| Held-out frames | 94.03 | 94.03 |
| Held-out part F1 | 90.26 | 90.26 |
| Song class | 116/148 | 121/148 |
| Clash | 4.5 | 4.5 |
| Real leaps | 24 | 24 |
| Bass | 87/148 | 87/148 |
| Hymn beats moved | | 0 |
| Song beats moved | | 5 |

Fires: beat 44 Baritone to G#3, beat 130 Baritone to G#3, beats 59, 145, and 169 Lead C#4 to B3. Beat 31 had no legal 1-part place.

**NOT ADOPTED.** Frames, clash, Bass, and hymns held, and song class rose by 5 beats. Real leaps stayed 24. A class gain that leaves leaps unchanged is not adopted.
