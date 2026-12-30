# Class-ok Bass misses: octave or other pitch

Date: 2026-12-24 22:43 MST. Diagnosis only. Engine not edited. MP3 not reconverted. `passed-studio.json` and `passed-octave.json` were not changed. Nothing committed. Hymns not scored.

Probe: `bass_octave_agent.py`. Log: `bass-octave.log`.
Score: `passed-studio.json`, identical to `passed-octave.json`. 1199 notes, class 122/148, Bass 90/148, real leaps 14, clash 4.5. Pyin median 42.08, already MIDI. Listen chroma lag was not applied. JSON `beat_seconds` were used as written.

## Question

On beats where the sung pitch class is already in the written chord, how often is Bass more than 1.5 semitones from the whole-beat pyin median, and is that miss an octave error?

## Frozen before scoring

- Heard beat: whole-beat pyin median is finite.
- Class hit: rounded whole-beat class is in the chord sounding at slot `beat*2`.
- Bass match: written Bass at slot `beat*2` is within 1.5 semitones of the whole-beat pyin median. This is the existing 90/148 gate.
- Class-ok Bass miss: class hit and Bass match fails.
- Octave miss: Bass is sounding and Bass pitch class equals the sung class, but the distance is over 1.5.
- Other miss: Bass is sounding and its class differs from the sung class.
- Silent miss: Bass is not sounding.
- Destination: the Bass-range pitch, 36 through 55, of the sung class closest to the whole-beat median. Ties take the lower MIDI.
- A candidate move rewrites Bass on the downbeat slot only, onto that destination, and must keep `v2.is_chord` and high-to-low order.
- Score each legal candidate alone against the current score: class at least 122, Bass at least 90, leaps at most 14, clash at most 4.5.
- Print downbeat-half Basic Pitch and CQT of the old Bass pitch and the destination. Basic Pitch MIDI of bin k is 21+k. Vocal CQT bin 0 is MIDI 36.
- A survivor must raise Bass match above 90, and Basic Pitch and CQT must not prefer the old pitch over the destination.
- Downbeat heard pitch: Bass-range pitch of the rounded downbeat-half class closest to the downbeat-half median. A silent downbeat half writes no heard downbeat pitch.
- KEEP only if a survivor also writes the pitch heard at the downbeat and both engines prefer it. Otherwise NO RULE.

## Counts

| Check | Value |
|---|---:|
| Heard beats | 148 |
| Class hits | 122 |
| Bass hits | 90 |
| Class-ok Bass misses | 43 |
| Octave misses | 14 |
| Other misses | 29 |
| Silent misses | 0 |

On the 122 beats where the sung class is already written, Bass is more than 1.5 semitones from the whole-beat pyin median on 43 beats (35.2%). Of those 43 misses, 14 are octave errors and 29 write a different pitch class. Bass is sounding on every one of them.

Octave beats: 34, 48, 75, 77, 110, 111, 115, 116, 120, 141, 182, 187, 188, 191.

Other beats: 4, 5, 22, 29, 32, 36, 56, 60, 63, 74, 76, 79, 84, 86, 91, 104, 108, 112, 118, 121, 122, 140, 142, 166, 173, 186, 189, 194, 195.

The other 15 Bass misses of the 58 total Bass misses are class misses, so they are outside this question.

## Candidate moves

42 of 43 destination rewrites keep `v2.is_chord` and high-to-low order. Beat 189 Bass E3 to A2 fails order: the chord is `E4 A3 C#4 E3`, and A2 would sit under C#4.

21 legal moves keep class 122, Bass at least 90, leaps 14, and clash at most 4.5. Beats 84 and 195 stay at Bass 90, because whole-beat pyin 56.18 is nearer G#3 than the Bass-range destination G#2. The other 19 of those 21 raise Bass to 91.

Every one of those 21 gate-holding moves has Basic Pitch and vocal CQT louder on the old Bass pitch than on the destination. None is a survivor.

Five moves have both engines preferring the destination. All five raise real leaps above 14:

| Beat | Kind | Move | After leaps | BP old -> dest | CQT old -> dest | Downbeat dest |
|---:|---|---|---:|---|---|---|
| 48 | octave | E2 to E3 | 16 | 0.108 -> 0.446 | 0.112 -> 2.113 | E3 |
| 74 | other | G#3 to E2 | 16 | 0.117 -> 0.279 | 0.158 -> 0.281 | E2 |
| 115 | octave | E2 to E3 | 15 | 0.355 -> 0.504 | 0.235 -> 1.657 | E3 |
| 116 | octave | E2 to E3 | 16 | 0.633 -> 0.634 | 0.677 -> 2.496 | E3 |
| 182 | octave | E2 to E3 | 16 | 0.127 -> 0.558 | 0.107 -> 1.836 | E3 |

Beat 188 Bass E3 to E2 has Basic Pitch preferring E2 (0.454 -> 0.643) and CQT preferring E3 (2.132 -> 0.258). Leaps rise to 16.

Most octave misses write E3 while the whole-beat median sits near E2. Folding those E3 notes down to E2 raises Bass match on the trial, and Basic Pitch and CQT still prefer the written E3. That is the same pattern as the earlier rejected Bass octave fold.

## Survivors

None.

## Verdict

**NO RULE.** No candidate raises Bass match above 90 while Basic Pitch and CQT both refuse the old pitch. The five engine-supported moves break the leap gate. Nothing was adopted.
