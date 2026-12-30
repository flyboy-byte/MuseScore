# Bass downbeat onto a strongly heard class octave

Date: 2026-12-24 21:45. Frozen before scoring. Engine not edited yet. MP3 not reconverted.

Score: `passed-studio.json` after `follow_downbeat_bass`. 1198 notes. Whole-beat class 121/148. Bass 89/148. Real leaps 14. Clash 4.5. Held-out frames baseline 94.05. Listen class 81.8%.

## Why this rule

`follow_downbeat_bass` already moves Bass onto the downbeat pyin pitch when Basic Pitch does not fall. Beat 39 still hears D on the downbeat and the whole beat, and writes `F#4 C#4 A3 E2`. Bass E2 to D2 is legal, keeps clash 4.5 and leaps 14, and raises class 121 to 122 and Bass 89 to 90. Destination D2 half-beat Basic Pitch is 0.094 against written E2 0.101, so the existing repair stayed. The same downbeat hears D4 at Basic Pitch 0.472. The class is present; the Bass bin is weak.

A scan of every Bass miss of the downbeat pyin pitch found that dropping the Basic Pitch gate fires many beats, including beats 68 and 154, where Bass match falls. Requiring the downbeat class to be missing, the downbeat class to match the whole-beat class, and some octave of that class to reach half-beat Basic Pitch 0.45 leaves beat 39 as the only legal song fire that raises class.

This is not the rejected attack-mode rewrite, which moved Bass F#2 to B2 on beats 68, 154, and 178 and dropped Bass match. It is not the rejected broad two-part class rewrite. Beat 39 Lead C#4 to D4 alone is not a legal chord.

## Frozen rule

After `follow_downbeat_bass`, on each downbeat:

- the downbeat pyin median exists
- written Bass is more than 1.5 semitones from that median
- a Bass-range pitch of the downbeat class is within 1.5 semitones of the median
- the downbeat class is missing from the downbeat chord
- the downbeat class equals the whole-beat class
- some MIDI of that class has downbeat-half Basic Pitch at least 0.45
- the Bass slot rewrite keeps SATB order and `v2.is_chord`
- real leaps do not rise
- Bass match does not fall
- destination Basic Pitch may be below the written pitch

Only the downbeat Bass slot moves. The 0.45 floor is the same floor `give_missing_unison` and `lift_other_unison` already use.

## Gates

- Held-out hymn frames stay at or above 94.05, and hymns should not move.
- Song clash stays at or below 4.5.
- Real leaps stay at or below 14.
- Bass match stays at or above 89/148.
- Whole-beat class stays at or above 121/148.
- Adopt only if the song fire writes the class heard at the attack, and a re-run matches.

Probe: `bass_class_octave_probe.py`.

## Score

Re-run of `bass_class_octave_probe.py` matched the first log (`bass-class-octave.rerun.log`, diff 0).

Held-out frames stayed 94.05 and hymns did not move. Song clash stayed 4.5, real leaps stayed 14, Bass 89/148 to 90/148, class 121/148 to 122/148. Fire: beat 39 Bass E2 to D2, half-beat Basic Pitch 0.101 to 0.094, class Basic Pitch 0.472 at D4.

## Verdict

**KEEP.** Engine `follow_heard_bass_class` now runs after `follow_downbeat_bass`. Cached decode of the previous score differs only at slot 78, Bass E2 to D2. Reconversion is `passed-octave`.
