# Overnight run `20261128-024138`

Updated 2026-11-28 08:38 · phase: finished · engine a7e3a8ebb113 (git e45e3ec+changes) · 74601 jobs ok, 0 failed · peak worker 733 MB
All audio except the real recording is synthetic singers: read percentages as an upper bound.
Conditions: choir = mixed hymn as printed · quartet = same, voiced for men · rough = quartet with loose timing, out-of-tune singers, changing vowels, bigger room, wandering tempo.
`forced` = the engine is told the choir type and 4 parts; `auto` = it decides.

## Baseline (default settings, all songs)

| condition | mode | songs | note+part | note | frames | type ok | 4 parts | key | meter | tempo | non-chord | all sounding |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| choir | auto | 253 | 66.7 | 82.7 | 61.6 | 26.5 | 91.3 | 88.1 | 90.4 | 87.4 | 9.9 | 55.5 |
| choir | forced | 253 | 70.0 | 82.8 | 64.8 | 100.0 | 100.0 | 88.1 | 90.8 | 87.4 | 10.4 | 52.0 |
| quartet | auto | 253 | 51.9 | 82.9 | 48.1 | 100.0 | 93.3 | 85.4 | 91.6 | 87.0 | 10.0 | 54.5 |
| quartet | forced | 253 | 52.7 | 82.9 | 49.0 | 100.0 | 100.0 | 85.4 | 91.6 | 87.0 | 10.5 | 51.1 |
| rough | auto | 253 | 54.2 | 83.2 | 50.3 | 98.8 | 96.0 | 84.6 | 80.3 | 74.7 | 9.3 | 60.8 |
| rough | forced | 253 | 54.9 | 83.3 | 51.1 | 100.0 | 100.0 | 85.0 | 79.9 | 74.3 | 9.5 | 58.8 |

## Where notes are lost (forced mode, default settings)
covered = share of true note-time still present at the right pitch; onsets = true note starts found; precise = share of the engine's note-time that is true.

| condition | after stage | covered | onsets | precise | covered by part (top to bass) |
|---|---|---|---|---|---|
| choir | detected | 94.4 | 96.8 | 79.8 | 96.4 / 91.4 / 90.8 / 98.9 |
| choir | merged | 94.4 | 96.1 | 79.7 | 96.5 / 91.5 / 90.9 / 98.9 |
| choir | slivers | 94.3 | 95.5 | 80.5 | 96.4 / 91.2 / 90.6 / 98.9 |
| choir | silence | 94.3 | 95.5 | 80.5 | 96.4 / 91.2 / 90.6 / 98.9 |
| choir | overtones | 79.8 | 81.2 | 91.2 | 73.0 / 67.1 / 80.1 / 98.9 |
| choir | range | 79.7 | 81.1 | 91.3 | 73.0 / 67.1 / 80.1 / 98.8 |
| choir | final | 80.1 | 79.7 | 88.1 | 72.6 / 68.1 / 81.1 / 98.7 |
| quartet | detected | 96.0 | 98.0 | 79.0 | 96.6 / 93.8 / 95.0 / 98.6 |
| quartet | merged | 96.0 | 96.8 | 78.8 | 96.7 / 93.9 / 95.0 / 98.6 |
| quartet | slivers | 95.9 | 96.5 | 79.8 | 96.5 / 93.7 / 94.9 / 98.6 |
| quartet | silence | 95.9 | 96.5 | 79.8 | 96.5 / 93.7 / 94.9 / 98.6 |
| quartet | overtones | 85.3 | 86.2 | 91.9 | 74.4 / 85.5 / 82.7 / 98.6 |
| quartet | range | 85.3 | 86.2 | 92.2 | 74.4 / 85.5 / 82.7 / 98.6 |
| quartet | final | 85.7 | 85.2 | 88.5 | 74.9 / 85.8 / 83.7 / 98.4 |
| rough | detected | 94.3 | 96.3 | 81.7 | 95.1 / 92.4 / 93.5 / 96.4 |
| rough | merged | 94.4 | 91.7 | 81.6 | 95.2 / 92.4 / 93.6 / 96.4 |
| rough | slivers | 94.2 | 91.3 | 82.3 | 95.0 / 92.3 / 93.4 / 96.3 |
| rough | silence | 94.2 | 91.3 | 82.3 | 95.0 / 92.3 / 93.4 / 96.3 |
| rough | overtones | 88.5 | 86.1 | 91.4 | 83.5 / 87.4 / 86.7 / 96.2 |
| rough | range | 88.5 | 86.1 | 91.5 | 83.5 / 87.4 / 86.7 / 96.2 |
| rough | final | 85.8 | 80.5 | 86.4 | 81.3 / 84.7 / 83.9 / 93.3 |

## Men or mixed?
Engine cut (median pitch < 60 = men) right on 73.6% of held-out songs. Best cut on tuning songs: 58 (79.2%), which gets 79.2% on held-out.

## One setting at a time (screening songs, forced)

| setting | jobs | note+part | change | non-chord | all sounding |
|---|---|---|---|---|---|
| onset=0.4 | 80 | 54.5 | 2.0 | 9.6 | 48.8 |
| onset=0.5 | 80 | 54.5 | 2.0 | 9.4 | 43.4 |
| frame=0.3 | 80 | 53.9 | 1.4 | 9.3 | 50.4 |
| min-ms=60 | 80 | 53.1 | 0.6 | 9.7 | 52.8 |
| drop_slivers.min_len=0.22 | 80 | 53.1 | 0.6 | 9.9 | 52.8 |
| remove_harmonics.tol=0.1 | 80 | 52.8 | 0.3 | 10.2 | 50.6 |
| min-ms=85 | 80 | 52.7 | 0.2 | 9.7 | 52.7 |
| legato=0 | 80 | 52.5 | 0.0 | 4.9 | 36.5 |
| legato=0.5 | 80 | 52.5 | 0.0 | 6.3 | 41.6 |
| legato=2 | 80 | 52.5 | 0.0 | 13.4 | 66.8 |
| merge_fragments.gap=0.25 | 80 | 52.5 | 0.0 | 9.7 | 53.0 |
| drop_slivers.min_amp=0.3 | 80 | 52.5 | 0.0 | 9.9 | 53.4 |
| drop_slivers.min_amp=0.5 | 80 | 52.5 | 0.0 | 9.6 | 52.9 |
| drop_silent.floor_db=40 | 80 | 52.5 | 0.0 | 9.8 | 53.1 |
| drop_silent.floor_db=60 | 80 | 52.5 | 0.0 | 9.7 | 53.0 |
| merge_fragments.gap=0.1 | 80 | 52.4 | -0.1 | 9.8 | 53.0 |
| remove_harmonics.min_lead=0.2 | 80 | 52.4 | -0.1 | 9.7 | 54.1 |
| merge_fragments.gap=0.06 | 80 | 52.3 | -0.2 | 9.8 | 53.0 |
| drop_slivers.min_len=0.08 | 80 | 52.3 | -0.2 | 10.2 | 53.9 |
| drop_slivers.min_len=0.11 | 80 | 52.3 | -0.2 | 10.2 | 53.9 |
| drop_slivers.min_amp=0.2 | 80 | 52.3 | -0.2 | 10.1 | 53.9 |
| remove_harmonics.min_lead=0.05 | 80 | 52.2 | -0.3 | 10.5 | 48.5 |
| remove_harmonics.tol=0.03 | 80 | 52.2 | -0.3 | 9.4 | 57.3 |
| onset=0.25 | 80 | 51.9 | -0.6 | 10.0 | 54.8 |
| onset=0.2 | 80 | 51.3 | -1.2 | 9.5 | 54.9 |
| frame=0.15 | 80 | 51.3 | -1.2 | 10.7 | 55.7 |
| onset=0.15 | 80 | 51.1 | -1.4 | 10.2 | 55.9 |
| grid=4 | 80 | 51.1 | -1.4 | 9.2 | 46.7 |
| merge_fragments.tol=0.12 | 80 | 50.9 | -1.6 | 12.8 | 54.0 |
| min-ms=150 | 80 | 50.1 | -2.4 | 9.9 | 49.2 |
| frame=0.1 | 80 | 48.8 | -3.7 | 14.2 | 69.9 |
| merge_fragments.tol=0.03 | 80 | 48.6 | -3.9 | 8.7 | 47.7 |

## Finalists on all tuning songs

| settings | jobs | note+part | choir | quartet | rough | non-chord | all sounding |
|---|---|---|---|---|---|---|---|
| drop_silent.floor_db=60 frame=0.3 legato=2 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.min_lead=0.2 remove_harmonics.tol=0.03 | 399 | 63.3 | 77.0 | 56.0 | 56.8 | 13.9 | 60.6 |
| drop_silent.floor_db=40 frame=0.3 legato=2 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.min_lead=0.2 remove_harmonics.tol=0.03 | 399 | 63.3 | 77.0 | 56.0 | 56.8 | 13.9 | 60.6 |
| drop_silent.floor_db=60 frame=0.3 legato=0.5 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.min_lead=0.2 remove_harmonics.tol=0.03 | 399 | 63.3 | 77.0 | 56.0 | 56.8 | 5.5 | 32.8 |
| drop_silent.floor_db=40 frame=0.3 legato=2 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 399 | 63.3 | 77.1 | 56.1 | 56.8 | 13.9 | 60.4 |
| drop_silent.floor_db=40 frame=0.3 legato=0 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 399 | 63.3 | 77.1 | 56.1 | 56.8 | 4.4 | 29.1 |
| drop_silent.floor_db=60 frame=0.3 legato=2 merge_fragments.gap=0.06 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.min_lead=0.2 remove_harmonics.tol=0.03 | 399 | 63.3 | 77.0 | 56.0 | 56.8 | 13.9 | 60.5 |
| frame=0.3 legato=2 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 399 | 63.3 | 77.1 | 56.1 | 56.8 | 13.9 | 60.3 |
| drop_silent.floor_db=40 frame=0.3 legato=0.5 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 399 | 63.3 | 77.1 | 56.1 | 56.8 | 5.5 | 32.6 |
| drop_silent.floor_db=60 frame=0.3 legato=2 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 399 | 63.3 | 77.1 | 56.1 | 56.8 | 13.9 | 60.3 |
| drop_silent.floor_db=40 frame=0.3 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 399 | 63.3 | 77.1 | 56.1 | 56.8 | 9.7 | 45.3 |
| drop_silent.floor_db=60 frame=0.3 legato=0.5 merge_fragments.gap=0.06 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.min_lead=0.2 remove_harmonics.tol=0.03 | 399 | 63.3 | 77.0 | 56.0 | 56.8 | 5.5 | 32.8 |
| drop_silent.floor_db=60 frame=0.3 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 399 | 63.3 | 77.1 | 56.1 | 56.8 | 9.7 | 45.2 |
| onset=0.5 | 399 | 62.6 | 75.8 | 55.6 | 56.4 | 10.0 | 44.6 |
| onset=0.4 | 398 | 61.9 | 74.2 | 54.9 | 56.9 | 10.0 | 49.1 |
| frame=0.3 | 399 | 61.3 | 73.6 | 54.5 | 55.8 | 9.9 | 50.1 |
| drop_slivers.min_len=0.22 | 399 | 60.2 | 72.0 | 53.6 | 55.1 | 10.3 | 53.2 |
| min-ms=60 | 399 | 59.8 | 70.6 | 53.3 | 55.6 | 10.4 | 53.8 |
| min-ms=85 | 399 | 59.6 | 70.5 | 53.1 | 55.2 | 10.3 | 53.9 |
| remove_harmonics.tol=0.1 | 399 | 59.4 | 70.1 | 53.1 | 54.8 | 10.7 | 51.5 |
| merge_fragments.gap=0.25 | 399 | 59.1 | 70.1 | 52.7 | 54.6 | 10.4 | 53.9 |
| drop_silent.floor_db=40 | 399 | 59.1 | 70.1 | 52.7 | 54.6 | 10.4 | 54.1 |
| drop_slivers.min_amp=0.5 | 399 | 59.1 | 70.0 | 52.7 | 54.5 | 10.2 | 53.7 |
| legato=0 | 399 | 59.1 | 70.0 | 52.7 | 54.6 | 5.2 | 37.0 |
| default | 399 | 59.1 | 70.0 | 52.7 | 54.6 | 10.4 | 54.0 |
| drop_slivers.min_amp=0.3 | 399 | 58.9 | 69.5 | 52.6 | 54.5 | 10.4 | 54.2 |

## Best five on HELD-OUT songs (the numbers that count)

| settings | jobs | note+part | choir | quartet | rough | non-chord | all sounding |
|---|---|---|---|---|---|---|---|
| drop_silent.floor_db=40 frame=0.3 legato=2 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 360 | 63.4 | 76.6 | 56.1 | 57.4 | 14.2 | 60.8 |
| drop_silent.floor_db=40 frame=0.3 legato=0 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 360 | 63.4 | 76.6 | 56.1 | 57.4 | 3.5 | 28.4 |
| frame=0.3 legato=2 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 360 | 63.4 | 76.6 | 56.1 | 57.4 | 14.2 | 60.8 |
| drop_silent.floor_db=40 frame=0.3 legato=0.5 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 360 | 63.4 | 76.6 | 56.1 | 57.4 | 4.5 | 32.0 |
| drop_silent.floor_db=60 frame=0.3 legato=2 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 360 | 63.4 | 76.6 | 56.1 | 57.4 | 14.2 | 60.8 |
| onset=0.5 | 360 | 62.7 | 75.5 | 55.6 | 57.0 | 9.5 | 44.7 |
| onset=0.4 | 360 | 61.9 | 73.2 | 55.0 | 57.4 | 9.4 | 49.2 |
| frame=0.3 | 359 | 61.5 | 73.5 | 54.8 | 56.2 | 9.4 | 50.5 |
| drop_slivers.min_len=0.22 | 360 | 60.5 | 72.1 | 53.7 | 55.7 | 9.8 | 53.3 |
| min-ms=60 | 360 | 60.1 | 70.4 | 53.6 | 56.4 | 9.9 | 54.0 |
| default | 360 | 59.3 | 69.9 | 52.7 | 55.2 | 9.8 | 54.0 |

## REAL SINGERS (12 quartet mixes, mixed voices): the check that matters
combined = balance of recall and precision. Settings were chosen on synthetic voices; only trust a synthetic gain that also shows here.

| settings | mixes | combined | change | recall | precision | non-chord |
|---|---|---|---|---|---|---|
| grid=4 | 12 | 58.2 | 1.7 | 55.1 | 62.3 | 19.3 |
| merge_fragments.tol=0.12 | 12 | 58.2 | 1.7 | 56.9 | 60.0 | 25.5 |
| drop_slivers.min_amp=0.5 | 12 | 57.4 | 0.9 | 55.5 | 59.9 | 22.8 |
| min-ms=150 | 12 | 57.3 | 0.8 | 55.5 | 59.7 | 23.5 |
| drop_slivers.min_len=0.22 | 12 | 57.3 | 0.8 | 54.8 | 60.5 | 21.2 |
| onset=0.4 | 12 | 57.2 | 0.7 | 54.5 | 60.7 | 22.6 |
| drop_silent.floor_db=40 | 12 | 57.1 | 0.6 | 55.4 | 59.4 | 23.8 |
| remove_harmonics.min_lead=0.05 | 12 | 56.8 | 0.3 | 54.8 | 59.4 | 24.4 |
| legato=0.5 | 12 | 56.6 | 0.1 | 53.6 | 60.4 | 22.2 |
| default | 12 | 56.5 | 0.0 | 54.7 | 58.9 | 24.0 |
| drop_silent.floor_db=60 | 12 | 56.5 | 0.0 | 54.7 | 58.9 | 24.0 |
| remove_harmonics.tol=0.1 | 12 | 56.5 | 0.0 | 54.6 | 59.0 | 24.3 |
| legato=0 | 12 | 56.3 | -0.2 | 51.6 | 62.5 | 19.3 |
| merge_fragments.gap=0.1 | 12 | 56.3 | -0.2 | 54.9 | 58.4 | 24.4 |
| frame=0.3 | 12 | 56.1 | -0.4 | 52.2 | 61.0 | 20.7 |
| merge_fragments.gap=0.06 | 12 | 56.0 | -0.5 | 54.6 | 58.1 | 24.7 |
| min-ms=85 | 12 | 55.9 | -0.6 | 54.3 | 58.2 | 25.0 |
| merge_fragments.gap=0.25 | 12 | 55.8 | -0.7 | 53.9 | 58.6 | 23.7 |
| legato=2 | 12 | 55.7 | -0.8 | 56.1 | 55.8 | 28.6 |
| remove_harmonics.min_lead=0.2 | 12 | 55.6 | -0.9 | 53.9 | 57.9 | 24.1 |
| frame=0.15 | 12 | 55.4 | -1.1 | 55.0 | 56.2 | 27.8 |
| drop_slivers.min_amp=0.3 | 12 | 55.3 | -1.2 | 53.7 | 57.5 | 27.0 |
| remove_harmonics.tol=0.03 | 12 | 55.3 | -1.2 | 53.9 | 57.1 | 24.2 |
| min-ms=60 | 12 | 55.2 | -1.3 | 53.7 | 57.4 | 27.2 |
| onset=0.25 | 12 | 54.3 | -2.2 | 52.7 | 56.5 | 26.2 |
| onset=0.2 | 12 | 53.9 | -2.6 | 52.0 | 56.3 | 26.3 |
| onset=0.15 | 12 | 53.4 | -3.1 | 51.8 | 55.5 | 28.7 |
| drop_slivers.min_amp=0.2 | 12 | 52.9 | -3.6 | 51.7 | 54.7 | 29.3 |
| drop_slivers.min_len=0.11 | 12 | 52.7 | -3.8 | 51.5 | 54.4 | 29.7 |
| merge_fragments.tol=0.03 | 12 | 52.4 | -4.1 | 49.7 | 55.9 | 24.2 |
| drop_slivers.min_len=0.08 | 12 | 52.4 | -4.1 | 51.2 | 54.1 | 29.7 |
| onset=0.5 | 12 | 48.9 | -7.6 | 43.9 | 55.7 | 21.0 |
| drop_silent.floor_db=60 frame=0.3 legato=0.5 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.min_lead=0.2 remove_harmonics.tol=0.03 | 12 | 47.4 | -9.1 | 40.2 | 58.1 | 19.4 |
| drop_silent.floor_db=60 frame=0.3 legato=2 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.min_lead=0.2 remove_harmonics.tol=0.03 | 12 | 47.2 | -9.3 | 43.5 | 52.2 | 27.1 |
| drop_silent.floor_db=60 frame=0.3 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 12 | 47.2 | -9.3 | 41.2 | 55.7 | 22.1 |
| drop_silent.floor_db=40 frame=0.3 legato=2 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.min_lead=0.2 remove_harmonics.tol=0.03 | 12 | 47.0 | -9.5 | 43.3 | 52.0 | 26.8 |
| frame=0.3 legato=2 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 12 | 46.9 | -9.6 | 43.2 | 52.1 | 27.1 |
| drop_silent.floor_db=40 frame=0.3 legato=0.5 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 12 | 46.9 | -9.6 | 39.8 | 57.7 | 19.1 |
| drop_silent.floor_db=60 frame=0.3 legato=2 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 12 | 46.9 | -9.6 | 43.2 | 52.1 | 27.1 |
| drop_silent.floor_db=40 frame=0.3 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 12 | 46.9 | -9.6 | 41.0 | 55.4 | 21.7 |
| drop_silent.floor_db=40 frame=0.3 legato=2 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 12 | 46.8 | -9.7 | 43.1 | 51.8 | 26.8 |
| drop_silent.floor_db=40 frame=0.3 legato=0 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | 12 | 46.5 | -10.0 | 38.0 | 60.1 | 17.8 |
| drop_silent.floor_db=60 frame=0.3 legato=0.5 merge_fragments.gap=0.06 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.min_lead=0.2 remove_harmonics.tol=0.03 | 12 | 46.0 | -10.5 | 39.1 | 56.4 | 19.1 |
| frame=0.1 | 12 | 45.8 | -10.7 | 48.0 | 44.1 | 43.3 |
| drop_silent.floor_db=60 frame=0.3 legato=2 merge_fragments.gap=0.06 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.min_lead=0.2 remove_harmonics.tol=0.03 | 12 | 45.7 | -10.8 | 42.2 | 50.5 | 25.6 |

## Real recording (no answer key: looks only)

| recording | settings | type | parts | bpm | non-chord | off key | big leaps | all sounding | together |
|---|---|---|---|---|---|---|---|---|---|
| real song | default | male | 4 | 78.0 | 21.9 | 4.9 | 15.7 | 58.8 | 57.1 |
| real song | onset=0.5 | male | 4 | 78.08 | 23.9 | 4.0 | 12.9 | 46.0 | 52.9 |
| real song | onset=0.4 | male | 4 | 77.97 | 20.0 | 4.3 | 12.1 | 54.8 | 58.1 |
| real song | frame=0.3 | male | 4 | 77.98 | 23.8 | 4.3 | 13.0 | 48.4 | 50.1 |
| real song | drop_slivers.min_len=0.22 | male | 4 | 77.98 | 17.5 | 3.8 | 14.1 | 51.3 | 51.9 |
| real song | min-ms=60 | male | 4 | 78.02 | 24.3 | 5.4 | 15.9 | 61.1 | 59.0 |
| real song | drop_silent.floor_db=40 frame=0.3 legato=2 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | male | 4 | 78.09 | 33.1 | 4.1 | 11.4 | 69.8 | 57.2 |
| real song | drop_silent.floor_db=40 frame=0.3 legato=0 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | male | 4 | 78.09 | 20.8 | 4.1 | 11.4 | 32.8 | 57.2 |
| real song | frame=0.3 legato=2 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | male | 4 | 78.09 | 33.1 | 4.1 | 11.4 | 69.5 | 57.1 |
| real song | drop_silent.floor_db=40 frame=0.3 legato=0.5 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | male | 4 | 78.09 | 22.6 | 4.1 | 11.4 | 41.3 | 57.2 |
| real song | drop_silent.floor_db=60 frame=0.3 legato=2 merge_fragments.tol=0.12 min-ms=60 onset=0.5 remove_harmonics.tol=0.03 | male | 4 | 78.09 | 32.8 | 4.1 | 11.3 | 69.3 | 57.0 |

## Hardest songs (forced, default)
- be-thou-my-vision (rough): 34.2%
- be-thou-my-vision (quartet): 34.3%
- how-shall-we-answer-terror-s-cry (rough): 36.1%
- yet-before-we-see-your-plans (quartet): 38.2%
- praise-to-the-lord-the-almighty (quartet): 38.4%
- how-shall-we-answer-terror-s-cry (quartet): 38.8%
- hark-the-herald-angels-sing (rough): 39.2%
- savior-like-a-shepherd-lead-us (quartet): 39.6%
- let-all-mortal-flesh-keep-silence (quartet): 40.1%
- joy-to-the-world (quartet): 40.3%

758 setting combinations screened. Raw data: `results.jsonl` (one JSON per job). A winner chosen from many tries flatters itself on tuning songs; trust the held-out table.
