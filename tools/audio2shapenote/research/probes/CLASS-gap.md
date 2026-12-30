# CLASS-gap: why the decoder drops a heard class

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted. Model search not rerun.

Probe: `lab/out/audio-import-run/class_gap_probe.py`  
Score: `passed-studio.json` (reconverted 2026-12-24 18:32, E major, 78 BPM, 4/4, pickup 1, 1209 notes)  
Caches: `v2-cache.npz`, `passed-studio.pyin.npz`, `vocals.wav`

Heard beat: median voiced pyin MIDI in `[beat_seconds[i], beat_seconds[i+1])`, SR 22050 hop 512. Class cover: that pitch class appears in the written chord at the first half-beat. Current score: **114 / 148 = 77.0%**.

The repair aims at the **tracked pyin median class**, not the strongest absent Basic Pitch class. It is not doubled-part class repair, insert-only chroma cover, `give_missing_unison`, keep-weak heads, or audio lock.

## Why the 34 misses

Basic Pitch rank is the rank of the best MIDI bin of the tracked class in the **full beat** mean `note` activation (bins 21–108). That ranking puts the sung class in the top-8 MIDI bins on **141 / 148** beats, matching the measured gap. Viterbi uses a different window: `slot_obs` on 0.2 s slots, top-12 MIDI candidates, then a chord-aware path, then heads below 0.1 are dropped.

| Diagnosis | Count |
|---|---:|
| Class-miss beats | **34 / 148** |
| Tracked class in BP MIDI rank 1–4 | **21 / 34** |
| Tracked class in BP MIDI rank 5–8 | **6 / 34** |
| Tracked class in BP MIDI rank 9+ | **7 / 34** |
| Tracked class in BP class-max rank 1–4 | **21 / 34** |
| Tracked class in Viterbi top-12 candidates at the half-beat | **18 / 34** |
| Tracked class in the Viterbi chosen path | **2 / 34** |
| Tracked class in surviving heads (`sure >= 0.1`) | **0 / 34** |
| A written part is silent at that half-beat | **10 / 34** |
| Any Viterbi head below the 0.1 threshold | **14 / 34** |
| Threshold dropped a head that had the tracked class | **2 / 34** |
| A legal 1-part place of the tracked class exists | **20 / 34** (silent fill **3 / 34**) |
| No legal part (SATB / chord / leap) | **14 / 34** |
| Of those 14, SATB involved | **14** |
| Of those 14, leap involved | **14** |
| Of those 14, chord involved | **10** |
| Written classes ⊆ pitch classes of BP’s top-8 MIDI bins | **24 / 34** |
| Page is a different BP-supported chord (written ⊆ top-8, tracked also in top-8) | **17 / 34** |

Cheapest legal part when one exists: Baritone 7, Bass 6, Lead 4, Tenor 3.

### What that means

The decoder almost never *hears then drops* the tracked class. On **32 / 34** misses the Viterbi path does not contain it. On **16 / 34** the 0.2 s top-12 candidate list does not contain it either, even though the full-beat Basic Pitch top-8 often does. The 0.2 s candidate prune and the clash/leap path cost are the drop. Thresholding a head that already had the class accounts for only **2 / 34**.

A 1-part insert of the tracked class is legal on **20 / 34**. The other 14 are blocked by SATB order and a new sixth-or-wider leap together; 10 of those also fail `is_chord`. On **17 / 34** the page already writes a chord whose classes sit inside Basic Pitch’s strong bins — a *different* chord than the tracker, which is why “strongest absent class” put C# on beat 4 while the tracker hears E.

Beat 4 (t = 4.37 s): page `F#4 A3 F#3 F#2`, tracker E, BP MIDI rank of E is **4**, E is **not** in the 0.2 s top-12 candidates, Tenor→E4 is a legal 1-part place. The strongest absent class on that beat is not E. That is the failure mode of the rejected strongest-absent repair.

## Repair: tracked-class cover

Frozen after the counts above.

On each half-beat that is not a full rest, take the pyin median class of the full beat. If that class is in the key, missing from the written chord, and among Basic Pitch’s top-8 MIDI bins on that beat, give it to one part. Prefer filling a silent part; otherwise replace the cheapest legal part. MIDI is the strongest Basic Pitch bin of that class inside the part range. SATB order, a remaining chord, and no new sixth-or-wider leap are required.

This follows the tracker’s class even when another absent class is stronger. It does not require a doubled part. It does not use CQT chroma. It does not lower the rest threshold.

## Song, before → after

| Metric | Before | After |
|---|---:|---:|
| Sung pitch class in the written chord | **114 / 148 = 77.0%** | **127 / 148 = 85.8%** |
| Bass match within 1.5 semitones | **85 / 148** | **87 / 148** |
| Real leaps (8+ st, gap ≤ 2 quarters) | **63** | **63** |
| Clash (not a chord %) | **4.0** | **3.5** |
| Slots moved / silent fills / notes | — | 35 / 3 / 1209 → 1218 |

## Held-out hymns

Eight holdout fixtures, decoded from cached activations with the current engine, then the same rewrite using each hymn’s cached `pyin.npz`. Means:

| Metric | Before | After |
|---|---:|---:|
| Frames | **93.7** | **92.8** |
| Part F1 | 89.9 | 88.5 |
| Clash | 2.6 | 2.5 |
| Real leaps | 3.2 | 3.2 |

Hymn fills were 0. Every hymn move replaced a sounding note. Worst drops: It Is Well 93.8 → 92.1 (10 moves), Whiter Than Snow 96.2 → 94.8 (9 moves). pyin on those mixes is not SATB truth, so inserting its class walks the decoded hymn off the page.

## Gates

- Held-out frames stay at 93.7: **92.8, fail**
- Song clash ≤ 4.5: **3.5, pass**
- Real leaps do not rise above 63: **63, pass**
- Bass match does not fall below 85/148: **87/148, pass**
- Sung class in the written chord rises above 114/148: **127/148, pass**

## Verdict

**REJECT.** Do not put this in the engine. Frames dropped. The song class cover rose because the repair follows pyin; the same follow-pyin move is what costs hymn frames.

The diagnosis still stands: Basic Pitch already has the tracked class on most of the 34 misses, and the decoder drops it because the 0.2 s Viterbi candidates and path do not keep it, not because the 0.1 threshold wipes a head that had it.
