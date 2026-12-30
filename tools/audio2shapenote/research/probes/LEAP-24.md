# Remaining 24 real leaps on the 19:40 score

Date: 2026-12-24. Diagnosis only. Engine not edited. MP3 not reconverted.

Score: `passed-studio.json`, 1197 notes. `weak_leap_probe.real_leaps` = 24.
Clash 4.5. Bass 87/148. Sung class 116/148.

A real leap is consecutive same-part notes, gap at most 4 half-beat slots, pitch change at least 8 semitones.

Voices loaded with `explain_chord_probe.voices_from_json`. Vocal CQT is `vocals.cqt.npz`, bin 0 = MIDI 36, 48 bins. Pyin is `passed-studio.pyin.npz` MIDI, sampled on JSON `beat_seconds`. Listen chroma lag is not applied.

Pyin sung class is the rounded median MIDI on the destination beat. Loudest CQT class is the max bin of each pitch class in that same beat window. Hold is legal only when the previous pitch keeps `v2.is_chord` and high-to-low SATB order on every slot of the destination note.

## Counts

| Measure | Count |
|---|---:|
| Real leaps | 24 |
| Tenor / Lead / Baritone / Bass | 2 / 1 / 8 / 13 |
| Destination class equals pyin sung class | 14/24 |
| Destination class equals loudest vocal CQT class | 13/24 |
| Holding previous pitch keeps chord and SATB order | 22/24 |
| Destination MIDI within 1.5 semitones of pyin | 7/24 |
| Bass destination within 1.5 semitones of pyin | 5/13 |
| Destination class is not loudest CQT, and source class is loudest CQT on the destination beat | 2/24 |
| Those 2 also hold, and Bass is not already on a pyin match | 2/24 |

The two candidate fires are both Bass A2 to G3, slots 83 and 255. On both beats pyin is 44.83 (A2), the loudest CQT class is A, the written destination G3 misses pyin, and holding A2 still chords in SATB order. Source A2 is within 1.5 semitones of pyin.

Five Bass destinations already match pyin within 1.5 semitones: slots 144, 155, 268, 316, and 384. Those stay put.

## Table

| Part | Slot | From | To | Interval | Dest dur | Dest = sung class | Dest = loudest CQT | Hold chords and SATB | Dest within 1.5 of pyin | Pyin MIDI | Loudest CQT | Source = loudest CQT on dest beat |
|---|---:|---|---|---:|---:|---|---|---|---|---:|---|---|
| Bass | 83 | A2 (45) | G3 (55) | 10 | 2 | no | no | yes | no | 44.83 | A | yes |
| Baritone | 121 | G#3 (56) | A2 (45) | 11 | 1 | no | no | no | yes | 44.38 | F# | no |
| Baritone | 138 | C#4 (61) | E3 (52) | 9 | 1 | yes | yes | yes | no | 39.98 | E | no |
| Bass | 144 | E2 (40) | E3 (52) | 12 | 1 | yes | yes | yes | yes | 52.08 | E | yes |
| Bass | 155 | E3 (52) | E2 (40) | 12 | 3 | yes | yes | yes | yes | 40.08 | E | yes |
| Bass | 178 | E2 (40) | C#3 (49) | 9 | 1 | no | no | yes | no | — | G# | no |
| Tenor | 236 | G#3 (56) | B4 (71) | 15 | 1 | yes | yes | yes | no | 46.88 | B | no |
| Lead | 239 | E3 (52) | C#4 (61) | 9 | 1 | yes | yes | yes | no | 48.78 | C# | no |
| Bass | 255 | A2 (45) | G3 (55) | 10 | 1 | no | no | yes | no | 44.83 | A | yes |
| Bass | 256 | G3 (55) | A2 (45) | 10 | 1 | no | no | yes | no | — | D | no |
| Baritone | 262 | C#4 (61) | E3 (52) | 9 | 1 | yes | yes | no | no | 40.08 | E | no |
| Bass | 268 | E2 (40) | E3 (52) | 12 | 1 | yes | yes | yes | yes | 51.98 | E | yes |
| Bass | 270 | E3 (52) | E2 (40) | 12 | 1 | no | yes | yes | no | — | E | yes |
| Baritone | 285 | G#3 (56) | B2 (47) | 9 | 1 | yes | yes | yes | yes | 46.58 | B | no |
| Baritone | 292 | G#3 (56) | B2 (47) | 9 | 1 | no | no | yes | no | 44.38 | F# | no |
| Bass | 300 | F#2 (42) | D3 (50) | 8 | 1 | no | no | yes | no | 43.18 | G# | no |
| Baritone | 310 | C#4 (61) | E3 (52) | 9 | 1 | yes | no | yes | no | 40.08 | B | no |
| Bass | 316 | E2 (40) | E3 (52) | 12 | 1 | yes | yes | yes | yes | 52.08 | E | yes |
| Bass | 318 | E3 (52) | E2 (40) | 12 | 1 | no | no | yes | no | — | G# | no |
| Baritone | 340 | G#3 (56) | B2 (47) | 9 | 1 | no | no | yes | no | 44.38 | F# | no |
| Baritone | 358 | C#4 (61) | E3 (52) | 9 | 1 | yes | yes | yes | no | 40.03 | E | no |
| Bass | 371 | E2 (40) | E3 (52) | 12 | 1 | yes | yes | yes | no | 39.98 | E | yes |
| Tenor | 371 | C#5 (73) | E4 (64) | 9 | 1 | yes | yes | yes | no | 39.98 | E | no |
| Bass | 384 | E3 (52) | E2 (40) | 12 | 1 | yes | no | yes | yes | 39.98 | B | no |

Baritone slots 121 and 262 cannot hold: the previous pitch breaks chord or SATB order.

## Frozen candidate

The table supports the allowed candidate. Hold a real leap when the destination class is not the loudest vocal CQT class on the destination beat, and the source class is the loudest CQT class on that same beat, only if holding the previous pitch keeps chord and SATB order. Do not move Bass off a pitch that already matches pyin within 1.5 semitones.

This is not an octave fold, not a weak-leap sure floor, not a louder-fundamental Bass leap hold, not a leap-destination harmonic pick, and not `hold_wide_baritone`.

Source-class loudness is read on the destination beat, because that is the window the held pitch would occupy. Reading source-class loudness on the previous beat would also fire Bass slot 318, where the destination beat has no pyin median.
