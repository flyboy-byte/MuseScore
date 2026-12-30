# Illegal half-beats on the join-next score

Date: 2026-12-24. Diagnosis only. Engine not edited. MP3 not reconverted.

Score: `passed-studio.json` after `join_leap_next`. 1197 notes. Real leaps 16. Clash 4.5. Bass 87/148. Sung class 117/148.

`v2.is_chord` is false on 19 half-beat slots. No one-part whole-note rewrite of those slots both restores a legal chord in SATB order and drops the real-leap count.

A two-part search within a fifth of each written pitch found one leap-dropping rewrite: slot 121, beat 60.5. Baritone A2 to C#3 and Bass F#2 to E2. Song leaps 16 to 15, clash 4.5 to 4.2. The slot becomes E4 B3 C#3 E2.

That rewrite is not frozen. Beat 60 pyin median is 44.38, class G#, and the downbeat already writes G#3. The offbeat Baritone A2 is 0.62 semitones from that tracked pitch. C#3 is 4.62 semitones away. Bass F#2 is 2.38 semitones away; E2 is 4.38. The rewrite drops a leap by moving both parts away from the tracked pitch.

## Illegal slots

| Slot | Beat | SATB | Classes |
|---:|---:|---|---|
| 54 | 27.0 | B3 A3 F#3 E2 | E F# A B |
| 73 | 36.5 | A4 E4 G#3 F#2 | E F# G# A |
| 79 | 39.5 | F#4 D4 A3 E2 | D E F# A |
| 105 | 52.5 | E4 C#4 G#3 F#2 | C# E F# G# |
| 109 | 54.5 | E4 C#4 F#3 B2 | B C# E F# |
| 121 | 60.5 | E4 B3 A2 F#2 | E F# A B |
| 126 | 63.0 | F#4 D4 A3 E2 | D E F# A |
| 129 | 64.5 | F#4 G#3 A3 A2 | F# G# A |
| 180 | 90.0 | B3 A3 F#3 C#3 | C# F# A B |
| 185 | 92.5 | A3 A3 B2 B2 | A B |
| 245 | 122.5 | A4 E4 G#3 F#2 | E F# G# A |
| 275 | 137.5 | F#4 B3 G#3 E2 | E F# G# B |
| 277 | 138.5 | E4 C#4 G#3 F#2 | C# E F# G# |
| 293 | 146.5 | E4 B3 A2 F#2 | E F# A B |
| 301 | 150.5 | F#4 G#3 A3 A2 | F# G# A |
| 341 | 170.5 | E4 B3 A2 F#2 | E F# A B |
| 346 | 173.0 | F#4 D4 A3 E2 | D E F# A |
| 356 | 178.0 | E4 rest rest F#2 | E F# |
| 357 | 178.5 | E4 rest rest F#2 | E F# |
