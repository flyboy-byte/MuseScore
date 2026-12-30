# Downbeat half-beat class misses on the 14-leap score

Date: 2026-12-24. Diagnosis only. Engine not edited. MP3 not reconverted.

Score: `passed-studio.json` after `join_leap_helper`, 1197 notes. Whole-beat sung class is in the written chord on 117/148 heard beats. Real leaps 14. Clash 4.5. Bass 87/148.

The class score and `listen.py` take the pyin median over the whole beat, then test that class against the chord at the beat start. A downbeat half-beat median can disagree with that whole-beat median.

| | Count |
|---|---:|
| Heard beats | 148 |
| Whole-beat class misses | 31 |
| Downbeat half-beat class missing from the beat-start chord | 22 |
| Whole-beat miss whose downbeat half-beat class is also missing | 14 |
| Whole-beat miss whose downbeat half-beat class is already written | 17 |

The 14 real downbeat misses are beats 7, 39, 43, 68, 79, 85, 91, 93, 104, 107, 125, 150, 154, and 178.

The 17 whole-beat misses whose downbeat class is already written include beats 117, 146, and 170. Beat 117 downbeat half-beat pyin is 52.18, class E, and the downbeat writes E. Beat 170 downbeat half-beat pyin is 46.98, class B, and the downbeat writes B. A rewrite that puts the whole-beat class onto those downbeats raises the whole-beat metric and moves the downbeat away from the pitch heard at the attack. That is why the Basic Pitch gated class-leap rewrite in `CLASS-14.md` was not adopted.

Measure 23 beat 91 and measure 26 beat 104 are real downbeat misses. Beat 91 hears F# against C#4 C#4 A3 A2. Beat 104 hears E against B4 B3 B3 G#3.
