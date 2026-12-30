# Essentia multi-pitch trial

Date: 2026-12-24. Lab only. Engine not edited. MP3 not reconverted.
Essentia 2.1b6.dev1389 lives in the throwaway `lab/out/audio-import-run/.pitch-venv`.
It is AGPL-3.0-only and is not imported by the shipped engine.

Slice: `slice-10s.wav`, 10–20 s of `vocals.wav`. Algorithms run at published defaults,
sample rate 44100. Probe: `essentia_slice_trial.py`.

Stop rule, stated before the run: if MultiPitchMelodia returns one melody plus octave
ghosts, stop. Keep going only if it returns four stable contours that cover the written
lines better than Basic Pitch.

## What the slice returned

Essentia returns one pitch list per frame (hop 128), not one contour per singer.

| Method | Median pitches / frame | Max | Frames with 4 pitches | Duration-weighted cover of 83 written notes | Notes covered for ≥ half their span |
| --- | ---: | ---: | ---: | ---: | ---: |
| MultiPitchMelodia | 1 | 3 | 0 | 19.5% | 12 / 83 |
| MultiPitchKlapuri | 2 | 2 | 0 | 29.8% | 19 / 83 |
| Basic Pitch top-8, floor 0.25 | — | — | — | 63.1% | 61 / 83 |

Melodia was silent on 1260 of 3447 frames. It heard 2 pitches on 1006 frames and 3 on 96.
Those extra pitches are not mostly octaves (interval median 15.9 semitones; 0 of the
2-pitch gaps sat within 1.5 semitones of an octave). The result is still one melody,
sometimes a second pitch, never four lines, and it covers the written page worse than
Basic Pitch.

Klapuri never returned a third pitch. 912 of 3185 two-pitch frames were an octave apart.
14.7% of its heard pitches sat above C5; the written notes in this window run from E2 to
F#4. At t = 15 s it reported F#6 and A6.

## Verdict

STOP. Neither method hears four quartet lines, and neither covers the written notes as
well as Basic Pitch. Do not retune the salience thresholds. Do not run the full song.
Do not ship Essentia.

The next note-match work stays on the Basic Pitch activations the engine already has.
