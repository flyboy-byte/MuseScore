# Offbeat halves where pyin, Basic Pitch, and CQT agree

Date: 2026-12-24 22:34 MST. Diagnosis only. Engine not edited. MP3 not reconverted. Nothing committed.

Probe: `offbeat_agree_probe.py`. Log: `offbeat-agree.log`.
Score: `passed-studio.json`, identical to `passed-octave.json`. 1199 notes, class 122/148, Bass 90/148, real leaps 14, clash 4.5. Pyin median 42.08, already MIDI. Listen chroma lag was not applied.

## Frozen rule

On an offbeat half-beat, if the rounded offbeat pyin class is missing from the offbeat chord, and Basic Pitch and vocal CQT both name that class as loudest, rewrite one sounding part onto the loudest Basic Pitch octave of that class. The rewrite must stay in range, keep high-to-low order, keep `v2.is_chord`, keep real leaps from rising, and leave Basic Pitch and CQT at least as strong on the new pitch as on the pitch being left. On the song, clash stays at or below 4.5, Bass stays at or above 90/148, and class stays at or above 122/148. Hymns must keep held-out frames at or above 94.05.

A rest is not filled by this rule. Two-part rewrites are outside this rule.

## Result

Offbeat halves with a voiced pyin median: 138. Offbeat class missing from the offbeat chord: 25. Pyin, Basic Pitch, and CQT agree on the missing class: 4.

| Beat | Offbeat | Chord | BP | CQT | One-part survivor |
|---:|---|---|---|---|---|
| 31 | F# 41.98, 5/17 voiced | rest rest B2 E2 | F#2 0.272 | F#2 1.348 | Bass E2 to F#2 |
| 40 | G# 43.98, 17/17 | F#4 rest A3 A2 | G#2 0.684 | G#2 3.209 | none |
| 126 | G# 43.98, 17/17 | F#4 rest A3 A2 | G#2 0.676 | G#2 3.204 | none |
| 174 | G# 43.88, 16/17 | F#4 D4 A3 A2 | G#2 0.588 | G#2 3.857 | none |

Beat 31 Bass E2 to F#2 keeps class 122, Bass 90, leaps 14, and clash 4.5. Notes rise 1199 to 1200 because the held Bass note splits. Written E2 Basic Pitch is 0.136 and CQT is 0.368. Both are below F#2. Held-out hymns moved 0. Frames stayed 94.05. Part F1 stayed 90.31.

This rewrite was not adopted. Listen class is scored on the downbeat chord. Beat 31 has no voiced downbeat half, and the whole-beat class F# is still missing from the downbeat chord. The rewrite does not raise listen class 82.4%. Basic Pitch F#2 is 0.272, below the 0.45 peak floor used earlier tonight. Only 5 of 17 offbeat frames are voiced. Real leaps stay 14.

Beats 40 and 126 hear G#2, and no one-part or two-part rewrite of the sounding parts writes G# as a legal ordered chord. F# with A and G# is not a legal chord. F# with G# alone is not a legal chord. A Lead insert of G#3 or G#4 breaks order against Baritone A3 and still leaves F# A G#.

Beat 174 has no one-part survivor. A two-part rewrite, Baritone A3 to G#3 and Bass A2 to G#2, writes `F#4 D4 G#3 G#2` and keeps class 122, Bass 90, leaps 14, and clash 4.5. D F# G# is accepted by `v2.is_chord`. The heard octave is G#2. G#3 Basic Pitch is 0.128 and CQT is 0.909, both below G#2. Two-part class rewrite was already rejected as a family. This two-part move was not hymn-scored and was not adopted.

## Verdict

**NO RULE.**

Four offbeats have agreeing audio for a missing class. The only one-part rewrite that keeps the song gates is Bass beat 31 E2 to F#2. Hymns do not move. The rewrite does not raise the listen score, and the offbeat evidence is thin. Not adopted. The current score is unchanged.
