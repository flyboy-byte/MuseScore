# LEAD-rest: silent Lead on the 19:40 score

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted.

Score: `passed-studio.json`, 1197 notes. Lead is silent on **27** half-beats. All 27 windows are voiced. The sung class is already in the written chord on 18 of those 27.

## Repair, frozen before scoring

When Lead is silent, another part is sounding, pyin is voiced, and the tracked class is in key and missing from the chord, place that class on Lead if SATB order, a legal chord, and no new leap of a sixth or wider survive. Do not fill a rest whose class is already written. Probe: `lead_rest_probe.py`. Current decoder path: `rank3_cover_probe.decode_current`.

## Result

| | Before | After |
|---|---:|---:|
| Held-out frames | 94.03 | 94.03 |
| Song class | 116/148 | 117/148 |
| Clash | 4.5 | 4.5 |
| Real leaps | 24 | 24 |
| Bass | 87/148 | 87/148 |
| Song slots moved | | 3 |
| Hymn slots moved | | 3 |

**NOT ADOPTED.** Frames, clash, leaps, and Bass held. Class rose by one beat and real leaps did not fall. A class-only gain that leaves leaps unchanged is not adopted.
