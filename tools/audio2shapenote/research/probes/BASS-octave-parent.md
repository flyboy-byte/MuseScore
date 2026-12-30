# Bass misses where the sung class is already written

Date: 2026-12-24 22:43 MST. Diagnosis only. Engine not edited. MP3 not reconverted. Nothing committed.

Probe: `bass_octave_survey.py`. Log: `bass-octave-parent.log`.
Score: `passed-studio.json`, identical to `passed-octave.json`. 1199 notes, class 122/148, Bass 90/148, real leaps 14, clash 4.5. Pyin median 42.08, already MIDI. Listen chroma lag was not applied.

## Frozen rule

A heard beat has a finite whole-beat pyin median. Class hits when that rounded class is in the chord at beat start. Bass matches when the written Bass at beat start is within 1.5 semitones of the whole-beat median. A class-ok Bass miss has the class written and Bass outside 1.5 semitones. An octave miss keeps the sung class on Bass and misses the octave. The destination is the Bass-range pitch of the sung class closest to the whole-beat median. A one-slot candidate moves Bass on the downbeat only. A survivor must keep the chord and order, raise Bass match above 90, keep class at least 122, leaps at most 14, and clash at most 4.5, and leave Basic Pitch and CQT at least as strong on the destination as on the written Bass.

## Result

Heard beats 148. Class 122. Bass 90. Class written and Bass missed: 43. Of those, 14 are octave misses, 29 write a different class, and 0 have Bass silent.

Every one-slot destination rewrite that stayed legal raised Bass match to 91, except beats 84 and 195, which stayed at 90. None met the survivor rule. Gate survivors: 0.

The usual miss is not an octave. On most of the 29 other-class misses, Basic Pitch and CQT still prefer the written Bass over the pyin pitch. Beat 4 is typical: whole-beat pyin is E 40.08, Bass writes F#2, and the downbeat engines prefer F#2 (Basic Pitch 0.465 against E2 0.105, CQT 2.195 against 0.243).

## Octave misses

| Beat | Sung | Written Bass | Destination | Engines prefer | One-slot leaps |
|---:|---:|---|---|---|---:|
| 34 | 40.08 | E3 | E2 | written E3 | 16 |
| 48 | 51.98 | E2 | E3 | destination E3 | 16 |
| 75 | 39.98 | E3 | E2 | written E3, by a small margin | 16 |
| 77 | 40.08 | E3 | E2 | written E3 | 14 |
| 110 | 40.08 | E3 | E2 | written E3 | 14 |
| 111 | 39.98 | E3 | E2 | written E3 | 15 |
| 115 | 51.78 | E2 | E3 | destination E3 | 15 |
| 116 | 51.88 | E2 | E3 | destination E3, Basic Pitch nearly tied | 16 |
| 120 | 40.08 | E3 | E2 | written E3 | 16 |
| 141 | 41.58 | F#3 | F#2 | written F#3 | 15 |
| 182 | 52.08 | E2 | E3 | destination E3 | 16 |
| 187 | 39.98 | E3 | E2 | written E3 | 16 |
| 188 | 40.08 | E3 | E2 | engines disagree: Basic Pitch E2, CQT E3 | 16 |
| 191 | 39.98 | E3 | E2 | written E3 | 14 |

Beats 77, 110, and 191 keep leaps at 14 and raise Bass to 91, and both engines still prefer the written upper octave. Pyin alone is not the match.

Beats 48, 115, 116, and 182 are the octave misses where pyin and both engines prefer E3 over written E2. A one-slot move creates a Bass leap onto E3 and back off it. Beat 74 is the other-class miss where both engines prefer the destination: Bass G#3 to E2, and leaps rise to 16.

## Whole-note follow-up

Rewriting the whole Bass note, rather than the downbeat slot, was then measured for the 14 octave misses. Beats 115 and 116 share one held E2 from slot 230 through 235. Moving that hold to E3 raises Bass 90 to 92 and keeps class 122 and clash 4.5. Real leaps rise 14 to 15. The new leap is Bass beat 115 E3 to beat 118 G#2. Beat 117 downbeat pyin is 52.18, and its offbeat pyin is 39.98, so the hold covers a half that hears E2. The class on beats 115 and 116 is already written. The leap-rise exception does not apply.

The other whole-note octave rewrites either raise leaps or leave both engines preferring the written pitch.

## Verdict

**NO RULE.**

Forty-three beats already write the sung class and still miss Bass by more than 1.5 semitones. Moving Bass onto the pyin octave does not produce a rewrite that keeps the gates and the heard-pitch check. The current score is unchanged.
