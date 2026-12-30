# CLASS-far: class misses farther than 1.5 semitones from every downbeat pitch

Date: 2026-12-24. Diagnosis only. Engine not edited. MP3 not reconverted. `v2.py` not edited.

Probe: `class_far_diag.py`, `class_far_leaps.py`  
Score: `passed-studio.json`, 1197 notes. Class 117/148. Bass 87/148. Real leaps 16. Clash 4.5. Held-out frames baseline 94.05.  
Voices: `explain_chord_probe.voices_from_json`.  
Pyin: `rank3_cover_probe.load_pyin` on `passed-studio.pyin.npz`. Song pyin is already MIDI (median 42.08). Sampled on JSON `beat_seconds`. Listen chroma lag is not applied.  
Basic Pitch: `v2-cache.npz`, MIDI of bin k is 21+k. Class strength is the loudest MIDI bin of that class on the beat.  
Vocal CQT, used only to judge audio support: `vocals-leap.cqt.npz`, bin 0 = MIDI 36.

Class is scored at beat-start slot `i*2` against the rounded pyin median class on that beat. A heard beat is a beat whose pyin window has at least one voiced frame. A far miss is a class miss whose pyin median is more than 1.5 semitones from every written downbeat pitch. Measure uses pickup 1: beat 0 is the pickup, measure `n` starts at beat `1+(n-1)*4`.

A one-part downbeat rewrite moves one sounding part, or fills a silent downbeat part, onto an in-range pitch of the sung class. The rewrite is listed when the downbeat slot keeps high-to-low SATB order and `v2.is_chord`. Whole-note legality and new real leaps are recorded beside each rewrite. Real leaps are `weak_leap_probe.real_leaps`.

## Counts

| | Count |
|---|---:|
| Heard beats | 148 |
| Class misses | **31** |
| Far misses | **20** |
| Near misses, pyin within 1.5 semitones of a written downbeat pitch | 11 |
| Far miss class is in E major | 16 / 20 |
| Offbeat of the same beat already writes the far-miss class | 9 / 20 |
| Basic Pitch of the far-miss class >= 0.25 | 11 / 20 |
| A SATB+chord one-part downbeat rewrite exists | 18 / 20 |
| A far-miss rewrite drops a real leap | **0 / 20** |
| A class-miss rewrite, far or near, drops a real leap | **0 / 31** |

The 20 far-miss beats are 7, 31, 39, 43, 55, 59, 79, 85, 91, 93, 104, 106, 107, 117, 125, 145, 146, 150, 169, and 170.

Beats 31 and 150 have no SATB+chord one-part downbeat rewrite. Beat 31 writes rest G#3 E3 E2 against sung F#. Beat 150 writes F#4 D4 A3 A2 against sung G; G against F# and A is not a legal chord.

The remaining 16 real leaps sit on destination beats 60.5, 72.0, 77.5, 89.0, 118.0, 134.0, 135.0, 142.5, 146.0, 158.0, 159.0, 170.0, 185.5, and 192.0, plus Bass slots 85 and 178. Only destination beats 146 and 170 are far misses. On those two beats Baritone leaps G#3 to B2. Rewriting that Baritone note to G#3 keeps SATB order and a legal chord, removes the incoming leap, and creates a new leap from G#3 to the following A2, so the real-leap count stays 16. That is the same net-leap result as the rejected sung-class leap hold.

## Far-miss table

| Beat | Measure | Sung MIDI | Class | In E major | BP | Offbeat has class | Downbeat SATB | One-part downbeat rewrites that keep SATB and a legal chord |
|---:|---|---:|---|---|---:|---|---|---|
| 7 | 2 | 37.18 | C# | yes | 0.104 | no | G#3 E3 E3 E2 | Tenor G#3->C#4; Tenor G#3->C#5; Baritone E3->C#3; Bass E2->C#2; Bass E2->C#3 |
| 31 | 8 | 41.98 | F# | yes | 0.187 | no | r G#3 E3 E2 | none |
| 39 | 10 | 38.08 | D | no | 0.555 | yes | F#4 C#4 A3 E2 | Bass E2->D2; Bass E2->D3 |
| 43 | 11 | 44.98 | A | yes | 0.268 | yes | E4 C#4 C#4 C#3 | Tenor E4->A4; Tenor E4->A5; Baritone C#4->A3; Bass C#3->A2 |
| 55 | 14 | 40.58 | F | no | 0.118 | no | D#4 B3 F#3 B2 | Baritone F#3->F3 |
| 59 | 15 | 47.28 | B | yes | 0.355 | yes | F#4 C#4 A3 A2 | Lead C#4->B3 |
| 79 | 20 | 44.98 | A | yes | 0.720 | yes | E4 C#4 C#4 E2 | Tenor E4->A4; Tenor E4->A5; Baritone C#4->A2; Baritone C#4->A3; Bass E2->A2 |
| 85 | 22 | 56.08 | G# | yes | 0.108 | no | r r E3 E2 | Tenor rest->G#3; Tenor rest->G#4; Tenor rest->G#5; Lead rest->G#3; Lead rest->G#4; Baritone E3->G#2; Baritone E3->G#3; Bass E2->G#2 |
| 91 | 23 | 41.88 | F# | yes | 0.245 | no | C#4 C#4 A3 A2 | Tenor C#4->F#4; Tenor C#4->F#5; Baritone A3->F#3; Bass A2->F#2; Bass A2->F#3 |
| 93 | 24 | 37.18 | C# | yes | 0.105 | no | G#3 G#3 B2 B2 | Tenor G#3->C#4; Tenor G#3->C#5; Baritone B2->C#3; Bass B2->C#2 |
| 104 | 26 | 39.98 | E | yes | 0.360 | yes | B4 B3 B3 G#3 | Tenor B4->E4; Tenor B4->E5; Lead B3->E4; Bass G#3->E2; Bass G#3->E3 |
| 106 | 27 | 39.98 | E | yes | 0.281 | no | F#4 A3 A3 F#2 | Tenor F#4->E4; Tenor F#4->E5; Lead A3->E4; Baritone A3->E3; Bass F#2->E2; Bass F#2->E3 |
| 107 | 27 | 39.98 | E | yes | 0.388 | yes | F#4 C#4 A3 A2 | Tenor F#4->E4; Tenor F#4->E5; Lead C#4->E4; Baritone A3->E3; Bass A2->E2; Bass A2->E3 |
| 117 | 30 | 47.18 | B | yes | 0.262 | no | G#3 E3 E3 E2 | Tenor G#3->B3; Tenor G#3->B4; Baritone E3->B2; Bass E2->B2 |
| 125 | 32 | 38.08 | D | no | 0.607 | yes | F#4 C#4 A3 E2 | Bass E2->D2; Bass E2->D3 |
| 145 | 37 | 47.28 | B | yes | 0.352 | yes | F#4 C#4 A3 A2 | Lead C#4->B3 |
| 146 | 37 | 44.38 | G# | yes | 0.232 | no | E4 B3 B2 B2 | Tenor E4->G#4; Tenor E4->G#5; Lead B3->G#3; Baritone B2->G#3; Bass B2->G#2 |
| 150 | 38 | 43.18 | G | no | 0.134 | no | F#4 D4 A3 A2 | none |
| 169 | 43 | 47.28 | B | yes | 0.356 | yes | F#4 C#4 A3 A2 | Lead C#4->B3 |
| 170 | 43 | 44.38 | G# | yes | 0.238 | no | E4 B3 B2 B2 | Tenor E4->G#4; Tenor E4->G#5; Lead B3->G#3; Baritone B2->G#3; Bass B2->G#2 |

Every listed rewrite leaves real leaps at 16. Rewrites that create a new real leap on that part: beat 7 Tenor C#5, Bass C#2, Bass C#3; beat 39 Bass D3; beat 43 Tenor A5, Bass A2; beat 79 Tenor A4, Tenor A5, Baritone A2; beat 85 Baritone G#2; beat 91 Tenor F#5, Bass F#3; beat 93 Tenor C#5, Bass C#2; beat 104 Tenor E5, Bass E2; beat 106 Tenor E5, Lead E4, Bass E3; beat 107 Tenor E5, Lead E4, Bass E3; beat 117 Tenor B4; beat 125 Bass D3; beat 146 Tenor G#5, Lead G#3, Baritone G#3; beat 170 Tenor G#5, Baritone G#3.

## Measures 23 and 26

Measure 23 still misses completely. Its only heard beat is 91, sung F# MIDI 41.88. Downbeat writes C#4 C#4 A3 A2. Basic Pitch F# is 0.245. The offbeat does not write F#. Legal rewrites include Bass A2 to F#2. Bass was not moved onto F#2: earlier diagnosis found A2 much louder than F#2 and the loudest CQT class was C#.

Measure 26 still misses at the beat start. Its only heard beat is 104, sung E MIDI 39.98. Downbeat writes B4 B3 B3 G#3. The offbeat already writes Bass E3. Pulling that offbeat chord onto the downbeat was rejected on hymn frames. Legal downbeat rewrites exist, and none drops a real leap.

## Audio support on far misses

CQT rank 1 far misses are beats 31, 59, 145, and 169. Beat 31 has no legal rewrite. Beats 59, 145, and 169 each have one legal rewrite, Lead C#4 to B3, and that is the song fire already measured by the loudest-CQT class cover. That cover raised song class and left real leaps unchanged, so it was not adopted. It is not remeasured.

Beat 79 has the strongest far-miss Basic Pitch, A at 0.720. The offbeat already writes Baritone A3. The CQT loudest class on that beat is E. A Bass E2 to A2 rewrite would put A in the chord and would match pyin 44.98, and real leaps would stay 16.

Beats 39 and 125 hear off-key D with Basic Pitch above 0.55. The offbeat already writes D. Those rewrites move Bass and leave leaps at 16.

The other far misses either have Basic Pitch below 0.25, CQT rank outside the top 2, or both.

## Frozen repair

No rule was frozen.

A repair that raises song class and also drops real leaps cannot fire on this score: no one-part downbeat rewrite of any remaining class miss drops a real leap, and the two far-miss leap destinations at beats 146 and 170 keep the real-leap count at 16 after the only class rewrite of that leaping Baritone note.

A class-only far-miss rewrite that leaves leaps at 16 cannot pass the keep bar. Real leaps must fall below 16. A class-only gain that leaves leaps unchanged is not adopted.

The remaining audio-supported far-miss rewrites are the already measured loudest-CQT cover on beats 59, 145, and 169, the already rejected offbeat-to-downbeat pull on beats whose offbeat already writes the class, and beat 31, which has no legal rewrite. Those covers were not remeasured. Beat 91 Bass was not moved onto F#2. Beat 104 was not repaired by pulling the offbeat E onto the downbeat.

Held-out hymns and the song were not scored. No threshold was invented.

## Verdict

**NO RULE.** Far-miss count 20. No rule frozen. Current gates remain class 117/148, Bass 87/148, real leaps 16, clash 4.5, held-out frames 94.05. The listen check still misses measures 23 and 26 completely.
