# Remaining sung-class misses on the 82.4% score

Date: 2026-12-24 22:03. Diagnosis only. This pass did not edit `v2.py`, `studio.py`, `adjust.py`, `lyrics.py`, `pipeline.py`, `audio2shapenote.py`, or `shape-note`. MP3 not reconverted. Nothing committed. Hymns not scored.

Score: `passed-studio.json`, identical to `passed-octave.json`, after `follow_heard_bass_class`. 1199 notes, E major, 78 BPM, 4/4, pickup 1. Whole-beat class 122/148. Bass 90/148. Real leaps 14. Clash 4.5. Held-out frames baseline 94.05. Listen class 82.4%. Beat 39 writes `F#4 C#4 A3 D2`.

Voices: `explain_chord_probe.voices_from_json`.  
Pyin: `rank3_cover_probe.load_pyin` on `passed-studio.pyin.npz`. Song pyin is already MIDI (median 42.08). Sampled on JSON `beat_seconds`. Listen chroma lag is not applied.  
Basic Pitch: `v2-cache.npz`, MIDI of bin k is 21+k.  
Vocal CQT: `vocals.cqt.npz`, bin 0 = MIDI 36.  
Helpers: `class_downbeat_diag.miss_sets`, `beat_median`, `downbeat_median`. Downbeat class is the rounded pyin median on the first half of the beat. A real miss is a heard beat whose whole-beat class and downbeat-half class are both missing from the chord at slot `beat*2`.

Rejected families were not remeasured: pyin leap hold, CLASS-15, CLASS-14, offbeat pull, broad other-part unison fallback, CLASS-far, two-part class rewrite, mixed-downbeat rewrite, attack-mode Bass rewrite, rank 2-3 class cover, chroma cover, loudest-CQT class cover, Lead-rest class fill.

## Recount

The parent recount matches this score.

| | Count |
|---|---:|
| Heard beats | 148 |
| Whole-beat class hits | 122 |
| Whole-beat class misses | **26** |
| Downbeat half-beat class missing from the beat-start chord | 17 |
| Real downbeat misses | **9** |
| Whole-beat miss whose downbeat half-beat class is already written | 14 |
| Whole-beat miss with no voiced downbeat half | 3 |

The 26 whole-beat misses are beats 7, 31, 35, 40, 43, 44, 55, 59, 64, 67, 68, 85, 93, 106, 107, 117, 126, 145, 146, 150, 154, 167, 169, 170, 174, and 178.

The 9 real downbeat misses are beats **7, 43, 68, 85, 93, 107, 150, 154, and 178**.

Beat 39 is no longer a miss. Beats 31, 55, and 106 are whole-beat misses with no voiced downbeat half: the offbeat still hears F#, F, and E.

The 14 whole-beat misses that already write the downbeat class are 35, 40, 44, 59, 64, 67, 117, 126, 145, 146, 167, 169, 170, and 174. A rewrite that put the whole-beat class onto those downbeats would raise the whole-beat metric and move the downbeat away from the pitch heard at the attack. That rewrite is not a match.

Beats 40 and 126 hear F# on the downbeat half (`42.03`), already written as `F#4 r A3 F#2`. Whole-beat rounding calls them G (`42.88` and `42.58`). Written Bass F#2 is 0.88 and 0.58 semitones from those whole-beat medians. G against written F# and A is not a legal chord.

The 17 downbeat-half misses also include beats 13, 53, 112, 121, 129, 139, 153, and 177. Those eight already write the whole-beat class, so they are outside the real-miss set.

## Per-beat audio

Half-beat Basic Pitch is the mean note activation on `[beat_seconds[i], midpoint)`. Class strength is the loudest MIDI bin of that class. CQT class loudness is the loudest octave of that class on the same half.

| Beat | Downbeat pyin | Whole-beat pyin | Downbeat SATB | Half BP of heard class | Half CQT of heard class | Audio verdict |
|---:|---|---|---|---|---|---|
| 7 | 37.18 C#, 14/17 voiced | 37.18 C# | G#3 E3 E3 E2 | 0.105 C#6, rank 12 | 0.361, loudest E 2.717 | pyin disagrees; BP and CQT still support E/G#/B |
| 43 | 44.98 A, 3/17 | 44.98 A | E4 C#4 C#4 C#3 | 0.207 A2, rank 4 | 0.648, loudest D 2.232 | sparse pyin; BP and CQT do not support A as the attack class |
| 68 | 45.38 A, 17/17 | 43.08 G | E4 r C#4 F#2 | 0.345 A2, rank 2 | 2.676, loudest A# 2.876 | BP and CQT support missing A2; mixed downbeat |
| 85 | 56.08 G#, 17/17 | 56.08 G# | r r E3 E2 | 0.113 G#3, rank 2 | 0.012, loudest G# 0.012 | neither: near-silent half, BP classes all about 0.10 |
| 93 | 37.18 C#, 12/17 | 37.18 C# | G#3 G#3 B2 B2 | 0.101 C#1, rank 12 | 0.205, loudest B 2.354 | pyin disagrees; BP and CQT still support G#/B |
| 107 | 39.98 E, 2/17 | 39.98 E | F#4 C#4 A3 A2 | 0.135 E3, rank 7 | 0.571, loudest F# 2.549 | pyin disagrees; BP and CQT still support F#/C#/A |
| 150 | 39.98 E, 16/16 | 43.18 G | F#4 D4 A3 A2 | 0.121 E5, rank 7 | 0.393, loudest F# 0.880 | pyin disagrees; BP and CQT still support D/F#/A |
| 154 | 45.48 A, 17/17 | 43.08 G | E4 r C#4 F#2 | 0.356 A2, rank 2 | 2.693, loudest A# 2.879 | BP and CQT support missing A2; mixed downbeat |
| 178 | 45.58 A#, 17/17 | 43.08 G | E4 r r F#2 | 0.179 A#2, rank 4 | 2.889, loudest A# 2.889 | CQT A# is loudest; BP A# is 0.179; attack starts near B |

### Beat 7

Pyin hears C# on the downbeat, the whole beat, and the offbeat. Downbeat SATB is `G#3 E3 E3 E2`. Half-beat Basic Pitch C# is 0.105, rank 12. Written G# / E half-beat Basic Pitch is 0.523 / 0.482–0.494. CQT loudest classes are E 2.717 and B 2.690; C# is 0.361. Onset C# is rank 8. The C# reading is the tracker. Legal Tenor G#3 to C#4 and Baritone E3 to C#3 lose half-beat Basic Pitch from about 0.52 to about 0.10.

### Beat 43

Only 3 of 17 downbeat frames are voiced. Half-beat Basic Pitch G is 0.676 and A is 0.207. Onset A2 is 0.312, rank 2. CQT loudest class is D 2.232; A is 0.648, below written C# 1.763 and E 1.268. Written C# and E remain the supported chord. Legal Tenor E4 to A4 and Baritone C#4 to A3 lose half-beat Basic Pitch to 0.100 and 0.110. Bass C#3 to A2 keeps Basic Pitch 0.207 and would raise class 122 to 123 and Bass 90 to 91, and it creates a new leap from the previous Bass G3, so real leaps rise 14 to 15. Offbeat already writes A2. Offbeat pull is rejected.

### Beats 68 and 154

These two downbeats still have the strongest remaining audio support for a missing class. Downbeat pyin is A on every half-beat frame. The first four voiced frames sit near MIDI 47, class B, then the half median slides to A. Whole-beat pyin is G. Half-beat Basic Pitch A2 is 0.345 and 0.356, rank 2, next to B2 at 0.358 and 0.377. Onset A2 is rank 1. CQT A2 is 2.676 and 2.693, third after A#2 and B2, and above written F#2 at 1.160 and 1.163.

The bind is the rewrite, not the audio:

- Bass F#2 to A2 keeps A2 half-beat Basic Pitch 0.345 / 0.356, clash 4.5, and leaps 14. Whole-beat class stays 122 because G is still missing. Written F#2 already matches whole-beat pyin 43.08 within 1.5 semitones, so Bass match falls 90/148 to 89/148.
- Baritone C#4 to A3 keeps Bass 90/148, clash 4.5, and leaps 14. A3 half-beat Basic Pitch is 0.128. The heard pitch is A2, not A3. Whole-beat class stays 122. This is a mixed-downbeat rewrite. That family was rejected.
- Baritone C#4 to A2 is a new leap of 16 semitones.
- Tenor E4 to A4 loses half-beat Basic Pitch. Lead fill A3 or A4 breaks high-to-low order against Tenor E4 and Baritone C#4.
- Attack-mode Bass F#2 to B2 was already rejected because Bass match fell.

No one-part rewrite both writes the heard A2 and keeps Bass at 90/148. Two-part class rewrite is rejected.

### Beat 85

Pyin hears G#3 on every downbeat frame, and Tenor and Lead are silent. Half-beat Basic Pitch G#3 is 0.113, rank 2, against E 0.114. Onset G# is rank 12. Half-beat CQT mean magnitude is 0.0012, against 0.0123 on beat 84 and 0.6738 on beat 86. This downbeat sits in the near-silent window after the 65.64 s break. CQT G# being loudest is a ranking inside that near-silent half.

Baritone E3 to G#3 is legal, adds no leap, keeps clash 4.5, Bass 90/148, and leaps 14, and raises whole-beat class 122 to 123. Destination half-beat Basic Pitch is 0.113. Silent Tenor or Lead fills cannot land through `chord.rebuild`, which only rewrites existing notes. Lead-rest class fill is a rejected family. A rewrite gated on that tracker reading, with Basic Pitch at 0.113 in a near-silent CQT window, is not frozen.

### Beat 93

Pyin hears C# on the downbeat half. Half-beat Basic Pitch C# is 0.101, rank 12. Written G# / B half-beat Basic Pitch is 0.638 / 0.621. CQT loudest class is B 2.354; C# is 0.205. Onset C# is rank 11. The C# reading is the tracker. Legal Tenor G#3 to C#4 and Baritone B2 to C#3 lose half-beat Basic Pitch from about 0.62–0.64 to about 0.10.

### Beat 107

Only 2 of 17 downbeat frames are voiced, both near E. Half-beat Basic Pitch E is 0.135, rank 7. C# is 0.588. CQT loudest class is F# 2.549, already written; E is 0.571. Written F# / C# / A remain the supported chord. Legal downbeat rewrites Tenor F#4 to E4, Baritone A3 to E3, and Bass A2 to E2 lose half-beat Basic Pitch. Pulling the offbeat E onto the downbeat is rejected.

### Beat 150

Downbeat pyin is E on all 16 half-beat frames. Whole-beat pyin is G. Half-beat Basic Pitch E is 0.121, rank 7. Written D / F# / A half-beat Basic Pitch is 0.381 / 0.379 / 0.317. CQT loudest class is F# 0.880, already written; E is 0.393. No legal one-part rewrite exists: E against written F#, D, and A is not a legal chord. A two-part rewrite is a rejected family. This is also a mixed downbeat.

### Beat 178

Downbeat pyin is A# on every half-beat frame. The first four voiced frames sit near MIDI 47, class B. Whole-beat pyin is G. A# is off-key. Half-beat Basic Pitch A#2 is 0.179, rank 4, below B2 0.366 and A2 0.338. CQT A#2 is the loudest half-beat class at 2.889, next to B2 2.826 and A2 2.675. Legal Tenor E4 to A#3 or A#4 loses half-beat Basic Pitch. Lead fill A#3 and Baritone fill A#2 are order-and-chord legal on the slot, and `chord.rebuild` does not place them. Bass F#2 to A#2 breaks the chord. Bass F#2 already matches whole-beat pyin within 1.5. Attack-mode Bass F#2 to B2 was already rejected. Writing off-key A# is not frozen. Putting whole-beat G on this downbeat would raise the whole-beat metric and move the downbeat away from the pitch heard at the attack.

## Why no new narrow repair

A keepable rewrite has to put the class heard at the attack onto that downbeat, keep SATB order and `v2.is_chord`, add no real leap, keep clash at or below 4.5, keep Bass at or above 90/148, and keep whole-beat class at or above 122/148. A rewrite that raises whole-beat class while the downbeat half already writes the heard class is not a match. A class-only gain that leaves real leaps unchanged is not adopted unless the rewrite puts the class heard at the attack onto the page, and Basic Pitch plus vocal CQT have to support that class.

Three one-part rows keep the song numbers and still are not candidates:

- Beats 68 and 154 Baritone C#4 to A3. Half-beat Basic Pitch 0.120 to 0.128 and 0.119 to 0.128. Whole-beat class stays 122 because the whole-beat median is G. The heard downbeat pitch is A2, not A3. These are mixed-downbeat rewrites. That family was rejected.
- Beat 85 Baritone E3 to G#3. Class 122 to 123, Bass 90, leaps 14, clash 4.5, half-beat Basic Pitch 0.108 to 0.113. Half-beat CQT mean is 0.0012. Onset G# is rank 12. Basic Pitch and vocal CQT do not support a sung G# on this half.

Beats 7, 93, 107, and 150 are tracker disagreements with a chord the other audio still supports. Beat 43 is a sparse A reading against a supported C#/E chord, and the only Bass rewrite that would write A adds a leap. Beats 68, 154, and 178 start near B while the half median is A or A# and the whole-beat median is G; the mixed-downbeat and attack-mode families were already rejected.

## Frozen repair

**NO RULE.**

No remaining miss has a new narrow rewrite that is outside the rejected families, writes the class heard at the attack, keeps the current song gates, and is supported by downbeat-half Basic Pitch and vocal CQT. Hymns were not scored. No threshold was invented.

## Verdict

**NO RULE.** Real downbeat misses remain 9: beats 7, 43, 68, 85, 93, 107, 150, 154, and 178. Beat 39 is cleared. This diagnosis did not edit the engine and did not reconvert the MP3. Current score gates remain class 122/148, Bass 90/148, real leaps 14, clash 4.5, held-out frames 94.05.

Diagnosis script: `class_remain_824_diag.py`. Log: `class-remain-824-diag.log`.
