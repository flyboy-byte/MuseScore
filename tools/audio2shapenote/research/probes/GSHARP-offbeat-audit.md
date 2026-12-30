# G# offbeat rewrite audit

Date: 2026-12-24 22:37 MST. Diagnosis only. This pass did not edit `v2.py`, `studio.py`, `adjust.py`, `lyrics.py`, `pipeline.py`, `audio2shapenote.py`, or `shape-note`. MP3 not reconverted. Nothing committed. Rejected searches were not rerun. Hymns were not scored.

Log: `gsharp-offbeat-audit.log`.

Score: `passed-studio.json`, identical to `passed-octave.json`. Voices: `explain_chord_probe.voices_from_json`. Pyin: `rank3_cover_probe.load_pyin` on `passed-studio.pyin.npz`. Median 42.08, already MIDI, not converted. Sampled on JSON `beat_seconds`. Listen chroma lag was not applied. Basic Pitch: `v2-cache.npz`, MIDI of bin k is 21+k. Vocal CQT: `vocals.cqt.npz`, bin 0 = MIDI 36. Offbeat windows are `[midpoint, beat_seconds[i+1])`. Rewrite used `DOWNBEAT-nine_probe.split_slot` via importlib.

## Frozen claim audited, not adopted

On offbeat halves of beats 40, 126, and 174, pyin, Basic Pitch, and vocal CQT all hear G#2 as the loudest pitch. The written offbeat chords are F#4 rest A3 A2, the same again, and F#4 D4 A3 A2. G# beside F# and A is not a legal chord. A parent measurement rewrote those offbeat sounding parts onto G# octaves:

- beat 40 and 126: F#4 rest A3 A2 -> G#4 rest G#3 G#2
- beat 174: F#4 D4 A3 A2 -> G#4 G#4 G#3 G#2

Lead D4 to G#3 was rejected because Lead then leaps G#3 to E4. Lead D4 to G#4 is the claimed repair. The parent says the three-beat rewrite keeps class 122, Bass 90, leaps 14, clash 4.5, notes 1199.

KEEP only if the rewrite writes the heard G#, keeps the gates, and both engines prefer G# over the removed pitches.

## Remeasured score

The remasured numbers match the expected current score, so the audit continued.

| Check | Remeasured | Tag |
|---|---:|---|
| JSON identity | identical | TESTED |
| Notes | 1199 | TESTED |
| Whole-beat class | 122/148 | TESTED |
| Bass match | 90/148 | TESTED |
| Real leaps | 14 | TESTED |
| Clash | 4.5 | TESTED |
| Pyin median | 42.08, already MIDI | TESTED |
| Engine | v2, E major, 78 BPM | TESTED |

## 1. Pyin contour

Offbeat pyin on beats 40, 126, and 174 does hold G#. Neighboring beats 41 and 127 have no voiced offbeat. Beat 175 holds A.

| Beat | Window | Voiced | Median | Round | Chord |
|---:|---|---|---:|---|---|
| 40 down | 32.058-32.442 | 14/16 | 42.03 | F# | F#4 r A3 F#2 |
| 40 off | 32.442-32.827 | 17/17 | 43.98 | G# | F#4 r A3 A2 |
| 41 down | 32.827-33.212 | 14/16 | 44.83 | A | F#4 r A3 A2 |
| 41 off | 33.212-33.596 | 0/17 | none | | E4 C#4 C#4 A2 |
| 126 down | 98.212-98.596 | 16/16 | 42.03 | F# | F#4 r A3 F#2 |
| 126 off | 98.596-98.981 | 17/17 | 43.98 | G# | F#4 r A3 A2 |
| 127 down | 98.981-99.365 | 14/16 | 44.83 | A | F#4 r A3 A2 |
| 127 off | 99.365-99.750 | 0/17 | none | | E4 C#4 C#4 A2 |
| 174 down | 135.135-135.519 | 16/16 | 41.98 | F# | F#4 D4 A3 F#2 |
| 174 off | 135.519-135.904 | 16/17 | 43.88 | G# | F#4 D4 A3 A2 |
| 175 down | 135.904-136.288 | 12/16 | 44.88 | A | E4 E4 A3 A2 |
| 175 off | 136.288-136.673 | 12/17 | 45.08 | A | E4 E4 A3 A2 |

Whole-beat pyin on 40, 126, and 174 is 42.88, 42.58, and 43.28, which rounds to G. Those three beats remain whole-beat class misses because the downbeat still writes F# and A.

On beat 40 offbeat, 14/17 voiced frames sit within 1 semitone of G#2. The last three frames fall to 40.38-40.48, then 44.88. The median still rounds to 44. Beat 126 is the same contour. Beat 174 stays between 43.08 and 44.88 on all 16 voiced frames.

The claimed written offbeat chords match the score. TESTED.

## 2. Basic Pitch and CQT on the three offbeats

Both engines name G#2 as the loudest MIDI and the loudest class on all three halves. A2 is second. A is not louder than G#2 on any of the three halves.

| Beat | BP loudest | CQT loudest | G#2 BP / CQT | A2 BP / CQT | F#2 BP / CQT |
|---:|---|---|---|---|---|
| 40 | G#2 0.684 | G#2 3.209 | 0.684 / 3.209 | 0.157 / 1.968 | 0.111 / 0.777 |
| 126 | G#2 0.676 | G#2 3.204 | 0.676 / 3.204 | 0.149 / 1.960 | 0.109 / 0.787 |
| 174 | G#2 0.588 | G#2 3.857 | 0.588 / 3.857 | 0.175 / 2.450 | 0.108 / 0.674 |

Written pitches on those halves are much quieter than G#2:

| Beat | F#4 BP / CQT | D4 BP / CQT | A3 BP / CQT | A2 BP / CQT |
|---:|---|---|---|---|
| 40 | 0.107 / 0.045 | | 0.104 / 0.383 | 0.157 / 1.968 |
| 126 | 0.108 / 0.045 | | 0.103 / 0.389 | 0.149 / 1.960 |
| 174 | 0.107 / 0.077 | 0.133 / 0.222 | 0.124 / 0.535 | 0.175 / 2.450 |

G#3 and G#4, the octaves the rewrite writes on Baritone, Tenor, and Lead, are also much quieter than G#2:

| Beat | G#3 BP / CQT | G#4 BP / CQT |
|---:|---|---|
| 40 | 0.100 / 0.693 | 0.103 / 0.417 |
| 126 | 0.103 / 0.702 | 0.101 / 0.420 |
| 174 | 0.128 / 0.909 | 0.103 / 0.379 |

The frozen claim that all three hear G#2 as the loudest pitch is TESTED and holds. G# beside F# and A is not a legal chord: `v2.is_chord({F#, A, G#})` is false. TESTED.

## 3. Claimed rewrite

`split_slot` rewrote the three offbeats. Each rewritten note already had duration 1, so notes stayed 1199.

| Beat | Before | After | `is_chord` | High-to-low order |
|---:|---|---|---|---|
| 40 | F#4 r A3 A2 | G#4 r G#3 G#2 | true | true |
| 126 | F#4 r A3 A2 | G#4 r G#3 G#2 | true | true |
| 174 | F#4 D4 A3 A2 | G#4 G#4 G#3 G#2 | true | true |

Downbeats of 40, 126, and 174 were left unchanged. Neighboring beats 41, 127, and 175 were left unchanged. All rewritten pitches sit in the male ranges. TESTED.

| Check | After rewrite | Gate |
|---|---:|---|
| Notes | 1199 | 1199 |
| Class | 122/148 | >= 122 |
| Bass | 90/148 | >= 90 |
| Real leaps | 14 | <= 14 |
| Clash | 4.5 | <= 4.5 |

The parent metric claim is TESTED and holds. Class stays 122 because class is scored on the downbeat chord, and those downbeats still miss whole-beat G.

Lead D4 to G#4 on beat 174 is a sixth, not a real leap. The next Lead note is E4, four semitones away. Lead D4 to G#3 would then leap G#3 to E4, eight semitones. That alternative was not applied.

## 4. Do the engines still prefer a removed pitch?

A is not still louder than G#2 on any of the three halves. TESTED. Bass A2 to G#2 is preferred by both engines on all three halves.

The upper G# octaves fail the preference check. CQT prefers each written G# octave over the pitch it replaced. Basic Pitch does not.

| Beat | Move | BP old -> new | BP prefers new | CQT old -> new | CQT prefers new |
|---:|---|---|---|---|---|
| 40 | Tenor F#4 -> G#4 | 0.10715 -> 0.10311 | no | 0.045 -> 0.417 | yes |
| 40 | Baritone A3 -> G#3 | 0.10433 -> 0.10042 | no | 0.383 -> 0.693 | yes |
| 40 | Bass A2 -> G#2 | 0.15683 -> 0.68360 | yes | 1.968 -> 3.209 | yes |
| 126 | Tenor F#4 -> G#4 | 0.10835 -> 0.10144 | no | 0.045 -> 0.420 | yes |
| 126 | Baritone A3 -> G#3 | 0.10323 -> 0.10322 | no | 0.389 -> 0.702 | yes |
| 126 | Bass A2 -> G#2 | 0.14936 -> 0.67586 | yes | 1.960 -> 3.204 | yes |
| 174 | Tenor F#4 -> G#4 | 0.10699 -> 0.10287 | no | 0.077 -> 0.379 | yes |
| 174 | Lead D4 -> G#4 | 0.13257 -> 0.10287 | no | 0.222 -> 0.379 | yes |
| 174 | Baritone A3 -> G#3 | 0.12435 -> 0.12787 | yes | 0.535 -> 0.909 | yes |
| 174 | Bass A2 -> G#2 | 0.17465 -> 0.58795 | yes | 2.450 -> 3.857 | yes |

On every rewritten half, Basic Pitch still prefers Tenor F#4 over G#4. On beats 40 and 126, Basic Pitch still prefers Baritone A3 over G#3; beat 126 is a near tie, 0.000006. On beat 174, Basic Pitch still prefers Lead D4 over G#4. CQT and Basic Pitch disagree on those upper octaves. The half-beat audio's loudest pitch remains G#2, not G#4 or G#3.

G#2 itself is louder than every removed pitch on both engines. That class-level fact does not make G#4 or G#3 the pitch those parts should write.

## Hymns

The song rewrite kept the numeric gates. Hymns were not scored by this audit.

## Verdict

**REJECTED.**

The offbeat halves do hear G#2, and the three-beat rewrite keeps class 122, Bass 90, leaps 14, clash 4.5, and 1199 notes. A is not louder than G# on any of the three halves. The rewrite still fails KEEP: Basic Pitch does not prefer the written G#4 and, on beats 40 and 126, G#3 over the pitches the rewrite removed. CQT prefers those upper octaves, so the two engines disagree. The heard pitch is G#2. Not adopted. Engine not edited. Current score unchanged.

A later auditor should remeasure `passed-studio.json` identity, the three offbeat pyin medians, G#2 versus A2 on Basic Pitch and CQT, and the Basic Pitch values of F#4, G#4, A3, G#3, D4, and G#4 on those halves.
