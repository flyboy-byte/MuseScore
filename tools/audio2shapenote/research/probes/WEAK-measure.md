# Six listen weak measures

Date: 2026-12-24 22:45 MST. Diagnosis only. This pass did not edit `v2.py`, `studio.py`, `adjust.py`, `lyrics.py`, `pipeline.py`, `audio2shapenote.py`, or `shape-note`. MP3 not reconverted. `passed-studio.json` and `passed-octave.json` were left identical. `weak_measure_diag.py` was not overwritten. Nothing committed. No rewrite adopted.

Listen file: `passed-studio.listen.fixed.txt`. Weak measures: m.11, m.43, m.37, m.27, m.17, m.2. Listen chroma lag was not applied.

Score: `passed-studio.json`, identical to `passed-octave.json`. 1199 notes, E major, 78 BPM, 4/4, pickup 1. Whole-beat class 122/148. Bass 90/148. Real leaps 14. Clash 4.5.

Voices: `explain_chord_probe.voices_from_json`.  
Pyin: `rank3_cover_probe.load_pyin` on `passed-studio.pyin.npz`. Median 42.08, already MIDI, not converted. Sampled on JSON `beat_seconds`.  
Basic Pitch: `v2-cache.npz`, MIDI of bin k is 21+k. Downbeat half is `[beat_seconds[i], midpoint)`.  
Vocal CQT: `vocals.cqt.npz`, bin 0 = MIDI 36.  
Measure = `int((beat - pickup) // 4) + 1` for beat >= pickup.  
A class miss is a heard beat whose whole-beat pyin class is missing from the chord at slot `beat*2`.

Probe: `weak_measure_class_diag.py`. Log: `weak-measure.log`. The earlier parent remasure is `weak-measure-parent.log`.

## Recount

The remasured whole-beat miss list matches the known list: 7, 31, 35, 40, 43, 44, 55, 59, 64, 67, 68, 85, 93, 106, 107, 117, 126, 145, 146, 150, 154, 167, 169, 170, 174, 178.

Listen sung-missing rates match the remasured whole-beat class-miss rates on these six measures.

| Measure | Heard | Class misses | Sung missing | Class-miss beats |
|---|---:|---:|---:|---|
| m.11 | 3 | 2 | 66.7% | 43, 44 |
| m.43 | 3 | 2 | 66.7% | 169, 170 |
| m.37 | 3 | 2 | 66.7% | 145, 146 |
| m.27 | 3 | 2 | 66.7% | 106, 107 |
| m.17 | 4 | 2 | 50.0% | 67, 68 |
| m.2 | 2 | 1 | 50.0% | 7 |

Eleven class-miss beats sit in these measures. None of them is outside the known whole-beat miss list.

| Kind | Beats | Count |
|---|---|---:|
| downbeat miss | 7, 43, 68, 107 | 4 |
| smear | 44, 67, 145, 146, 169, 170 | 6 |
| silent downbeat | 106 | 1 |

A downbeat miss means the downbeat-half class is also missing from the downbeat chord. A smear means the downbeat-half class is already written, and the whole-beat median names a different class. A silent downbeat means the downbeat half has no voiced pyin.

## Per-beat remasure

Whole, down, and off are pyin medians. BP and CQT are the loudest class on the downbeat half. `missing` is whether the whole-beat class is missing from the downbeat chord.

### m.11, 32.827 s

| Beat | Whole | Down | Off | Downbeat chord | Offbeat chord | Missing | BP | CQT |
|---:|---|---|---|---|---|---|---|---|
| 41 | 44.83 A | 44.83 A | none | F#4 - A3 A2 | E4 C#4 C#4 A2 | no | A2 0.538 | A2 3.858 |
| 42 | none | none | none | E4 C#4 C#4 A2 | E4 E4 C#4 G3 | no | G3 0.493 | D5 1.381 |
| 43 | 44.98 A | 44.98 A | 46.08 A# | E4 C#4 C#4 C#3 | E4 C#4 C#4 A2 | yes | G3 0.676 | D5 2.232 |
| 44 | 43.88 G# | 44.98 A | 43.13 G | E4 A3 A3 A2 | E4 A3 A3 G#2 | yes | A2 0.523 | A2 4.755 |

### m.43, 131.289 s

| Beat | Whole | Down | Off | Downbeat chord | Offbeat chord | Missing | BP | CQT |
|---:|---|---|---|---|---|---|---|---|
| 169 | 47.28 B | 44.98 A | 47.28 B | F#4 C#4 A3 A2 | E4 B3 G#3 B2 | yes | A3 0.407 | A4 1.565 |
| 170 | 44.38 G# | 46.98 B | 41.98 F# | E4 B3 B2 B2 | E4 B3 A2 F#2 | yes | B2 0.468 | B2 2.606 |
| 171 | 39.98 E | 39.98 E | 40.28 E | E4 E3 E3 E2 | E4 B3 G#3 E2 | no | E2 0.753 | E2 3.806 |
| 172 | none | none | none | E4 B3 G#3 E2 | E4 C#4 G#3 E2 | no | E2 0.694 | E2 2.314 |

### m.37, 112.827 s

| Beat | Whole | Down | Off | Downbeat chord | Offbeat chord | Missing | BP | CQT |
|---:|---|---|---|---|---|---|---|---|
| 145 | 47.28 B | 45.13 A | 47.28 B | F#4 C#4 A3 A2 | E4 E4 G#3 B2 | yes | A3 0.422 | A4 1.571 |
| 146 | 44.38 G# | 46.98 B | 41.98 F# | E4 B3 B2 B2 | E4 B3 A2 F#2 | yes | B2 0.466 | B2 2.568 |
| 147 | 39.98 E | 39.98 E | 40.18 E | E4 E3 E3 E2 | E4 B3 G#3 E2 | no | E2 0.745 | E2 3.970 |
| 148 | none | none | none | E4 B3 G#3 E2 | E4 C#4 G#3 E2 | no | G#3 0.503 | D#5 1.963 |

### m.27, 82.058 s

| Beat | Whole | Down | Off | Downbeat chord | Offbeat chord | Missing | BP | CQT |
|---:|---|---|---|---|---|---|---|---|
| 105 | none | none | none | F#4 F#3 A3 C#3 | F#4 G#3 G#3 B2 | no | A3 0.463 | F#4 1.800 |
| 106 | 39.98 E | none | 39.98 E | F#4 A3 A3 F#2 | B3 G#3 G#3 G#2 | yes | A3 0.555 | F#4 2.850 |
| 107 | 39.98 E | 39.98 E | 41.08 F | F#4 C#4 A3 A2 | C#4 A3 E3 A2 | yes | C#4 0.588 | F#4 2.549 |
| 108 | 40.08 E | 40.08 E | 46.83 B | B3 G#3 E3 G#2 | A3 A3 E3 A2 | no | E3 0.500 | G#2 1.625 |

### m.17, 51.289 s

| Beat | Whole | Down | Off | Downbeat chord | Offbeat chord | Missing | BP | CQT |
|---:|---|---|---|---|---|---|---|---|
| 65 | 45.08 A | 44.98 A | 45.08 A | E4 G#3 A3 A2 | E4 C#4 A3 A2 | no | A2 0.507 | A2 3.098 |
| 66 | 45.08 A | 45.08 A | 45.13 A | E4 C#4 A3 A2 | E4 C#4 A3 A2 | no | A2 0.653 | A2 3.630 |
| 67 | 45.98 A# | 45.08 A | 46.08 A# | E4 C#4 C#4 A2 | E4 C#4 C#4 B2 | yes | C#4 0.383 | A2 1.360 |
| 68 | 43.08 G | 45.38 A | 42.38 F# | E4 - C#4 F#2 | E4 - C#4 F#2 | yes | B2 0.358 | A#2 2.876 |

### m.2, 5.135 s

| Beat | Whole | Down | Off | Downbeat chord | Offbeat chord | Missing | BP | CQT |
|---:|---|---|---|---|---|---|---|---|
| 5 | 41.98 F# | 41.98 F# | none | C#4 A3 F#3 A2 | C#4 A3 E3 A2 | no | C#4 0.524 | A2 2.866 |
| 6 | none | none | none | B3 G#3 E3 G#2 | B3 G#3 E3 B2 | no | G#2 0.551 | G#2 3.403 |
| 7 | 37.18 C# | 37.18 C# | 37.18 C# | G#3 E3 E3 E2 | G#3 E3 E3 E2 | yes | B2 0.608 | E2 2.717 |
| 8 | none | none | none | G#3 E3 E3 E2 | G#3 G#3 E3 E2 | no | E2 0.605 | E2 3.110 |

## Class-miss beats

### Downbeat misses

**Beat 7, m.2.** Pyin hears C# on the downbeat, the whole beat, and the offbeat. Downbeat chord is `G#3 E3 E3 E2`. Downbeat half is 14/17 voiced. Basic Pitch loudest class is B2 0.608. CQT loudest class is E2 2.717. Heard C# is Basic Pitch 0.105 and CQT 0.361. The written E/G# chord is the louder audio.

**Beat 43, m.11.** Only 3 of 17 downbeat frames are voiced. Whole-beat and downbeat pyin are A. Downbeat chord is `E4 C#4 C#4 C#3`. Basic Pitch loudest class is G3 0.676. CQT loudest class is D5 2.232. Heard A is Basic Pitch 0.207 and CQT 0.648. The two engines disagree with pyin and with each other. Offbeat already writes A2.

**Beat 68, m.17.** Downbeat pyin is A on 17/17 frames. Whole-beat pyin is G. Downbeat chord is `E4 - C#4 F#2`. Basic Pitch loudest class is B2 0.358. CQT loudest class is A#2 2.876. Heard downbeat A is Basic Pitch A2 0.345 and CQT A2 2.676. Whole-beat G is Basic Pitch 0.136 and CQT 0.853. The audio shows A on the downbeat half, and the two engines still name different loudest classes.

**Beat 107, m.27.** Only 2 of 17 downbeat frames are voiced. Whole-beat and downbeat pyin are E. Downbeat chord is `F#4 C#4 A3 A2`. Basic Pitch loudest class is C#4 0.588. CQT loudest class is F#4 2.549. Heard E is Basic Pitch 0.135 and CQT 0.571. The written F#/C#/A chord is the louder audio. Offbeat writes E3.

### Smears

**Beat 44, m.11.** Downbeat pyin is A, already written as `E4 A3 A3 A2`. Whole-beat pyin is G#. Downbeat Basic Pitch and CQT both name A2. Offbeat pyin is G, missing from `E4 A3 A3 G#2`.

**Beat 67, m.17.** Only 3 of 17 downbeat frames are voiced. Downbeat pyin is A, already written as `E4 C#4 C#4 A2`. Whole-beat pyin is A#. A# is off-key. Downbeat Basic Pitch loudest class is C#4 0.383. CQT loudest class is A2 1.360. Whole-beat A# is Basic Pitch 0.110. Offbeat pyin is A#, missing from `E4 C#4 C#4 B2`.

**Beats 145 and 169, m.37 and m.43.** Downbeat pyin is A, already written as `F#4 C#4 A3 A2`. Only 2/17 and 1/17 downbeat frames are voiced. Whole-beat pyin is B. Downbeat Basic Pitch and CQT both name A. Offbeat pyin is B, already written.

**Beats 146 and 170, m.37 and m.43.** Downbeat pyin is B, already written as `E4 B3 B2 B2`. Whole-beat pyin is G#. Downbeat Basic Pitch and CQT both name B2. Offbeat pyin is F#, already written.

On these six smears, putting the whole-beat class onto the downbeat would move the page away from the pitch heard at the attack.

### Silent downbeat

**Beat 106, m.27.** The downbeat half has 0/17 voiced frames. Whole-beat and offbeat pyin are E. Downbeat chord is `F#4 A3 A3 F#2`. Downbeat Basic Pitch loudest class is A3 0.555. CQT loudest class is F#4 2.850. Heard E on the downbeat half is Basic Pitch 0.110 and CQT 0.199. Offbeat chord is `B3 G#3 G#3 G#2`, and E is missing there. The whole-beat miss is the offbeat E reading after a silent downbeat.

## Repair

No class-miss beat in these six measures has pyin, Basic Pitch, and vocal CQT agreeing on a missing downbeat class. Beat 68 is the only downbeat miss whose downbeat-half audio still shows the missing class above the written Bass, and Basic Pitch and CQT still disagree on the loudest class. This pass did not search or adopt a rewrite.

## Verdict

Per-measure class-miss counts: m.11 2, m.43 2, m.37 2, m.27 2, m.17 2, m.2 1. Split: 4 downbeat misses, 6 smears, 1 silent downbeat. No class-miss beat in these measures is outside the known whole-beat miss list. The engine was not edited. The MP3 was not reconverted. `passed-studio.json` stayed identical to `passed-octave.json`.
