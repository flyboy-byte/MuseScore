# Other doubled part onto the missing downbeat class

Date: 2026-12-24. Frozen before scoring. Re-run matched. Adopted as `lift_other_unison`. Reconverted.

Score: `passed-studio.json` after `cover_downbeat_class`, 1197 notes. Class 119/148. Bass 87/148. Real leaps 14. Clash 4.5. Held-out frames baseline 94.05.

## Why beat 79 stayed

Beat 79, measure 20, hears A on the downbeat. The downbeat writes E4 C#4 C#4 E2. Lead and Baritone share C#4. Slot Basic Pitch of A3 is 0.716, above the 0.45 floor in `give_missing_unison`.

`give_missing_unison` lifts the weaker doubled part. Lead and Baritone have the same C#4 support, so it tries Lead. Lead C#4 to A3 leaves E4 A3 C#4 E2, which breaks high-to-low order. The function then leaves the slot. Baritone C#4 to A3 leaves E4 C#4 A3 E2, which keeps order and the chord. That other part is never tried.

A broad fallback that tries the other doubled part on every such slot moves many song slots, and most of those targets are not the sung class. That broad rule is not frozen.

## Frozen repair

On a downbeat slot only:

- all four parts sound
- exactly one pitch is doubled, and the slot writes three distinct pitches
- the downbeat half-beat pyin class is missing from the slot
- slot Basic Pitch has an unwritten in-key pitch of that class, at or above 0.45, among the top 8 bins
- the weaker doubled part cannot take that pitch without breaking order, chord, or adding a leap
- the other doubled part can take it, with the same order, chord, and leap guards
- Bass match does not fall, and real leaps do not rise

Prefer the earlier slot. Repeat while a fire remains.

Gates: held-out frames >= 94.05, clash <= 4.5, Bass >= 87/148, class >= 119/148, real leaps <= 14. Hymn decode is `rank3_cover_probe.decode_current`, which now includes `cover_downbeat_class`. Hymn pyin is `rank3_cover_probe.load_pyin`.

Probe: `class_unison_other_probe.py`.

## Score

Re-run matched the first score. Held-out frames stayed 94.05 and hymns did not move. Song class 119/148 to 120/148, clash stayed 4.5, Bass stayed 87/148, real leaps stayed 14. Fire: slot 158 Baritone C#4 to A3, Basic Pitch 0.716.

Adopted 2026-12-24 21:24 as `lift_other_unison`, after `cover_downbeat_class`. Reconverted `passed-unison`: 1197 notes, leaps 14, class 120/148, Bass 87/148. Only Baritone beat 79.0 C#4 to A3 differs from the downbeat score. Listen class 81.1%. Lyrics 218/218. Promoted to `passed-studio`.
