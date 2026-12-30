# Offbeat halves of the 14 whole-beat class smears

Date: 2026-12-24 22:32 MST. Diagnosis only. This pass did not edit `v2.py`, `studio.py`, `adjust.py`, `lyrics.py`, `pipeline.py`, `audio2shapenote.py`, or `shape-note`. MP3 not reconverted. Nothing committed. Hymns not scored.

## Frozen rule

On the 82.4% score, 14 whole-beat class misses already write the downbeat-half class: beats 35, 40, 44, 59, 64, 67, 117, 126, 145, 146, 167, 169, 170, and 174. Putting the whole-beat class onto those downbeats is already rejected, because it would move the downbeat off the pitch heard at the attack.

For each of those 14 beats, measure the offbeat half separately:

- offbeat pyin median and rounded class
- chord written at slot `beat*2+1`
- whether the offbeat class is already in that offbeat chord
- Basic Pitch and vocal CQT loudest class on that offbeat half
- whether Basic Pitch and CQT agree with the offbeat pyin class

Also recount the three whole-beat misses with no voiced downbeat half: beats 31, 55, and 106. `CLASS-remain-824.md` said their offbeats still hear F#, F, and E. Remeasure that.

A candidate repair exists only if an offbeat class is missing from the offbeat chord, Basic Pitch and vocal CQT both prefer that class over the pitch being left, the rewrite keeps clash <= 4.5, Bass >= 90/148, class >= 122/148, and real leaps do not rise unless the rewrite writes the class heard at that half-beat attack. If CQT and Basic Pitch disagree, pyin alone is not the match. Do not pull an offbeat class onto the downbeat. Offbeat pull was already rejected because held-out frames fell.

Hymns are not scored unless a song survivor passes those gates.

## Remeasured score

Score: `passed-studio.json`, identical to `passed-octave.json`. Voices: `explain_chord_probe.voices_from_json`. Pyin: `rank3_cover_probe.load_pyin` on `passed-studio.pyin.npz`. Median 42.08, already MIDI, not converted. Sampled on JSON `beat_seconds`. Listen chroma lag is not applied. Basic Pitch: `v2-cache.npz`, MIDI of bin k is 21+k. Vocal CQT: `vocals.cqt.npz`, bin 0 = MIDI 36. Offbeat windows are `[midpoint, beat_seconds[i+1])`. Current decoder path remains `rank3_cover_probe.decode_current`. This pass did not call `explain_chord_probe.decode_cached` or `class_gap_half_probe.decode_current`.

| Check | Remeasured |
|---|---:|
| JSON identity | identical |
| Notes | 1199 |
| Whole-beat class | 122/148 |
| Bass match | 90/148 |
| Real leaps | 14 |
| Clash | 4.5 |
| Listen sung class in the written chord | 82.4% of 148 |
| Listen lag / chroma | -50 / 0.824 |
| Key, tempo, meter | E major, 78 BPM, 4/4, pickup 1 |
| Beat 39 | `F#4 C#4 A3 D2` |

The remasured numbers match the expected current score, so scoring continued.

The 14 already-written downbeat-class beats remasured as 35, 40, 44, 59, 64, 67, 117, 126, 145, 146, 167, 169, 170, and 174.

Probe: `smear_offbeat_probe.py`. Log: `smear-offbeat.log`. Listen remasure: `smear-offbeat.listen.txt`.

## Per-beat table

Offbeat class is the rounded pyin median on the second half of the beat. Basic Pitch and CQT class loudness is the loudest octave of that class on the same half. Agreement is whether that engine's loudest class equals the offbeat pyin class.

| Beat | Offbeat pyin | Offbeat chord | Offbeat class in chord | BP loudest | CQT loudest | BP agrees with pyin | CQT agrees with pyin |
|---:|---|---|---|---|---|---|---|
| 35 | 48.08 C, 15/16 | E4 E4 G#3 B2 | no | B 0.674 | B 3.913 | no | no |
| 40 | 43.98 G#, 17/17 | F#4 r A3 A2 | no | G# 0.684 | G# 3.209 | yes | yes |
| 44 | 43.13 G, 16/16 | E4 A3 A3 G#2 | no | G# 0.405 | G 3.648 | no | yes |
| 59 | 47.28 B, 16/16 | E4 E4 G#3 B2 | yes | G# 0.639 | B 3.144 | no | yes |
| 64 | 43.88 G#, 17/17 | F#4 G#3 A3 A2 | yes | G# 0.583 | G# 3.838 | yes | yes |
| 67 | 46.08 A#, 16/16 | E4 C#4 C#4 B2 | no | C# 0.567 | B 4.757 | no | no |
| 117 | 39.98 E, 15/17 | r r E3 E2 | yes | F# 0.267 | F# 1.363 | no | no |
| 126 | 43.98 G#, 17/17 | F#4 r A3 A2 | no | G# 0.676 | G# 3.204 | yes | yes |
| 145 | 47.28 B, 16/16 | E4 E4 G#3 B2 | yes | G# 0.593 | B 3.106 | no | yes |
| 146 | 41.98 F#, 16/16 | E4 B3 A2 F#2 | yes | F# 0.543 | F# 3.048 | yes | yes |
| 167 | 40.08 E, 14/17 | G#4 E4 C#3 E3 | yes | E 0.594 | E 2.733 | yes | yes |
| 169 | 47.28 B, 16/16 | E4 B3 G#3 B2 | yes | G# 0.607 | B 3.126 | no | yes |
| 170 | 41.98 F#, 16/16 | E4 B3 A2 F#2 | yes | F# 0.546 | F# 3.058 | yes | yes |
| 174 | 43.88 G#, 16/17 | F#4 D4 A3 A2 | no | G# 0.588 | G# 3.857 | yes | yes |

Of the 14 offbeats, **8 already write the offbeat class**: 59, 64, 117, 145, 146, 167, 169, and 170. **6 offbeat classes are missing**: 35, 40, 44, 67, 126, and 174.

On beats 59, 145, and 169 the offbeat already writes B. CQT loudest class is B. Basic Pitch loudest class is G#, a small margin above B. Those halves are already written, so they are outside the repair set.

Beat 117 already writes E. Both engines' loudest class is F#. The offbeat class is present, so that half is also outside the repair set.

## Silent-downbeat recount

Beats 31, 55, and 106 still have no voiced downbeat half. Their offbeats still hear the classes named in `CLASS-remain-824.md`.

| Beat | Downbeat pyin | Offbeat pyin | Claimed | Remeasured | Offbeat chord | Offbeat class in chord | BP loudest | CQT loudest |
|---:|---|---|---|---|---|---|---|---|
| 31 | none, 0 voiced | 41.98 F#, 5/17 | F# | F# | r r B2 E2 | no | F# 0.272 | F# 1.348 |
| 55 | none, 0 voiced | 40.58 F, 6/17 | F | F | D#4 B3 F#3 B2 | no | D# 0.487 | F# 2.070 |
| 106 | none, 0 voiced | 39.98 E, 16/16 | E | E | B3 G#3 G#3 G#2 | no | B 0.694 | G# 2.792 |

These three beats are whole-beat misses with a silent downbeat. They are not in the 14-beat smear set. Beat 31 is the only one of the three where Basic Pitch and CQT both agree with the offbeat pyin class. Beat 55 pyin F disagrees with both engines. Beat 106 pyin E disagrees with both engines. This pass did not freeze a rewrite on those three beats.

## Missing offbeat classes

A rewrite was searched only on the six missing offbeat halves, and only on the offbeat slot. The downbeat chord was left unchanged. Two-part class rewrite and Lead-rest class fill were not searched.

### Beats 40 and 126

Offbeat pyin is G# on every frame. Basic Pitch and CQT both hear G# as the loudest class. The offbeat chord is `F#4 r A3 A2`. G# is missing. No one-part G# rewrite is a legal chord against written F# and A. Lead is silent; a Lead G# insert also fails order or chord. These two halves have audio agreement and no legal rewrite.

### Beat 174

Offbeat pyin is G# 43.88. Basic Pitch and CQT both hear G# as the loudest class. The offbeat chord is `F#4 D4 A3 A2`. G# is missing. No one-part G# rewrite is a legal chord against written F#, D, and A.

### Beat 35

Offbeat pyin is C 48.08. C is off-key in E major. Basic Pitch C is 0.120, rank 5. CQT C is 1.832. Both engines' loudest class is B, already written. The offbeat chord is `E4 E4 G#3 B2`.

Legal one-part C rewrites exist on Baritone and Bass. They keep class 122/148, Bass 90/148, and clash 4.5. Baritone G#3 to C3 and Bass B2 to C2 raise real leaps. Baritone G#3 to C4 and Bass B2 to C3 keep leaps at 14. None of them is a match: Basic Pitch and CQT both still prefer the pitch being left, and neither engine's loudest class is C. Pyin C is not the match.

### Beat 44

Offbeat pyin is G 43.13. CQT loudest class is G 3.648. Basic Pitch loudest class is G# 0.405; G is 0.315, rank 2. The engines disagree, so pyin G is not the match. The only legal rewrite is Bass G#2 to G2 or G3. CQT prefers G over G#2. Basic Pitch still prefers G#2. Both-prefer fails.

### Beat 67

Offbeat pyin is A# 46.08. A# is off-key. Basic Pitch loudest class is C# 0.567; A# is 0.153, rank 7. CQT loudest class is B 4.757; A# is 3.291. The engines disagree with each other and with pyin. The only legal rewrite is Bass B2 to A#2. It keeps class 122, Bass 90, leaps 14, and clash 4.5. Basic Pitch and CQT both still prefer written B2. This is the same off-key A# offbeat noted on the earlier 80.4% score, now remasured on the 82.4% score.

## Gate rows that still fail the audio check

Nine legal one-part rewrites keep clash <= 4.5, Bass >= 90/148, and class >= 122/148. Real leaps stay 14, or rise only on a rewrite that writes the offbeat class. None of those nine has Basic Pitch and vocal CQT both preferring the missing class over the pitch being left.

| Beat | Rewrite | Class | Bass | Leaps | Clash | Both engines prefer the missing class |
|---:|---|---:|---:|---:|---:|---|
| 35 | Baritone G#3 to C3, slot | 122 | 90 | 16 | 4.5 | no. BP 0.120 vs G#3 0.630; CQT 1.832 vs 1.921 |
| 35 | Baritone G#3 to C4, slot | 122 | 90 | 14 | 4.5 | no. same class strengths |
| 35 | Bass B2 to C2, slot | 122 | 90 | 16 | 4.5 | no. BP 0.120 vs B2 0.674; CQT 1.832 vs 3.913 |
| 35 | Bass B2 to C2, whole | 122 | 90 | 15 | 4.5 | no. same class strengths |
| 35 | Bass B2 to C3, slot | 122 | 90 | 14 | 4.5 | no. same class strengths |
| 35 | Bass B2 to C3, whole | 122 | 90 | 14 | 4.5 | no. same class strengths |
| 44 | Bass G#2 to G2, slot | 122 | 90 | 14 | 4.5 | no. BP still prefers G#2; engines disagree |
| 44 | Bass G#2 to G3, slot | 122 | 90 | 16 | 4.5 | no. BP still prefers G#2; engines disagree |
| 67 | Bass B2 to A#2, slot | 122 | 90 | 14 | 4.5 | no. BP 0.153 vs B2 0.414; CQT 3.291 vs 4.757 |

No rewrite passed. Hymns were not scored.

## Verdict

**NO RULE.**

Of the 14 smear offbeats, 8 already write the offbeat class and 6 leave it unwritten. The six missing classes have no rewrite that both engines support and that keeps the song gates. Beats 40, 126, and 174 have agreeing G# audio and no legal G# chord. Beats 35, 44, and 67 fail the audio check. Offbeat class was not pulled onto any downbeat. The current score remains 1199 notes, class 122/148, Bass 90/148, real leaps 14, clash 4.5, listen 82.4%.
