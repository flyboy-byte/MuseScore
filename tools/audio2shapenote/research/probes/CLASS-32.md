# CLASS-32: remaining sung-class misses

Date: 2026-12-24. Diagnosis only. Engine not edited. MP3 not reconverted.

Probe: `class32_diag.py`  
Score: `passed-studio.json`, 1197 notes. Class 116/148. Bass 87/148. Real leaps 22. Clash 4.5.  
Voices: `explain_chord_probe.voices_from_json`.  
Pyin: `passed-studio.pyin.npz`, already MIDI, sampled on JSON `beat_seconds` with no listen chroma lag.  
Vocal CQT: `vocals-leap.cqt.npz`, bin 0 = MIDI 36, 48 bins.  
Basic Pitch: `v2-cache.npz`, MIDI of bin k is 21+k.  
Class is scored at beat-start slot `i*2` against the rounded pyin median class on that beat.

A heard beat is a beat whose pyin window has at least one voiced frame. A miss is a heard beat whose sung class is absent from the written chord at the beat start. Measure uses pickup 1: beat 0 is the pickup, measure `n` starts at beat `1+(n-1)*4`.

Basic Pitch rank is among in-key classes, using the loudest MIDI bin of each class on the beat. CQT rank is among all 12 classes, using the loudest octave of each class. A legal rewrite moves one part's whole downbeat note, or fills a silent downbeat part, onto an in-range pitch of the sung class. Every slot of that note must keep high-to-low SATB order and `v2.is_chord`. The move must not create a new real leap on that part. A leap-removing rewrite is a legal rewrite that also lowers `weak_leap_probe.real_leaps`.

## Counts

| | Count |
|---|---:|
| Heard beats | 148 |
| Class misses | **32** |
| Offbeat of the same beat already writes the sung class | **11 / 32** |
| Sung class is CQT rank 1 | **6 / 32** |
| Basic Pitch hears the sung class at >= 0.25 | **17 / 32** |
| A legal leap-removing rewrite exists | **1 / 32** |
| A legal rewrite with no new real leap exists | 29 / 32 |
| Sung class is in key | 19 / 32 |
| A real leap touches the beat | 10 / 32 |

The six CQT rank-1 misses are beats 31, 44, 59, 130, 145, and 169. Beats 31, 40, and 126 have no legal single-part rewrite.

The one leap-removing miss is beat 130, measure 33. Baritone writes C#4 for slots 260-261, then leaps to E3. The sung class is G#. Moving that whole Baritone note to G#3 keeps SATB order and a legal chord, removes the C#4 to E3 leap, and does not create a new leap. Slot-only rewrite of the downbeat would split C#4 / G#3 / C#4 and leave the leap in place.

Measure 23 beat 91 hears F#2. The page writes C#4 C#4 A3 A2. CQT loudest class is C#. Bass A2 to F#2 is a legal class rewrite and does not remove a leap. That Bass move is not used.

Measure 26 beat 104 hears E. The offbeat already writes E3. Legal downbeat moves exist and none removes a leap.

## Miss table

| Beat | Time | Measure | Sung MIDI | Class | SATB | Offbeat has class | BP | BP rank in key | CQT rank | Loudest CQT | Leap into or out | Legal rewrite | Leap-removing rewrite |
|---:|---:|---|---:|---|---|---|---:|---:|---:|---|---|---|---|
| 7 | 6.673 | 2 | 37.18 | C# | G#3 E3 E3 E2 | no | 0.104 | 7 | 11 | E | no | yes | no |
| 31 | 25.135 | 8 | 41.98 | F# | r G#3 E3 E2 | no | 0.187 | 1 | 1 | F# | no | no | no |
| 35 | 28.212 | 9 | 43.68 | G# | F#4 C#4 A3 A2 | yes | 0.390 | 2 | 4 | B | no | yes | no |
| 39 | 31.289 | 10 | 38.08 | D | F#4 C#4 A3 E2 | yes | 0.555 | off-key | 2 | A | no | yes | no |
| 40 | 32.058 | 10 | 42.88 | G | F#4 r A3 F#2 | no | 0.119 | off-key | 2 | G# | no | no | no |
| 43 | 34.366 | 11 | 44.98 | A | E4 C#4 C#4 C#3 | yes | 0.268 | 3 | 4 | A# | no | yes | no |
| 44 | 35.135 | 11 | 43.88 | G# | E4 A3 A3 A2 | yes | 0.263 | 2 | 1 | G# | no | yes | no |
| 55 | 43.596 | 14 | 40.58 | F | D#4 B3 F#3 B2 | no | 0.118 | off-key | 5 | F# | no | yes | no |
| 59 | 46.673 | 15 | 47.28 | B | F#4 C#4 A3 A2 | yes | 0.355 | 2 | 1 | B | Baritone G#3@119->A2@121 out | yes | no |
| 64 | 50.519 | 16 | 43.08 | G | F#4 D4 A3 F#2 | no | 0.133 | off-key | 2 | G# | no | yes | no |
| 67 | 52.827 | 17 | 45.98 | A# | E4 C#4 C#4 A2 | no | 0.132 | off-key | 2 | B | no | yes | no |
| 68 | 53.596 | 17 | 43.08 | G | E4 r C#4 F#2 | no | 0.304 | off-key | 2 | F# | Baritone C#4@137->E3@138 out | yes | no |
| 79 | 62.058 | 20 | 44.98 | A | E4 C#4 C#4 E2 | yes | 0.720 | 2 | 3 | E | no | yes | no |
| 85 | 66.673 | 22 | 56.08 | G# | r r E3 E2 | no | 0.108 | 4 | 8 | B | no | yes | no |
| 91 | 71.289 | 23 | 41.88 | F# | C#4 C#4 A3 A2 | no | 0.245 | 4 | 4 | C# | no | yes | no |
| 93 | 72.827 | 24 | 37.18 | C# | G#3 G#3 B2 B2 | no | 0.105 | 7 | 11 | B | no | yes | no |
| 104 | 81.289 | 26 | 39.98 | E | B4 B3 B3 G#3 | yes | 0.360 | 3 | 5 | B | no | yes | no |
| 106 | 82.827 | 27 | 39.98 | E | F#4 A3 A3 F#2 | no | 0.281 | 6 | 10 | G# | no | yes | no |
| 107 | 83.596 | 27 | 39.98 | E | F#4 C#4 A3 A2 | yes | 0.388 | 3 | 2 | C# | no | yes | no |
| 117 | 91.289 | 30 | 47.18 | B | G#3 E3 E3 E2 | no | 0.262 | 3 | 5 | F# | Tenor G#3@230->B4@236 out; Lead E3@230->C#4@239 out | yes | no |
| 125 | 97.443 | 32 | 38.08 | D | F#4 C#4 A3 E2 | yes | 0.607 | off-key | 2 | A | no | yes | no |
| 126 | 98.212 | 32 | 42.58 | G | F#4 r A3 F#2 | no | 0.120 | off-key | 2 | G# | no | no | no |
| 130 | 101.289 | 33 | 43.88 | G# | E4 A3 C#4 A2 | no | 0.258 | 2 | 1 | G# | Baritone C#4@260->E3@262 out | yes | **yes, Baritone C#4->G#3, leaps 22->21** |
| 145 | 112.827 | 37 | 47.28 | B | F#4 C#4 A3 A2 | yes | 0.352 | 2 | 1 | B | Baritone G#3@291->B2@292 out | yes | no |
| 146 | 113.596 | 37 | 44.38 | G# | E4 B3 B2 B2 | no | 0.232 | 3 | 5 | F# | Baritone G#3@291->B2@292 into | yes | no |
| 150 | 116.673 | 38 | 43.18 | G | F#4 D4 A3 D3 | no | 0.134 | off-key | 2 | G# | Bass F#2@298->D3@300 into | yes | no |
| 154 | 119.750 | 39 | 43.08 | G | E4 r C#4 F#2 | no | 0.290 | off-key | 2 | F# | Baritone C#4@309->E3@310 out | yes | no |
| 167 | 129.750 | 42 | 48.38 | C | G#4 B3 C#3 C#3 | no | 0.158 | off-key | 4 | C# | no | yes | no |
| 169 | 131.289 | 43 | 47.28 | B | F#4 C#4 A3 A2 | yes | 0.356 | 2 | 1 | B | Baritone G#3@339->B2@340 out | yes | no |
| 170 | 132.058 | 43 | 44.38 | G# | E4 B3 B2 B2 | no | 0.238 | 3 | 5 | F# | Baritone G#3@339->B2@340 into | yes | no |
| 174 | 135.135 | 44 | 43.28 | G | F#4 D4 A3 F#2 | no | 0.130 | off-key | 2 | G# | no | yes | no |
| 178 | 138.212 | 45 | 43.08 | G | E4 r r F#2 | no | 0.281 | off-key | 2 | F# | no | yes | no |

On beats 146 and 170, holding Baritone on G#3 would remove the incoming leap and create a new leap from G#3 to the following A2, so that rewrite is not legal. That is the same net-leap result as the rejected sung-class leap hold.

## Frozen repair

The table supports one new repair, and only one miss can drop a leap.

On a heard beat, if the in-key sung class is missing from the written chord at the beat start, and a sounding part's note at that beat start is the source or destination of a real leap, rewrite that whole note onto an in-range pitch of the sung class. Keep the rewrite only when every slot of the note stays in SATB order and a legal chord, the rewrite creates no new real leap on that part, and the real-leap count falls. If more than one rewrite qualifies, take the one that drops the most leaps, then the smallest pitch change.

This is not a loudest-CQT cover, not a rank 2-3 cover, not an offbeat pull, not a hole fill, and not a sung-class leap hold. Those rules either ignore leaps or restore the previous pitch. This rule fires only when putting the sung class on the leaping note removes a real leap.

Rejected rules listed in the task were not remeasured.
