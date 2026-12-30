# TWO-PART-class: remaining class misses on the 19:40 score

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted. Model search not rerun.

Probe: `lab/out/audio-import-run/two_part_class_probe.py`  
Score: `passed-studio.json` (reconverted 2026-12-24 19:40, E major, 78 BPM, 4/4, pickup 1, male quartet, 1197 notes, engine v2)  
Caches: `v2-cache.npz`, `passed-studio.pyin.npz`, `vocals.wav`, `vocals.cqt.npz`  
pyin cache stores MIDI.

Heard beat: median voiced pyin MIDI in `[beat_seconds[i], beat_seconds[i+1])`, SR 22050 hop 512. Class cover: that pitch class appears in the written chord at the first half-beat. Current score: **116 / 148 = 78.4%**.

Decoder reproduced from cached activations with the current path: half-beat edges from `beat_seconds`, `v2.slot_obs`, `notes_to_grid`, `share_rhythm`, `hold_wide_baritone`, `give_missing_unison`, `follow_louder_bass`, `cover_tracked_class`, `reassign_explained_bass`. Copied from `rank3_cover_probe.decode_current`. Decoded voices match `passed-studio.json` exactly: clash 4.5, real leaps 24, Bass 87/148, class 116/148, 1197 notes.

## Why the 32 misses

Basic Pitch rank is the rank of the best MIDI bin of the tracked class in the **full beat** mean `note` activation (bins 21–108).

| Diagnosis | Count |
|---|---:|
| Class-miss beats | **32 / 148** |
| Tracked class in BP MIDI rank 1–4 | **19 / 32** |
| Tracked class in BP MIDI rank 5–8 | **6 / 32** |
| Tracked class in BP MIDI rank 9+ | **7 / 32** |
| Tracked class in BP class-max rank 1–4 | **20 / 32** |
| Tracked class in BP class-max rank 1 | **1 / 32** |
| Tracked class in key | **19 / 32** |
| Tracked class off key | **13 / 32** |
| A written part is silent at that half-beat | **7 / 32** |
| A legal 1-part place of the tracked class exists | **29 / 32** (silent fill **1 / 32**) |
| 1-part SATB+chord exists | **29 / 32** |
| 1-part SATB+chord only with a new sixth-or-wider leap | **0 / 32** |
| No 1-part SATB+chord | **3 / 32** |
| Previous half-beat already writes tracked class | **7 / 32** |
| Next half-beat already writes tracked class | **11 / 32** |
| One-slot hole (prev AND next write tracked class) | **5 / 32** |
| Second half-beat already writes tracked class | **11 / 32** |
| In-key miss with no legal 1-part place | **1 / 32** |
| Two-part rewrite exists on that beat | **1 / 1** |
| Two-part rewrite fires after the second-half gate | **1 / 32** |
| Bass already within 1.5 semitones of the tracked pitch | **12 / 32** |

The three beats with no legal 1-part place are m.8 beat 31 (hear F#, in key), m.10 beat 40 (hear G, off key), and m.32 beat 126 (hear G, off key). The preferred two-part rewrite can fire, so it was frozen. It is not a tracked-class cover, not a hole fill, and not a threshold retune of a rejected probe.

The one firing beat is m.8, t=25.14 s: page rest / G#3 / E3 / E2, hear F#2. Cheapest legal rewrite that also holds on the second half-beat: Baritone E3 to F#3 and Bass E2 to D#2. Bass is 1.98 semitones from the tracked F#2, so the 1.5-semitone Bass lock does not apply. The second half-beat writes rest / rest / B2 / E2; the same two MIDI pitches stay a legal in-key chord there.

## Repair: two-part class rewrite

Frozen after the counts above, before scoring.

On the first half-beat of a heard beat, if the sung class is in key, missing from the written chord, and no legal 1-part place exists OR the only 1-part places would create a new leap of a sixth or wider, try moving two sounding parts so the sung class enters, every sounding pitch stays in the key, `is_chord` holds, SATB order holds, and neither moved part takes a new leap of a sixth or wider. Do not move Bass off a pitch that already matches the tracked bass within 1.5 semitones. Apply only on that first half-beat, and only if the same two parts taking the same two MIDI pitches is legal on the second half-beat, or the second half-beat already contains the class. Among legal rewrites, take the smallest total semitone movement, then the lower part indices, then the lower MIDI numbers.

A legal 1-part place means some in-range MIDI of the sung class keeps SATB order, a chord, and no new sixth-or-wider leap.

## Gates, frozen before measuring

- Held-out hymn frames stay at or above **94.03**
- Song clash stays at or below **4.5**
- Real leaps must **fall below 24** to adopt, and must not rise
- Bass match must not fall below **87 / 148**
- Sung class must rise above **116 / 148**
- A class-only gain that leaves leaps unchanged is not adopted

Holdout hymns: the 8 in `dev-cache/` whose names are not `to-god-be-the-glory`, `christ-arose`, `the-comforter-has-come`, `more-love-to-thee`. Decoded from cached activations with the current half-beat engine, then the same rewrite using each hymn’s cached `pyin.npz`.

## Song, before → after

| Metric | Before | After |
|---|---:|---:|
| Sung pitch class in the written chord | **116 / 148 = 78.4%** | **117 / 148 = 79.1%** |
| Bass match within 1.5 semitones | **87 / 148** | **87 / 148** |
| Real leaps (8+ st, gap ≤ 2 quarters) | **24** | **24** |
| Clash (not a chord %) | **4.5** | **4.5** |
| Beats rewritten / notes | — | 1 / 1197 → 1200 |

The one song fire is beat 31: Baritone 52 to 54, Bass 40 to 39.

## Held-out hymns

Eight holdout fixtures. Means:

| Metric | Before | After |
|---|---:|---:|
| Frames | **94.03** | **93.49** |
| Part F1 | 90.26 | 89.08 |
| Clash | 2.60 | 2.60 |
| Real leaps | 2.88 | 2.88 |

Hymn beats rewritten: 14. Whiter Than Snow 6 (frames 97.90 → 95.90), Savior Like a Shepherd 2, The Lily of the Valley 2, It Is Well / I Know Whom I Have Believed / Amazing Grace / Under His Wings 1 each, Pass Me Not 0.

## Verdict

**REJECT.** Do not put this in the engine. Gates that decided it: **held-out frames 93.49, dropped below 94.03**, and **real leaps stayed 24, did not fall below 24**. Clash, Bass, and class passed. The song class cover rose by the one m.8 rewrite; the same two-part rewrite walks six of the eight holdout hymns off the page, and song leaps stay 24.
