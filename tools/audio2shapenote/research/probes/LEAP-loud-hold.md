# Loud-CQT leap hold

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted.

Probe: `leap_loud_hold_probe.py`  
Diagnosis: `LEAP-24.md`  
Score: `passed-studio.json`, 19:40, 1197 notes. Real leaps 24.  
Hymn path: `rank3_cover_probe.decode_current`.  
Song path: `explain_chord_probe.voices_from_json`.

## Frozen rule

Hold a real leap when the destination pitch class is not the loudest class in the destination beat's vocal CQT, and the source pitch class is the loudest class in that same beat. A real leap is consecutive same-part notes, gap at most 4 half-beat slots, pitch change at least 8 semitones. Holding the previous pitch must keep `v2.is_chord` and high-to-low SATB order on every slot of the destination note. Do not move Bass off a pitch that already matches pyin within 1.5 semitones.

CQT is bin 0 = MIDI 36, 48 bins. Pyin uses JSON `beat_seconds` and no listen chroma lag.

This is the candidate named before scoring. The 24-leap table supports it: 2 of 24 leaps have destination class not loudest and source class loudest, both Bass A2 to G3, both still chord in SATB order, and neither Bass destination matches pyin. On those beats pyin is 44.83 and the loudest CQT class is A.

Rejected rules were not retuned: octave fold, Bass octave fold, weak-leap hold floor 0.3, louder-fundamental Bass leap hold, leap-destination harmonic pick, slow Bass contour hold, and `hold_wide_baritone`.

## Gates

KEEP only if all of these hold: held-out frames stay at or above 94.03; song clash stays at or below 4.5; real leaps fall below 24; Bass match stays at or above 87/148; sung class stays at or above 116/148. A leap drop that lowers Bass or frames is REJECT. If leaps do not fall, NOT ADOPTED.

## Result

| | Before | After |
|---|---:|---:|
| Held-out frames | 94.03 | 94.05 |
| Held-out part F1 | 90.26 | 90.31 |
| Held-out clash | 2.60 | 2.60 |
| Held-out leaps | 2.88 | 2.88 |
| Song clash | 4.5 | 4.5 |
| Song real leaps | 24 | 22 |
| Song Bass | 87/148 | 87/148 |
| Song sung class | 116/148 | 116/148 |
| Song notes | 1197 | 1197 |
| Hymn notes held | | 1 |
| Song notes held | | 2 |

Held-out hymns, frames before to after:

| Hymn | Frames | Held |
|---|---|---:|
| whiter-than-snow | 97.90 to 97.90 | 0 |
| it-is-well-with-my-soul | 92.10 to 92.10 | 0 |
| i-know-whom-i-have-believed | 91.00 to 91.20 | 1 |
| amazing-grace | 96.10 to 96.10 | 0 |
| savior-like-a-shepherd-lead-us | 91.50 to 91.50 | 0 |
| under-his-wings | 95.50 to 95.50 | 0 |
| the-lily-of-the-valley | 94.90 to 94.90 | 0 |
| pass-me-not-o-gentle-savior | 93.20 to 93.20 | 0 |

## Fires

Song:

- Bass slot 83, A2 to G3, held as A2. Destination duration 2 slots. Beat 41 pyin 44.83, loudest CQT class A.
- Bass slot 255, A2 to G3, held as A2. Beat 127 pyin 44.83, loudest CQT class A.

Hymn:

- i-know-whom-i-have-believed, Tenor slot 65, D#4 to C5, held as D#4. That hymn's frames rose 91.00 to 91.20.

After the song holds, Bass slots 255 and 256 both sit on A2, so the reverse leap G3 to A2 at slot 256 also disappears. The slot 83 hold covers slots 83-84; the following Bass G3 at slot 85 then leaps from A2, so that one leap moves rather than vanishing. Net real leaps 24 to 22.

Bass match and sung class stay 87/148 and 116/148 because those two scores read the downbeat of each heard beat. Beats 42 and 128 have no pyin median. The held G3 notes were off the pyin match on the destination start beat, and the downbeat Bass samples did not change.

## Verdict

**KEEP.** Held-out frames 94.03 to 94.05. Song clash stayed 4.5. Real leaps 24 to 22. Bass stayed 87/148. Sung class stayed 116/148. `v2.py` was not edited.
