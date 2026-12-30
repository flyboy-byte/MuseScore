# Remaining 22 real leaps on the leap-hold score

Date: 2026-12-24. Diagnosis only. Engine not edited. MP3 not reconverted.

Score: `passed-studio.json`, leap-hold reconversion, 1197 notes. `weak_leap_probe.real_leaps` = 22.
Clash 4.5. Bass 87/148. Sung class 116/148. Held-out hymn frames baseline 94.05.

A real leap is consecutive same-part notes, gap at most 4 half-beat slots, pitch change at least 8 semitones.

Voices loaded with `explain_chord_probe.voices_from_json`. Pyin is `passed-studio.pyin.npz` MIDI, sampled on JSON `beat_seconds`. Vocal CQT is `vocals-leap.cqt.npz`, bin 0 = MIDI 36, 48 bins. Listen chroma lag is not applied.

Pyin sung class is the rounded median MIDI on the destination beat. Loudest CQT class is the max bin of each pitch class in that same beat window. Hold is legal only when the previous pitch keeps `v2.is_chord` and high-to-low SATB order on every slot of the destination note. The next note is the immediately following same-part note after the destination.

## Counts

| Measure | Count |
|---|---:|
| Real leaps | 22 |
| Tenor / Lead / Baritone / Bass | 2 / 1 / 8 / 11 |
| Destination class equals pyin sung class | 14/22 |
| Destination class equals loudest vocal CQT class | 13/22 |
| Holding previous pitch keeps chord and SATB order | 20/22 |
| Destination MIDI within 1.5 semitones of pyin | 7/22 |
| Holding the source would create a new real leap into the next same-part note | 13/22 |
| Pair-hold of destination and that next note keeps chord and SATB | 9/22 |

Bass E2/E3 octave leaps that already match pyin within 1.5 semitones stay put: slots 144, 155, 268, 316, and 384.

## Table

| Part | Slot | Beat | From | To | Dest dur | Dest = sung class | Dest = loudest CQT | Hold chords and SATB | Dest within 1.5 of pyin | Pyin MIDI | Loudest CQT | Next same-part note | Hold source creates new leap into next |
|---|---:|---:|---|---|---:|---|---|---|---|---:|---|---|---|
| Tenor | 236 | 118.0 | G#3 (56) | B4 (71) | 1 | yes | yes | yes | no | 46.88 | B | G#4 at 119.5 | yes |
| Tenor | 371 | 185.5 | C#5 (73) | E4 (64) | 1 | yes | yes | yes | no | 39.98 | E | E4 at 186.0 | yes |
| Lead | 239 | 119.5 | E3 (52) | C#4 (61) | 1 | yes | yes | yes | no | 48.78 | C# | B3 at 120.0 | no |
| Baritone | 121 | 60.5 | G#3 (56) | A2 (45) | 1 | no | no | no | yes | 44.38 | F# | E3 at 61.0 | no |
| Baritone | 138 | 69.0 | C#4 (61) | E3 (52) | 1 | yes | yes | yes | no | 39.98 | E | B3 at 69.5 | no |
| Baritone | 262 | 131.0 | C#4 (61) | E3 (52) | 1 | yes | yes | no | no | 40.08 | E | E3 at 131.5 | yes |
| Baritone | 285 | 142.5 | G#3 (56) | B2 (47) | 1 | yes | yes | yes | yes | 46.58 | B | C#3 at 143.0 | no |
| Baritone | 292 | 146.0 | G#3 (56) | B2 (47) | 1 | no | no | yes | no | 44.38 | F# | A2 at 146.5 | yes |
| Baritone | 310 | 155.0 | C#4 (61) | E3 (52) | 1 | yes | no | yes | no | 40.08 | B | B3 at 155.5 | no |
| Baritone | 340 | 170.0 | G#3 (56) | B2 (47) | 1 | no | no | yes | no | 44.38 | F# | A2 at 170.5 | yes |
| Baritone | 358 | 179.0 | C#4 (61) | E3 (52) | 1 | yes | yes | yes | no | 40.03 | E | B3 at 179.5 | no |
| Bass | 85 | 42.5 | A2 (45) | G3 (55) | 1 | no | no | yes | no | — | D | C#3 at 43.0 | no |
| Bass | 144 | 72.0 | E2 (40) | E3 (52) | 1 | yes | yes | yes | yes | 52.08 | E | E3 at 72.5 | yes |
| Bass | 155 | 77.5 | E3 (52) | E2 (40) | 3 | yes | yes | yes | yes | 40.08 | E | E2 at 79.0 | yes |
| Bass | 178 | 89.0 | E2 (40) | C#3 (49) | 1 | no | no | yes | no | — | G# | B2 at 89.5 | no |
| Bass | 268 | 134.0 | E2 (40) | E3 (52) | 1 | yes | yes | yes | yes | 51.98 | E | E3 at 134.5 | yes |
| Bass | 270 | 135.0 | E3 (52) | E2 (40) | 1 | no | yes | yes | no | — | E | E2 at 135.5 | yes |
| Bass | 300 | 150.0 | F#2 (42) | D3 (50) | 1 | no | no | yes | no | 43.18 | G# | A2 at 150.5 | no |
| Bass | 316 | 158.0 | E2 (40) | E3 (52) | 1 | yes | yes | yes | yes | 52.08 | E | E3 at 158.5 | yes |
| Bass | 318 | 159.0 | E3 (52) | E2 (40) | 1 | no | no | yes | no | — | G# | E2 at 159.5 | yes |
| Bass | 371 | 185.5 | E2 (40) | E3 (52) | 1 | yes | yes | yes | no | 39.98 | E | G#3 at 186.0 | yes |
| Bass | 384 | 192.0 | E3 (52) | E2 (40) | 1 | yes | no | yes | yes | 39.98 | B | E2 at 192.5 | yes |

Baritone slots 121 and 262 cannot hold: the previous pitch breaks chord or SATB order.

## Sung-class leap candidates

The sung-class leap hold fires when the source class is the tracked sung class on the destination beat and the destination class is not. Three remaining leaps match that class test:

| Part | Slot | Beat | From | To | Dest hold legal | Hold creates leap into next | Pair-hold legal |
|---|---:|---:|---|---|---|---|---|
| Baritone | 121 | 60.5 | G#3 | A2 | no | no | no |
| Baritone | 292 | 146.0 | G#3 | B2 | yes | yes | no |
| Baritone | 340 | 170.0 | G#3 | B2 | yes | yes | no |

Slot 121 is the dest-only hold that already failed order or chord. Slots 292 and 340 are the two fires of `leap_sung_hold_probe.py`.

## Beats 146 and 170

Written Baritone around beat 146: 144.0 E3, 144.5 E3, 145.0 A3, 145.5 G#3, **146.0 B2**, **146.5 A2**, 147.0 E3, 147.5 G#3.

Written Baritone around beat 170: 168.0 E3, 168.5 E3, 169.0 A3, 169.5 G#3, **170.0 B2**, **170.5 A2**, 171.0 E3, 171.5 G#3.

Pyin on beat 146 is 44.38, class G#. Pyin on beat 170 is 44.38, class G#. Destination B2 is class B, so the dest-only sung-class hold is eligible. Holding G#3 on the destination eighth keeps SATB order and the chord E G# B:

- Beat 146.0: Tenor E4, Lead B3, Baritone B2, Bass B2 → Baritone G#3
- Beat 170.0: Tenor E4, Lead B3, Baritone B2, Bass B2 → Baritone G#3

The next Baritone note is A2 on the following eighth. G#3 to A2 is 11 semitones, so dest-only hold creates a new real leap. That is why the earlier sung-class hold raised song class 116 to 118 and left real leaps at 22.

Pair-hold would keep G#3 through both the destination eighth and the following A2 eighth. SATB order would survive. The chord would not:

- Beat 146.5 now: Tenor E4, Lead B3, Baritone A2, Bass F#2. Holding Baritone at G#3 writes E F# G# B, which `v2.is_chord` rejects.
- Beat 170.5 now: Tenor E4, Lead B3, Baritone A2, Bass F#2. Holding Baritone at G#3 writes E F# G# B, which `v2.is_chord` rejects.

The following eighth is already not a chord on the current page (E F# A B). Pair-hold does not repair that slot; it still fails the legal-chord check.

If pair-hold were applied anyway, the next Baritone note after A2 is E3, and G#3 to E3 is 4 semitones, so that later step would not be a real leap. Real leaps would then fall. The chord check blocks that pair-hold, so the real-leap count would not drop under the frozen legality rule.

**Pair-hold at beats 146 and 170 is not legal.** Destination hold is legal. Holding G#3 through the following A2 eighth keeps SATB order and breaks the chord.
