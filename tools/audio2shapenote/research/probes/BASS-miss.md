# Bass miss classification and one new repair

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted. No models downloaded.

Probe: `lab/out/audio-import-run/bass_miss_probe.py`  
Score: `passed-studio.json` (E major, 78 BPM, 4/4, pickup 1, 1209 notes)  
Caches: `vocals.wav` / `vocals.cqt.npz`, `v2-cache.npz`, `passed-studio.pyin.npz`

Heard beat: median voiced pyin MIDI in `[beat_seconds[i], beat_seconds[i+1])`, SR 22050 hop 512. Bass match: written Bass sounding and `|sung - written| <= 1.5`. Current score: **85 / 148**.

pyin is a weak Bass judge on this recording. It is used only to name the 63 misses and to score the Bass-match gate. The repair does not move Bass onto the tracked pitch.

A first repair, Bass class-doubling triad fill, already failed: 21 Bass moves, leaps stayed 63, Bass stayed 85/148. This file measures a different repair.

## 1. Distance classes

63 misses of 148 heard beats.

| Class | Rule | Count |
|---|---|---:|
| Octave | same pitch class, distance 9–15 st | **10** |
| Neighbour | distance 2–4 st | **17** |
| Other | remaining pitch disagreements | **35** |
| No Bass | no written Bass sounding | **1** |

Finer split of the 63: 5 near-misses (1.5–2 st), 10 at 2–3 st, 10 at 3–5 st, 27 farther or different-class, 10 octaves, 1 with no Bass. Neighbour here is the 2–4 st rule from `BASS-studio.md` (18 on the earlier 64-miss score).

## 2. Flags on each miss

Thin chord: the four sounding parts have at most two pitch classes. Bass is a chord tone of that thin chord when Bass is sounding, its class is in the set, and `v2.is_chord` still holds. Basic Pitch “hears” the tracked pitch when mean `note` activation in the beat window at `round(sung)` is at least 0.25 (MIDI bins 21–108). Another part “sings the tracked pitch” when Tenor, Lead, or Baritone is within 1.5 st of sung.

| Flag | Count |
|---|---:|
| Another written part sings the tracked pitch (within 1.5 st) | **7 / 63** |
| Another written part has the tracked pitch class (any octave) | **39 / 63** |
| Basic Pitch hears the tracked pitch (mean ≥ 0.25) | **22 / 63** |
| Written Bass CQT fundamental louder than tracked | **45 / 63** |
| Sounding chord thin (≤ 2 pitch classes) | **19 / 63** |
| Written Bass is a chord tone of that thin chord | **18 / 63** |
| Upper three parts thin | **34 / 63** |
| Bass is a chord tone of the upper-part chord | **60 / 63** |
| Bass pitch class already in an upper part | **41 / 63** |
| Thin-tone and Bass class already upper | **15 / 63** |
| Not other-sings and Basic Pitch does not hear tracked | **40 / 63** |

### Three-flag cross

| Other part sings tracked | BP hears tracked | Bass chord tone of thin chord | Count |
|---|---|---|---:|
| yes | yes | yes | 4 |
| yes | yes | no | 2 |
| yes | no | yes | 0 |
| yes | no | no | 1 |
| no | yes | yes | 4 |
| no | yes | no | 12 |
| no | no | yes | 10 |
| no | no | no | **30** |

Largest bucket: **30 / 63**. pyin tracked a pitch no other part is singing, Basic Pitch does not hear it, and the written chord is already a full (3+ class) chord. On those beats the page should not follow pyin.

By distance class:

| Class | n | Other sings | BP hears | Thin-tone | Bass louder |
|---|---:|---:|---:|---:|---:|
| Octave | 10 | 2 | 6 | 3 | 8 |
| Neighbour | 17 | 2 | 6 | 8 | 11 |
| Other | 35 | 3 | 10 | 7 | 26 |
| No Bass | 1 | 0 | 0 | 0 | 0 |

High Bass notes (MIDI > G3) are often MIDI unisons with Baritone (A3/B3/G#3). After subtracting the upper three harmonic templates from the CQT, residual energy at those unison pitches is ~0, so the high note is the upper singer. That is the opening this repair uses. The 10 E2↔E3 octave misses stay out: those destinations sit at or below G3.

## 3. Repair: Bass explained-unison wide-leap reassignment

Not on the rejected list. Frozen before scoring.

When Bass leaps 13 or more semitones (larger than an octave) onto a pitch above G3, and that destination is a MIDI unison with an upper part or its CQT residual after subtracting the upper templates is at most 0.25 of the raw bin, reassign Bass in E2–G3. Prefer the previous Bass pitch if it still chords and stays SATB. Else take the nearest in-key chord tone within a fifth of previous (no Basic Pitch floor on that near set). Farther candidates need residual ≥ 0.10 or Basic Pitch ≥ 0.20. Consecutive notes above G3 keep that replacement while chord and order survive.

This uses CQT residual plus Basic Pitch. It does not follow pyin. It does not fold E2↔E3 octaves. It is not a whole-line Bass rewrite, louder-fundamental leap hold, leap-destination harmonic pick, `follow_louder_bass`, unison split, or the rejected triad fill.

Moved 4 song notes: slot 250 A3→F#2, slots 311/313/314 B3/A3/G#3→E2. Hymns moved 0.

## 4. Song, before → after

| Metric | Before | After |
|---|---:|---:|
| Held-out hymn frames | **93.7** | **93.7** |
| Part F1 | 89.9 | 89.9 |
| Song clash (not a chord %) | **4.0** | **3.7** |
| Real leaps (8+ st, gap ≤ 2 quarters) | **63** | **61** |
| Bass match within 1.5 st | **85 / 148** | **87 / 148** |
| Sung class in written chord | **114 / 148** | **114 / 148** |
| Notes | 1209 | 1209 |
| Bass notes moved | — | 4 |

## 5. Held-out hymns

Eight holdout fixtures, decoded from cached activations with the current engine (`hold_wide_baritone`, `give_missing_unison`, `follow_louder_bass`), then the same Bass repair. The repair moved **0** hymn slots. Means:

| Metric | Before | After |
|---|---:|---:|
| Frames | **93.7** | **93.7** |
| Part F1 | 89.9 | 89.9 |
| Clash | 2.6 | 2.6 |
| Real leaps | 3.2 | 3.2 |

Per hymn, frames were unchanged: Whiter Than Snow 96.2, It Is Well 93.8, I Know Whom 91.0, Amazing Grace 95.3, Savior Like a Shepherd 90.1, Under His Wings 94.2, Lily of the Valley 95.2, Pass Me Not 93.6.

## 6. Gates

- Held-out frames ≥ 93.0 and at baseline 93.7: **93.7, no drop, pass**
- Song clash ≤ 4.5: **3.7, pass**
- Real leaps fall below 63: **63 → 61, pass**
- Bass match does not fall below 85/148: **87/148, pass**

## Verdict

**KEEP.** Do not put it in the engine in this pass (probe only, as requested). The repair is ready: hymns did not move, song leaps fell 63 to 61, clash 4.0 to 3.7, Bass match 85/148 to 87/148, sung class stayed 114/148.

The 30-miss bucket is still open. pyin still tracks a pitch Basic Pitch does not hear, on a chord that already has three classes. This repair only touched four high unison notes after a wider-than-octave leap. The 10 E2↔E3 octave misses and the unexplained G#3 spikes at slots 77 and 296 stayed put on purpose.
