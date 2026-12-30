# Remaining real downbeat class misses

Date: 2026-12-24 21:20. Diagnosis only. This pass did not edit `v2.py`, `studio.py`, `adjust.py`, `lyrics.py`, `pipeline.py`, or any other shipped engine file. MP3 not reconverted. Nothing committed.

Score: `passed-studio.json` after `cover_downbeat_class`, 1197 notes, E major, 78 BPM, 4/4, pickup 1. Whole-beat class 119/148. Bass 87/148. Real leaps 14. Clash 4.5. Held-out frames baseline 94.05. Listen class 80.4%.

Voices: `explain_chord_probe.voices_from_json`.  
Pyin: `rank3_cover_probe.load_pyin` on `passed-studio.pyin.npz`. Song pyin is already MIDI (median 42.08). Sampled on JSON `beat_seconds`. Listen chroma lag is not applied.  
Basic Pitch note and onset: `v2-cache.npz`, MIDI of bin k is 21+k.  
Vocal CQT: `vocals.cqt.npz`, bin 0 = MIDI 36.  
Helpers: `class_downbeat_diag.miss_sets`. Downbeat class is the rounded pyin median on the first half of the beat. A real miss is a heard beat whose whole-beat class and downbeat-half class are both missing from the chord at slot `beat*2`.

The hardcoded `REAL` tuple in `class_downbeat_diag.py` still lists 91 and 104. Those two beats are not used. After `cover_downbeat_class`, beat 91 writes F# and beat 104 writes E.

Rejected families were not remeasured: pyin leap hold, CLASS-15, CLASS-14, offbeat pull, broad other-part unison fallback, CLASS-far, two-part class rewrite.

Beat 79 is already under the frozen unison-other candidate. It is recounted here and not searched for a new repair.

At 21:19, `v2.py` `decode_voices` and `rank3_cover_probe.decode_current` both continued past `cover_downbeat_class` into `lift_other_unison`. That edit was not made by this diagnosis. `passed-studio.json` stayed the 21:14 file, so the recount below is still the 119/148 score.

## Recount

| | Count |
|---|---:|
| Heard beats | 148 |
| Whole-beat class hits | 119 |
| Whole-beat class misses | 29 |
| Downbeat half-beat class missing from the beat-start chord | 20 |
| Real downbeat misses | **12** |
| Whole-beat miss whose downbeat half-beat class is already written | 14 |

The 12 real downbeat misses are beats **7, 39, 43, 68, 79, 85, 93, 107, 125, 150, 154, and 178**.

Beats 91 and 104 are no longer downbeat misses. Beats 40 and 126 still hear whole-beat G while the downbeat half-beat class F# is already written. Beats 117, 146, and 170 still write the class heard on the downbeat half-beat. A rewrite that put the whole-beat class onto those downbeats would raise the whole-beat metric and move the downbeat away from the pitch heard at the attack. That rewrite is not a match.

## Per-beat audio

Half-beat Basic Pitch is the mean note activation on `[beat_seconds[i], midpoint)`. Class strength is the loudest MIDI bin of that class. Onset is the same window on the onset head. CQT class loudness is the loudest octave of that class.

| Beat | Downbeat pyin | Whole-beat pyin | Downbeat SATB | Half BP of heard class | Half onset | Half CQT of heard class | Why `cover_downbeat_class` stayed |
|---:|---|---|---|---|---|---|---|
| 7 | 37.18 C#, 14/17 voiced | 37.18 C# | G#3 E3 E3 E2 | 0.105 C#3, rank 12 | 0.134, rank 8 | 0.361, loudest E 2.717 | C# half BP near 0.10; written G#/E half BP 0.48–0.52 |
| 39 | 38.08 D, 7/16 | 38.08 D | F#4 C#4 A3 E2 | 0.472 D4, rank 3 | 0.269, rank 2 | 1.269, loudest A 1.409 | off-key D; only legal one-part is Bass E2 to D2, D2 half BP 0.094 |
| 43 | 44.98 A, 3/17 | 44.98 A | E4 C#4 C#4 C#3 | 0.207 A2, rank 4 | 0.312 A2, rank 2 | 0.648, loudest D 2.232 | A half BP 0.207; legal Tenor A4 / Baritone A3 half BP 0.100 / 0.110 |
| 68 | 45.38 A, 17/17 | 43.08 G | E4 r C#4 F#2 | 0.345 A2, rank 2 | 0.361 A2, rank 1 | 2.676, loudest A# 2.876 | downbeat A differs from whole-beat G |
| 79 | 44.98 A, 15/16 | 44.98 A | E4 C#4 C#4 E2 | 0.716 A3, rank 2 | 0.231, rank 2 | 1.581, loudest E 2.172 | frozen unison-other candidate; Lead/Baritone C#4 half BP 0.831 |
| 85 | 56.08 G#, 17/17 | 56.08 G# | r r E3 E2 | 0.113 G#3, rank 2 | 0.104, rank 12 | 0.012, loudest G# 0.012 | G# half BP 0.113; half-beat CQT mean magnitude 0.001 |
| 93 | 37.18 C#, 12/17 | 37.18 C# | G#3 G#3 B2 B2 | 0.101 C#5, rank 12 | 0.116, rank 11 | 0.205, loudest B 2.354 | C# half BP near 0.10; written G#/B half BP 0.62–0.64 |
| 107 | 39.98 E, 2/17 | 39.98 E | F#4 C#4 A3 A2 | 0.135 E3, rank 7 | 0.228, rank 4 | 0.571, loudest F# 2.549 | E half BP 0.135; offbeat already writes E3 |
| 125 | 38.08 D, 7/16 | 38.08 D | F#4 C#4 A3 E2 | 0.526 D4, rank 3 | 0.274, rank 2 | 1.252, loudest A 1.413 | off-key D; only legal one-part is Bass E2 to D2, D2 half BP 0.144 |
| 150 | 39.98 E, 16/16 | 43.18 G | F#4 D4 A3 A2 | 0.121 E5, rank 7 | 0.133, rank 10 | 0.393, loudest F# 0.880 | no legal one-part rewrite; downbeat E differs from whole-beat G |
| 154 | 45.48 A, 17/17 | 43.08 G | E4 r C#4 F#2 | 0.356 A2, rank 2 | 0.385 A2, rank 1 | 2.693, loudest A# 2.879 | downbeat A differs from whole-beat G |
| 178 | 45.58 A#, 17/17 | 43.08 G | E4 r r F#2 | 0.179 A#2, rank 4 | 0.237, rank 3 | 2.889, loudest A# 2.889 | off-key A#; downbeat A# differs from whole-beat G |

## Why no new narrow repair

A keepable rewrite has to put the downbeat-half class onto that downbeat, keep SATB order and `v2.is_chord`, add no real leap, keep clash at or below 4.5, keep Bass at or above 87/148, and keep whole-beat class at or above 119/148. Destination half-beat Basic Pitch at or above 0.25 is the same floor `cover_downbeat_class` already uses. A rewrite that raises whole-beat class while the downbeat half already writes the heard class is not a match.

**Beats 7 and 93.** Pyin hears C# on the downbeat half. Basic Pitch C# is rank 12 at 0.105 and 0.101. Onset C# is rank 8 and 11. CQT C# is far below the written E/B/G# fundamentals. Legal rewrites Tenor to C#4 and Baritone to C#3 lose half Basic Pitch from about 0.52–0.64 to about 0.10. The C# reading is the tracker, not a missing chord tone.

**Beats 39 and 125.** Pyin, Basic Pitch D4 (0.472 / 0.526), and onset all hear off-key D. The only legal one-part rewrite is Bass E2 to D2. D2 half Basic Pitch is 0.094 and 0.144. Lead C#4 to D4 leaves F#4 D4 A3 E2, which is not a legal chord. Putting D4 on the page needs a two-part rewrite, which is a rejected family. The offbeat already writes D, and offbeat pull is rejected. An off-key Bass move onto weakly supported D2 is not frozen.

**Beat 43.** Only 3 of 17 downbeat frames are voiced. Half-beat Basic Pitch G is 0.676 and A is 0.207. Onset A2 is 0.312, but A2 is Bass. Bass C#3 to A2 is a legal chord and would raise whole-beat class 119 to 120 and Bass 87 to 88, and it creates a new leap from the previous Bass G3, so real leaps rise 14 to 15. Tenor E4 to A4 and Baritone C#4 to A3 are legal and lose half Basic Pitch to 0.100 and 0.110. Offbeat already writes A2. Offbeat pull is rejected.

**Beats 68 and 154.** These are the strongest remaining audio misses besides beat 79. Downbeat pyin is A on every half-beat frame. Half-beat Basic Pitch A2 is 0.345 and 0.356. Onset A2 is rank 1. Whole-beat pyin is G, so `cover_downbeat_class` does not fire. The bind is the destination:

- Bass F#2 to A2 keeps A2 half Basic Pitch 0.345 / 0.356, clash 4.5, and leaps 14. Whole-beat class stays 119 because G is still missing. Written F#2 already matches whole-beat pyin 43.08 within 1.5 semitones, so that Bass hit is real on the current metric. After A2, Bass match falls 87/148 to 86/148. Doing both beats drops Bass to 85/148. The Bass gate fails.
- Baritone C#4 to A3 keeps Bass 87/148, clash 4.5, and leaps 14. A3 half Basic Pitch is 0.128 and 0.128, below 0.25. The heard pitch is A2, not A3. Whole-beat class stays 119.
- Tenor E4 to A4 keeps Bass 87/148. A4 half Basic Pitch is 0.109 and 0.108.
- Lead fill A3 or A4 breaks high-to-low order against Tenor E4 and Baritone C#4.
- Baritone C#4 to A2 is a new leap of 16 semitones from the previous C#4.

No one-part rewrite both writes the heard A2 and keeps Bass at 87/148. Two-part class rewrite is rejected.

**Beat 85.** Pyin hears G#3 on every downbeat frame, and Tenor and Lead are silent. Half-beat Basic Pitch G#3 is 0.113. Onset G# is rank 12. Half-beat CQT mean magnitude is 0.00116, against 0.012 on beat 84 and 0.674 on beat 86. A rest fill of Tenor G#3 or Lead G#3 is legal, adds no leap, keeps clash 4.5, Bass 87/148, and leaps 14, and raises whole-beat class 119 to 120. Destination half Basic Pitch is 0.113. Baritone E3 to G#3 has the same 0.113 support. G#4 and G#5 fills add leaps. Lead-rest class fill was already measured on an earlier score and not adopted. A fill gated on pyin alone, in a near-silent CQT window, with Basic Pitch at 0.113, is not frozen.

**Beat 107.** Only 2 of 17 downbeat frames are voiced, both near E. Half-beat Basic Pitch E is 0.135, rank 7. C# is 0.588. Whole-beat E Basic Pitch is 0.388 because the offbeat already writes Baritone E3. Legal downbeat rewrites Tenor F#4 to E4, Baritone A3 to E3, and Bass A2 to E2 lose half Basic Pitch. Pulling the offbeat E onto the downbeat is rejected. Half-beat CQT loudest class is F#, which the page already writes.

**Beat 150.** Downbeat pyin is E on all 16 half-beat frames. Whole-beat pyin is G. Half-beat Basic Pitch E is 0.121, rank 7. No legal one-part rewrite exists: E against written F#, D, and A is not a legal chord. A two-part rewrite is a rejected family. Half-beat CQT loudest class is F#, already written.

**Beat 178.** Downbeat pyin is A# on every half-beat frame. Whole-beat pyin is G. A# is off-key. Half-beat Basic Pitch A#2 is 0.179. CQT A#2 is the loudest half-beat class at 2.889, next to B2 2.826 and A2 2.675. Legal Tenor E4 to A#3 or A#4 loses half Basic Pitch. Lead fill A#3 is legal and has half Basic Pitch 0.106. Baritone fill A#2 adds a leap. Bass F#2 already matches whole-beat pyin within 1.5. Writing off-key A# is not frozen. Putting whole-beat G on this downbeat would raise the whole-beat metric and move the downbeat away from the pitch heard at the attack.

**Beat 79.** Recounted only. Downbeat and whole-beat pyin hear A. Half-beat Basic Pitch A3 is 0.716. Lead and Baritone share C#4 at 0.831. Already under the frozen unison-other candidate. Not searched here.

## Frozen repair

**NO RULE.**

No remaining miss except the already frozen beat 79 has a new narrow rewrite that is outside the rejected families, keeps destination half-beat Basic Pitch at or above 0.25, keeps Bass at or above 87/148, and writes the class heard on the downbeat half. Hymns were not scored. No threshold was invented. No probe was scored.

## Verdict

**NO RULE.** Real downbeat misses remain 12: beats 7, 39, 43, 68, 79, 85, 93, 107, 125, 150, 154, and 178. Beat 79 stays with the frozen unison-other candidate. The other 11 have no new keepable repair. This diagnosis did not edit the engine and did not reconvert the MP3. Current score gates remain class 119/148, Bass 87/148, real leaps 14, clash 4.5, held-out frames 94.05.

Diagnosis script: `class_remain_downbeat_diag.py`. Log: `class-remain-downbeat-diag.log`.
