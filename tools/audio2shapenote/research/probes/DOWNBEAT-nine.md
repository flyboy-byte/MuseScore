# Nine real downbeat class misses

Date: 2026-12-24 22:24 MST. Remeasure only. Engine not edited. MP3 not reconverted. Hymns not scored. Model search not rerun.

Score: `passed-studio.json`, identical to `passed-octave.json`. 1199 notes, E major, 78 BPM, 4/4, pickup 1. Whole-beat class 122/148. Bass 90/148. Real leaps 14. Clash 4.5. Listen 82.4% was not rerun on this pass.

Voices: `explain_chord_probe.voices_from_json`.  
Pyin: `rank3_cover_probe.load_pyin` on `passed-studio.pyin.npz`. Median 42.08, already MIDI, not converted. Sampled on JSON `beat_seconds`. Listen chroma lag is not applied.  
Basic Pitch: `v2-cache.npz`, MIDI of bin k is 21+k. Half-beat mean note strength on `[beat_seconds[i], midpoint)`.  
Vocal CQT: `vocals.cqt.npz`, bin 0 = MIDI 36.  
Decoder: not used. `rank3_cover_probe.decode_current` was not needed. `explain_chord_probe.decode_cached` and `class_gap_half_probe.decode_current` were not used.

`CLASS-remain-824.md` was not treated as proof. This pass remasured the nine beats, the audio, and every one-part rewrite that writes the downbeat class, including slot splits, whole-note moves, silent inserts, and leap-raising moves.

Probe: `DOWNBEAT-nine_probe.py`. Log: `DOWNBEAT-nine.log`. Second run matched the first.

## Recount

| Check | Value | Tag |
|---|---|---|
| JSON identity | `passed-studio.json` == `passed-octave.json` | TESTED |
| Notes / class / Bass / leaps / clash | 1199 / 122/148 / 90/148 / 14 / 4.5 | TESTED |
| Pyin median | 42.08 MIDI | TESTED |
| Whole-beat class misses | 26 | TESTED |
| Real downbeat misses | 9: beats 7, 43, 68, 85, 93, 107, 150, 154, 178 | TESTED |
| Beat 39 | writes `F#4 C#4 A3 D2`, not a miss | TESTED |

A real miss means the whole-beat class and the downbeat-half class are both missing from the chord at slot `beat*2`. Downbeat class is the rounded pyin median on the first half of the beat.

## Nine-beat table

Half-beat Basic Pitch and CQT are the strengths at the written MIDI and at the loudest octave of the heard class. CQT class loudness is the loudest octave of that class.

| Beat | Downbeat pyin | Whole-beat class | Written SATB | Heard-class BP / CQT | Written BP / CQT | One-part rewrite that keeps the gates | BP and CQT both prefer the new pitch over the pitch left |
|---:|---|---|---|---|---|---|---|
| 7 | 37.18 C#, 14/17 | C# | G#3 E3 E3 E2 | C# 0.105 rank 12 / C#3 0.361 | G#3 0.523/1.545, E3 0.482/1.908, E2 0.494/2.717 | Yes, several; class 123, Bass 90, leaps 14 or 15, clash 4.5 | No. BP and CQT still prefer G# / E |
| 43 | 44.98 A, 3/17 | A | E4 C#4 C#4 C#3 | A2 0.207 rank 4 / A2 0.648 | E4 0.452/0.769, C#4 0.459/0.901, C#3 0.129/0.217 | Yes. Bass C#3 to A2: class 123, Bass 91, leaps 15, clash 4.5 | Left Bass only. BP and CQT still prefer written C#4 0.459 / 0.901, and the half loudest classes disagree: BP G, CQT D |
| 68 | 45.38 A, 17/17 | G | E4 r C#4 F#2 | A2 0.345 rank 2 / A2 2.676 | E4 0.152/0.512, C#4 0.120/0.238, F#2 0.279/1.160 | Yes. Baritone C#4 to A2: class 122, Bass 90, leaps 16, clash 4.5. Baritone C#4 to A3: class 122, Bass 90, leaps 14, clash 4.5 | A2 over C#4: yes. Half loudest classes disagree: BP B 0.358, CQT A# 2.876. Attack frames are B. A3 is weaker than written F#2 |
| 85 | 56.08 G#, 17/17 | G# | r r E3 E2 | G#3 0.113 rank 2 / G#3 0.012 | E3 0.108/0.004, E2 0.114/0.002 | Yes. Baritone E3 to G#3: class 123, Bass 90, leaps 14, clash 4.5 | Left Baritone only. BP still prefers E2 0.114. Half CQT mean 0.0012. BP loudest E, CQT loudest G# |
| 93 | 37.18 C#, 12/17 | C# | G#3 G#3 B2 B2 | C# 0.101 rank 12 / C#3 0.205 | G#3 0.638/1.451, B2 0.621/2.354 | Yes, several; class 123, Bass 90, leaps 14 or 15, clash 4.5 | No. BP and CQT still prefer G# / B |
| 107 | 39.98 E, 2/17 | E | F#4 C#4 A3 A2 | E3 0.135 rank 7 / E4 0.571 | F#4 0.411/2.549, C#4 0.588/1.605, A3 0.377/1.415, A2 0.279/0.678 | Yes, several; class 123, Bass 90 or 91, leaps 14 or 15, clash 4.5 | No. BP and CQT still prefer C# / F# / A |
| 150 | 39.98 E, 16/16 | G | F#4 D4 A3 A2 | E5 0.121 rank 7 / E5 0.393 | F#4 0.198/0.288, D4 0.381/0.674, A3 0.317/0.867, A2 0.144/0.420 | Only Lead D4 to E4, and that raises leaps 14 to 15. Class stays 122 because the whole-beat class is G | No. BP and CQT still prefer D4. Attack frames are D. No other one-part E rewrite is legal |
| 154 | 45.48 A, 17/17 | G | E4 r C#4 F#2 | A2 0.356 rank 2 / A2 2.693 | E4 0.155/0.509, C#4 0.119/0.243, F#2 0.252/1.163 | Same pattern as beat 68. Baritone C#4 to A2: class 122, Bass 90, leaps 16, clash 4.5 | A2 over C#4: yes. Half loudest classes disagree: BP B 0.377, CQT A# 2.879. Attack frames are B |
| 178 | 45.58 A#, 17/17 | G | E4 r r F#2 | A#2 0.179 rank 4 / A#2 2.889 | E4 0.150/0.512, F#2 0.263/1.142 | Yes. Silent Lead A#3 and Baritone A#2/A#3 keep class 122, Bass 90, clash 4.5 | CQT A# is loudest. BP loudest is B 0.366, then A 0.338. The engines disagree, so pyin A# is not the match. Attack frames are B. A# is off-key |

Bass F#2 to A2 on beats 68 and 154 keeps class 122 and leaps 14, and both engines prefer A2 over F#2, but Bass falls 90 to 89. That rewrite fails the Bass gate.

## Closest numeric survivors

These rewrites write the downbeat class and keep clash <= 4.5, Bass >= 90/148, and class >= 122/148. Leap rises are listed because a rewrite that puts the attack class on the page may raise leaps. None of them is a match.

| Beat | Rewrite | Class | Bass | Leaps | Clash | Left BP -> new BP | Left CQT -> new CQT | Why it is not kept |
|---:|---|---:|---:|---:|---:|---|---|---|
| 43 | Bass C#3 to A2 | 123 | 91 | 15 | 4.5 | 0.129 -> 0.207 | 0.217 -> 0.648 | 3/17 voiced. BP and CQT still prefer written C#4. Half loudest BP G, CQT D |
| 68 | Baritone C#4 to A2 | 122 | 90 | 16 | 4.5 | 0.120 -> 0.345 | 0.238 -> 2.676 | First four frames are B. BP loudest B, CQT loudest A#. Onset A2 is rank 1, but the half engines disagree |
| 68 | Baritone C#4 to A3 | 122 | 90 | 14 | 4.5 | 0.120 -> 0.128 | 0.238 -> 0.589 | Heard pitch is A2, not A3. Written F#2 stays louder |
| 85 | Baritone E3 to G#3 | 123 | 90 | 14 | 4.5 | 0.108 -> 0.113 | 0.004 -> 0.012 | Near-silent half. BP still prefers E2. Onset G# rank 12 |
| 154 | Baritone C#4 to A2 | 122 | 90 | 16 | 4.5 | 0.119 -> 0.356 | 0.243 -> 2.693 | Same bind as beat 68 |
| 154 | Baritone C#4 to A3 | 122 | 90 | 14 | 4.5 | 0.119 -> 0.128 | 0.243 -> 0.597 | Same bind as beat 68 A3 |
| 178 | Baritone rest to A#2 | 122 | 90 | 16 | 4.5 | rest -> 0.179 | rest -> 2.889 | BP still prefers F#2 0.263. BP loudest B, CQT loudest A#. Off-key. Attack frames are B |

On every one of the nine halves, Basic Pitch and vocal CQT disagree on the loudest class. Pyin alone is not the match.

## Per-beat notes

**Beat 7.** Pyin hears C# on the attack, the half, and the whole beat. Half-beat Basic Pitch C# is 0.105, rank 12. CQT C#3 is 0.361, against written E2 2.717. Legal rewrites raise class to 123 and leave the written chord as the louder audio.

**Beat 43.** Only 3 of 17 downbeat frames are voiced. The first voiced frame is G. Onset A2 is rank 2 at 0.312, next to E 0.316. Half-beat Basic Pitch A is 0.207, rank 4, behind G, C#, and E. CQT loudest class is D. Bass C#3 to A2 prefers A2 over the weak written Bass, raises class to 123 and Bass to 91, and adds a leap from the previous Bass G3. The written C#4 remains louder on both engines.

**Beats 68 and 154.** The first four voiced frames sit near MIDI 47, class B. The half median then slides to A. Whole-beat pyin is G. Half-beat Basic Pitch B2 is 0.358 / 0.377, above A2 0.345 / 0.356. CQT A#2 is loudest, then B2, then A2. A2 is still louder than written F#2 and C#4. Baritone C#4 to A2 writes the half-median class and keeps Bass 90, but it adds leaps into and out of A2, and the two engines do not agree that A is the half. Baritone C#4 to A3 writes the class without a new leap, and A3 is not the heard octave. Bass F#2 to A2 drops Bass to 89.

**Beat 85.** Pyin hears G#3 on every downbeat frame. Tenor and Lead are silent. Half-beat CQT mean is 0.0012, against 0.0123 on beat 84 and 0.6738 on beat 86. Basic Pitch classes are all about 0.10. Onset G# is rank 12. A G# rewrite raises class to 123 and does not have a sung half behind it.

**Beat 93.** Pyin hears C# on the downbeat half. Half-beat Basic Pitch C# is 0.101, rank 12. Written G# / B are 0.638 / 0.621. CQT loudest class is B 2.354. Legal rewrites lose both engines.

**Beat 107.** Only 2 of 17 downbeat frames are voiced. Half-beat Basic Pitch E is 0.135, rank 7. CQT loudest class is written F# 2.549. Legal rewrites lose both engines.

**Beat 150.** The first four voiced frames are D. The half median is E. Whole-beat pyin is G. Written D4 is already on the page. Half-beat Basic Pitch E is 0.121, rank 7. CQT loudest class is written F#. E against written F#, D, and A is not a legal one-part chord except Lead D4 to E4, which loses both engines and adds a leap.

**Beat 178.** The first four voiced frames are B. The half median is A#. Whole-beat pyin is G. A# is off-key. CQT A#2 is the loudest half-beat class at 2.889. Basic Pitch A#2 is 0.179, rank 4, below B2 0.366 and A2 0.338. The engines disagree. Silent fills keep the song numbers and still leave Basic Pitch on the written F#2.

## Verdict

**NO RULE.**

No one-part rewrite writes the downbeat class, keeps clash <= 4.5, Bass >= 90/148, and class >= 122/148, and has Basic Pitch and vocal CQT both prefer the new pitch over the pitch being left without still preferring a written pitch, and without the two engines disagreeing on the half. Hymns were not scored. No threshold was frozen. The engine was not edited. The MP3 was not reconverted.

A later auditor should remasure these nine beats from `passed-studio.json`, `passed-studio.pyin.npz`, `v2-cache.npz`, and `vocals.cqt.npz` before trusting this report. Do not treat a left-pitch gain alone as a match when the written chord or the other engine still hears a different pitch.
