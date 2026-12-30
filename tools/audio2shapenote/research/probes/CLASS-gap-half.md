# CLASS-gap-half: remaining class misses on the 19:40 score

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted. Model search not rerun.

Probe: `lab/out/audio-import-run/class_gap_half_probe.py`  
Score: `passed-studio.json` (reconverted 2026-12-24 19:40, E major, 78 BPM, 4/4, pickup 1, male quartet, 1197 notes, engine v2)  
Caches: `v2-cache.npz`, `passed-studio.pyin.npz`, `vocals.wav`, `vocals.cqt.npz`  
pyin cache stores MIDI. `CLASS-gap.md` (18:32, 1209 notes, 114/148) is stale.

Heard beat: median voiced pyin MIDI in `[beat_seconds[i], beat_seconds[i+1])`, SR 22050 hop 512. Class cover: that pitch class appears in the written chord at the first half-beat. Current score: **116 / 148 = 78.4%**.

Decoder now: half-beat edges, `notes_to_grid`, `share_rhythm`, `hold_wide_baritone`, `give_missing_unison`, `follow_louder_bass`, `cover_tracked_class`, `reassign_explained_bass`. `cover_tracked_class` only writes a missing in-key class when that class is Basic Pitch’s strongest class on the beat (floor 0.25).

## Why the 32 misses

Basic Pitch rank is the rank of the best MIDI bin of the tracked class in the **full beat** mean `note` activation (bins 21–108).

| Diagnosis | Count |
|---|---:|
| Class-miss beats | **32 / 148** |
| Tracked class in BP MIDI rank 1–4 | **19 / 32** |
| Tracked class in BP MIDI rank 5–8 | **6 / 32** |
| Tracked class in BP MIDI rank 9+ | **7 / 32** |
| Tracked class in BP class-max rank 1–4 | **20 / 32** |
| Tracked class in BP class-max rank 1 (already `cover_tracked_class`) | **1 / 32** |
| Tracked class in key | **19 / 32** |
| A written part is silent at that half-beat | **7 / 32** |
| A legal 1-part place of the tracked class exists | **29 / 32** (silent fill **1 / 32**) |
| No legal part (SATB / chord / leap) | **3 / 32** |
| Of those 3, SATB involved | **2** |
| Of those 3, leap involved | **0** |
| Of those 3, chord involved | **3** |
| Previous half-beat already writes tracked class | **7 / 32** |
| Next half-beat already writes tracked class | **11 / 32** |
| One-slot hole (prev AND next write tracked class) | **5 / 32** (all 5 legal with neighbor MIDI) |
| Misses in measures 23 or 26 | **2 / 32** |

Cheapest legal part when one exists: Baritone 10, Bass 9, Lead 5, Tenor 5.

### What that means

`cover_tracked_class` is almost exhausted: only **1 / 32** remaining misses have the tracked class as Basic Pitch’s strongest class, and that beat (m.8, t=25.14 s, hear F#, page rest / G#3 / E3 / E2) has no legal 1-part place. The other 31 misses are rank 2 or worse, so the rank-1 gate never fires.

A 1-part insert of the tracked class is legal on **29 / 32**. The three blocked beats fail `is_chord` (two also fail SATB). Thirteen of the 32 tracked classes are out of key; putting those on the page would be a clash risk.

Measures 23 and 26 still miss the sung class completely:

| Measure | Beat | t | Heard | Written | BP MIDI rank | Legal 1-part | Silent | Hole |
|---|---:|---:|---|---|---:|---|---|---|
| 23 | 91 | 71.29 s | F# | C#4 C#4 A3 A2 | 6 | Baritone→F#3 | no | no |
| 26 | 104 | 81.29 s | E | B4 B3 B3 G#3 | 4 | Bass→E3 | no | yes |

m.23 is a different chord (A / C#) while the tracker hears F#. m.26 is a one-slot hole: neighbors already write E, the downbeat writes B / G#.

## Repair: one-slot class-hole fill

Frozen after the counts above, before scoring. Not on the rejected list in `LOOP.md`. Not a tracked-class cover variant, Viterbi coverage bonus, strongest-absent class, insert-only chroma, or audio lock.

On each half-beat that is not a full rest, take the pyin median class of the full beat. If that class is in the key, missing from the written chord, and **already written on both the previous and next half-beats**, copy the previous MIDI of that class onto one legal part. Prefer the same part that held it; a silent part may take it. SATB order, a remaining chord, and no new sixth-or-wider leap are required. MIDI comes from the neighboring written note, not from a Basic Pitch rank.

This only restores a class the page already writes on both sides of a one-slot hole. It does not follow pyin onto a new chord.

## Gates, frozen before measuring

- Held-out hymn frames stay ≥ 93.0 and should not drop below **94.03**
- Song clash stays ≤ **4.5**
- Real leaps do not rise above **24**
- Bass match does not fall below **87 / 148**
- Sung class in the written chord must rise above **116 / 148**

Holdout hymns: the 8 in `dev-cache/` whose names are not `to-god-be-the-glory`, `christ-arose`, `the-comforter-has-come`, `more-love-to-thee`. Decoded from cached activations with the current half-beat engine (`notes_to_grid` through `follow_louder_bass`). `cover_tracked_class` and `reassign_explained_bass` did not move those hymns.

## Song, before → after

| Metric | Before | After |
|---|---:|---:|
| Sung pitch class in the written chord | **116 / 148 = 78.4%** | **121 / 148 = 81.8%** |
| Bass match within 1.5 semitones | **87 / 148** | **87 / 148** |
| Real leaps (8+ st, gap ≤ 2 quarters) | **24** | **24** |
| Clash (not a chord %) | **4.5** | **4.5** |
| Slots moved / silent fills / notes | — | 8 / 0 / 1197 → 1198 |

## Held-out hymns

Eight holdout fixtures, decoded from cached activations, then the same rewrite using each hymn’s cached `pyin.npz`. Means:

| Metric | Before | After |
|---|---:|---:|
| Frames | **94.03** | **93.94** |
| Part F1 | 90.29 | 90.10 |
| Clash | 2.60 | 2.60 |
| Real leaps | 2.88 | 2.88 |

Hymn fills were 0. Moves: Whiter Than Snow 1, I Know Whom I Have Believed 2, Savior Like a Shepherd 1. Worst drop: I Know Whom I Have Believed 91.00 → 90.60.

## Verdict

**REJECT.** Do not put this in the engine. Gate that decided it: **held-out frames 93.94, dropped below 94.03**. Clash, leaps, Bass, and class all passed. The song class cover rose because five first-half holes (including m.26) took the neighbor MIDI; the same follow-pyin hole fill walks three hymns off the page.

The diagnosis still stands: Basic Pitch already has the tracked class in MIDI rank 1–4 on 19 of the 32 misses, and a legal 1-part place exists on 29 of 32. Rank-1 cover cannot take them. Measures 23 and 26 still miss; only m.26 is a one-slot hole.
