# PawCT choral transcription trial

Date: 2026-12-24. Lab only. Engine not edited. MP3 not reconverted.
PawCT is not imported by the shipped engine.

Model: Hanyu-Meng/PawCT-PagCT, checkpoint `pawct-base.pth` (31 MB, MIT).
SHA256 `2a45cf5328a4e75e21d0f608eea4e921e95083f0e9a7e50bf6c8194cff2cbfa5`, matching the published sum.
Code: Multimodal-Music-Research-Lab/Paw_Choral_AMT at `b0718f8`, Apache-2.0.
Published thresholds stayed as in `pawct-base.json`. They were not retuned.
Training set named in that config: YouChorale. Cantoria was not used.
Lab venv: `.pawct-venv` with CPU torch 2.10.0. Slice: `slice-10s.wav`, 10–20 s of `vocals.wav`.
Probe: `pawct_slice_trial.py`. Notes: `pawct-slice.json`.

Male quartet. PawCT labels S/A/T/B. This trial judged pitches and pitch classes, not those names.

## Pre-registered stop rule

Written before any PawCT audio was transcribed.

STOP and do not run the full song, and do not propose an engine change, if any of these hold on the 10–20 s slice:

- PawCT writes fewer than 2 parts on most sounding frames.
- Duration-weighted cover of the current written notes is not higher than Basic Pitch cover at floor 0.25 on the same slice.
- On heard beats whose window overlaps 10–20 s, the share of beats whose pyin pitch class appears in a PawCT note is not higher than the current score's class cover on those same beats.
- Extra PawCT pitches, beyond what the current score already writes, are mostly octaves of a pitch the score already writes.

CONTINUE only if the slice has at least 2 parts on most sounding frames, written-note cover beats Basic Pitch, sung-class cover beats the current score, and the extra pitches are not mostly octaves.

## Slice numbers

Checkpoint loaded with no missing or unexpected keys.

| Part | Notes |
| --- | ---: |
| S | 0 |
| A | 0 |
| T | 46 |
| B | 53 |

Sounding frames 197/200. Median parts 2. Share with at least 2 parts 0.990. Max parts 2.

| Check | PawCT | Comparison |
| --- | ---: | ---: |
| Written-note cover | 84.7% (68/83) | Basic Pitch floor 0.25: 80.6% (63/83) |
| Sung class on heard beats in the slice | 5/6 | Current score: 6/6 |
| Extra notes | 4 | Octave ghosts 3, rate 0.750 |

Beat 24 at 19.75 s heard E. The score writes E. PawCT wrote nothing at the beat middle.

## Verdict

**STOP.** Do not run the full song. Do not propose an engine change. Do not retune the published thresholds.

Two clauses failed. Sung-class cover was 5/6, below the score's 6/6. Extra notes were mostly octaves (3/4). The two-part clause and the written-note cover clause passed, but only tenor and bass wrote notes. Soprano and alto wrote none on this male-quartet slice.

This is a slice measurement only. It is not an engine improvement.
