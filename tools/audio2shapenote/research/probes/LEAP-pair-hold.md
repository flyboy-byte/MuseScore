# Sung-class leap pair-hold

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted.

Probe: `leap_pair_hold_probe.py`  
Diagnosis: `LEAP-22.md`  
Score: `passed-studio.json`, leap-hold reconversion, 1197 notes. Real leaps 22. Class 116/148. Bass 87/148. Clash 4.5.  
Hymn path: `rank3_cover_probe.decode_current`, then the pair hold.  
Song path: `explain_chord_probe.voices_from_json`.

## Pair-hold legality at beats 146 and 170

The sung-class leap hold fires on Baritone beat 146 G#3 to B2 and Baritone beat 170 G#3 to B2. Destination hold is legal: Tenor E4, Lead B3, Baritone G#3, Bass B2 keeps SATB order and the chord E G# B. The next Baritone note is A2, so dest-only hold creates a new real leap of 11 semitones.

Pair-hold would keep G#3 through both the destination eighth and the following A2 eighth. SATB order would survive. The chord would not. At beats 146.5 and 170.5 the page writes Tenor E4, Lead B3, Baritone A2, Bass F#2. Holding Baritone at G#3 writes E F# G# B, which `v2.is_chord` rejects. Pair-hold at those two fires is not legal, so the guarded repair does not apply it.

## Frozen rule

After the current decoder, apply the sung-class leap hold. When that hold would create a new real leap from the held pitch into the immediately following same-part note, also hold that following note at the same source pitch if order and chord survive on every slot of both notes. Do not move Bass off a pyin match within 1.5 semitones.

Gates, frozen before scoring: held-out frames stay at or above 94.05; song clash stays at or below 4.5; real leaps must fall below 22; Bass match must not fall below 87/148; sung class must not fall below 116/148. A class gain that leaves leaps unchanged is not adopted.

## Result

| | Before | After |
|---|---:|---:|
| Held-out frames | 94.05 | 94.05 |
| Held-out part F1 | 90.31 | 90.31 |
| Held-out clash | 2.60 | 2.60 |
| Held-out leaps | 2.88 | 2.88 |
| Song class | 116/148 | 118/148 |
| Clash | 4.5 | 4.5 |
| Real leaps | 22 | 22 |
| Bass | 87/148 | 87/148 |
| Song notes | 1197 | 1197 |
| Hymn notes held | | 0 |
| Hymn pair-holds | | 0 |
| Song notes held | | 2 |
| Song pair-holds | | 0 |

Held-out hymns, frames before to after:

| Hymn | Frames | Held | Pair |
|---|---|---:|---:|
| whiter-than-snow | 97.90 to 97.90 | 0 | 0 |
| it-is-well-with-my-soul | 92.10 to 92.10 | 0 | 0 |
| i-know-whom-i-have-believed | 91.20 to 91.20 | 0 | 0 |
| amazing-grace | 96.10 to 96.10 | 0 | 0 |
| savior-like-a-shepherd-lead-us | 91.50 to 91.50 | 0 | 0 |
| under-his-wings | 95.50 to 95.50 | 0 | 0 |
| the-lily-of-the-valley | 94.90 to 94.90 | 0 | 0 |
| pass-me-not-o-gentle-savior | 93.20 to 93.20 | 0 | 0 |

Song fires: Baritone beat 146.0 G#3 to B2, dest-only hold, pair=False. Baritone beat 170.0 G#3 to B2, dest-only hold, pair=False. Both put the sung class back on the page. After each dest-only hold, G#3 then leaps to A2 on the next eighth, so real leaps stay 22.

## Verdict

**NOT ADOPTED.** `ADOPT=False`. Held-out frames stayed 94.05. Song clash stayed 4.5. Bass stayed 87/148. Sung class rose 116/148 to 118/148. Real leaps stayed 22. Pair-hold did not fire, because holding G#3 on the following A2 eighth is not a legal chord. A class gain that leaves leaps unchanged is not adopted. `v2.py` was not edited.
