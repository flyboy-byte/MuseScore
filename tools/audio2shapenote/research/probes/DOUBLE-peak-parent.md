# Doubled-part peak cover on the 82.4% score

Date: 2026-12-24 22:24. Diagnosis only. This pass did not edit `v2.py`, `studio.py`, `adjust.py`, `lyrics.py`, `pipeline.py`, `audio2shapenote.py`, or `shape-note`. MP3 not reconverted. Nothing committed. Hymns not scored.

Score: `passed-studio.json`. 1199 notes, class 122/148, Bass 90/148, real leaps 14, clash 4.5. Pyin cache median 42.08, already MIDI. Listen lag was not applied.

Probe: `double_peak_parent.py`. Log: `double-peak-parent.log`.

## Frozen rule

When two parts write the same pitch and a Basic Pitch peak at or above 0.45 is more than 1 semitone from every written pitch, one doubled part may move onto that peak only if the other copy keeps the old pitch.

A survivor must stay in key, keep a legal chord and high-to-low order, stay in the part range, add no real leap, and hold clash <= 4.5, Bass >= 90/148, and class >= 122/148. Basic Pitch and vocal CQT must both prefer the new pitch over the pitch being left.

The first pass also counted off-key G3 peaks. Those stay off the E-major page. The tightened count below requires the new pitch to be in E major and Basic Pitch to prefer it.

## Result

69 half-beats miss at least one peak at floor 0.45. 53 of those have a doubled pitch. The loose filter printed 21 survivors, including off-key G3. The tightened filter leaves 8:

| Half | Part | Move | Basic Pitch new / old | CQT new / old |
|---:|---|---|---|---|
| 7.0 | Baritone | E3 to B2 | 0.608 / 0.482 | 2.690 / 1.908 |
| 8.0 | Baritone | E3 to B2 | 0.567 / 0.305 | 1.989 / 1.815 |
| 21.5 | Baritone | A3 to E3 | 0.647 / 0.449 | 2.281 / 1.548 |
| 91.5 | Baritone | A3 to E3 | 0.517 / 0.251 | 1.618 / 0.659 |
| 121.0 | Baritone | C#4 to A3 | 0.487 / 0.410 | 1.020 / 0.804 |
| 162.0 | Baritone | B3 to G#3 | 0.456 / 0.336 | 1.646 / 0.753 |
| 175.5 | Lead | E4 to C#4 | 0.502 / 0.475 | 1.002 / 0.721 |
| 183.5 | Baritone | B3 to G#3 | 0.566 / 0.383 | 1.620 / 0.886 |

Applying all 8 moves keeps clash 4.5, leaps 14, Bass 90/148, and class 122/148. Notes rise 1199 to 1201 because a moved half-beat splits the note. Real leaps do not fall. Whole-beat class does not rise. None of these moves writes the class heard at a downbeat miss.

`give_missing_unison` tries only the weaker doubled part. On all 8 slots that weaker part is Lead or Tenor, and moving it onto the missing peak breaks high-to-low order. `lift_other_unison` tries the other doubled part only on a downbeat, and only when the missing pitch is the sung class. These 8 peaks are not that sung class, so the current decoder leaves them unwritten.

## Half 33.5

Written `G#4 C#4 E3 E3`. Lead C#4 Basic Pitch 0.101, CQT 0.279. B3 Basic Pitch 0.565, CQT 0.903. E3 Basic Pitch 0.568, CQT 3.052. Half-beat pyin is 40.03, class E, already written. Moving Lead C#4 to B3 keeps the song gates and leaves leaps at 14. B3 is not louder than the written E3 in CQT. Not a match.

## Beats 68, 154, and 178

Downbeat pyin is about 45.4, class A. Whole-beat median is 43.08, class G. Written Bass is F#2. On the downbeat half, CQT A2 is about 2.68 and CQT F#2 is about 1.16. Basic Pitch A2 is about 0.35, below 0.45.

Bass F#2 to A2 on any one of those downbeats keeps class 122 and drops Bass match 90 to 89. The Bass gate uses the whole-beat median. A2 is 1.92 semitones from 43.08, so it fails the 1.5 semitone Bass match. F#2 is 1.08 semitones from that median, so the gate keeps F#2 even though the downbeat heard A. Not adopted.

## Nine downbeat class misses

Downbeat half-beat, Basic Pitch and vocal CQT at the heard class. A rewrite needs both sources to prefer the heard class. Pyin alone is not the match.

| Beat | Downbeat pyin | Heard class | Strongest heard-class bin | Basic Pitch | CQT | Written |
|---:|---:|---|---|---:|---:|---|
| 7 | 37.18 | C# | C#3 | 0.103 | 0.361 | G#3 E3 E3 E2 |
| 43 | 44.98 | A | A2 | 0.207 | 0.648 | E4 C#4 C#4 C#3 |
| 68 | 45.38 | A | A2 | 0.345 | 2.676 | E4 rest C#4 F#2 |
| 85 | 56.08 | G# | G#3 | 0.113 | 0.012 | rest rest E3 E2 |
| 93 | 37.18 | C# | C#3 | 0.098 | 0.204 | G#3 G#3 B2 B2 |
| 107 | 39.98 | E | E4 | 0.128 | 0.571 | F#4 C#4 A3 A2 |
| 150 | 39.98 | E | E2 | 0.106 | 0.137 | F#4 D4 A3 A2 |
| 154 | 45.48 | A | A2 | 0.356 | 2.693 | E4 rest C#4 F#2 |
| 178 | 45.58 | A# | A#2 | 0.179 | 2.889 | E4 rest rest F#2 |

Beat 178 downbeat pyin 45.58 rounds to A#, not A. CQT hears A#2. Basic Pitch A#2 is 0.179. The two sources disagree, so pyin alone is not the match.

Beats 7, 85, 93, 107, and 150 have Basic Pitch below 0.15 on every octave of the heard class. Beats 68 and 154 have CQT support for A2 and Basic Pitch below 0.45. Writing A2 there drops Bass match, as above.

## Verdict

**NO RULE.**

The 8 doubled-part moves write a peak Basic Pitch and CQT prefer, and they keep the old pitch on the other part. They do not drop a real leap and they do not raise whole-beat class. The current leap gate does not adopt a rewrite that leaves real leaps unchanged, except when the rewrite puts the class heard at the attack onto the page. These moves are not that exception. Hymns were not scored. The engine was not edited.
