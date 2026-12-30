# Studio leaps, eighths, and Lead=Baritone unisons

Date: 2026-12-24. Read-only diagnosis of `passed-studio.musicxml` and `passed-studio.json`.
No reconversion, no engine edit, no model search.

A real leap is the same definition as `PAGE-studio.md`: a consecutive move in one part, gap of at most two quarters, pitch change of 8 semitones or more. Tied notes are merged, so the score has 1205 notes. Cache decode used the existing `v2-cache.npz` activations and the studio `beat_seconds`. That decode matches the written sounding pitches in every slot. `share_rhythm` leaves pitch unchanged.

## 1. The 66 leaps, split by size

| part | sixth/seventh | octave | larger than octave | all leaps | immediately reversed |
|---|---:|---:|---:|---:|---:|
| Tenor | 5 | 2 | 0 | 7 | 0 |
| Lead | 8 | 1 | 0 | 9 | 0 |
| Baritone | 12 | 1 | 9 | 22 | 1 |
| Bass | 7 | 14 | 7 | 28 | 1 |
| all parts | 32 | 18 | 16 | 66 | 2 |

Sixth/seventh sizes: 16 minor sixths, 8 major sixths, 7 minor sevenths, 1 major seventh. All 14 Bass octaves are E2 ↔ E3. All 9 Baritone leaps larger than an octave, and 7 of the 7 Bass leaps larger than an octave, sit on those two lower parts. Tenor and Lead never leap past an octave.

Immediately reversed means the next written note in that part returns to the pitch before the leap. Only two leaps do that:

- Baritone m10: A3 → G#2 → A3, the G#2 lasting one eighth.
- Bass m47: E3 → E2 → E3.

Bass also walks E2 ↔ E3 more slowly. On 6 of 28 Bass leaps the next pitch change returns to the earlier E, after the new octave has already been held for a quarter or longer. Those are octave oscillations, and they are not one-note flickers. Lead’s G#3 → E4 at m15 returns at m15–16, three and a half beats later.

Most leap destinations are short: 51 of 66 destinations are eighth notes. The Viterbi path already contains the jumps. 39 of the 66 written leaps are a direct consecutive jump on that path. `share_rhythm` did not create any of the 66.

## 2. Why the page is eighth notes

`passed-studio.json` has a `beats` field on every note. Tied-merged counts:

| duration | JSON notes |
|---|---:|
| eighth (0.5) | 1008 |
| quarter (1.0) | 148 |
| longer than a quarter | 49 |
| all notes | 1205 |

1008 / 1205 = 83.7% eighths, 197 longer. Written MusicXML, before ties are merged, is the page-card figure: 1020 eighths, 180 quarters, 24 halves, 1224 notes, 83.3% eighths. Holds of a half or longer: 24.

The flood is already present before the shared-syllable rewrite.

| stage | notes | eighths | eighth share |
|---|---:|---:|---:|
| `notes_to_grid` only (`passed-v2b.json`) | 1055 | 800 | 75.8% |
| after `share_rhythm` (studio JSON) | 1205 | 1008 | 83.7% |

`notes_to_grid` writes a new note when the pitch changes, and also when the pitch holds but the onset at that half-beat is above 0.5. On this song those starts are 613 pitch changes, 344 same-pitch onset splits, and 98 first notes or notes after a gap. Same-pitch neighbours in the studio JSON: 514. Of the 1008 JSON eighths, 449 are same-pitch restarts and 554 start on a pitch change.

`share_rhythm` then splits a held pitch at each shared syllable attack and keeps the MIDI. It adds 150 notes (Tenor 52, Lead 40, Baritone 17, Bass 41) and raises the eighth count from 800 to 1008. That rewrite thickens an already eighth-heavy grid. The main cause is `notes_to_grid` writing a new note on pitch changes and on strong onsets.

## 3. Lead=Baritone unisons come from the model heads

On the written score, Lead and Baritone share a MIDI on 75 of 357 full-ensemble half-beats, 21.0% of full time. `notes_to_grid` and `share_rhythm` sounding pitches match, so the rewrite did not create these unisons. On every full-ensemble half-beat where the written Lead and Baritone agree, the Viterbi heads at the middle of that half-beat already hold that same MIDI.

Eight sampled beats, spread through the song. Beat 0 is the pickup. Measure = 1 + floor((beat − 1) / 4) after the pickup.

| beat | measure | written T / L / Bari / Bass | Viterbi heads | heads gave Lead and Baritone the same MIDI |
|---:|---:|---|---|---|
| 1.0 | 1 | B3 / G#3 / G#3 / E2 | 59, 56, 56, 40 | yes |
| 12.0 | 3 | B3 / F#3 / F#3 / F#2 | 59, 54, 54, 42 | yes |
| 50.0 | 13 | G#4 / B3 / B3 / E2 | 68, 59, 59, 40 | yes |
| 80.0 | 20 | E4 / A3 / A3 / E2 | 64, 57, 57, 40 | yes |
| 106.0 | 27 | F#4 / A3 / A3 / F#2 | 66, 57, 57, 42 | yes |
| 117.0 | 30 | G#3 / E3 / E3 / E2 | 56, 52, 52, 40 | yes |
| 189.0 | 48 | E4 / A3 / A3 / E3 | 64, 57, 57, 52 | yes |
| 195.0 | 49 | B3 / G#3 / G#3 / E2 | 59, 56, 56, 40 | yes |

On the raw Viterbi path, heads 1 and 2 choose the same MIDI on 239 of 786 slots (30.4%). Heads 0–3 print as Tenor, Lead, Baritone, Bass. Nothing later separates a doubled inner pair.

## 4. Smallest engine change, not implemented

PROPOSED: in `notes_to_grid`, when the next kept pitch leaps 8 or more semitones from the previous written note and that destination slot’s model `sure` is below 0.3, keep writing the previous pitch.

This does not train a new model, fold octaves, add a unison penalty, or rewrite rhythm. It only refuses a weak leap destination. Rechecked on 2026-12-24 from `v2-cache.npz`: at the destination half-beat middle, 19 of the 66 leap slots have `sure` below 0.3. The count moves with the slot chosen, so 19 is the figure to use. The change is still unimplemented.

Reject the change if any of these happen:

- held-out hymn frames fall below 93.0
- Passed All Sorrow real-leap count stays at 66
- studio clash rises above 4.5

A drop in held-out frames would mean the hold is flattening real hymn leaps. An unchanged leap count would mean the weak destinations are not the leaps the page is writing.
