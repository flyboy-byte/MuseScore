# Remaining 14 real leaps on the join-helper score

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted.

Score: `passed-studio.json` after `join_leap_helper`, 1197 notes. `weak_leap_probe.real_leaps` = 14.
Clash 4.5. Bass 87/148. Sung class 117/148. Held-out hymn frames baseline 94.05.

A real leap is consecutive same-part notes, gap at most 4 half-beat slots, pitch change at least 8 semitones.

Voices loaded with `explain_chord_probe.voices_from_json`. Pyin is `passed-studio.pyin.npz`, loaded with `rank3_cover_probe.load_pyin` (median 42.08, already MIDI), sampled on JSON `beat_seconds`. Basic Pitch is `v2-cache.npz`, MIDI of bin k is 21+k. Listen chroma lag is not applied. Hymn decode path is `rank3_cover_probe.decode_current`, which includes `join_leap_helper`.

Pyin sung class is the rounded median MIDI on the destination beat. Destination half-beat pyin is the median on that half-beat window. Downbeat half-beat pyin is the median on the first half of the destination beat. Hold is legal only when the previous pitch keeps `v2.is_chord` and high-to-low SATB order on every slot of the destination note. The next note is the immediately following same-part note after the destination.

## Counts

| Measure | Count |
|---|---:|
| Real leaps | 14 |
| Tenor / Lead / Baritone / Bass | 1 / 0 / 4 / 9 |
| Destination class equals pyin sung class | 8/14 |
| Holding previous pitch keeps chord and SATB order | 13/14 |
| Holding the source would create a new real leap into the next same-part note | 11/14 |
| Hold legal and does not create a following real leap | 2/14 |
| Downbeat half-beat already matches the written destination within 1.5 semitones | 6/14 |

Bass beat 89.0 C#3 to B2 is gone. `join_leap_helper` moved that C#3 to B2 and Tenor E4 to F#4.

Bass E2/E3 octave leaps that already match pyin within 1.5 semitones stay put: slots 144, 155, 268, 316, and 384.

The two leaps whose hold is legal and does not create a following leap are Baritone slot 285 and Bass slot 85. Baritone slot 285 destination B2 already matches pyin 46.58 and destination-half 46.98, and destination Basic Pitch is 0.440 against source 0.113. Bass slot 85 is a remaining song fire of the rejected unheard-destination hold. Neither hold is remeasured.

Known dead ends, rechecked on this score:

- Tenor beat 118 G#3 to B4: rewriting B4 to C#4, D4, or D#4 drops leaps, but destination-beat Basic Pitch is 0.101 to 0.107 against written B4 0.129. Destination half-beat pyin is 43.68, so B4 is not the heard pitch, and those dest rewrites still lose Basic Pitch.
- Baritone beat 60.5 G#3 to A2: destination A2 is within 1.5 semitones of beat pyin 44.38. Hold is illegal. A dest rewrite to G#3 with a helper raises dest Basic Pitch 0.137 to 0.244 and drops leaps, but it moves A2 away from the heard pitch.
- Baritone beats 146 and 170: downbeat half-beat pyin is 46.98, class B, and the written destination B2 already matches that heard pitch. Destination rewrites to C#3, D3, D#3, or E3 drop leaps and are not used. Source rewrites to D3, D#3, or E3 drop leaps and lose source Basic Pitch 0.364/0.372 to about 0.12.
- Bass beat 185.5 E2 to E3: destination half-beat pyin 39.98 still matches the source E2. Holding E2 is legal and still creates a following leap E2 to G#3. Destination E3 Basic Pitch is 0.272 against E2 0.178. A chain that holds E3 to E2 and moves the following G#3 to B2 drops leaps, and both moved pitches lose Basic Pitch.
- Bass beats 77.5, 135, and 159: destination E2 already matches the heard destination half-beat where pyin is voiced. Rewriting that E2 to B2 drops leaps and loses destination Basic Pitch.

Join-next, source-onto-destination, and join-helper are already in the engine. No remaining leap still meets those frozen rules. Baritone beat 142.5 can rewrite the one-slot source G#3 onto destination B2, and source-beat Basic Pitch supports B2 at 0.440 against G#3 0.113, but that rewrite leaves leaps at 14 because the previous Baritone B3 would then leap into B2. Bass beat 42.5 can join the following C#3 and drop leaps, but destination G3 Basic Pitch is 0.539 against next 0.103.

## Table

| Part | Slot | Beat | From | To | Dest dur | Next | Pyin | Dest half | Down half | Dest class | Sung class | Hold legal | Hold creates following leap | Src BP | Dest BP | Dest=down |
|---|---:|---:|---|---|---:|---|---:|---:|---:|---|---|---|---|---:|---:|---|
| Tenor | 236 | 118.0 | G#3 (56) | B4 (71) | 1 | G#4 | 46.88 | 43.68 | 43.68 | B | B | yes | yes | 0.611 | 0.129 | no |
| Baritone | 121 | 60.5 | G#3 (56) | A2 (45) | 1 | E3 | 44.38 | 41.98 | 46.98 | A | G# | no | no | 0.386 | 0.137 | no |
| Baritone | 285 | 142.5 | G#3 (56) | B2 (47) | 1 | C#3 | 46.58 | 46.98 | 44.18 | B | B | yes | no | 0.113 | 0.440 | no |
| Baritone | 292 | 146.0 | G#3 (56) | B2 (47) | 1 | A2 | 44.38 | 46.98 | 46.98 | B | G# | yes | yes | 0.364 | 0.284 | yes |
| Baritone | 340 | 170.0 | G#3 (56) | B2 (47) | 1 | A2 | 44.38 | 46.98 | 46.98 | B | G# | yes | yes | 0.372 | 0.285 | yes |
| Bass | 85 | 42.5 | A2 (45) | G3 (55) | 1 | C#3 | - | - | - | G | - | yes | no | 0.321 | 0.539 | no |
| Bass | 144 | 72.0 | E2 (40) | E3 (52) | 1 | E3 | 52.08 | 51.83 | 51.83 | E | E | yes | yes | 0.540 | 0.569 | yes |
| Bass | 155 | 77.5 | E3 (52) | E2 (40) | 3 | E2 | 40.08 | 40.18 | 39.98 | E | E | yes | yes | 0.418 | 0.333 | no |
| Bass | 268 | 134.0 | E2 (40) | E3 (52) | 1 | E3 | 51.98 | 52.03 | 52.03 | E | E | yes | yes | 0.484 | 0.528 | yes |
| Bass | 270 | 135.0 | E3 (52) | E2 (40) | 1 | E2 | - | - | - | E | - | yes | yes | 0.528 | 0.475 | no |
| Bass | 316 | 158.0 | E2 (40) | E3 (52) | 1 | E3 | 52.08 | 51.83 | 51.83 | E | E | yes | yes | 0.112 | 0.550 | yes |
| Bass | 318 | 159.0 | E3 (52) | E2 (40) | 1 | E2 | - | - | - | E | - | yes | yes | 0.550 | 0.266 | no |
| Bass | 371 | 185.5 | E2 (40) | E3 (52) | 1 | G#3 | 39.98 | 39.98 | 39.68 | E | E | yes | yes | 0.178 | 0.272 | no |
| Bass | 384 | 192.0 | E3 (52) | E2 (40) | 1 | E2 | 39.98 | 39.98 | 39.98 | E | E | yes | yes | 0.606 | 0.638 | yes |

Baritone slot 121 cannot hold: the previous pitch breaks chord or SATB order. Destination A2 matches pyin 44.38.

Downbeat half-beat already matches the written destination on Baritone beats 146.0 and 170.0, and on Bass beats 72.0, 134.0, 158.0, and 192.0. Those destinations stay.

## Search

Song-only search, before any hymn score:

- One-note dest or source rewrite that drops leaps and keeps or raises Basic Pitch: 0 fires.
- Neighbor destination rewrite onto a pitch that is not the source, dest, or next note, gated on destination-beat Basic Pitch at least the written destination: 0 fires.
- Destination rewrite toward destination-half pyin that drops leaps and keeps Basic Pitch: 0 fires.
- Source rewrite toward source-half pyin that drops leaps and keeps Basic Pitch: 0 fires.
- Two-slot source+dest rewrite that drops leaps and keeps or raises Basic Pitch: 0 fires.
- Chain rewrite of dest and the following same-part note that drops leaps and keeps or raises destination Basic Pitch: 0 fires.
- Two-part dest+helper rewrite that drops leaps and keeps Basic Pitch on both moved notes: 0 fires.
- Two-part source+helper rewrite that drops leaps and keeps Basic Pitch on both moved notes: 0 fires.
- Previous+source rewrite that drops leaps and keeps Basic Pitch on each rewritten note: 1 fire.

That fire is Baritone beat 142.5. Destination B2 already matches destination-half pyin 46.98 and beat pyin 46.58. Rewriting the source G#3 onto B2 alone would create a new octave leap from the previous B3. Rewriting previous B3 to F#3 and source G#3 to B2 leaves the heard destination, keeps SATB order and a legal chord on those notes, and drops leaps 14 to 13. Previous-beat Basic Pitch rises 0.485 to 0.513. Source-beat Basic Pitch rises 0.113 to 0.440. Clash stays 4.5, Bass stays 87/148, sung class stays 117/148.

This is not a dest hold, not join-next, not join-helper, not source-onto-destination alone, not an unheard-destination hold, not a sung-class hold, not a pair-hold, not an octave fold, not a Bass pyin leap hold, and not a class-leap rewrite.

## Frozen repair

When a real-leap destination already matches the destination half-beat tracked pitch within 1.5 semitones, leave that destination. Rewrite the previous same-part note and the leap source only when all of these hold:

- destination half-beat pyin is voiced
- the destination is not rewritten
- previous-note beat Basic Pitch supports the new previous pitch at least as much as the written previous pitch
- source-beat Basic Pitch supports the new source pitch at least as much as the written source pitch
- both rewritten notes keep SATB order and a legal chord on every slot of those notes
- the real-leap count falls
- Bass is not moved off a pitch that already matches pyin within 1.5 semitones
- a Bass E2/E3 octave leap is not rewritten

Apply one fire at a time. If several rewrites qualify, take the largest leap drop, then the largest Basic Pitch gain, then the earlier slot.

This repair does not hold a destination, does not rewrite a destination whose downbeat half-beat already matches the written pitch, and does not fold or pyin-hold a Bass octave.

Probe: `leap_prev_source_probe.py`. Gates: held-out frames >= 94.05, clash <= 4.5, leaps below 14, Bass >= 87/148, class >= 117/148. Hymn decode is `rank3_cover_probe.decode_current`. Hymn pyin is `rank3_cover_probe.load_pyin`.

Diagnosis: `leap14_diag.py`, `leap14_search.py`, `leap14_bp.py`.

Frozen before hymn scoring.

## Result

Scored after the freeze. Hymn path: `rank3_cover_probe.decode_current`, then the repair. Song path: `explain_chord_probe.voices_from_json`, then the repair. Pyin: `rank3_cover_probe.load_pyin`.

| | Before | After |
|---|---:|---:|
| Held-out frames | 94.05 | 94.05 |
| Held-out part F1 | 90.31 | 90.31 |
| Held-out clash | 2.60 | 2.60 |
| Held-out leaps | 2.75 | 2.75 |
| Song clash | 4.5 | 4.5 |
| Song real leaps | 14 | **13** |
| Song Bass | 87/148 | 87/148 |
| Song sung class | 117/148 | 117/148 |
| Song notes | 1197 | 1197 |
| Hymn notes moved | | 0 |
| Song notes moved | | 2 |

Held-out hymns did not move.

Song fire: Baritone beat 142.5, previous B3 to F#3 and source G#3 to B2. Destination B2 stays.

## Raw score lines

```
FROZEN: when a real-leap destination already matches the destination half-beat tracked pitch within 1.5 semitones, leave that destination and rewrite the previous same-part note and the leap source if Basic Pitch on each rewritten note does not fall, SATB and chord survive, and real leaps fall. Do not move Bass off a pyin match within 1.5 semitones. Do not rewrite a Bass E2/E3 octave.
GATES: holdout frames >= 94.05; song clash <= 4.5; real leaps must fall below 14; Bass >= 87/148; sung class >= 117/148
whiter-than-snow: frames 97.90->97.90 part 95.40->95.40 clash 0.0->0.0 leaps 3->3 moved 0
it-is-well-with-my-soul: frames 92.10->92.10 part 84.20->84.20 clash 2.5->2.5 leaps 4->4 moved 0
i-know-whom-i-have-believed: frames 91.20->91.20 part 86.80->86.80 clash 2.3->2.3 leaps 5->5 moved 0
amazing-grace: frames 96.10->96.10 part 88.60->88.60 clash 0.0->0.0 leaps 2->2 moved 0
savior-like-a-shepherd-lead-us: frames 91.50->91.50 part 91.30->91.30 clash 3.1->3.1 leaps 0->0 moved 0
under-his-wings: frames 95.50->95.50 part 94.40->94.40 clash 5.8->5.8 leaps 3->3 moved 0
the-lily-of-the-valley: frames 94.90->94.90 part 92.50->92.50 clash 1.6->1.6 leaps 3->3 moved 0
pass-me-not-o-gentle-savior: frames 93.20->93.20 part 89.30->89.30 clash 5.5->5.5 leaps 2->2 moved 0
HOLDOUT frames 94.05->94.05 part 90.31->90.31 clash 2.60->2.60 leaps 2.75->2.75 moved 0
SONG clash 4.5->4.5 leaps 14->13 Bass 87/148->87/148 class 117/148->117/148 moved 1 notes 1197->1197
  prev Baritone B3->F#3 src G#3->B2 dest B2 beat 142.5 prevBP 0.485->0.513 srcBP 0.113->0.440 dest_half 46.98 leaps 14->13
GATES frames 94.05 clash 4.5 leaps 13 bass 87 class 117 leaps_fall True ADOPT=True
```

## Verdict

**KEEP.** Held-out frames stayed 94.05 and hymns did not move. Song clash stayed 4.5, real leaps fell 14 to 13, Bass stayed 87/148, and sung class stayed 117/148.

Independent re-run of `leap_prev_source_probe.py` matched that score. `v2.py` was not edited. The MP3 was not reconverted.
