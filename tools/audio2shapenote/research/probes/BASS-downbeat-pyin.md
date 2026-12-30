# Bass move onto the downbeat pyin pitch

Date: 2026-12-24 21:36. Frozen before scoring. Re-run matched. Adopted as `follow_downbeat_bass`. Reconverted.

Score: `passed-studio.json` after `lift_other_unison`, 1197 notes. Class 120/148. Bass 87/148. Real leaps 14. Clash 4.5. Held-out frames baseline 94.05.

## Why this is not the rejected pyin Bass lock

The earlier pyin Bass lock moved Bass across the song and was rejected. This freeze moves only a downbeat slot, and only when the new Bass pitch is within 1.5 semitones of the downbeat pyin median, the downbeat-half Basic Pitch of that pitch is at least the written pitch, the chord stays legal, and real leaps do not rise.

On the current song, that scan's leap-safe fires are:

| Beat | Move | Downbeat pyin | Half BP | Bass match | Class |
|---:|---|---:|---|---|---|
| 68 | F#2 to A2 | 45.38 | 0.279 to 0.345 | 87 to 86 | 120 to 120 |
| 125 | E2 to D2 | 38.08 | 0.102 to 0.144 | 87 to 88 | 120 to 121 |
| 149 | F#2 to D2 | 38.08 | 0.102 to 0.104 | 87 to 88 | 120 to 120 |
| 154 | F#2 to A2 | 45.48 | 0.252 to 0.356 | 87 to 86 | 120 to 120 |

Beats 68 and 154 drop Bass match, so a Bass-match guard leaves them out. Beat 39 Bass E2 to D2 is not a fire: D2 half Basic Pitch 0.094 is below the written E2 at 0.101. Both remaining Basic Pitch values are below 0.25. This freeze does not use a 0.25 floor, because the destination is the pitch pyin already tracks.

## Frozen repair

On a downbeat slot:

- written Bass is more than 1.5 semitones from the downbeat pyin median
- a Bass-range pitch of the downbeat class is within 1.5 semitones of that median
- downbeat-half Basic Pitch of the new pitch is at least the written Bass pitch
- only the downbeat slot moves
- SATB order and `v2.is_chord` hold
- real leaps do not rise
- whole-beat Bass match does not fall

Prefer the pitch closest to the downbeat pyin median, then the earlier beat. Repeat while a fire remains.

Gates: held-out frames >= 94.05, clash <= 4.5, Bass >= 87/148, class >= 120/148, real leaps <= 14. Hymn decode is `rank3_cover_probe.decode_current`, which includes `lift_other_unison`. Hymn pyin is `rank3_cover_probe.load_pyin`.

Probe: `bass_downbeat_pyin_probe.py`.

## Score

Re-run matched the first score. Held-out frames stayed 94.05 and hymns did not move. Song Bass 87/148 to 89/148, class 120/148 to 121/148, clash stayed 4.5, real leaps stayed 14. Fires: beat 125 Bass E2 to D2, beat 149 Bass F#2 to D2.

Adopted 2026-12-24 21:39 as `follow_downbeat_bass`, after `lift_other_unison`. Reconverted `passed-bass`: 1198 notes, leaps 14, class 121/148, Bass 89/148. Only those two Bass slots differ from the unison score. Listen class 81.8%. Measure 32 left the disagreement list. Lyrics 218/218. Promoted to `passed-studio`.
