# Cuesta Late/Deep multif0 full-song lab measurement

Date: 2026-12-24. Lab only. Engine files were not edited. The MP3 was not reconverted. Nothing was committed. Nothing was installed into `tools/audio2shapenote/.venv`. Threshold 0.5 was not retuned.

The 10–20 s slice verdict was CONTINUE (`MULTIF0-stop-rule.md`, `MODEL-search.md`). This run is the full-song lab measurement named there. The model is not for the engine.

## Setup

- Audio: `vocals.wav` (same bytes as `vocals-leap.wav`), 158.267 s.
- Weights: `.multif0/exp3multif0.pkl`, published `model3`. Keras 3 `load_weights` refused the `.pkl` name. The same h5py load as the slice trial succeeded.
- Lab venv: `.multif0-venv`. Features: published HCQT (22.05 kHz, hop 256, fmin 32.7 Hz, 6 octaves, 60 bins/octave, harmonics 1–5, log magnitude, phase difference).
- Peak threshold: 0.5.
- Prediction used overlapping time slices of 800 frames with 32 frames of context, because RAM was tight. The model and threshold were unchanged. Slice context covers the model's 12-frame time receptive field.
- Probe: `multif0_song_trial.py`.
- Frame MIDI lists: `multif0-song.json` (241,539 bytes, 13,632 frames, times 0.000–158.256 s).
- Score: `passed-studio.json`, leap-hold reconversion, sung class in the written chord on 116/148 heard beats.
- Pyin: `passed-studio.pyin.npz` (MIDI). `beat_seconds` are recording times.
- Basic Pitch: `v2-cache.npz`. Cache times run 0.000–157.184 s and cover the last beat at 152.058 s.

Full-song frames: median 3 pitches, 59.4% of frames have at least 3, 2,556 silent frames. Runtime 120.0 s.

## Definitions

On each of the 148 heard beats of `passed-studio.json`:

- Sung class: median voiced pyin MIDI on `[beat_seconds[i], beat_seconds[i+1])`, rounded, then pitch class. Same window as the listen check.
- Class miss: that class is absent from the written chord at the beat start.
- Multif0 hit: the sung class appears in any multif0 MIDI during that beat window.
- Basic Pitch hit: that class has activation >= 0.25 somewhere in the beat, from `v2-cache.npz`.

## Counts

| Check | Count |
| --- | ---: |
| Heard beats | 148 |
| Sung class in the written chord | 116 |
| Class misses | 32 |
| Misses where multif0 has the sung class | 26 |
| Misses where Basic Pitch has the sung class | 24 |
| Misses where multif0 has it and Basic Pitch does not | 2 |

The two multif0-only misses are beat 40 at 32.058 s (sung G, MIDI 42.88) and beat 126 at 98.212 s (sung G, MIDI 42.58). Basic Pitch recovered no class-miss beat that multif0 missed. Six class misses were recovered by neither: beats 7, 64, 85, 93, 150, and 174.

## Verdict

**CONTINUE** only as a lab observation. Multif0 recovers the sung class on 26 class-miss beats. Basic Pitch already recovers it on 24. That is more class-miss beats, so the stop clause does not fire.

Do not edit the engine. Do not retune threshold 0.5. Do not ship this model. Training sets include non-commercial choir data (Dagstuhl ChoirSet, ESMUC, and a CSD record listed as CC BY-NC). The released weights are MIT; shipping is a separate question and is not proposed here.
