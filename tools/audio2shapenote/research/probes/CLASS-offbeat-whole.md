# Offbeat rewrite of whole-beat class misses whose downbeat already writes the attack

Date: 2026-12-24. Diagnosis only. This agent did not edit the engine. MP3 not reconverted.

Probe: `class_offbeat_whole_diag.py`  
Log: `class-offbeat-whole.log`  
Score: `passed-studio.json`, 1197 notes. Whole-beat class 119/148. Bass 87/148. Real leaps 14. Clash 4.5. Held-out frames baseline 94.05. Listen class 80.4%.  
Voices: `explain_chord_probe.voices_from_json`.  
Pyin: `rank3_cover_probe.load_pyin` on `passed-studio.pyin.npz`. Song pyin is already MIDI (median 42.08). Sampled on JSON `beat_seconds`. Listen chroma lag is not applied.  
Class is scored at beat-start slot `i*2` against the rounded pyin median class on that beat. Downbeat class is the rounded pyin median on `[beat_seconds[i], midpoint)`. Offbeat class is the rounded pyin median on `[midpoint, beat_seconds[i+1])`. A heard beat is a beat whose pyin window has at least one voiced frame. Measure uses pickup 1: beat 0 is the pickup, measure `n` starts at beat `1+(n-1)*4`.

A rewrite that raises the whole-beat class metric by moving a downbeat whose half-beat already writes the heard attack class is not a match to the recording. Offbeat-to-downbeat pull, CLASS-14, CLASS-15, and pyin leap hold were not remeasured.

## Recount

| | Count |
|---|---:|
| Heard beats | 148 |
| Whole-beat class hits | 119 |
| Whole-beat class misses | **29** |
| Downbeat chord already has the whole-beat class | **0** |
| Downbeat half-beat hears a different class from the whole-beat median | **18** |
| Downbeat half-beat class missing from the downbeat chord | **15** |

The 29 whole-beat misses are beats 7, 31, 35, 39, 40, 43, 44, 55, 59, 64, 67, 68, 79, 85, 93, 106, 107, 117, 125, 126, 145, 146, 150, 154, 167, 169, 170, 174, and 178.

The 18 different-heard beats are 35, 40, 44, 59, 64, 67, 68, 117, 126, 145, 146, 150, 154, 167, 169, 170, 174, and 178.

The 15 missing-downbeat-class beats are 7, 31, 39, 43, 55, 68, 79, 85, 93, 106, 107, 125, 150, 154, and 178.

Those two lists overlap on beats 68, 150, 154, and 178: the downbeat hears a class other than the whole-beat class, and that downbeat class is also missing. Exclusive counts: 14 misses already write the attack class, 8 misses hear the whole-beat class on the downbeat and leave it unwritten, and 7 misses hear a different or silent downbeat class and leave that class unwritten. Beats 31, 55, and 106 have no voiced downbeat half-beat.

No whole-beat miss already writes the whole-beat class on the downbeat. That follows from scoring class on the beat-start chord.

## Beats 40 and 126

| Beat | Whole MIDI | Whole class | Downbeat MIDI | Downbeat class | Offbeat class | Downbeat SATB | Written Bass | Distance to whole-beat pyin |
|---:|---:|---|---:|---|---|---|---|---:|
| 40 | 42.88 | G | 42.03 | F# | G# | F#4 r A3 F#2 | F#2 | 0.88 |
| 126 | 42.58 | G | 42.03 | F# | G# | F#4 r A3 F#2 | F#2 | 0.58 |

Both downbeat halves still hear F#, and F# is already written. The offbeat halves hear G#, not G. F# with G is not a legal chord. These two beats stay out of the rewrite set.

## The 14 misses whose downbeat already writes the attack class

| Beat | Whole | Down | Off | Downbeat SATB | Offbeat SATB | Offbeat hears whole-beat class | Offbeat already writes it |
|---:|---|---|---|---|---|---|---|
| 35 | G# 43.68 | F# 42.08 | C 48.08 | F#4 C#4 A3 A2 | E4 E4 G#3 B2 | no | yes |
| 40 | G 42.88 | F# 42.03 | G# 43.98 | F#4 r A3 F#2 | F#4 r A3 A2 | no | no |
| 44 | G# 43.88 | A 44.98 | G 43.13 | E4 A3 A3 A2 | E4 A3 A3 G#2 | no | yes |
| 59 | B 47.28 | A 45.13 | B 47.28 | F#4 C#4 A3 A2 | E4 E4 G#3 B2 | yes | yes |
| 64 | G 43.08 | F# 41.98 | G# 43.88 | F#4 D4 A3 F#2 | F#4 G#3 A3 A2 | no | no |
| 67 | A# 45.98 | A 45.08 | A# 46.08 | E4 C#4 C#4 A2 | E4 C#4 C#4 B2 | yes | no |
| 117 | B 47.18 | E 52.18 | E 39.98 | G#3 E3 E3 E2 | r r E3 E2 | no | no |
| 126 | G 42.58 | F# 42.03 | G# 43.98 | F#4 r A3 F#2 | F#4 r A3 A2 | no | no |
| 145 | B 47.28 | A 45.13 | B 47.28 | F#4 C#4 A3 A2 | E4 E4 G#3 B2 | yes | yes |
| 146 | G# 44.38 | B 46.98 | F# 41.98 | E4 B3 B2 B2 | E4 B3 A2 F#2 | no | no |
| 167 | C 48.38 | C# 48.83 | E 40.08 | G#4 B3 C#3 C#3 | G#4 E4 C#3 E3 | no | no |
| 169 | B 47.28 | A 44.98 | B 47.28 | F#4 C#4 A3 A2 | E4 B3 G#3 B2 | yes | yes |
| 170 | G# 44.38 | B 46.98 | F# 41.98 | E4 B3 B2 B2 | E4 B3 A2 F#2 | no | no |
| 174 | G 43.28 | F# 41.98 | G# 43.88 | F#4 D4 A3 F#2 | F#4 D4 A3 A2 | no | no |

Beats 117, 146, and 170 still write the class heard at the attack. Beat 117 downbeat half-beat is 52.18, class E. Beats 146 and 170 downbeat half-beats are 46.98, class B. Their offbeat halves hear E and F#, not the whole-beat class. Putting B or G# on those downbeats would raise the whole-beat metric and move the attack off the pitch heard there.

On 10 of the 14, the offbeat half-beat does not hear the whole-beat class, so an offbeat rewrite onto that class would write a pitch the later half-beat did not hear. On beats 35 and 44 the offbeat already writes the whole-beat class even though the offbeat median is another class; copying that class back onto the downbeat is the rejected offbeat-to-downbeat pull.

On beats 59, 145, and 169 the offbeat hears B and already writes B. The whole-beat miss is the downbeat, which hears A and writes A. An offbeat rewrite has nothing to add.

## Beat 67, the only offbeat candidate

Beat 67 is the only one of the 14 where the downbeat writes the attack class, the offbeat hears the whole-beat class, and the offbeat does not yet write that class.

The downbeat half-beat has 3 voiced frames, all A, median 45.08. A is written. That downbeat stays.

The offbeat half-beat has 16 voiced frames, median 46.08, class A#. Frame classes on that half are A# 6, A 4, B 3, C# 2, G 1. Whole-beat median 45.98 rounds to A# by 0.02. A# is off-key in E major. Offbeat-half Basic Pitch of A#2 is 0.153. Offbeat-half Basic Pitch of the written Bass B2 is 0.414.

A slot rewrite of offbeat Bass B2 to A#2 leaves the downbeat E4 C#4 C#4 A2, writes E4 C#4 C#4 A#2, keeps SATB and `v2.is_chord` through the rare diminished set, leaves real leaps at 14, leaves Bass at 87/148, and leaves clash at 4.5. The whole-beat class metric stays 119/148, because that metric reads the downbeat chord.

That rewrite is not frozen. It writes an off-key class, Basic Pitch prefers the written B, the offbeat frames are mixed, and the class score would not move. One song slot is not a rule.

No other one-part or two-part offbeat rewrite on the 14 keeps the downbeat, writes the whole-beat class on a half-beat that hears it, and survives the leap and Bass guards.

## Frozen repair

**NO RULE.**

Hymns were not scored. No threshold was invented. The rejected offbeat-to-downbeat pull was not remeasured.

## Verdict

**NO RULE.** Whole-beat class misses remain 29. Split: 0 already write the whole-beat class on the downbeat, 18 hear a different downbeat class, 15 miss the downbeat class. Of the 14 whose downbeat already writes the attack class, 10 offbeats do not hear the whole-beat class, 3 already write it, and beat 67's offbeat A# rewrite is off-key, weakly supported, and leaves class at 119/148. Engine files were not edited by this diagnosis. MP3 not reconverted. Current gates remain class 119/148, Bass 87/148, real leaps 14, clash 4.5, held-out frames 94.05.
