# CLASS-15: remaining sung-class misses on the 15-leap score

Date: 2026-12-24. Diagnosis and freeze. Engine not edited. MP3 not reconverted. `v2.py` not edited.

Probe: `class15_diag.py`, `class15_inspect.py`, `class15_slots.py`, `class15_enum.py`  
Score: `passed-studio.json`, 1197 notes. Class 117/148. Bass 87/148. Real leaps 15. Clash 4.5. Held-out frames baseline 94.05.  
Voices: `explain_chord_probe.voices_from_json`.  
Pyin: `rank3_cover_probe.load_pyin` on `passed-studio.pyin.npz`. Song pyin is already MIDI (median 42.08). Sampled on JSON `beat_seconds`. Listen chroma lag is not applied.  
Class is scored at beat-start slot `i*2` against the rounded pyin median class on that beat. A heard beat is a beat whose pyin window has at least one voiced frame. A far miss is a class miss whose pyin median is more than 1.5 semitones from every written downbeat pitch. Measure uses pickup 1: beat 0 is the pickup, measure `n` starts at beat `1+(n-1)*4`.  
Illegal slots are half-beats where at least two parts sound and `v2.is_chord` is false.

## Recount

| | 16-leap join score | 15-leap studio score |
|---|---:|---:|
| Heard beats | 148 | 148 |
| Class hits | 117 | **117** |
| Class misses | 31 | **31** |
| Far misses | 20 | **20** |
| Near misses | 11 | 11 |
| Illegal half-beat slots | 19 | **19** |
| Real leaps | 16 | **15** |
| Bass | 87/148 | 87/148 |
| Clash | 4.5 | 4.5 |

The 31 class-miss beats are 7, 31, 35, 39, 40, 43, 44, 55, 59, 64, 67, 68, 79, 85, 91, 93, 104, 106, 107, 117, 125, 126, 145, 146, 150, 154, 167, 169, 170, 174, and 178.

The 20 far-miss beats are 7, 31, 39, 43, 55, 59, 79, 85, 91, 93, 104, 106, 107, 117, 125, 145, 146, 150, 169, and 170. Those are the same far-miss beats as CLASS-far.

The only note change from `passed-join.json` is Tenor slot 370, beat 185.0, C#5 to E4. Beat 185 is heard, sung E MIDI 39.98, and the downbeat writes E4 C#4 C#4 E2, so the sung class is already in the chord. The miss-beat set is unchanged. Tenor 185 did not alter any class-miss beat.

Beat 60.5, slot 121, still writes E4 B3 A2 F#2. Classes E F# A B. `v2.is_chord` is still false. The 19 illegal slots are the same slots as CLASH-16.

Remaining real leaps: Tenor beat 118.0; Baritone beats 60.5, 142.5, 146.0, and 170.0; Bass beats 42.5, 72.0, 77.5, 89.0, 134.0, 135.0, 158.0, 159.0, 185.5, and 192.0. The Tenor leap at beat 185.5 is gone.

Beats 40 and 126 still hear G against written F# and A. Beat 91 still hears F#2 against C#4 C#4 A3 A2. Beat 104 still hears E against B4 B3 B3 G#3, with E already on the offbeat. Those slots were not rewritten.

## Why one-part class rewrites still leave 15 leaps

A one-part downbeat rewrite of a remaining class miss still drops no real leap. Whole-note and slot rewrites were both checked. That matches CLASS-far on the unchanged miss beats.

Three remaining class misses sit on a leaping note:

| Beat | Sung | Downbeat | Leap |
|---:|---|---|---|
| 117 | B MIDI 47.18 | G#3 E3 E3 E2 | Tenor G#3@230 -> B4@236 |
| 146 | G# MIDI 44.38 | E4 B3 B2 B2 | Baritone G#3@291 -> B2@292 |
| 170 | G# MIDI 44.38 | E4 B3 B2 B2 | Baritone G#3@339 -> B2@340 |

On beat 117 the Tenor hold lasts slots 230-234. Tenor B3 keeps an octave leap to B4. Tenor B4 removes that leap and creates a new octave leap from the previous B3. Baritone B2 and Bass B2 put B in the chord and leave the Tenor leap in place. One-part therefore cannot put B on the page and drop the leap.

On beats 146 and 170, rewriting the leaping Baritone B2 to G#3 removes the incoming leap and creates a new leap from G#3 to the following A2. That is the same net-leap result as the rejected sung-class leap hold.

## Two-part leap-dropping class rewrites

A two-part whole-note rewrite can put the missing class on one part and move the leaping note to a pitch that drops the leap.

Beat 117, all legal, class 118/148, clash 4.5, leaps 15 to 14, no new class miss:

| Rewrite | Bass | Slot movement |
|---|---:|---:|
| Tenor G#3 to E4, Lead E3 to B3 | 87/148 | 75 |
| Tenor G#3 to E4, Baritone E3 to B2 | 87/148 | 70 |
| Tenor G#3 to E4, Bass E2 to B2 | 88/148 | 82 |

Tenor E4 is 4 semitones above the previous B3 and 7 semitones below the following B4, so the Tenor leap is gone and no new Tenor leap appears. Slots 230-234 stay in SATB order and a legal chord.

Beat 146 and beat 170 have the same shape. In-key whole-note rewrites that drop a leap move Baritone B2 to C#3 or E3 and put G# on another part. Baritone D3 and D#3 also drop the leap and were left out of the frozen rule because those pitches are outside E major. Lead G#3 plus Baritone C#3 on beat 146 does not drop the leap count: Lead E4@291 to G#3@292 is a new octave leap.

These rewrites are not a one-part CLASS-far rewrite, not the kept leaping-class rewrite, not the rejected two-part class rewrite, not a loudest-CQT cover, not a Lead-rest fill, not an agreement cover, not a rank 2-3 cover, and not an offbeat pull. The rejected two-part class rewrite fired on beat 31, where no leap drops. Beat 31 has no leaping downbeat note, so this rule does not fire there. Bass is not moved onto F#2 at beat 91. Off-key G is not written at beats 40 or 126.

## Frozen repair

On a heard beat, if the in-key sung class is missing from the written chord at the beat start, and a sounding note at that beat start is the source or destination of a real leap, try a two-part whole-note rewrite. Rewrite that leaping note to an in-range in-key pitch. Rewrite one other sounding part onto an in-range in-key pitch of the sung class. Keep the rewrite only when every slot of both notes stays in SATB order and a legal chord, neither rewrite creates a new real leap on that part, the sung class is in the downbeat chord, and the real-leap count falls. If more than one rewrite qualifies, take the one that drops the most leaps, then the smallest total semitone movement, then the earlier beat, then the lower leaping-part index, then the lower partner-part index. Apply one fire at a time.

Gates: held-out frames >= 94.05, clash <= 4.5, leaps < 15, Bass >= 87/148, class >= 117/148 and preferably rising.

Hymn path: `rank3_cover_probe.decode_current`, then the repair. Hymn pyin: `rank3_cover_probe.load_pyin`. Song path: `explain_chord_probe.voices_from_json`, then the repair. Song pyin: `rank3_cover_probe.load_pyin`.

The rule is frozen here before hymn scoring.

## Result

Scored after the freeze. Probe: `class15_repair_probe.py`. Hymn path: `rank3_cover_probe.decode_current`, then the repair. Song path: `explain_chord_probe.voices_from_json`, then the repair. Pyin: `rank3_cover_probe.load_pyin`.

| | Before | After |
|---|---:|---:|
| Held-out frames | 94.05 | **94.01** |
| Held-out part F1 | 90.31 | 90.25 |
| Held-out clash | 2.60 | 2.60 |
| Held-out leaps | 2.75 | 2.62 |
| Song clash | 4.5 | 4.5 |
| Song real leaps | 15 | 12 |
| Song Bass | 87/148 | 88/148 |
| Song sung class | 117/148 | 120/148 |
| Song notes | 1197 | 1197 |
| Hymn notes moved | | 1 |
| Song notes moved | | 3 |

Held-out hymns, frames before to after:

| Hymn | Frames | Moved |
|---|---|---:|
| whiter-than-snow | 97.90 to 97.90 | 0 |
| it-is-well-with-my-soul | 92.10 to 92.10 | 0 |
| i-know-whom-i-have-believed | 91.20 to 91.20 | 0 |
| amazing-grace | 96.10 to 96.10 | 0 |
| savior-like-a-shepherd-lead-us | 91.50 to 91.50 | 0 |
| under-his-wings | 95.50 to 95.50 | 0 |
| the-lily-of-the-valley | 94.90 to 94.60 | 1 |
| pass-me-not-o-gentle-savior | 93.20 to 93.20 | 0 |

Hymn fire: The Lily of the Valley beat 78, Bass A2 to C3 and Tenor F4 to G4, leaps 3 to 2. That hymn's frames fell 94.90 to 94.60.

Song fires: beat 146 Baritone B2 to C#3 and Bass B2 to G#2; beat 170 Baritone B2 to C#3 and Lead B3 to G#3; beat 117 Tenor G#3 to E4 and Baritone E3 to B2.

## Raw score lines

```
FROZEN: on a class-miss beat, rewrite a leaping downbeat note to an in-key pitch and rewrite one other sounding part onto the sung class, only when SATB, chord, and no new leap survive and real leaps fall.
GATES: holdout frames >= 94.05; song clash <= 4.5; real leaps must fall below 15; Bass >= 87/148; sung class >= 117/148
whiter-than-snow: frames 97.90->97.90 part 95.40->95.40 clash 0.0->0.0 leaps 3->3 moved 0
it-is-well-with-my-soul: frames 92.10->92.10 part 84.20->84.20 clash 2.5->2.5 leaps 4->4 moved 0
i-know-whom-i-have-believed: frames 91.20->91.20 part 86.80->86.80 clash 2.3->2.3 leaps 5->5 moved 0
amazing-grace: frames 96.10->96.10 part 88.60->88.60 clash 0.0->0.0 leaps 2->2 moved 0
savior-like-a-shepherd-lead-us: frames 91.50->91.50 part 91.30->91.30 clash 3.1->3.1 leaps 0->0 moved 0
under-his-wings: frames 95.50->95.50 part 94.40->94.40 clash 5.8->5.8 leaps 3->3 moved 0
the-lily-of-the-valley: frames 94.90->94.60 part 92.50->92.00 clash 1.6->1.6 leaps 3->2 moved 1
  beat 78 Bass A2->C3; Tenor F4->G4 leaps 3->2 move 5
pass-me-not-o-gentle-savior: frames 93.20->93.20 part 89.30->89.30 clash 5.5->5.5 leaps 2->2 moved 0
HOLDOUT frames 94.05->94.01 part 90.31->90.25 clash 2.60->2.60 leaps 2.75->2.62 moved 1
SONG clash 4.5->4.5 leaps 15->12 Bass 87/148->88/148 class 117/148->120/148 moved 3 notes 1197->1197
  beat 146 Baritone B2->C#3; Bass B2->G#2 leaps 15->14 move 8
  beat 170 Baritone B2->C#3; Lead B3->G#3 leaps 14->13 move 8
  beat 117 Tenor G#3->E4; Baritone E3->B2 leaps 13->12 move 70
GATES frames 94.01 clash 4.5 leaps 12 bass 88 class 120 leaps_fall True ADOPT=False
```

## Verdict

**REJECTED.** Song clash stayed 4.5, real leaps fell 15 to 12, Bass rose 87/148 to 88/148, and sung class rose 117/148 to 120/148. Held-out frames fell 94.05 to 94.01, so the frames gate failed. The rule was not adopted. `v2.py` was not edited. The MP3 was not reconverted. Current gates remain class 117/148, Bass 87/148, real leaps 15, clash 4.5, held-out frames 94.05.
