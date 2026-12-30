# Remaining sung-class misses on the 81.8% score

Date: 2026-12-24 21:44. Diagnosis only. This pass did not edit `v2.py`, `studio.py`, `adjust.py`, `lyrics.py`, `pipeline.py`, `audio2shapenote.py`, or `shape-note`. MP3 not reconverted. Nothing committed. Hymns not scored.

Score: `passed-studio.json` after `follow_downbeat_bass`, 1198 notes, E major, 78 BPM, 4/4, pickup 1. Whole-beat class 121/148. Bass 89/148. Real leaps 14. Clash 4.5. Held-out frames baseline 94.05. Listen class 81.8%.

Voices: `explain_chord_probe.voices_from_json`.  
Pyin: `rank3_cover_probe.load_pyin` on `passed-studio.pyin.npz`. Song pyin is already MIDI (median 42.08). Sampled on JSON `beat_seconds`. Listen chroma lag is not applied.  
Basic Pitch: `v2-cache.npz`, MIDI of bin k is 21+k.  
Helpers: `class_downbeat_diag.miss_sets`. Downbeat class is the rounded pyin median on the first half of the beat. A real miss is a heard beat whose whole-beat class and downbeat-half class are both missing from the chord at slot `beat*2`.

Rejected families were not remeasured: pyin leap hold, CLASS-15, CLASS-14, offbeat pull, broad other-part unison fallback, CLASS-far, two-part class rewrite, mixed-downbeat rewrite, attack-mode Bass rewrite, rank 2-3 class cover, chroma cover, loudest-CQT class cover, Lead-rest class fill.

Already adopted and cleared on this score: beat 79 Baritone C#4 to A3 (`lift_other_unison`), beat 125 Bass E2 to D2 and beat 149 Bass F#2 to D2 (`follow_downbeat_bass`).

## Recount

| | Count |
|---|---:|
| Heard beats | 148 |
| Whole-beat class hits | 121 |
| Whole-beat class misses | **27** |
| Downbeat half-beat class missing from the beat-start chord | 18 |
| Real downbeat misses | **10** |
| Whole-beat miss whose downbeat half-beat class is already written | 14 |

The 27 whole-beat misses are beats 7, 31, 35, 39, 40, 43, 44, 55, 59, 64, 67, 68, 85, 93, 106, 107, 117, 126, 145, 146, 150, 154, 167, 169, 170, 174, and 178.

The 10 real downbeat misses are beats **7, 39, 43, 68, 85, 93, 107, 150, 154, and 178**.

Beats 79 and 125 are no longer real misses. Beats 40 and 126 still hear whole-beat G while the downbeat half-beat class F# is already written. G against written F# and A is not a legal chord. Those downbeats stay on F#.

The 14 whole-beat misses that already write the downbeat class are 35, 40, 44, 59, 64, 67, 117, 126, 145, 146, 167, 169, 170, and 174. A rewrite that put the whole-beat class onto those downbeats would raise the whole-beat metric and move the downbeat away from the pitch heard at the attack. That rewrite is not a match.

## Per-beat audio

Half-beat Basic Pitch is the mean note activation on `[beat_seconds[i], midpoint)`. Class strength is the loudest MIDI bin of that class.

| Beat | Downbeat pyin | Whole-beat pyin | Downbeat SATB | Half BP of heard class | Why existing repairs stayed |
|---:|---|---|---|---|---|
| 7 | 37.18 C#, 14/17 voiced | 37.18 C# | G#3 E3 E3 E2 | 0.105 C#6, rank 12 | C# half BP near 0.10; written G#/E half BP 0.48–0.52 |
| 39 | 38.08 D, 7/16 | 38.08 D | F#4 C#4 A3 E2 | 0.472 D4, rank 3 | off-key D; only legal one-part is Bass E2 to D2, D2 half BP 0.094 |
| 43 | 44.98 A, 3/17 | 44.98 A | E4 C#4 C#4 C#3 | 0.207 A2, rank 4 | A half BP 0.207; legal Tenor A4 / Baritone A3 half BP 0.100 / 0.110 |
| 68 | 45.38 A, 17/17 | 43.08 G | E4 r C#4 F#2 | 0.345 A2, rank 2 | downbeat A differs from whole-beat G; Bass F#2 matches whole-beat pyin within 1.5 |
| 85 | 56.08 G#, 17/17 | 56.08 G# | r r E3 E2 | 0.113 G#3, rank 2 | G# half BP 0.113; half-beat CQT mean 0.0012 |
| 93 | 37.18 C#, 12/17 | 37.18 C# | G#3 G#3 B2 B2 | 0.101 C#1, rank 12 | C# half BP near 0.10; written G#/B half BP 0.62–0.64 |
| 107 | 39.98 E, 2/17 | 39.98 E | F#4 C#4 A3 A2 | 0.135 E3, rank 7 | E half BP 0.135; offbeat already writes E3 |
| 150 | 39.98 E, 16/16 | 43.18 G | F#4 D4 A3 A2 | 0.121 E5, rank 7 | no legal one-part rewrite; downbeat E differs from whole-beat G |
| 154 | 45.48 A, 17/17 | 43.08 G | E4 r C#4 F#2 | 0.356 A2, rank 2 | downbeat A differs from whole-beat G; Bass F#2 matches whole-beat pyin within 1.5 |
| 178 | 45.58 A#, 17/17 | 43.08 G | E4 r r F#2 | 0.179 A#2, rank 4 | off-key A#; downbeat A# differs from whole-beat G |

`cover_downbeat_class` stayed because the class is off-key, the downbeat class differs from the whole-beat class, a silent part is skipped, Bass already matches whole-beat pyin within 1.5, or no legal rewrite keeps half-beat Basic Pitch at or above the written pitch and 0.25. `lift_other_unison` stayed because the slot is not a four-part single-doubling, the class is off-key, or no in-key Basic Pitch pitch of that class is at or above 0.45 in the top 8. `follow_downbeat_bass` stayed because destination half-beat Basic Pitch is below the written Bass, the Bass move adds a leap or breaks the chord, Bass match would fall, or no Bass-range pitch of the downbeat class sits within 1.5 of the downbeat median.

## Beat 39

Pyin hears D on the downbeat, the whole beat, and the offbeat (38.08). Downbeat SATB is F#4 C#4 A3 E2. Half-beat Basic Pitch D4 is 0.472, rank 3. Onset D is rank 2 at 0.269. D2 half-beat Basic Pitch is 0.094, below written E2 at 0.101.

Every one-part move of Tenor, Lead, or Baritone onto D breaks `v2.is_chord`. Lead C#4 to D4 leaves F#4 D4 A3 E2, which is not a legal chord, and clash would rise 4.5 to 4.7. The only legal one-part rewrite is Bass E2 to D2. That leaves F#4 C#4 A3 D2, a legal Dmaj7, class 121 to 122, Bass 89 to 90, leaps 14, clash 4.5. Destination half-beat Basic Pitch falls 0.101 to 0.094, so `follow_downbeat_bass` did not fire. Bass E2 to D3 keeps Basic Pitch 0.123 but adds a real leap, 14 to 16.

The adopted neighbour beat 125 now writes F#4 C#4 A3 D2. Its D2 half-beat Basic Pitch is 0.144, at or above the old E2. Beat 39 is the same chord shape with weaker D2 support.

A two-part trial Lead C#4 to D4 plus Bass E2 to D2 leaves legal F#4 D4 A3 D2, class 122, Bass 90, leaps 14, clash 4.5. Lead half-beat Basic Pitch rises 0.188 to 0.472. Bass half-beat Basic Pitch still falls 0.101 to 0.094. The broad two-part class rewrite family is rejected and was not remeasured. A narrower two-part rule that fires only on this off-key D downbeat would still write D2 below the written Bass Basic Pitch, so it is not frozen. Relaxing `follow_downbeat_bass` by 0.007 to admit D2 is a patch of an already kept family, and it is not frozen.

The offbeat already writes Lead D4, with SATB F#4 D4 A3 E2. That offbeat is not a legal chord. Offbeat pull is rejected.

No narrower new rule on beat 39 keeps destination half-beat Basic Pitch at or above the written pitch.

## Why no new narrow repair

A keepable rewrite has to put the downbeat-half class onto that downbeat, keep SATB order and `v2.is_chord`, add no real leap, keep clash at or below 4.5, keep Bass at or above 89/148, and keep whole-beat class at or above 121/148. Destination half-beat Basic Pitch must not fall below the written pitch.

Three one-part rows pass those song numbers and still are not candidates:

- Beat 85 Baritone E3 to G#3. Class 121 to 122, Bass 89, leaps 14, clash 4.5, half-beat Basic Pitch 0.108 to 0.113. The half-beat CQT mean is 0.0012, against 0.0123 on beat 84 and 0.6738 on beat 86. Onset G# is rank 12. This downbeat sits in the near-silent window after the 65.64 s break. Pyin still reports G#3 on all 17 half-beat frames. A rewrite gated on that tracker reading, with Basic Pitch at 0.113, is not frozen. Lead-rest class fill is a rejected family. Silent Tenor or Lead fills also cannot land through `chord.rebuild`, which only rewrites existing notes.
- Beats 68 and 154 Baritone C#4 to A3. Half-beat Basic Pitch 0.120 to 0.128 and 0.119 to 0.128. Whole-beat class stays 121 because the whole-beat median is G. The heard downbeat pitch is A2, not A3. These are mixed-downbeat rewrites. That family was rejected.

**Beats 7 and 93.** Pyin hears C# on the downbeat half. Basic Pitch C# is rank 12 at 0.105 and 0.101. CQT C# is far below the written E/B/G# fundamentals. Legal rewrites Tenor to C#4 and Baritone to C#3 lose half Basic Pitch from about 0.52–0.64 to about 0.10.

**Beat 43.** Only 3 of 17 downbeat frames are voiced. Half-beat Basic Pitch A is 0.207. Tenor E4 to A4 and Baritone C#4 to A3 lose half Basic Pitch to 0.100 and 0.110. Bass C#3 to A2 keeps Basic Pitch 0.207 and would raise class and Bass, and it creates a new leap from the previous Bass G3, so real leaps rise 14 to 15.

**Beat 107.** Only 2 of 17 downbeat frames are voiced. Half-beat Basic Pitch E is 0.135, rank 7. Legal downbeat rewrites lose half Basic Pitch. Pulling the offbeat E onto the downbeat is rejected.

**Beat 150.** Downbeat pyin is E on all 16 half-beat frames. Whole-beat pyin is G. Half-beat Basic Pitch E is 0.121, rank 7. No legal one-part rewrite exists.

**Beats 68 and 154 Bass F#2 to A2.** Destination half-beat Basic Pitch rises, and Bass match falls 89 to 88 because written F#2 already matches whole-beat pyin within 1.5. Attack-mode Bass F#2 to B2 was already rejected.

**Beat 178.** Downbeat pyin is A# on every half-beat frame. Whole-beat pyin is G. A# is off-key. Half-beat Basic Pitch A#2 is 0.179. Legal Tenor rewrites lose half Basic Pitch. Bass F#2 to A#2 breaks the chord and would drop Bass match.

## Frozen repair

**NO RULE.**

No remaining miss has a new narrow rewrite that is outside the rejected families, writes the class heard on the downbeat half, keeps destination half-beat Basic Pitch at or above the written pitch, keeps Bass at or above 89/148, and keeps whole-beat class at or above 121/148. Hymns were not scored. No threshold was invented.

## Verdict

**NO RULE.** Real downbeat misses remain 10: beats 7, 39, 43, 68, 85, 93, 107, 150, 154, and 178. Beat 39 still has no keepable one-part repair, and no narrower new rule is frozen. This diagnosis did not edit the engine and did not reconvert the MP3. Current score gates remain class 121/148, Bass 89/148, real leaps 14, clash 4.5, held-out frames 94.05.

Diagnosis script: `class_remain_818_diag.py`. Log: `class-remain-818-diag.log`.
