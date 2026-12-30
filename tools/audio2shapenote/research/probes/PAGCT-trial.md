# PagCT merged-track trial

Date: 2026-12-24. Lab only. Engine not edited. MP3 not reconverted.
PagCT is not imported by the shipped engine.

Model: Hanyu-Meng/PawCT-PagCT, checkpoint `pagct.pth` (58 MB, MIT).
SHA256 `8166a9dca14df890722f60e85ce7f4d385aa9d86ac1cd908fa70348c3021f5fa`, matching the published sum.
Code: Multimodal-Music-Research-Lab/Paw_Choral_AMT at `b0718f8`, Apache-2.0.
Published thresholds stayed as in `pagct.json`. They were not retuned.
PawCT already stopped on the 10–20 s slice: only tenor and bass wrote notes, and that slice has no class miss.

This trial used a window that contains a class miss. Beat 59, 46.67–47.44 s, pyin hears B.
The page writes F#4 C#4 A3 A2. Window vocal chroma peaks A 0.156, B 0.120, G# 0.117, F# 0.112.
The same chroma shape repeats at beats 145 and 169. Slice: `slice-44-50.wav`.
Probe: `pagct_slice_trial.py`. Notes: `pagct-slice.json`.

## Pre-registered stop rule

Written before any PagCT audio was transcribed.

STOP and do not run the full song, and do not propose an engine change, if either holds:

- At the middle of beat 59, PagCT is not sounding pitch class B.
- Duration-weighted cover of the current written notes in 44–50 s is not higher than Basic Pitch cover at floor 0.25 on the same window.

CONTINUE only if PagCT sounds B on beat 59 and its written-note cover beats Basic Pitch.

## Slice numbers

Checkpoint loaded with no missing or unexpected keys. PagCT wrote 15 short notes.

At the middle of beat 59, 47.06 s, PagCT was sounding nothing. B3 starts at 47.12 s, after that midpoint, and lasts to 49.73 s. The frozen sample is the midpoint, so class B was not sounding.

| Check | PagCT | Basic Pitch floor 0.25 |
| --- | ---: | ---: |
| Written-note cover, 44–50 s | 36.9% (17/55) | 72.8% (38/55) |

## Verdict

**STOP.** Do not run the full song. Do not propose an engine change. Do not move the sample point to 47.12 s after seeing the notes.

Both clauses failed. PagCT was silent at the beat-59 midpoint, and its written-note cover was well below Basic Pitch.

This is a slice measurement only. It is not an engine improvement.
