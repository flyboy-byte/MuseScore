# Cuesta Late/Deep multif0 stop rule

Written 2026-12-24 before any audio was transcribed with this model.

Model: helenacuesta/multif0-estimation-polyvocals, Late/Deep `model3`,
weights `exp3multif0.pkl` (15.3 MB, MIT). Published peak threshold 0.5
from `predict_on_audio.py`. Do not retune.

Slice: `slice-10s.wav` (10–20 s of `vocals.wav`). Score notes: `passed-studio.json`.

STOP and do not run the full song, and do not propose an engine change, if either holds:

- The model writes fewer than 3 simultaneous pitches on most frames of the slice.
  Most means more than half of all frames, including silent frames.
- Extra notes are mostly octaves of notes Basic Pitch already has.
  An extra note is a rounded MIDI that the model writes on a frame and that
  is not among the current score pitches sounding at that time.
  An octave ghost is an extra whose pitch class matches a Basic Pitch note
  (activation >= 0.25 at MIDI 21–108) an octave or more away on the same frame.
  Mostly means at least half of the extra frame-notes are octave ghosts.
  Zero extra notes counts as failing to add pitches Basic Pitch missed.

Also record duration-weighted cover of the current written notes in 10–20 s.
A written note is covered on a frame if any model F0 rounds to that MIDI.
Cover is the duration-weighted share of written-note time that is covered.

This model outputs a mixed pitch list per frame, not SATB note tracks.
