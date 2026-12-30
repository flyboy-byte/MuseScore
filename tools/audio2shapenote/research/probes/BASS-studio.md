# Bass check: studio score vs sung line, Passed All Sorrow

Date: 2026-12-24. Read-only. The song was not reconverted.

Files:
- Vocals: `vocals.wav`
- Score report: `passed-studio.json` (beat times are recording times; voices Tenor, Lead, Baritone, Bass)
- Vocal pitch cache: `passed-studio.pyin.npz` (same pyin settings as `listen.py`: fmin 70, fmax 700, hop 512)
- Basic Pitch cache: `v2-cache.npz` (`note`, `onset`, `times`; 13610 frames)

Heard beat: median voiced MIDI in `[beat_seconds[i], beat_seconds[i+1])`. Bass match: written Bass sounding and `|sung - written| <= 1.5` semitones. That reproduces the fixed listen numbers: 148 heard beats, Bass match 84/148 = 56.8%.

A monophonic tracker follows one strong line, often the lowest. The quartet sings together, so a tracker miss is a disagreement with that one line.

## 1. Bass miss counts

64 of 148 heard beats miss written Bass.

| Class | Rule | Count |
|---|---|---:|
| Octave error | same pitch class, distance 9–15 semitones | **10** |
| Neighbour | distance 2–4 semitones | **18** |
| Other | every remaining miss | **36** |

Other breaks down as:
- 5 near misses, 1.5–2 semitones (includes the opening E2 vs F#2 at 4.37 s, distance 1.92)
- 14 misses of more than 4 and less than 9 semitones (includes m.6 E2 vs G#2, distance 4.02)
- 16 misses of 9 or more semitones with a different pitch class (tracker near E2 or D2 while Bass is written G#3, F#3, B3, A3, or G3)
- 1 beat with no Bass note sounding (m.22, 66.67 s, tracker G#3)

Octave misses, all same pitch class:

| Measure | Time | Tracked | Written Bass | Distance |
|---|---|---|---|---:|
| 9 | 27.44 s | 40.1 E2 | E3 | 11.92 |
| 20 | 60.52 s | 40.1 E2 | E3 | 11.92 |
| 28 | 86.67 s | 40.0 E2 | E3 | 12.02 |
| 29 | 89.75 s | 51.8 E3 | E2 | 11.78 |
| 29 | 90.52 s | 51.9 E3 | E2 | 11.88 |
| 30 | 93.60 s | 40.1 E2 | E3 | 11.92 |
| 36 | 109.75 s | 41.6 F#2 | F#3 | 12.42 |
| 47 | 145.13 s | 40.0 E2 | E3 | 12.02 |
| 48 | 148.21 s | 40.0 E2 | E3 | 12.02 |
| 48 | 148.98 s | 40.0 E2 | E3 | 12.02 |

Nine of those ten octave misses arrive by step or leap smaller than an octave: C#3→E3, B2→E3, B2→E2, B2→F#3, F#3→E3. Only m.48 enters E3 by an octave leap from E2.

## 2. Basic Pitch support on the octave misses

`v2-cache.npz` is present. Support means mean `note` activation ≥ 0.25 in the beat window, MIDI bins 21–108. Activation at a pitch can come from any singer, so E3 support does not by itself name the Bass singer.

| Measure | Time | Written mean/max | Tracked-octave mean/max | Support | Stronger mean |
|---|---|---|---|---|---|
| 9 | 27.44 s | E3 0.730/0.871 | E2 0.142/0.325 | written | written |
| 20 | 60.52 s | E3 0.418/0.739 | E2 0.333/0.666 | both | written |
| 28 | 86.67 s | E3 0.322/0.641 | E2 0.139/0.248 | written | written |
| 29 | 89.75 s | E2 0.480/0.667 | E3 0.552/0.780 | both | tracked |
| 29 | 90.52 s | E2 0.620/0.706 | E3 0.634/0.692 | both | tracked |
| 30 | 93.60 s | E3 0.734/0.855 | E2 0.153/0.313 | written | written |
| 36 | 109.75 s | F#3 0.513/0.648 | F#2 0.118/0.144 | written | written |
| 47 | 145.13 s | E3 0.600/0.823 | E2 0.330/0.656 | both | written |
| 48 | 148.21 s | E3 0.606/0.698 | E2 0.364/0.507 | both | written |
| 48 | 148.98 s | E3 0.491/0.569 | E2 0.638/0.838 | both | tracked |

Totals at mean ≥ 0.25: **written 4, both 6, tracked 0, neither 0**. The same four-way split holds at mean ≥ 0.20, mean ≥ 0.30, and max ≥ 0.40.

On 7 of 10 octave misses the written octave has the higher mean. The tracker’s E2 is weak on m.9, m.28, m.30, and m.36. Measure 29 is the reverse case: both E2 and E3 are present, Lead and Baritone are written E3, and the tracker sits on E3 while Bass stays E2. On m.48 at 148.98 s the tracker octave is stronger, and the page still writes E3.

## 3. Opening measures, beat by beat

Pickup is measure 0. The table covers measure 0 through measure 8. pyin has no voiced frame before 4.69 s, so the first heard beat is 4.37 s with a short voiced tail. Unheard beats have no tracked MIDI. Basic Pitch still shows the written Bass pitch on those beats.

Pitch-class disagreement is scored only when a tracked pitch exists. Every heard opening miss is a pitch-class disagreement. None is an octave error.

| Meas | Beat | Time | Tracked MIDI | Written Bass | Dist | Result | Pitch-class disagreement |
|---|---:|---:|---:|---|---:|---|---|
| 0 | 0 | 1.29 s | — | E2 | — | unheard | — |
| 1 | 1 | 2.06 s | — | E2 | — | unheard | — |
| 1 | 2 | 2.83 s | — | E2 | — | unheard | — |
| 1 | 3 | 3.60 s | — | E2 | — | unheard | — |
| 1 | 4 | 4.37 s | 40.1 | F#2 | 1.92 | miss, other | yes (E vs F#) |
| 2 | 5 | 5.13 s | 42.0 | A2 | 3.02 | miss, neighbour | yes (F# vs A) |
| 2 | 6 | 5.90 s | — | G#2 | — | unheard | — |
| 2 | 7 | 6.67 s | 37.2 | E2 | 2.82 | miss, neighbour | yes (C# vs E) |
| 2 | 8 | 7.44 s | — | E2 | — | unheard | — |
| 3 | 9 | 8.21 s | — | E2 | — | unheard | — |
| 3 | 10 | 8.98 s | 40.0 | E2 | 0.02 | match | no |
| 3 | 11 | 9.75 s | — | E2 | — | unheard | — |
| 3 | 12 | 10.52 s | — | F#2 | — | unheard | — |
| 4 | 13 | 11.29 s | 47.0 | B2 | 0.02 | match | no |
| 4 | 14 | 12.06 s | 47.0 | B2 | 0.02 | match | no |
| 4 | 15 | 12.83 s | — | B2 | — | unheard | — |
| 4 | 16 | 13.60 s | — | E2 | — | unheard | — |
| 5 | 17 | 14.37 s | — | E2 | — | unheard | — |
| 5 | 18 | 15.13 s | 40.0 | E2 | 0.02 | match | no |
| 5 | 19 | 15.90 s | 40.2 | E2 | 0.18 | match | no |
| 5 | 20 | 16.67 s | — | F#2 | — | unheard | — |
| 6 | 21 | 17.44 s | — | A2 | — | unheard | — |
| 6 | 22 | 18.21 s | 40.0 | G#2 | 4.02 | miss, other | yes (E vs G#) |
| 6 | 23 | 18.98 s | — | E2 | — | unheard | — |
| 6 | 24 | 19.75 s | 40.1 | E2 | 0.08 | match | no |
| 7 | 25 | 20.52 s | 40.1 | E2 | 0.08 | match | no |
| 7 | 26 | 21.29 s | 40.0 | E2 | 0.02 | match | no |
| 7 | 27 | 22.06 s | — | C#3 | — | unheard | — |
| 7 | 28 | 22.83 s | — | B2 | — | unheard | — |
| 8 | 29 | 23.60 s | 40.0 | B2 | 7.02 | miss, other | yes (E vs B) |
| 8 | 30 | 24.37 s | — | E2 | — | unheard | — |
| 8 | 31 | 25.14 s | 42.0 | E2 | 1.98 | miss, other | yes (F# vs E) |
| 8 | 32 | 25.90 s | 47.0 | G#2 | 2.98 | miss, neighbour | yes (B vs G#) |

Heard opening beats: 15. Matches: 8. Misses: 7, all pitch-class disagreements.

Basic Pitch on the heard opening misses favours the written Bass on five of seven beats:

| Time | Tracked | Written | Written mean/max | Tracked-bin mean/max |
|---|---|---|---|---|
| 4.37 s | E2 | F#2 | 0.284/0.680 | 0.113/0.149 |
| 5.13 s | F#2 | A2 | 0.448/0.560 | 0.100/0.106 |
| 6.67 s | C#2 | E2 | 0.353/0.662 | 0.099/0.104 |
| 18.21 s | E2 | G#2 | 0.253/0.646 | 0.128/0.260 |
| 23.60 s | E2 | B2 | 0.624/0.782 | 0.435/0.659 |
| 25.14 s | F#2 | E2 | 0.176/0.292 | 0.187/0.724 |
| 25.90 s | B2 | G#2 | 0.262/0.810 | 0.462/0.853 |

The 4.37 s opening miss is a real pitch-class disagreement between the tracker and the page. Basic Pitch’s F#2 activation is stronger than its E2 activation on that beat, and the lowest strong Basic Pitch bin is F#2. The same pattern holds at 5.13 s, 6.67 s, 18.21 s, and 23.60 s. At 25.14 s both bins are weak. At 25.90 s the tracked B2 is stronger than written G#2; Baritone is written B2 on that beat.

## 4. Octave-leap fold

Rule tested: walk the written Bass notes left to right; when a note is exactly 12 semitones from the previous Bass pitch, move it by an octave toward that previous pitch. The previous pitch used is the already folded pitch.

Result against the same 148 heard beats: Bass match **84 → 72**. Beats repaired: **0**. Beats that currently match and would miss after the fold: **12**.

Measures where that rule makes the page worse: **12, 18, 20, 21, 24, 34, 46, 47, 49**.

Those worse beats are places where the tracker already agrees with the written octave, and the fold moves Bass to the other octave. Examples: m.12 at 38.21 s tracker 52.0 and written E3, folded to E2; m.20 at 61.29 s tracker 40.1 and written E2, folded to E3.

A wider fold of every leap of 12 semitones or more gives the same 84 → 72 result. A run fold that also rewrites later notes still sitting on the leaped pitch repairs only the two m.48 octave misses, drops the match to 68/148, and makes measures **12, 13, 18, 20, 21, 24, 34, 46, 47, 49** worse.

The fold misses the Bass problem because 9 of 10 octave errors were written as a third or a fifth, and because the large misses are often a different pitch class: tracker on E2, page on G#3, F#3, B3, or A3.

## Verdict

On recording beat times the studio Bass misses the tracked vocal line on 64 of 148 heard beats: 10 octave errors, 18 neighbours, and 36 others. The octave errors are real disagreements with that tracker, and Basic Pitch supports the written octave on 4 of them and both octaves on the other 6; it never supports the tracked octave alone. The opening heard misses are pitch-class disagreements, and on the first of them, at 4.37 s, the tracker’s E2 is the weaker Basic Pitch bin beside the written F#2. Folding Bass octave leaps back toward the previous Bass pitch lowers the recording match from 84 to 72 and makes measures 12, 18, 20, 21, 24, 34, 46, 47, and 49 worse, because most of the page’s high Bass notes were approached by a third or a fifth, and because several of those octave leaps currently match the tracker.
