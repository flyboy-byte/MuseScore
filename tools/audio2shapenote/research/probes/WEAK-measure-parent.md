# Listen weak measures, half by half

Date: 2026-12-24 22:45 MST. Diagnosis only. Engine not edited. MP3 not reconverted. Nothing committed.

Probe: `weak_measure_diag.py`. Log: `weak-measure-parent.log`.
Score: `passed-studio.json`, identical to `passed-octave.json`. 1199 notes, class 122/148, Bass 90/148, real leaps 14, clash 4.5. Pickup 1, 4/4. Pyin median 42.08, already MIDI. Listen chroma lag was not applied.

## Why this was measured

The listen check prints six weak measures: m.11, m.43, m.37, m.27, m.17, and m.2. The question was whether those measures hide a class miss outside the known 26-beat list, or a repair the earlier searches had not named.

## Result

The printed sung-missing percentages are the whole-beat class misses inside each measure.

| Measure | Heard beats | Class misses | Sung missing | Miss beats |
|---|---:|---:|---:|---|
| m.2 | 2 | 1 | 50.0% | 7 |
| m.11 | 3 | 2 | 66.7% | 43, 44 |
| m.17 | 4 | 2 | 50.0% | 67, 68 |
| m.27 | 3 | 2 | 66.7% | 106, 107 |
| m.37 | 3 | 2 | 66.7% | 145, 146 |
| m.43 | 3 | 2 | 66.7% | 169, 170 |

Every miss beat is already on the known list: 7, 31, 35, 40, 43, 44, 55, 59, 64, 67, 68, 85, 93, 106, 107, 117, 126, 145, 146, 150, 154, 167, 169, 170, 174, 178.

| Beat | Kind | Downbeat pyin | Whole pyin | Downbeat chord |
|---:|---|---:|---:|---|
| 7 | downbeat miss | 37.18 C# | 37.18 C# | G#3 E3 E3 E2 |
| 43 | downbeat miss | 44.98 A | 44.98 A | E4 C#4 C#4 C#3 |
| 44 | smear | 44.98 A | 43.88 G# | E4 A3 A3 A2 |
| 67 | smear | 45.08 A | 45.98 A# | E4 C#4 C#4 A2 |
| 68 | downbeat miss | 45.38 A | 43.08 G | E4 rest C#4 F#2 |
| 106 | silent downbeat | silent | 39.98 E | F#4 A3 A3 F#2 |
| 107 | downbeat miss | 39.98 E | 39.98 E | F#4 C#4 A3 A2 |
| 145 | smear | 45.13 A | 47.28 B | F#4 C#4 A3 A2 |
| 146 | smear | 46.98 B | 44.38 G# | E4 B3 B2 B2 |
| 169 | smear | 44.98 A | 47.28 B | F#4 C#4 A3 A2 |
| 170 | smear | 46.98 B | 44.38 G# | E4 B3 B2 B2 |

On the four downbeat misses, Basic Pitch and vocal CQT disagree on the loudest class. That is the same disagreement already recorded for beats 7, 43, 68, and 107. The smear beats already write the downbeat class. Beat 106 has no voiced downbeat, and its offbeat still hears E while the offbeat chord writes B, G#, and G#.

Measures 37 and 43 repeat the same two smear beats: 145 with 169, and 146 with 170.

## Verdict

**NO RULE.**

The six weak measures contain 11 class-miss beats, and none of them is new. Four are downbeat misses where the engines disagree. Six already write the downbeat class. One has a silent downbeat. The current score is unchanged.
