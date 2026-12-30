# Remaining 16 real leaps on the join-next score

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted.

Score: `passed-studio.json` after `join_leap_next`, 1197 notes. `weak_leap_probe.real_leaps` = 16.
Clash 4.5. Bass 87/148. Sung class 117/148. Held-out hymn frames baseline 94.05.

A real leap is consecutive same-part notes, gap at most 4 half-beat slots, pitch change at least 8 semitones.

Voices loaded with `explain_chord_probe.voices_from_json`. Pyin is `passed-studio.pyin.npz`, loaded with `rank3_cover_probe.load_pyin`, sampled on JSON `beat_seconds`. Basic Pitch is `v2-cache.npz`, MIDI of bin k is 21+k. Listen chroma lag is not applied.

Pyin sung class is the rounded median MIDI on the destination beat. Hold is legal only when the previous pitch keeps `v2.is_chord` and high-to-low SATB order on every slot of the destination note. The next note is the immediately following same-part note after the destination.

## Counts

| Measure | Count |
|---|---:|
| Real leaps | 16 |
| Tenor / Lead / Baritone / Bass | 2 / 0 / 4 / 10 |
| Destination class equals pyin sung class | 9/16 |
| Holding previous pitch keeps chord and SATB order | 15/16 |
| Holding the source would create a new real leap into the next same-part note | 12/16 |
| Hold legal and does not create a following real leap | 3/16 |

Bass E2/E3 octave leaps that already match pyin within 1.5 semitones stay put: slots 144, 155, 268, 316, and 384.

The two Bass leaps whose destination class is not the sung class, whose hold is legal, and whose hold does not create a following leap, are slots 85 and 178. Those are remaining song fires of the rejected unheard-destination hold. That rule is not remeasured.

Sung-class leap hold and pair-hold are also not remeasured. Pair-hold remains illegal on Baritone beats 146.5 and 170.5. Baritone slot 285 holds legally and does not create a following leap, but the destination B2 already matches pyin and the sung class.

Join-next is already in the engine. No remaining leap still meets that frozen join: one-slot destination, source-to-next under 8 semitones, destination Basic Pitch weaker than the following pitch, legal rewrite, and a falling leap count.

## Table

| Part | Slot | Beat | From | To | Dest = sung class | Hold source legal | Hold creates following leap |
|---|---:|---:|---|---|---|---|---|
| Tenor | 236 | 118.0 | G#3 (56) | B4 (71) | yes | yes | yes |
| Tenor | 371 | 185.5 | C#5 (73) | E4 (64) | yes | yes | yes |
| Baritone | 121 | 60.5 | G#3 (56) | A2 (45) | no | no | no |
| Baritone | 285 | 142.5 | G#3 (56) | B2 (47) | yes | yes | no |
| Baritone | 292 | 146.0 | G#3 (56) | B2 (47) | no | yes | yes |
| Baritone | 340 | 170.0 | G#3 (56) | B2 (47) | no | yes | yes |
| Bass | 85 | 42.5 | A2 (45) | G3 (55) | no | yes | no |
| Bass | 144 | 72.0 | E2 (40) | E3 (52) | yes | yes | yes |
| Bass | 155 | 77.5 | E3 (52) | E2 (40) | yes | yes | yes |
| Bass | 178 | 89.0 | E2 (40) | C#3 (49) | no | yes | no |
| Bass | 268 | 134.0 | E2 (40) | E3 (52) | yes | yes | yes |
| Bass | 270 | 135.0 | E3 (52) | E2 (40) | no | yes | yes |
| Bass | 316 | 158.0 | E2 (40) | E3 (52) | yes | yes | yes |
| Bass | 318 | 159.0 | E3 (52) | E2 (40) | no | yes | yes |
| Bass | 371 | 185.5 | E2 (40) | E3 (52) | yes | yes | yes |
| Bass | 384 | 192.0 | E3 (52) | E2 (40) | yes | yes | yes |

Baritone slot 121 cannot hold: the previous pitch breaks chord or SATB order.

## Source-onto-destination candidate

One remaining leap has a one-slot source that can move onto the destination pitch. Tenor beat 185 writes C#5 for one slot, then leaps to E4, and the next Tenor note is also E4. Source-beat Basic Pitch supports E4 at 0.220 against C#5 at 0.170. Rewriting that C#5 to E4 keeps SATB order and the chord, and real leaps fall 16 to 15. The other fifteen source-onto-destination rewrites either break order or chord, or leave the leap count at 16 because the previous same-part note would then leap into the rewritten source.

No remaining destination rewrite drops the leap count while Basic Pitch on the destination beat supports the new pitch at least as strongly as the written destination.

This rewrite moves the leap source, not the destination. It is not a source hold, not an unheard-destination hold, not a sung-class hold, not a pair-hold, not an octave fold, and not join-next.

## Frozen repair

Rewrite a one-slot real-leap source onto the destination pitch when source-beat Basic Pitch supports the destination pitch more than the source, the rewrite keeps SATB order and a legal chord on every slot of the source note, and the real-leap count falls. Do not move Bass off a pitch that already matches pyin within 1.5 semitones. Do not rewrite a Bass E2/E3 octave leap. Apply one fire at a time.

Probe: `leap_source_dest_probe.py`. Gates: held-out frames >= 94.05, clash <= 4.5, leaps below 16, Bass >= 87/148, class >= 117/148. Hymn decode is `rank3_cover_probe.decode_current`. Hymn pyin is `rank3_cover_probe.load_pyin`.

Diagnosis: `leap16_diag.py`.

## Result

Scored after the freeze. Hymn path: `rank3_cover_probe.decode_current`, then the repair. Song path: `explain_chord_probe.voices_from_json`, then the repair. Pyin: `rank3_cover_probe.load_pyin`.

| | Before | After |
|---|---:|---:|
| Held-out frames | 94.05 | 94.05 |
| Held-out part F1 | 90.31 | 90.31 |
| Held-out clash | 2.60 | 2.60 |
| Held-out leaps | 2.88 | 2.75 |
| Song clash | 4.5 | 4.5 |
| Song real leaps | 16 | **15** |
| Song Bass | 87/148 | 87/148 |
| Song sung class | 117/148 | 117/148 |
| Song notes | 1197 | 1197 |
| Hymn notes moved | | 1 |
| Song notes moved | | 1 |

Song fire: Tenor beat 185.0 C#5 to E4. Hymn fire: It Is Well Baritone beat 58.5 F4 to G#3; that hymn's frames stayed 92.10.

## Raw score lines

```
FROZEN: rewrite a one-slot real-leap source onto the destination pitch when source-beat Basic Pitch supports the destination more than the source, SATB and chord survive, and real leaps fall. Do not move Bass off a pyin match within 1.5 semitones. Do not rewrite a Bass E2/E3 octave.
GATES: holdout frames >= 94.05; song clash <= 4.5; real leaps must fall below 16; Bass >= 87/148; sung class >= 117/148
whiter-than-snow: frames 97.90->97.90 part 95.40->95.40 clash 0.0->0.0 leaps 3->3 moved 0
it-is-well-with-my-soul: frames 92.10->92.10 part 84.20->84.20 clash 2.5->2.5 leaps 5->4 moved 1
  source Baritone beat 58.5 F4->G#3 srcBP 0.142 destBP 0.156 leaps 5->4
i-know-whom-i-have-believed: frames 91.20->91.20 part 86.80->86.80 clash 2.3->2.3 leaps 5->5 moved 0
amazing-grace: frames 96.10->96.10 part 88.60->88.60 clash 0.0->0.0 leaps 2->2 moved 0
savior-like-a-shepherd-lead-us: frames 91.50->91.50 part 91.30->91.30 clash 3.1->3.1 leaps 0->0 moved 0
under-his-wings: frames 95.50->95.50 part 94.40->94.40 clash 5.8->5.8 leaps 3->3 moved 0
the-lily-of-the-valley: frames 94.90->94.90 part 92.50->92.50 clash 1.6->1.6 leaps 3->3 moved 0
pass-me-not-o-gentle-savior: frames 93.20->93.20 part 89.30->89.30 clash 5.5->5.5 leaps 2->2 moved 0
HOLDOUT frames 94.05->94.05 part 90.31->90.31 clash 2.60->2.60 leaps 2.88->2.75 moved 1
SONG clash 4.5->4.5 leaps 16->15 Bass 87/148->87/148 class 117/148->117/148 moved 1 notes 1197->1197
  source Tenor beat 185.0 C#5->E4 srcBP 0.170 destBP 0.220 leaps 16->15
GATES frames 94.05 clash 4.5 leaps 15 bass 87 class 117 leaps_fall True ADOPT=True
```

## Verdict

**KEEP.** Held-out frames stayed 94.05. Song clash stayed 4.5, real leaps fell 16 to 15, Bass stayed 87/148, and sung class stayed 117/148.

Re-run of `leap_source_dest_probe.py` matched that score. `v2.rewrite_leap_source` on the same voices matched the probe. Reconverted `passed-source`: 1197 notes, leaps 15, class 117/148, Bass 87/148, clash 4.5. Only Tenor beat 185.0 C#5 to E4 differs from the join-next score. Listen class stayed 79.1%. Lyrics 218/218. Promoted to `passed-studio`.
