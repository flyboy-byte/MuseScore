# G# offbeats blocked by the written chord

Date: 2026-12-24 22:38 MST. Diagnosis only. Engine not edited. MP3 not reconverted. Nothing committed.

Score: `passed-studio.json`, identical to `passed-octave.json`. 1199 notes, class 122/148, Bass 90/148, real leaps 14, clash 4.5. Pyin median 42.08, already MIDI. Listen chroma lag was not applied.

## What the offbeat hears

On the offbeat halves of beats 40, 126, and 174, the pyin contour rises from F# near MIDI 42 to G# near MIDI 44 and holds G#. Basic Pitch and vocal CQT both have G#2 as the loudest pitch.

| Beat | G#2 Basic Pitch | G#2 CQT | A2 Basic Pitch | A2 CQT | Written offbeat |
|---:|---:|---:|---:|---:|---|
| 40 | 0.684 | 3.209 | 0.157 | 1.968 | F#4 rest A3 A2 |
| 126 | 0.676 | 3.204 | 0.149 | 1.960 | F#4 rest A3 A2 |
| 174 | 0.588 | 3.857 | 0.175 | 2.450 | F#4 D4 A3 A2 |

E and B are weak on those halves. The legal E-major chords that contain G# are C# E G#, E G# B, and the related sevenths. Those chords are not what the half is sounding. G# with A is not a legal chord under `v2.is_chord`. F# with A and G# is not a legal chord.

## Rewrites measured

Bass A2 to G#2 on beats 40 and 126 writes the pitch both engines prefer. The chord becomes F#4 A3 G#2, which `v2.is_chord` rejects. Clash rises 4.5 to 5.0. Class stays 122, Bass stays 90, leaps stay 14. Not adopted.

Rewriting every sounding part on beats 40 and 126 onto G# octaves writes `G#4 rest G#3 G#2`. That chord is legal. Class stays 122, Bass stays 90, leaps stay 14, clash stays 4.5. Basic Pitch does not prefer the upper octaves: on beat 40, F#4 is 0.107 and G#4 is 0.103; A3 is 0.104 and G#3 is 0.100. CQT prefers the G# octaves. The engines disagree on the upper parts. Not adopted.

Beat 174 cannot take the same rewrite cleanly. Lead D4 to G#3 creates a Lead leap from G#3 to E4 and raises leaps 14 to 15. Lead D4 to G#4 keeps leaps at 14, but Basic Pitch D4 is 0.133 and G#4 is 0.103. Basic Pitch still prefers the written D4. Not adopted.

Rewriting the following downbeat as well drops class 122 to 119. Not adopted.

## Verdict

**NO RULE.**

The offbeat G# is real, and Bass A2 to G#2 is the move both engines support. That move makes an illegal chord and raises clash. The legal rewrite that keeps the song gates puts Tenor and Baritone on G# octaves that Basic Pitch does not prefer. The current score is unchanged.
