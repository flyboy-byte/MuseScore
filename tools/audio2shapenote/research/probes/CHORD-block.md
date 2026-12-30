# Heard classes the written chord refuses

Date: 2026-12-24 22:41 MST. Diagnosis only. Engine not edited. MP3 not reconverted. Nothing committed.

Probe: `chord_block_survey.py`. Log: `chord-block.log`.
Score: `passed-studio.json`, identical to `passed-octave.json`. 1199 notes, class 122/148, Bass 90/148, real leaps 14, clash 4.5. Pyin median 42.08, already MIDI. Listen chroma lag was not applied.

## Frozen rule

On every half-beat with a finite pyin median, the heard class is the rounded median. The half is missing when that class is absent from the written chord. The engines agree when Basic Pitch and vocal CQT both name that same class as loudest on the same half. A legal one-part write moves one sounding part onto the loudest Basic Pitch octave of that class, stays in the male range, keeps high-to-low order, and makes `v2.is_chord` true. A half is blocked when the engines agree and no legal one-part write exists.

This survey does not rewrite the score.

## Result

Voiced halves: 278. Heard class missing from the chord: 42. Pyin, Basic Pitch, and CQT agree on the missing class: 4. Those 4 are all offbeats. No downbeat half has that three-way agreement.

| Half | Heard | Chord | BP | CQT | Legal one-part |
|---:|---|---|---|---|---|
| 31.5 | F# 41.98, 5/17 voiced | rest rest B2 E2 | F#2 0.272 | F#2 1.348 | Bass E2 to F#2 |
| 40.5 | G# 43.98, 17/17 | F#4 rest A3 A2 | G#2 0.684 | G#2 3.209 | none |
| 126.5 | G# 43.98, 17/17 | F#4 rest A3 A2 | G#2 0.676 | G#2 3.204 | none |
| 174.5 | G# 43.88, 16/17 | F#4 D4 A3 A2 | G#2 0.588 | G#2 3.857 | none |

Legal one-part: 1. Blocked: 3, halves 40.5, 126.5, and 174.5.

The other 38 missing halves do not have pyin, Basic Pitch, and CQT agreeing on the missing class. On those halves the chord rule is not the thing stopping a three-way match.

Beat 31.5 Bass E2 to F#2 is the same move already left out at 22:34. Listen class is scored on the downbeat chord. Beat 31 has no voiced downbeat. Basic Pitch F#2 is 0.272. Not adopted again.

Halves 40.5, 126.5, and 174.5 write F# with A and hear G#. F# with A and G# is not a legal chord. That rewrite family was already measured at 22:38 and rejected. This survey found no further blocked half.

## Verdict

**NO RULE.**

The chord rule blocks three agreeing offbeats, and those three were already measured. The survey found no new half where a legal write of the heard class was waiting. The current score is unchanged.

An independent audit at 22:41 recomputed the same five counts and the same blocked list. Verdict CONFIRMED. Report: `CHORD-block-audit.md`. Log: `chord-block-audit.log`.
