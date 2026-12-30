# Downbeat class rewrite when the whole-beat class differs

Date: 2026-12-24 21:28. Frozen before scoring. Scored REJECT. Engine not edited. MP3 not reconverted.

Score: `passed-studio.json` after `lift_other_unison`, 1197 notes. Class 120/148. Bass 87/148. Real leaps 14. Clash 4.5. Held-out frames baseline 94.05. Listen class 81.1%.

`cover_downbeat_class` fires only when the downbeat half-beat class matches the whole-beat class. Beats whose pitch changes inside the beat can hear one class at the attack and another class on the whole-beat median. Those attacks are outside that repair.

## What the scan found

On the current score, a one-part downbeat rewrite that keeps order, chord, and leaps, and whose downbeat-half Basic Pitch is at least the written pitch and at least 0.25, exists on these in-key misses:

| Beat | Downbeat | Whole beat | Rewrite | Half BP | Note |
|---:|---|---|---|---|---|
| 68 | A | G | Bass F#2 to A2 | 0.279 to 0.345 | Bass F#2 matches whole-beat pyin 43.08 within 1.5 |
| 121 | F# | G# | Tenor G#4 to F#4 | 0.140 to 0.392 | whole-beat class differs; Bass is not the move |
| 154 | A | G | Bass F#2 to A2 | 0.252 to 0.356 | Bass F#2 matches whole-beat pyin 43.08 within 1.5 |

Beats 68 and 154 stay blocked by the existing Bass guard. Beat 121 is the candidate this freeze scores. Off-key rewrites on beats 129, 153, and 177 are not candidates.

The earlier remaining-miss diagnosis scored only beats whose downbeat class matched the whole-beat class, so beat 121 was outside that set.

## Frozen repair

Same guards as `cover_downbeat_class`, except the downbeat half-beat class may differ from the whole-beat class:

- downbeat half-beat pyin class is missing from the downbeat chord
- that class is in the key
- one sounding part can move on that downbeat slot onto an in-range pitch of that class
- the move rewrites only the downbeat slot
- SATB order and `v2.is_chord` hold
- no new real leap
- downbeat-half Basic Pitch of the new pitch is at least the written pitch and at least 0.25
- Bass stays put when the written Bass already matches whole-beat pyin within 1.5 semitones
- real leaps do not rise, and Bass match does not fall

Prefer largest Basic Pitch gain, then smallest semitone move, then earlier part, then earlier beat. Repeat while a fire remains.

This freeze does not relax the Bass guard. Beats 68 and 154 are not adoption targets of this probe.

Gates: held-out frames >= 94.05, clash <= 4.5, Bass >= 87/148, class >= 120/148, real leaps <= 14. Hymn decode is `rank3_cover_probe.decode_current`, which includes `lift_other_unison`. Hymn pyin is `rank3_cover_probe.load_pyin`.

Probe: `class_mixed_downbeat_probe.py`.

## Score

Held-out frames stayed 94.05 and hymns did not move. Song clash stayed 4.5, leaps stayed 14, Bass stayed 87/148. The repair fired once: beat 121 Tenor G#4 to F#4, downbeat-half Basic Pitch 0.140 to 0.392. Whole-beat class fell 120/148 to 119/148, and downbeat-half class rose 121/140 to 122/140.

**REJECT.** The class gate failed. Beat 121 downbeat frames are F# for 8 of 11 voiced frames, then the beat climbs through G, G#, B, and C. The whole-beat median class is G#, which the unrepaired downbeat already writes. Putting F# on that downbeat matches the attack and drops the whole-beat class. That trade is not adopted under the current class gate.

Log: `class-mixed-downbeat.log`.
