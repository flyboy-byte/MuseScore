# Remaining 21 real leaps on the leaping-class score

Date: 2026-12-24. Diagnosis only. Engine not edited. MP3 not reconverted.

Score: `passed-studio.json` after `rewrite_leaping_class`, 1197 notes. `weak_leap_probe.real_leaps` = 21.
Clash 4.5. Bass 87/148. Sung class 117/148. Held-out hymn frames baseline 94.05.

A real leap is consecutive same-part notes, gap at most 4 half-beat slots, pitch change at least 8 semitones.

Voices loaded with `explain_chord_probe.voices_from_json`. Pyin is `passed-studio.pyin.npz`, loaded with `rank3_cover_probe.load_pyin`, sampled on JSON `beat_seconds`. Vocal CQT is `vocals-leap.cqt.npz`, bin 0 = MIDI 36, 48 bins. Basic Pitch is `v2-cache.npz`, MIDI of bin k is 21+k. Listen chroma lag is not applied.

Pyin sung class is the rounded median MIDI on the destination beat. Loudest CQT class is the max bin of each pitch class in that same beat window. Hold is legal only when the previous pitch keeps `v2.is_chord` and high-to-low SATB order on every slot of the destination note. The next note is the immediately following same-part note after the destination.

## Counts

| Measure | Count |
|---|---:|
| Real leaps | 21 |
| Tenor / Lead / Baritone / Bass | 2 / 1 / 7 / 11 |
| Destination class equals pyin sung class | 13/21 |
| Destination class equals loudest vocal CQT class | 12/21 |
| Holding previous pitch keeps chord and SATB order | 20/21 |
| Destination MIDI within 1.5 semitones of pyin | 7/21 |
| Holding the source would create a new real leap into the next same-part note | 12/21 |
| Hold legal and does not create a following real leap | 8/21 |
| Destination class neither sung nor loudest | 7/21 |

Bass E2/E3 octave leaps that already match pyin within 1.5 semitones stay put: slots 144, 155, 268, 316, and 384.

The three Bass leaps whose destination class is neither sung nor loudest, whose hold is legal, and whose hold does not create a following leap, are slots 85, 178, and 300. Those are the song fires of the rejected unheard-destination hold. That rule is not remeasured.

Sung-class leap hold and pair-hold are also not remeasured. Pair-hold remains illegal on Baritone beats 146.5 and 170.5.

## Table

| Part | Slot | Beat | From | To | Dest = sung class | Dest = loudest CQT | Hold source legal | Hold creates following leap |
|---|---:|---:|---|---|---|---|---|---|
| Tenor | 236 | 118.0 | G#3 (56) | B4 (71) | yes | yes | yes | yes |
| Tenor | 371 | 185.5 | C#5 (73) | E4 (64) | yes | yes | yes | yes |
| Lead | 239 | 119.5 | E3 (52) | C#4 (61) | yes | yes | yes | no |
| Baritone | 121 | 60.5 | G#3 (56) | A2 (45) | no | no | no | no |
| Baritone | 138 | 69.0 | C#4 (61) | E3 (52) | yes | yes | yes | no |
| Baritone | 285 | 142.5 | G#3 (56) | B2 (47) | yes | yes | yes | no |
| Baritone | 292 | 146.0 | G#3 (56) | B2 (47) | no | no | yes | yes |
| Baritone | 310 | 155.0 | C#4 (61) | E3 (52) | yes | no | yes | no |
| Baritone | 340 | 170.0 | G#3 (56) | B2 (47) | no | no | yes | yes |
| Baritone | 358 | 179.0 | C#4 (61) | E3 (52) | yes | yes | yes | no |
| Bass | 85 | 42.5 | A2 (45) | G3 (55) | no | no | yes | no |
| Bass | 144 | 72.0 | E2 (40) | E3 (52) | yes | yes | yes | yes |
| Bass | 155 | 77.5 | E3 (52) | E2 (40) | yes | yes | yes | yes |
| Bass | 178 | 89.0 | E2 (40) | C#3 (49) | no | no | yes | no |
| Bass | 268 | 134.0 | E2 (40) | E3 (52) | yes | yes | yes | yes |
| Bass | 270 | 135.0 | E3 (52) | E2 (40) | no | yes | yes | yes |
| Bass | 300 | 150.0 | F#2 (42) | D3 (50) | no | no | yes | no |
| Bass | 316 | 158.0 | E2 (40) | E3 (52) | yes | yes | yes | yes |
| Bass | 318 | 159.0 | E3 (52) | E2 (40) | no | no | yes | yes |
| Bass | 371 | 185.5 | E2 (40) | E3 (52) | yes | yes | yes | yes |
| Bass | 384 | 192.0 | E3 (52) | E2 (40) | yes | no | yes | yes |

Baritone slot 121 cannot hold: the previous pitch breaks chord or SATB order.

## Join-next candidates

Five remaining leaps are one-slot destinations whose following same-part pitch is already within a seventh of the source, whose destination Basic Pitch is weaker than that following pitch, and whose rewrite onto the following pitch is a legal chord in SATB order and drops the real-leap count:

| Part | Beat | From | To | Next | Dest BP | Next BP | Join leaps |
|---|---:|---|---|---|---:|---:|---:|
| Lead | 119.5 | E3 | C#4 | B3 | 0.096 | 0.324 | 20 |
| Baritone | 69.0 | C#4 | E3 | B3 | 0.147 | 0.251 | 20 |
| Baritone | 155.0 | C#4 | E3 | B3 | 0.134 | 0.325 | 20 |
| Baritone | 179.0 | C#4 | E3 | B3 | 0.176 | 0.255 | 20 |
| Bass | 150.0 | F#2 | D3 | A2 | 0.153 | 0.157 | 20 |

Bass beat 42.5 A2 to G3 can join the following C#3 and drop leaps, but destination G3 Basic Pitch is 0.539 against next 0.103, so that G3 stays. Bass beat 89.0 E2 to C#3 has a stronger following B2, but joining B2 is not a legal chord. Bass E2/E3 octaves either match the following pitch already or leave a source-to-next interval of 12 or more.

This join is not a source hold, not an unheard-destination hold, not a sung-class hold, not a pair-hold, and not an octave fold.

## Frozen repair

Rewrite a one-slot real-leap destination onto the following same-part pitch when the source-to-next interval is under 8 semitones, destination-beat Basic Pitch supports the following pitch more than the destination, the rewrite keeps SATB order and a legal chord on every slot of the destination note, and the real-leap count falls. Do not move Bass off a pitch that already matches pyin within 1.5 semitones. Do not rewrite a Bass E2/E3 octave leap. Apply one fire at a time.

Probe: `leap_join_next_probe.py`. Gates: held-out frames >= 94.05, clash <= 4.5, leaps below 21, Bass >= 87/148, class >= 117/148.

Scored after freeze: held-out frames stayed 94.05, hymns did not move, song leaps 21 to 16, clash 4.5, Bass 87/148, class 117/148. Verdict: `LEAP-join-next.md`.
