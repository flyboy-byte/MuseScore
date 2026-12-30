# Engine-agree survey audit

Date: 2026-12-24 22:43 MST. Independent remesure. Engine not edited. MP3 not reconverted. Nothing committed. `passed-studio.json` and `passed-octave.json` were not changed.

Probe: `engine_agree_audit.py`. Log: `engine-agree-audit.log`. Parent counts in `ENGINE-agree.md`, `engine-agree.log`, and `engine-agree-score.log` were not copied; every number below was recomputed from the caches.

## Verdict

**CONFIRMED.**

The remesured survey matches the parent measurement. Score files stayed identical.

| Check | Remeasured |
|---|---|
| JSON identity | identical, sha256 `a36c034210d578d26a110a52cfda5f78e8642c567f03e9c37e5074dc9f044c7c` |
| Notes | 1199 |
| Whole-beat class | 122/148 |
| Bass match | 90/148 |
| Real leaps | 14 |
| Clash | 4.5 |
| Pyin median | 42.07508, already MIDI, not converted |
| Score files after the audit | unchanged and still identical |

## Definitions used

- Song pyin loaded from `passed-studio.pyin.npz`. Median 42.08. Already MIDI.
- Half windows use JSON `beat_seconds`. Downbeat half is beat start to midpoint. Offbeat half is midpoint to next beat. Listen chroma lag was not applied.
- Basic Pitch loudest class from `v2-cache.npz`, MIDI of bin k is 21+k. Vocal CQT loudest class from `vocals.cqt.npz`, bin 0 is MIDI 36. Loudest class is the class of the strongest octave.
- Engine-agree when both engines name the same loudest class on that half. Pyin is printed beside the engines and is not required to agree.
- Missing when that class is absent from sounding JSON pitches at slot `beat*2` or `beat*2+1`.
- Legal one-part: a sounding part moves to the loudest Basic Pitch octave of that class, stays in Tenor 55-81, Lead 50-72, Baritone 43-67, Bass 36-55, keeps high-to-low order, and `v2.is_chord` stays true. Rests were not filled.

## Counts

| Count | Remeasured | Parent |
|---|---:|---:|
| Halves | 392 | 392 |
| Engine-agree | 241 | 241 |
| Missing | 12 | 12 |
| Pyin-same | 4 | 4 |
| Pyin-other | 6 | 6 |
| Pyin-silent | 2 | 2 |
| Legal one-part | 7 | 7 |
| Blocked | 5 | 5 |

The 12 missing halves: 27.0, 31.5, 40.5, 68.5, 85.5, 117.5, 126.5, 154.5, 157.0, 162.0, 174.5, 178.5.

Legal halves: 31.5, 68.5, 85.5, 154.5, 157.0, 162.0, 178.5. Half 85.5 has two legal one-part writes.

Blocked halves: 27.0, 40.5, 117.5, 126.5, 174.5.

| Half | Engine class | Pyin | Chord | Legal one-part |
|---:|---|---|---|---|
| 27.0 | C# | silent | B3 A3 F#3 E2 | none |
| 31.5 | F# | F# 41.98 | rest rest B2 E2 | Bass E2 to F#2 |
| 40.5 | G# | G# 43.98 | F#4 rest A3 A2 | none |
| 68.5 | G | F# 42.38 | E4 rest C#4 F#2 | Bass F#2 to G2 |
| 85.5 | B | G# 56.03 | rest rest E3 E2 | Baritone E3 to B2, Bass E2 to B2 |
| 117.5 | F# | E 39.98 | rest rest E3 E2 | none |
| 126.5 | G# | G# 43.98 | F#4 rest A3 A2 | none |
| 154.5 | G | F# 42.38 | E4 rest C#4 F#2 | Bass F#2 to G2 |
| 157.0 | G# | E 39.98 | E4 E4 B3 E2 | Baritone B3 to G#3 |
| 162.0 | G# | silent | E4 B3 B3 B2 | Baritone B3 to G#3 |
| 174.5 | G# | G# 43.88 | F#4 D4 A3 A2 | none |
| 178.5 | G | F# 42.38 | E4 rest rest F#2 | Bass F#2 to G2 |

## Move scores

Each rewrite keeps class 122, Bass 90, leaps 14, and clash 4.5. On every listed move, Basic Pitch and CQT both prefer the new pitch over the pitch left. Hymns were not scored. These rewrites were not adopted.

| Move | Class | Bass | Leaps | Clash | BP old→new | CQT old→new | BP prefers new | CQT prefers new |
|---|---:|---:|---:|---:|---|---|---|---|
| 31.5 Bass E2 to F#2 | 122 | 90 | 14 | 4.5 | 0.136→0.272 | 0.368→1.348 | yes | yes |
| 68.5 Bass F#2 to G2 | 122 | 90 | 14 | 4.5 | 0.412→0.499 | 3.722→3.875 | yes | yes |
| 85.5 Baritone E3 to B2 | 122 | 90 | 14 | 4.5 | 0.104→0.115 | 0.059→0.203 | yes | yes |
| 85.5 Bass E2 to B2 | 122 | 90 | 14 | 4.5 | 0.103→0.115 | 0.020→0.203 | yes | yes |
| 154.5 Bass F#2 to G2 | 122 | 90 | 14 | 4.5 | 0.388→0.458 | 3.722→3.880 | yes | yes |
| 157.0 Baritone B3 to G#3 | 122 | 90 | 14 | 4.5 | 0.711→0.758 | 0.877→1.999 | yes | yes |
| 162.0 Baritone B3 to G#3 | 122 | 90 | 14 | 4.5 | 0.336→0.456 | 0.753→1.646 | yes | yes |
| 178.5 Bass F#2 to G2 | 122 | 90 | 14 | 4.5 | 0.378→0.451 | 3.735→3.885 | yes | yes |

On 68.5, 154.5, and 178.5 the Basic Pitch and CQT margins for G2 over F#2 are small, and F#2 stays loud. On 85.5 both engines name B2, and both values are weak: B2 Basic Pitch 0.115, CQT 0.203. Whole-beat class stays 122 on every move because listen class reads the downbeat chord.

## Half-beat pyin on 68.5, 85.5, and 157.0

### 68.5

Window 53.98100 to 54.36600 s, frames 2325:2341, 16 voiced of 16. Median 42.38, rounds to F#. Rounded classes: F# 7, G 6, F 1, E 2.

Frames: 41.775, 41.975, 42.075, 42.175, 42.275, 42.475, 42.675, 42.975, 43.175, 43.175, 43.075, 42.875, 42.475, 41.175, 40.175, 39.975. The half starts on F#, crosses G, and falls toward E.

### 85.5

Window 67.05800 to 67.44300 s, frames 2888:2905, 12 voiced of 17. Median 56.03, rounds to G#. Rounded classes: G# 11, D# 1.

Frames: 56.075, 56.075, 56.075, 55.975, 55.975, 55.975, 55.875, 55.875, 56.075, 56.375, 56.475, silent, silent, silent, silent, silent, 51.075. Pyin holds G# near MIDI 56 on 11 of 12 voiced frames. Writing B2 would leave the pitch pyin hears.

### 157.0

Window 122.05800 to 122.44250 s, frames 5257:5273, 7 voiced of 16. Median 39.98, rounds to E. All 7 voiced frames round to E.

Frames: nine silent, then 39.975, 39.975, 39.975, 40.075, 40.075, 40.075, 39.975. Bass already writes E2. The rewrite would change Baritone B3 to G#3 while the tracked line stays E.

## Score files

`passed-studio.json` and `passed-octave.json` stayed identical after the audit. sha256 `a36c034210d578d26a110a52cfda5f78e8642c567f03e9c37e5074dc9f044c7c`.

The current score is unchanged.
