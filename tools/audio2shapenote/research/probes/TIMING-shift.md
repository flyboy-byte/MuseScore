# Timing shift of the Passed All Sorrow class grid

Date: 2026-12-24 22:31 MST. Diagnosis only. Engine not edited. MP3 not reconverted. Notes not rewritten. No shift adopted. Model search and settings sweep not rerun.

## Frozen rule

Is the remaining class miss mostly a timing error? Score whole-beat class match and offbeat class match after shifting the written chord grid by -2, -1, 0, +1, and +2 half-beat slots, and after shifting the pyin windows by -1, 0, and +1 half beat. Also score Bass match within 1.5 semitones of the whole-beat pyin median under the same shifts.

A timing repair is interesting only if a nonzero shift raises whole-beat class above 122/148 AND does not drop Bass match below 90/148. A class rise that comes from comparing a beat to the neighboring beat's chord is not a match unless the downbeat-half class also moves onto the chord heard at that attack. Report the current 122/148 as the zero-shift baseline. Do not adopt a shift. Do not rewrite notes.

CANDIDATE only if a nonzero shift raises class above 122 and keeps Bass at least 90, and the downbeat-half check still supports that shift. Otherwise NO RULE.

Class match rule used tonight: a heard beat is a beat whose whole-beat pyin window has at least one voiced frame. Whole-beat class is the rounded pyin median on `[beat_seconds[i], beat_seconds[i+1])`. That class is a hit when it is in the chord written at slot `i*2`. Offbeat class uses the second half of the beat against the chord at slot `i*2+1`. JSON `beat_seconds` are recording times. Listen chroma lag is not applied to pyin samples.

Probe: `timing_shift_probe.py`. Log: `timing-shift.log`.  
Voices: `explain_chord_probe.voices_from_json`.  
Pyin: `rank3_cover_probe.load_pyin` on `passed-studio.pyin.npz`. Song pyin is already MIDI, median 42.08. Not converted.

## Remeasured baseline

`passed-studio.json` is identical to `passed-octave.json`.

| Check | Value |
|---|---|
| Notes | 1199 |
| Whole-beat class | 122/148 |
| Bass within 1.5 semitones | 90/148 |
| Real leaps | 14 |
| Clash | 4.5 |
| Listen class | 82.4% of 148 heard beats |
| Listen lag | -50 frames, chroma 0.824 |
| Pyin median | 42.08 MIDI |
| `grid_misfit` | steady 0.189, tracked 0.205 |
| First `beat_seconds` | 1.289 |
| Last `beat_seconds` | 152.058 |
| Beat 39 | `F#4 C#4 A3 D2` |

Zero-shift probe: class 122/148, offbeat 113/138, downbeat-half 123/140, Bass 90/148. The current 122/148 is the zero-shift baseline.

Listen class and lag are from `passed-studio.listen.fixed.txt`. This pass remasured class, Bass, leaps, and clash. It did not rerun listen.

## Shift table

Grid shift `k` compares beat `i` to the chord at slot `i*2+k`, and the offbeat to slot `i*2+1+k`. Pyin shift `s` moves each half-beat window by `s` half beats on the same `beat_seconds` grid. A pyin shift can change which windows have a voiced frame, so the heard count can leave 148.

| Shift | Whole-beat class | Offbeat class | Downbeat-half class | Bass |
|---|---:|---:|---:|---:|
| grid -2 | 102/148 | 87/138 | 94/140 | 53/148 |
| grid -1 | 102/148 | 100/138 | 94/140 | 62/148 |
| **grid 0, pyin 0** | **122/148** | **113/138** | **123/140** | **90/148** |
| grid +1 | 119/148 | 96/138 | 107/140 | 84/148 |
| grid +2 | 106/148 | 81/138 | 92/140 | 61/148 |
| pyin -1 | 126/167 | 107/140 | 96/137 | 92/167 |
| pyin +1 | 116/167 | 94/140 | 99/137 | 74/167 |

Every written-grid shift lowers whole-beat class and Bass. Grid +1 is the nearest miss: class 119/148, Bass 84/148, downbeat-half 107/140.

Pyin -1 is the only nonzero shift whose raw class count is above 122 and whose raw Bass count stays at least 90: class 126/167, Bass 92/167. The heard set grew from 148 to 167. On that larger set, class is 75.4% and Bass is 55.1%. Zero-shift class is 82.4% and Bass is 60.8%. Downbeat-half class falls from 123/140 to 96/137. The extra whole-beat hits come from scoring a window that is no longer the attack of that beat. The downbeat-half class does not move onto the chord at that attack.

Pyin +1 lowers class to 116/167, Bass to 74/167, and downbeat-half to 99/137.

Best nonzero raw counts: class 126/167 and Bass 92/167, at pyin -1. Best shift that keeps 148 heard beats: the zero-shift baseline, 122/148 and 90/148.

## Verdict

**NO RULE.**

No written-grid shift raises class above 122/148. Pyin -1 raises the raw class count to 126 and the raw Bass count to 92, and the downbeat-half check does not support that shift. No shift was adopted. No notes were rewritten.
