# CLASS-32 repair: leaping-note sung-class rewrite

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted.

Probe: `class32_repair_probe.py`  
Diagnosis: `CLASS-32.md`  
Score: `passed-studio.json`, 1197 notes.  
Hymn path: `rank3_cover_probe.decode_current`, then the repair.  
Song path: `explain_chord_probe.voices_from_json`, then the repair.

## Frozen rule

On a heard beat, if the in-key sung class is missing from the written chord at the beat start, and a sounding part's note at that beat start is the source or destination of a real leap, rewrite that whole note onto an in-range pitch of the sung class. Keep the rewrite only when every slot of the note stays in SATB order and a legal chord, the rewrite creates no new real leap on that part, and the real-leap count falls. If more than one rewrite qualifies, take the one that drops the most leaps, then the smallest pitch change.

The class-miss table had 32 misses. Only beat 130 had a legal leap-removing rewrite: Baritone C#4 to G#3, leaps 22 to 21.

This is not a loudest-CQT cover, rank 2-3 cover, offbeat pull, hole fill, or sung-class leap hold.

## Gates

ADOPT only if held-out frames stay at or above 94.05, song clash stays at or below 4.5, real leaps fall below 22, Bass stays at or above 87/148, and sung class stays at or above 116/148.

## Result

| | Before | After |
|---|---:|---:|
| Held-out frames | 94.05 | **93.78** |
| Held-out part F1 | 90.31 | 90.11 |
| Held-out clash | 2.60 | 2.60 |
| Held-out leaps | 2.88 | 2.12 |
| Song clash | 4.5 | 4.5 |
| Song real leaps | 22 | 21 |
| Song Bass | 87/148 | 87/148 |
| Song sung class | 116/148 | 117/148 |
| Song notes | 1197 | 1197 |
| Hymn notes moved | | 6 |
| Song notes moved | | 1 |

Held-out hymns, frames before to after:

| Hymn | Frames | Moved |
|---|---|---:|
| whiter-than-snow | 97.90 to 97.20 | 1 |
| it-is-well-with-my-soul | 92.10 to 91.80 | 2 |
| i-know-whom-i-have-believed | 91.20 to 91.20 | 0 |
| amazing-grace | 96.10 to 96.10 | 0 |
| savior-like-a-shepherd-lead-us | 91.50 to 91.50 | 0 |
| under-his-wings | 95.50 to 94.70 | 1 |
| the-lily-of-the-valley | 94.90 to 94.50 | 2 |
| pass-me-not-o-gentle-savior | 93.20 to 93.20 | 0 |

Song fire: beat 130, Baritone C#4 to G#3, leaps 22 to 21.

## Verdict

The first hymn score read `dev-cache/*/pyin.npz` as MIDI. Those caches store pyin Hz. `rank3_cover_probe.load_pyin` now converts a cache whose median is above 80 from Hz to MIDI. Re-run after that fix:

| | Before | After |
|---|---:|---:|
| Held-out frames | 94.05 | 94.05 |
| Held-out part F1 | 90.31 | 90.31 |
| Song class | 116/148 | 117/148 |
| Clash | 4.5 | 4.5 |
| Real leaps | 22 | 21 |
| Bass | 87/148 | 87/148 |
| Hymn notes moved | | 0 |
| Song notes moved | | 1 |

Song fire: beat 130, Baritone C#4 to G#3, leaps 22 to 21.

**KEEP.** Held-out frames stayed 94.05 and hymns did not move. Song clash stayed 4.5, real leaps fell 22 to 21, Bass stayed 87/148, and sung class rose 116/148 to 117/148. The earlier frame drop came from the Hz caches, not from this rewrite.
