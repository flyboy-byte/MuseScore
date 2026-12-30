# Eighth-note share: Passed All Sorrow against held-out hymns

Date: 2026-12-24 22:50 MST. Diagnosis only. Engine not edited. Song not reconverted. `passed-studio.json` unchanged and still identical to `passed-octave.json`. Nothing committed. Model search not rerun. Onset merge not adopted.

Probe: `hymn_eighth_probe.py`. Log: `hymn-eighth.log`.
Score: `passed-studio.json`. 1199 notes.
Decoder: `rank3_cover_probe.decode_current`. `explain_chord_probe.decode_cached` was not used.
Hymn pyin: `rank3_cover_probe.load_pyin` on `dev-cache/<name>/pyin.npz`.
Held-out hymns: the eight `split == holdout` entries in `dev_leap_check.HYMNS`.

GAPS.md G-17 recorded 999/1199 eighth notes and 579/1195 consecutive same-voice same-pitch pairs on the song, and said that audit did not measure a real hymn page. This pass measures those two shares on the song, on each held-out hymn decode, and on each held-out hymn truth score.

## What an eighth is

- Song JSON: `beats == 0.5` is one half-beat slot. `voices_from_json` maps that to `du == 1`.
- Hymn decode: `decode_current` returns `(start_slot, duration_slots, midi)`. Duration 1 is one half-beat slot.
- Consecutive same-voice pairs: notes of one voice in start order, including pairs with a rest between them. Song pairs are 1199 - 4 = 1195.

## Truth durations are not stored as half-beat slots

`dev_leap_check.truth_notes` returns seconds: `(part, start_sec, end_sec, midi)`. Those seconds come from `music.parse_abc`, whose note durations are quarter-note beats, plus a 0.5 s lead-in.

To count the same shares, each truth duration was converted back with the hymn bpm: `duration_beats = (end_sec - start_sec) / (60 / bpm)`, then `duration_slots = duration_beats * 2`. A truth eighth is 0.5 quarter-note beats, which is 1 half-beat slot after that conversion.

Six of the eight truth pages land on integer half-beat slots. Two do not:

- The Lily of the Valley has 4 notes of 0.5 slot (sixteenths).
- Pass Me Not has 24 notes of 0.5 slot and 24 notes of 1.5 slots.

Those shorter or dotted values were counted as written. They were not rounded onto the half-beat grid. Decode durations are integer slots.

## Song

| | Count | Share |
|---|---:|---:|
| Notes | 1199 | |
| Duration 1 half-beat slot | 999/1199 | **83.32%** |
| Consecutive same-voice pairs that repeat the same pitch | 579/1195 | 48.45% |

Song duration slots: 1: 999, 2: 152, 3: 20, 4: 8, 5: 7, 6: 11, 10: 2.

## Held-out hymn decode

| Hymn | Notes | 1-slot notes | Eighth share | Same-pitch pairs |
|---|---:|---:|---:|---:|
| Whiter Than Snow | 266 | 43/266 | 16.17% | 118/262 (45.04%) |
| It Is Well with My Soul | 261 | 49/261 | 18.77% | 111/257 (43.19%) |
| I Know Whom I Have Believed | 288 | 162/288 | 56.25% | 153/284 (53.87%) |
| Amazing Grace | 146 | 52/146 | 35.62% | 57/142 (40.14%) |
| Savior, Like a Shepherd Lead Us | 260 | 122/260 | 46.92% | 119/256 (46.48%) |
| Under His Wings | 313 | 28/313 | 8.95% | 141/309 (45.63%) |
| The Lily of the Valley | 394 | 190/394 | 48.22% | 184/390 (47.18%) |
| Pass Me Not, O Gentle Savior | 201 | 76/201 | 37.81% | 72/197 (36.55%) |
| **Pooled** | **2129** | **722/2129** | **33.91%** | **955/2097 (45.54%)** |

Decode eighth-share range: **8.95% to 56.25%**. Same-pitch range: 36.55% to 53.87%.

## Held-out hymn truth

| Hymn | Meter | Notes | 1-slot notes | Eighth share | Same-pitch pairs |
|---|---|---:|---:|---:|---:|
| Whiter Than Snow | 3/4 | 258 | 28/258 | 10.85% | 116/254 (45.67%) |
| It Is Well with My Soul | 4/4 | 219 | 12/219 | 5.48% | 88/215 (40.93%) |
| I Know Whom I Have Believed | 4/4 | 265 | 118/265 | 44.53% | 135/261 (51.72%) |
| Amazing Grace | 3/4 | 127 | 25/127 | 19.69% | 38/123 (30.89%) |
| Savior, Like a Shepherd Lead Us | 4/4 | 248 | 116/248 | 46.77% | 110/244 (45.08%) |
| Under His Wings | 6/4 | 297 | 8/297 | 2.69% | 128/293 (43.69%) |
| The Lily of the Valley | 6/8 | 391 | 183/391 | 46.80% | 183/387 (47.29%) |
| Pass Me Not, O Gentle Savior | 4/4 | 193 | 25/193 | 12.95% | 66/189 (34.92%) |
| **Pooled** | | **1998** | **515/1998** | **25.78%** | **864/1966 (43.95%)** |

Truth eighth-share range: **2.69% to 46.80%**. Same-pitch range: 30.89% to 51.72%.

## Comparison

The song page is outside both hymn ranges on eighth notes.

- Song eighth share 83.32% is above every held-out decode. The highest decode is I Know Whom I Have Believed at 56.25%.
- Song eighth share 83.32% is above every held-out truth page. The highest truth page is The Lily of the Valley at 46.80%.
- Pooled decode eighths are 33.91%. Pooled truth eighths are 25.78%.

The same-pitch share is not outside the hymn range. Song 48.45% sits inside the decode range 36.55% to 53.87% and inside the truth range 30.89% to 51.72%. Printed hymns already repeat a pitch on a large share of consecutive same-voice pairs.

The decoder writes more eighths than the printed page on every held-out hymn, and the song is still far above those decoded pages.

## Pyin cache note

`load_pyin` converts a cache whose finite median is above 80. Seven holdout caches converted from Hz to MIDI. Savior, Like a Shepherd Lead Us has raw median 78.12 and values from 70.41 to 157.14, so the cache is Hz and `load_pyin` left it unconverted. This eighth-note count does not use pyin. `decode_current` recomputes pyin from the hymn wav.

## Not done

No engine edit. No song reconversion. No change to `passed-studio.json`. No onset merge. No model search.
