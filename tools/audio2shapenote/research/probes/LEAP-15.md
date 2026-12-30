# Remaining 15 real leaps on the source-rewrite score

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted.

Score: `passed-studio.json` after `rewrite_leap_source`, 1197 notes. `weak_leap_probe.real_leaps` = 15.
Clash 4.5. Bass 87/148. Sung class 117/148. Held-out hymn frames baseline 94.05.
Listen: `passed-studio.listen.fixed.txt` class 79.1%.

A real leap is consecutive same-part notes, gap at most 4 half-beat slots, pitch change at least 8 semitones.

Voices loaded with `explain_chord_probe.voices_from_json`. Pyin is `passed-studio.pyin.npz`, loaded with `rank3_cover_probe.load_pyin` (median 42.08, already MIDI), sampled on JSON `beat_seconds`. Basic Pitch is `v2-cache.npz`, MIDI of bin k is 21+k. Listen chroma lag is not applied. Hymn decode path is `rank3_cover_probe.decode_current`.

Pyin sung class is the rounded median MIDI on the destination beat. Hold is legal only when the previous pitch keeps `v2.is_chord` and high-to-low SATB order on every slot of the destination note. The next note is the immediately following same-part note after the destination. Source Basic Pitch is the source pitch on the source beat. Destination Basic Pitch is the destination pitch on the destination beat.

## Counts

| Measure | Count |
|---|---:|
| Real leaps | 15 |
| Tenor / Lead / Baritone / Bass | 1 / 0 / 4 / 10 |
| Destination class equals pyin sung class | 8/15 |
| Holding previous pitch keeps chord and SATB order | 14/15 |
| Holding the source would create a new real leap into the next same-part note | 11/15 |
| Hold legal and does not create a following real leap | 3/15 |

The Tenor beat 185.0 C#5 to E4 leap from the join-next score is gone. `rewrite_leap_source` moved that C#5 to E4.

Bass E2/E3 octave leaps that already match pyin within 1.5 semitones stay put: slots 144, 155, 268, 316, and 384.

The two Bass leaps whose hold is legal and does not create a following leap, slots 85 and 178, are remaining song fires of the rejected unheard-destination hold. That rule is not remeasured. Baritone slot 285 holds legally and does not create a following leap, but the destination B2 already matches pyin and the sung class, and destination Basic Pitch is 0.440 against source 0.113.

Known dead ends, rechecked on this score:

- Tenor beat 118 G#3 to B4: rewriting B4 to B3 still leaves leaps at 15 because the following G#4 is then a leap. Destination rewrites to C#4, D4, or D#4 drop leaps, but destination-beat Basic Pitch is 0.101 to 0.107 against written B4 0.129. No one-note, pair, chain, or two-part rewrite drops the leap without losing Basic Pitch.
- Bass beat 185.5 E2 to E3: pyin 39.98 still matches the source E2. Holding E2 is legal and still creates a following leap E2 to G#3, so leap count stays 15. Destination E3 Basic Pitch is 0.272 against E2 0.178. A chain that holds E3 to E2 and moves the following G#3 to B2 drops leaps, but both moved pitches lose Basic Pitch (0.178/0.272 and 0.236/0.296). Tenor beat 185.0 is now E4; that change did not open a legal dest-only rewrite.

Join-next and source-onto-destination are already in the engine. No remaining leap still meets those frozen rules. Bass beat 42.5 can join the following C#3 and drop leaps, but destination G3 Basic Pitch is 0.539 against next 0.103. Bass beat 89.0 E2 to C#3 has a stronger following B2 (0.320 against 0.245), but joining B2 alone is not a legal chord.

## Table

| Part | Slot | Beat | From | To | Dest dur | Next | Pyin | Dest class | Sung class | Hold legal | Hold creates following leap | Src BP | Dest BP |
|---|---:|---:|---|---|---:|---|---:|---|---|---|---|---:|---:|
| Tenor | 236 | 118.0 | G#3 (56) | B4 (71) | 1 | G#4 | 46.88 | B | B | yes | yes | 0.611 | 0.129 |
| Baritone | 121 | 60.5 | G#3 (56) | A2 (45) | 1 | E3 | 44.38 | A | G# | no | no | 0.386 | 0.137 |
| Baritone | 285 | 142.5 | G#3 (56) | B2 (47) | 1 | C#3 | 46.58 | B | B | yes | no | 0.113 | 0.440 |
| Baritone | 292 | 146.0 | G#3 (56) | B2 (47) | 1 | A2 | 44.38 | B | G# | yes | yes | 0.364 | 0.284 |
| Baritone | 340 | 170.0 | G#3 (56) | B2 (47) | 1 | A2 | 44.38 | B | G# | yes | yes | 0.372 | 0.285 |
| Bass | 85 | 42.5 | A2 (45) | G3 (55) | 1 | C#3 | - | G | - | yes | no | 0.321 | 0.539 |
| Bass | 144 | 72.0 | E2 (40) | E3 (52) | 1 | E3 | 52.08 | E | E | yes | yes | 0.540 | 0.569 |
| Bass | 155 | 77.5 | E3 (52) | E2 (40) | 3 | E2 | 40.08 | E | E | yes | yes | 0.418 | 0.333 |
| Bass | 178 | 89.0 | E2 (40) | C#3 (49) | 1 | B2 | - | C# | - | yes | no | 0.147 | 0.245 |
| Bass | 268 | 134.0 | E2 (40) | E3 (52) | 1 | E3 | 51.98 | E | E | yes | yes | 0.484 | 0.528 |
| Bass | 270 | 135.0 | E3 (52) | E2 (40) | 1 | E2 | - | E | - | yes | yes | 0.528 | 0.475 |
| Bass | 316 | 158.0 | E2 (40) | E3 (52) | 1 | E3 | 52.08 | E | E | yes | yes | 0.112 | 0.550 |
| Bass | 318 | 159.0 | E3 (52) | E2 (40) | 1 | E2 | - | E | - | yes | yes | 0.550 | 0.266 |
| Bass | 371 | 185.5 | E2 (40) | E3 (52) | 1 | G#3 | 39.98 | E | E | yes | yes | 0.178 | 0.272 |
| Bass | 384 | 192.0 | E3 (52) | E2 (40) | 1 | E2 | 39.98 | E | E | yes | yes | 0.606 | 0.638 |

Baritone slot 121 cannot hold: the previous pitch breaks chord or SATB order. Destination A2 matches pyin 44.38.

## Search

Song-only search, before any hymn score:

- Neighbor destination rewrite onto a pitch that is not the source, dest, or next note, gated on destination-beat Basic Pitch at least the written destination: 0 fires.
- Multi-slot source or destination rewrite onto the other leap pitch: legal on several Bass octaves and on Tenor beat 118, and every such rewrite leaves leaps at 15.
- One-note dest, source, or next rewrite that drops leaps and keeps or raises Basic Pitch: 0 fires.
- Two-slot source+dest rewrite that drops leaps and keeps or raises Basic Pitch: 0 fires.
- Chain rewrite of dest and the following same-part note that drops leaps and keeps or raises Basic Pitch: 0 fires.
- Destination rewrite that drops leaps with Basic Pitch at least 0.25: 0 fires.
- Two-part rewrite of a leap source or destination plus one other sounding part, full range, leap drop, Basic Pitch kept or raised on both moved notes, Bass pyin matches left alone: 1 fire.

That fire is Bass beat 89.0. Join-next would rewrite C#3 onto the following B2, source-to-next is 7 semitones, and destination-beat Basic Pitch supports B2 at 0.320 against C#3 at 0.245. The dest-only rewrite leaves E4 A3 A3 B2, which is not a legal chord. Moving Tenor E4 to F#4 on the same slot makes F#4 A3 A3 B2, which `v2.is_chord` accepts in SATB order. Tenor Basic Pitch rises 0.129 to 0.160. Song leaps 15 to 14, clash stays 4.5, Bass stays 87/148, sung class stays 117/148. Pyin is silent on beat 89. Tenor leaps stay 1. Bass leaps 10 to 9.

This is not join-next, because join-next requires the destination rewrite alone to be legal. It is not an unheard-destination hold, not a sung-class hold, not a pair-hold, not an octave fold, not a far-class rewrite, and not the rejected CLASH-16 two-part rewrite at beat 60.5.

## Frozen repair

When a one-slot real-leap destination would meet join-next except that rewriting the destination onto the following same-part pitch is not a legal chord in SATB order, rewrite that destination onto the following pitch and move one other sounding part on the same slot. Fire only when all of these hold:

- the source-to-next interval is under 8 semitones
- destination-beat Basic Pitch supports the following pitch more than the destination
- destination-beat Basic Pitch supports the helper's new pitch at least as much as the helper's written pitch
- both rewritten notes keep SATB order and a legal chord on every slot of those notes
- the real-leap count falls
- Bass is not moved off a pitch that already matches pyin within 1.5 semitones
- a Bass E2/E3 octave leap is not rewritten

Apply one fire at a time. If several helpers qualify, take the largest leap drop, then the largest Basic Pitch gain.

Probe: `leap_join_helper_probe.py`. Gates: held-out frames >= 94.05, clash <= 4.5, leaps below 15, Bass >= 87/148, class >= 117/148. Hymn decode is `rank3_cover_probe.decode_current`. Hymn pyin is `rank3_cover_probe.load_pyin`.

Diagnosis: `leap15_diag.py`.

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
| Song real leaps | 15 | **14** |
| Song Bass | 87/148 | 87/148 |
| Song sung class | 117/148 | 117/148 |
| Song notes | 1197 | 1197 |
| Hymn notes moved | | 0 |
| Song notes moved | | 2 |

Held-out hymns did not move.

Song fire: Bass beat 89.0 C#3 to B2, helper Tenor E4 to F#4.

## Raw score lines

```
FROZEN: when join-next would fire except the destination rewrite is not a legal chord in SATB order, rewrite the destination onto the following pitch and move one other sounding part whose destination-beat Basic Pitch does not fall, if SATB and chord survive and real leaps fall. Do not move Bass off a pyin match within 1.5 semitones. Do not rewrite a Bass E2/E3 octave.
GATES: holdout frames >= 94.05; song clash <= 4.5; real leaps must fall below 15; Bass >= 87/148; sung class >= 117/148
whiter-than-snow: frames 97.90->97.90 part 95.40->95.40 clash 0.0->0.0 leaps 3->3 moved 0
it-is-well-with-my-soul: frames 92.10->92.10 part 84.20->84.20 clash 2.5->2.5 leaps 4->4 moved 0
i-know-whom-i-have-believed: frames 91.20->91.20 part 86.80->86.80 clash 2.3->2.3 leaps 5->5 moved 0
amazing-grace: frames 96.10->96.10 part 88.60->88.60 clash 0.0->0.0 leaps 2->2 moved 0
savior-like-a-shepherd-lead-us: frames 91.50->91.50 part 91.30->91.30 clash 3.1->3.1 leaps 0->0 moved 0
under-his-wings: frames 95.50->95.50 part 94.40->94.40 clash 5.8->5.8 leaps 3->3 moved 0
the-lily-of-the-valley: frames 94.90->94.90 part 92.50->92.50 clash 1.6->1.6 leaps 3->3 moved 0
pass-me-not-o-gentle-savior: frames 93.20->93.20 part 89.30->89.30 clash 5.5->5.5 leaps 2->2 moved 0
HOLDOUT frames 94.05->94.05 part 90.31->90.31 clash 2.60->2.60 leaps 2.75->2.75 moved 0
SONG clash 4.5->4.5 leaps 15->14 Bass 87/148->87/148 class 117/148->117/148 moved 1 notes 1197->1197
  join Bass beat 89.0 C#3->B2 helper Tenor E4->F#4 destBP 0.245 nextBP 0.320 helperBP 0.129->0.160 leaps 15->14
GATES frames 94.05 clash 4.5 leaps 14 bass 87 class 117 leaps_fall True ADOPT=True
```

## Verdict

**KEEP.** Held-out frames stayed 94.05 and hymns did not move. Song clash stayed 4.5, real leaps fell 15 to 14, Bass stayed 87/148, and sung class stayed 117/148.

Independent re-run of `leap_join_helper_probe.py` matched that score. `v2.join_leap_helper` on the same voices moved only Tenor slot 178 E4 to F#4 and Bass slot 178 C#3 to B2, and real leaps fell 15 to 14. Engine `join_leap_helper` now runs after `rewrite_leap_source`. Reconverted `passed-helper`: 1197 notes, leaps 14, class 117/148, Bass 87/148, clash 4.5. Only those two notes differ from the source-leap score. Listen class stayed 79.1%, lag -50, chroma 0.824. Lyrics 218/218. Promoted to `passed-studio`.

## Rejected on the same score

Bass half-beat pyin leap hold: REJECT. When destination half-beat pyin matched the source and not the destination, hold the destination on the source and, if leaps did not fall, step the following Bass note within a fifth. Song leaps 15 to 14, but held-out frames fell 94.05 to 93.40. The same pyin lag rewrote correct hymn Bass octaves. Probe: `leap15_pyin_hold_probe.py`. Log: `leap15-pyin-hold.log`.
