# Downbeat half-beat class repair on the 14-leap score

Date: 2026-12-24. Diagnosis only. Engine not edited. MP3 not reconverted. `v2.py` not edited.

Probe: `class_downbeat_repair_probe.py`  
Score: `passed-studio.json` after `join_leap_helper`, 1197 notes. Whole-beat sung class is in the written chord on 117/148 heard beats. Bass 87/148. Real leaps 14. Clash 4.5. Held-out frames baseline 94.05.  
Voices: `explain_chord_probe.voices_from_json`.  
Pyin: `rank3_cover_probe.load_pyin` on `passed-studio.pyin.npz`. Song pyin is already MIDI (median 42.08). Sampled on JSON `beat_seconds`. Listen chroma lag is not applied.  
Basic Pitch: `v2-cache.npz`, MIDI of bin k is 21+k. Top classes use the loudest MIDI bin of that class on the downbeat half-beat. Receiving-pitch support uses that same half-beat mean: Basic Pitch of the new pitch is at least the Basic Pitch of the written pitch on every moved sounding part.

Downbeat class is the rounded pyin median on the first half of the beat. Whole-beat class is the rounded pyin median on the whole beat. Class is scored at beat-start slot `i*2`. A heard beat is a beat whose pyin window has at least one voiced frame. Measure uses pickup 1: beat 0 is the pickup, measure `n` starts at beat `1+(n-1)*4`.

A legal one-part rewrite moves one sounding part, or fills a silent downbeat part, onto an in-range pitch of the downbeat heard class. A legal two-part rewrite moves two parts, and at least one moved pitch has that class. Every changed slot keeps high-to-low SATB order and `v2.is_chord`. The rewrite does not create a new real leap, does not raise the real-leap count, and does not drop Bass match. Bass is not moved onto F#2 at beat 91. The offbeat chord is not pulled onto the downbeat.

## Recount

| | Count |
|---|---:|
| Heard beats | 148 |
| Whole-beat class hits | 117 |
| Real downbeat misses | **14** |
| Remaining real leaps | 14 |
| Downbeat notes of the 14 that touch a real leap | **0** |
| Beats with a legal one-part rewrite | 13 / 14 |
| Beats with a legal two-part rewrite | 14 / 14 |
| Beats with a one-part rewrite that keeps Basic Pitch | 6 / 14 |
| Beats with a two-part rewrite that keeps Basic Pitch | 7 / 14 |
| Legal one-part or two-part rewrite that drops a real leap | **0** |

The 14 real downbeat misses are beats 7, 39, 43, 68, 79, 85, 91, 93, 104, 107, 125, 150, 154, and 178.

Remaining real leaps sit on destination beats 60.5, 72.0, 77.5, 118.0, 134.0, 135.0, 142.5, 146.0, 158.0, 159.0, 170.0, 185.5, and 192.0, plus Bass beat 42.5. None of those source or destination notes is a downbeat note of the 14. A rewrite confined to the 14 therefore cannot drop a real leap.

Beats 40 and 126 still hear whole-beat G. Their downbeat half-beat pyin is 42.03, class F#, and F# is already written. They are not in the 14. Beats 117, 146, and 170 still write the class heard on the downbeat half-beat.

## 14-beat table

| Beat | Measure | Downbeat MIDI | Downbeat class | Whole-beat class | Downbeat SATB | Written classes | BP top classes on the downbeat half-beat | In key | One-part legal | Two-part legal | BP keeps receiving pitch |
|---:|---|---:|---|---|---|---|---|---|---|---|---|
| 7 | 2 | 37.18 | C# | C# | G#3 E3 E3 E2 | E G# | B 0.608, G# 0.523, E 0.494, F# 0.172 | yes | yes | yes | no / no |
| 39 | 10 | 38.08 | D | D | F#4 C#4 A3 E2 | C# E F# A | A 0.615, F# 0.507, D 0.472, E 0.233 | no | yes | yes | no / yes |
| 43 | 11 | 44.98 | A | A | E4 C#4 C#4 C#3 | C# E | G 0.676, C# 0.459, E 0.452, A 0.207 | yes | yes | yes | no / no |
| 68 | 17 | 45.38 | A | G | E4 r C#4 F#2 | C# E F# | B 0.358, A 0.345, F# 0.279, A# 0.178 | yes | yes | yes | yes / yes |
| 79 | 20 | 44.98 | A | A | E4 C#4 C#4 E2 | C# E | C# 0.831, A 0.716, E 0.516, G# 0.139 | yes | yes | yes | no / no |
| 85 | 22 | 56.08 | G# | G# | r r E3 E2 | E | E 0.114, G# 0.113, A 0.111, C 0.108 | yes | yes | yes | yes / yes |
| 91 | 23 | 41.88 | F# | F# | C#4 C#4 A3 A2 | C# A | C# 0.548, A 0.420, F# 0.378, D# 0.200 | yes | yes | yes | yes / yes |
| 93 | 24 | 37.18 | C# | C# | G#3 G#3 B2 B2 | G# B | G# 0.638, B 0.621, E 0.510, F# 0.164 | yes | yes | yes | no / no |
| 104 | 26 | 40.08 | E | E | B4 B3 B3 G#3 | G# B | B 0.541, G# 0.515, E 0.441, C# 0.143 | yes | yes | yes | yes / yes |
| 107 | 27 | 39.98 | E | E | F#4 C#4 A3 A2 | C# F# A | C# 0.588, F# 0.411, A 0.377, B 0.217 | yes | yes | yes | no / no |
| 125 | 32 | 38.08 | D | D | F#4 C#4 A3 E2 | C# E F# A | A 0.639, F# 0.531, D 0.526, E 0.250 | no | yes | yes | yes / yes |
| 150 | 38 | 39.98 | E | G | F#4 D4 A3 A2 | D F# A | D 0.381, F# 0.379, A 0.317, G# 0.159 | yes | no | yes | no / no |
| 154 | 39 | 45.48 | A | G | E4 r C#4 F#2 | C# E F# | B 0.377, A 0.356, F# 0.252, A# 0.186 | yes | yes | yes | yes / yes |
| 178 | 45 | 45.58 | A# | G | E4 r r F#2 | E F# | B 0.366, A 0.338, F# 0.263, A# 0.179 | no | yes | yes | no / no |

BP keep is written as one-part / two-part. Every legal rewrite in this table leaves real leaps at 14.

One-part examples that keep SATB, chord, Bass match, and the leap count:

- Beat 7: Tenor G#3 to C#4; Baritone E3 to C#3. Both lose Basic Pitch.
- Beat 39: Bass E2 to D2. Bass match rises 87/148 to 88/148. D is off-key. Basic Pitch falls 0.101 to 0.094.
- Beat 43: Tenor E4 to A4; Baritone C#4 to A3. Both lose Basic Pitch. Offbeat G 0.676 is louder than A 0.207.
- Beat 68: Baritone C#4 to A3 keeps Basic Pitch 0.120 to 0.128. Tenor E4 to A4 loses Basic Pitch.
- Beat 79: Bass E2 to A2. Bass match rises to 88/148. Basic Pitch falls 0.463 to 0.119. C# is the loudest half-beat class.
- Beat 85: Baritone E3 to G#3 keeps Basic Pitch 0.108 to 0.113. Half-beat activations are all near 0.11.
- Beat 91: Baritone A3 to F#3 keeps Basic Pitch 0.312 to 0.378. Tenor C#4 to F#4 loses Basic Pitch. Bass was not moved onto F#2. C# remains the loudest half-beat class, and A2 stays louder than F#2.
- Beat 93: Tenor G#3 to C#4; Baritone B2 to C#3. Both lose Basic Pitch.
- Beat 104: Tenor B4 to E4 keeps Basic Pitch 0.437 to 0.441. Lead B3 to E4 and Bass G#3 to E3 lose Basic Pitch. Offbeat already writes Bass E3. The offbeat chord was not pulled onto the downbeat.
- Beat 107: Tenor F#4 to E4; Baritone A3 to E3; Bass A2 to E2. All three lose Basic Pitch. C# is the loudest half-beat class.
- Beat 125: Bass E2 to D2 keeps Basic Pitch 0.102 to 0.144. D is off-key. Bass match rises to 88/148.
- Beat 150: no one-part rewrite. E against written F#, D, and A is not a legal chord. A two-part rewrite such as Lead D4 to A3 and Baritone A3 to E3 keeps the chord and leaves leaps at 14. Both moved pitches lose Basic Pitch.
- Beat 154: Baritone C#4 to A3 keeps Basic Pitch 0.119 to 0.128.
- Beat 178: Tenor E4 to A#3 or A#4. A# is off-key. Both lose Basic Pitch. Whole-beat class is G.

## Search for a new repair

Rejected rules were not remeasured: agreement cover, Bass doubling, one-slot pyin hole fill, band-pass Basic Pitch, PawCT, PagCT, chroma-gated hole fill, rank 2-3 plus chroma top 4, Essentia, Lead-rest fill, two-part class rewrite, loudest-CQT cover, offbeat-to-downbeat pull, sung-class leap hold, pair-hold, unheard-destination leap hold, far-class one-part rewrite, Bass half-beat pyin leap hold, ungated leaping class rewrite, and Basic Pitch gated class-leap rewrite.

A new repair aimed at these 14 has to drop real leaps below 14. The 14 downbeat notes do not touch any remaining real leap, so a one-part or two-part rewrite of those notes cannot drop a leap. Three-part rewrites of the same notes have the same limit. A class-only rewrite that raises whole-beat class and leaves leaps at 14 is not adopted.

Beats 68, 154, and 178 hear a downbeat class that differs from the whole-beat class. A rewrite that put the whole-beat class G onto those downbeats would raise the whole-beat metric and move the downbeat away from the pitch heard at the attack. That rewrite was not used.

## Frozen repair

**NO RULE.**

No candidate dropped a real leap. Hymns were not scored. No threshold was invented.

## Verdict

**NO RULE.** The 14 downbeat half-beat misses remain. Legal one-part rewrites exist on 13 of 14 beats, and legal two-part rewrites exist on all 14. None drops a real leap. A class-only gain that leaves leaps at 14 is not adopted. Engine not edited. MP3 not reconverted. Current gates remain class 117/148, Bass 87/148, real leaps 14, clash 4.5, held-out frames 94.05.
