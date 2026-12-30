# Band-pass Basic Pitch trial

Date: 2026-12-24. Lab only. Engine not edited. MP3 not reconverted. Models not downloaded.

Idea under test: jckuan/A-Cappella-Transcription runs Basic Pitch on band-passed vocal
ranges instead of only the full mix, because a mixed quartet masks inner and bass lines.
This trial asks whether range-filtered Basic Pitch hears pitches the full-mix activations
miss, on the 10–20 s vocal slice first.

Probe: `bandpass_bp_trial.py`  
Slice: `slice-10s.wav` (10–20 s of `vocals.wav`)  
Baseline activations: `v2-cache.npz` sliced to 10–20 s  
Score: `passed-studio.json` (sung class in written chord 116/148, Bass 87/148, real leaps 24, clash 4.5)  
pyin: `passed-studio.pyin.npz` (stores MIDI)

Male ranges used by the decoder, with a 2-semitone margin, Butterworth order 4:

| Band | MIDI | MIDI with margin | Hz |
| --- | --- | --- | --- |
| Tenor | 55–81 | 53–83 | 174.6–987.8 |
| Lead | 50–72 | 48–74 | 130.8–587.3 |
| Baritone | 43–67 | 41–69 | 87.3–440.0 |
| Bass | 36–55 | 34–57 | 58.3–220.0 |

Filtered wavs: `slice-10s-tenor.wav`, `slice-10s-lead.wav`, `slice-10s-baritone.wav`,
`slice-10s-bass.wav`. Activations: `slice-10s-*-bp.npz`, `bandpass-slice.npz`.

## Pre-registered stop rule

Written before any band-pass Basic Pitch numbers were computed.

STOP and do not run the full song if, on the 10–20 s slice, the best band-pass Basic Pitch
does not raise duration-weighted cover of the written notes in that window above the
full-mix Basic Pitch cover, OR if the extra pitches are mostly octave ghosts of notes the
full mix already heard.

Also STOP if band-pass cover of the sung pitch class on class-miss beats in that window is
not higher than full-mix cover.

Definitions frozen with the stop rule:

- A written note is covered if the matching Basic Pitch activation mean over its span
  (clipped to 10–20 s) is >= 0.25. Duration weight is the note's overlap with 10–20 s.
- Best band-pass cover is the union of the four bands: per MIDI bin, the max activation
  across the four filtered runs. Each band's own cover is reported too.
- Class-miss beat: heard beat whose `[beat_seconds[i], beat_seconds[i+1])` overlaps 10–20 s,
  pyin median MIDI class not in the written chord at the first half-beat.
- Sung-class cover on a class-miss beat: that class is among the top-4 classes by class-max
  activation, and that class-max is >= 0.25. Band-pass uses the union activations.
- Extra band-pass peak: a MIDI bin that is a local maximum of the 10–20 s mean union
  activation, union mean >= 0.25, and full-mix mean at that MIDI < 0.25.
- Octave ghost: an extra peak whose pitch class matches a full-mix peak (local max, mean
  >= 0.25) an octave or more away.
- Mostly octave ghosts: at least half of the extra peaks are octave ghosts. Zero extra
  peaks counts as failing to raise new pitches.

CONTINUE only if union cover is strictly higher than full-mix cover, extra peaks are not
mostly octave ghosts, and sung-class cover on class-miss beats is strictly higher than
full-mix cover. If STOP, do not run the full song and do not propose an engine change.

## Slice numbers

Written notes overlapping 10–20 s: 83. Duration weight 37.827 s.

| Source | Duration-weighted cover | Notes covered |
| --- | ---: | ---: |
| Full-mix Basic Pitch | 80.6% | 63 / 83 |
| Tenor band | 53.5% | 37 / 83 |
| Lead band | 53.5% | 38 / 83 |
| Baritone band | 70.8% | 53 / 83 |
| Bass band | 73.9% | 61 / 83 |
| Union of four bands | 89.5% | 72 / 83 |

Union cover is higher than full-mix cover (89.5% vs 80.6%). No single band beat the full
mix. Union gained 10 written notes and lost 1 (Lead G#3 at 19.75–20.00 s, a window-edge
clip). Several gains sit just across the 0.25 floor.

Heard beats overlapping the window: 6. Class-miss beats in the window: **0**. The song
still has 32 class misses (116/148); the nearest are beat 7 at 6.67 s (C#) and beat 31 at
25.14 s (F#). On the 6 heard beats in this window the sung class was already in the
written chord, and both full-mix and union already put that class in the top-4 at floor
0.25.

Sung-class cover on class-miss beats: full-mix 0/0, union 0/0. That is not higher.

10–20 s mean peaks, floor 0.25:

- Full mix: B2
- Union: B2, E3, F#3, G#3, B3, B4
- Extra: E3, F#3, G#3, B3, B4
- Octave ghosts: B3, B4 (same class as full-mix B2)
- Ghost rate: 2/5 = 40%, not mostly

A frame-level check, not part of the frozen stop rule: union frame peaks include 10 MIDI
values that never peaked in the full mix, and all 10 are an octave of a full-mix frame
peak.

## Verdict

**STOP.** Do not run the full song. Do not propose an engine change.

The clause that decided it: band-pass cover of the sung pitch class on class-miss beats
in 10–20 s is not higher than full-mix cover. This window has no class-miss beats, so
neither source can raise that cover. Union written-note cover did rise, and the frozen
10 s-mean extra peaks were not mostly octave ghosts. Those two clauses passed. The
class-miss clause did not.

This is a slice measurement only. It is not an engine improvement.
