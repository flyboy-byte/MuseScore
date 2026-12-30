# Halves where Basic Pitch and CQT agree on a missing class

Date: 2026-12-24 22:41 MST. Diagnosis only. Engine not edited. MP3 not reconverted. Nothing committed.

Probe: `engine_agree_survey.py`, then `engine_agree_score.py`. Logs: `engine-agree.log`, `engine-agree-score.log`.
Score: `passed-studio.json`, identical to `passed-octave.json`. 1199 notes, class 122/148, Bass 90/148, real leaps 14, clash 4.5. Pyin median 42.08, already MIDI. Listen chroma lag was not applied.

## Why this was measured

The chord-block survey required pyin to agree with both engines. That left 38 missing halves where the engines disagree with pyin or with each other. This survey drops the pyin requirement and asks whether Basic Pitch and vocal CQT already agree on a class the chord omits.

## Result

Half-beats: 392. Basic Pitch and CQT name the same loudest class: 241. That class is missing from the chord: 12. Pyin names the same class: 4. Pyin names another class: 6. Pyin is silent: 2.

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

Each legal move keeps class 122, Bass 90, leaps 14, and clash 4.5. Hymns were not scored, because none of these moves was adopted.

## Why the new moves stay out

Beat 31.5 is the move already left out at 22:34.

Halves 68.5, 154.5, and 178.5 are the same contour. Pyin starts on F#, crosses G, and falls toward E. The median 42.38 rounds to F#. About half the voiced frames sit nearer F#2 and half nearer G2. Basic Pitch prefers G2 only slightly: 0.499 against 0.412 on 68.5, 0.458 against 0.388 on 154.5, 0.451 against 0.378 on 178.5. CQT prefers G2 by a small margin as well, and F#2 stays loud. Writing G2 would follow the middle of a smeared half and leave the opening F#. Whole-beat class stays 122, because listen class reads the downbeat chord.

Half 85.5 pyin holds G# near MIDI 56 on 11 of 12 voiced frames. The chord writes E3 and E2. Basic Pitch and CQT name B2, and both values are weak: B2 Basic Pitch 0.115, CQT 0.203. G#3 Basic Pitch is 0.102 and CQT is 0.034. Writing B2 would leave the pitch pyin hears. Writing G#3 is not preferred by either engine. Not adopted.

Half 157.0 pyin is E2 on all 7 voiced frames, and Bass already writes E2. Basic Pitch G#3 is 0.758 and B3 is 0.711. CQT prefers G#3. The rewrite would change an inner part while the tracked line stays E. Whole-beat class stays 122. Not adopted.

Half 162.0 has no voiced pyin frame. There is no sung attack to match. Not adopted.

Halves 27.0 and 117.5 have no legal one-part write. Halves 40.5, 126.5, and 174.5 are the G# offbeats already rejected.

## Verdict

**NO RULE.**

Twelve halves have both engines naming a class the chord omits. Seven have a legal one-part write. Every one of those writes keeps the numeric gates and leaves real leaps at 14. None writes a half-beat pitch that pyin, Basic Pitch, and CQT all support, except the beat 31 move already left out. The current score is unchanged.
