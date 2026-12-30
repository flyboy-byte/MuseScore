# G-miss: beats 40 and 126 on the leaping-class score

Date: 2026-12-24. Diagnosis only. Engine not edited. MP3 not reconverted. Multif0 not shipped.

Probe: `g_miss_diag.py`  
Score: `passed-studio.json`, 1197 notes. Class 117/148. Bass 87/148. Real leaps 21. Clash 4.5. Held-out frames baseline 94.05.  
Voices: `explain_chord_probe.voices_from_json`.  
Pyin: `passed-studio.pyin.npz`, already MIDI, sampled on JSON `beat_seconds` with no listen chroma lag.  
Vocal CQT: `vocals-leap.cqt.npz`, bin 0 = MIDI 36, 48 bins.  
Basic Pitch: `v2-cache.npz`, MIDI of bin k is 21+k.  
Multif0: `multif0-song.json`, frame MIDI lists in `midis` and `times`. Lab observation only.

Class is scored at beat-start slot `i*2` against the rounded pyin median class on that beat. A heard beat is a beat whose pyin window has at least one voiced frame. Measure uses pickup 1: beat 0 is the pickup, measure `n` starts at beat `1+(n-1)*4`.

A legal rewrite moves one sounding part, or fills the silent Lead, onto an in-range G, on the downbeat or the offbeat. Every changed slot must keep high-to-low SATB order and `v2.is_chord`. The rewrite must not create a new real leap. If no one-slot rewrite is legal, a two-slot rewrite of the same part on both halves of the beat is checked. Whole-note rewrites of the sounding notes on those slots are also checked.

G is off-key in E major. `v2.is_chord` accepts F# with A, and rejects F# with G, G with A, and F# with G and A.

## Current score

Beats 40 and 126 still miss. The leaping-class rewrite moved Baritone on beat 130 and left these two G beats unchanged.

| | Beat 40 | Beat 126 |
|---|---|---|
| Time | 32.058–32.827 | 98.212–98.981 |
| Measure | 10 | 32 |
| Pyin median MIDI | 42.88 | 42.58 |
| Sung class | G | G |
| Voiced frames | 31/33 | 33/33 |
| Pyin min–max | 38.08–44.88 | 37.88–44.88 |
| Downbeat SATB | F#4 r A3 F#2 | F#4 r A3 F#2 |
| Offbeat SATB | F#4 r A3 A2 | F#4 r A3 A2 |
| Downbeat classes | F# A | F# A |
| Offbeat classes | F# A | F# A |
| CQT rank of G | 2 | 2 |
| Loudest CQT class | G# | G# |
| CQT G | 1.580 | 1.591 |
| Basic Pitch G | 0.119 | 0.120 |
| Basic Pitch G rank | 8 | 9 |
| Multif0 has G | yes, 3/66 frames, MIDI 43 | yes, 2/66 frames, MIDI 43 |

On both beats every sounding note is one slot long. Lead is silent on both halves. Bass writes F#2 on the downbeat and A2 on the offbeat.

## CQT class ranks

Beat 40: G# 1.872, G 1.580, F# 1.315, A 1.160, F 1.154, E 0.911, D 0.635, D# 0.500, C 0.482, A# 0.401, C# 0.380, B 0.304.

Beat 126: G# 1.866, G 1.591, F# 1.362, F 1.295, A 1.161, E 1.068, D 0.630, D# 0.602, C 0.493, A# 0.401, C# 0.380, B 0.315.

## Basic Pitch class strengths

Beat 40: G# 0.420, F# 0.242, D 0.153, C 0.145, A 0.145, A# 0.123, F 0.121, G 0.119, E 0.116, D# 0.113, C# 0.109, B 0.107. Loudest G MIDI is G2 at 0.119.

Beat 126: G# 0.412, F# 0.264, D 0.171, A 0.154, C 0.148, E 0.140, F 0.129, A# 0.123, G 0.120, D# 0.117, B 0.110, C# 0.107. Loudest G MIDI is G2 at 0.120.

## Multif0

Beat 40 has G at 32.694, 32.705, and 32.717, each MIDI 43. Beat 126 has G at 98.847 and 98.859, each MIDI 43. Multif0 also lists C#, D, E, F, F#, G#, A, and A# on those beats. This stays a lab observation.

## Rewrite search

Every in-range G was tried on Tenor, Baritone, and Bass, and as a Lead fill, on the downbeat and on the offbeat. The same pitches were tried as whole-note rewrites and as two-slot rewrites of one part. No candidate kept a legal chord on the changed slot.

Beat 40 and beat 126 fail the same way, because both beats write the same SATB on each half.

| Slot | Move | Resulting SATB | Why illegal |
|---|---|---|---|
| downbeat | Tenor F#4 to G3 | G3 r A3 F#2 | SATB, chord, new leap |
| downbeat | Tenor F#4 to G4 | G4 r A3 F#2 | chord |
| downbeat | Tenor F#4 to G5 | G5 r A3 F#2 | chord, new leap |
| downbeat | Baritone A3 to G2 | F#4 r G2 F#2 | chord, new leap |
| downbeat | Baritone A3 to G3 | F#4 r G3 F#2 | chord |
| downbeat | Baritone A3 to G4 | F#4 r G4 F#2 | SATB, chord, new leap |
| downbeat | Bass F#2 to G2 | F#4 r A3 G2 | chord |
| downbeat | Bass F#2 to G3 | F#4 r A3 G3 | chord, new leap |
| downbeat | Lead rest to G3 | F#4 G3 A3 F#2 | SATB, chord |
| downbeat | Lead rest to G4 | F#4 G4 A3 F#2 | SATB, chord |
| offbeat | Tenor F#4 to G3 | G3 r A3 A2 | SATB, chord, new leap |
| offbeat | Tenor F#4 to G4 | G4 r A3 A2 | chord |
| offbeat | Tenor F#4 to G5 | G5 r A3 A2 | chord, new leap |
| offbeat | Baritone A3 to G2 | F#4 r G2 A2 | SATB, chord, new leap |
| offbeat | Baritone A3 to G3 | F#4 r G3 A2 | chord |
| offbeat | Baritone A3 to G4 | F#4 r G4 A2 | SATB, chord, new leap |
| offbeat | Bass A2 to G2 | F#4 r A3 G2 | chord |
| offbeat | Bass A2 to G3 | F#4 r A3 G3 | chord, new leap |
| offbeat | Lead rest to G3 | F#4 G3 A3 A2 | SATB, chord |
| offbeat | Lead rest to G4 | F#4 G4 A3 A2 | SATB, chord |

The two-slot rewrites fail on both halves for the same chord or SATB reasons. Whole-note rewrites match the one-slot results because every note on these beats lasts one slot.

The closest candidates keep SATB order and create no new leap: Tenor to G4, Baritone to G3, and Bass to G2. Each of those writes G against F# and A, and `{F#, G, A}` is not a legal chord. Filling Lead with G3 or G4 also breaks SATB order against Tenor F#4 or Baritone A3.

## Measures 23 and 26

Measure 23 still misses completely. Its only heard beat is 91, sung F# MIDI 41.88. Downbeat writes C#4 C#4 A3 A2. Offbeat writes C#4 A3 A3 A2. Bass was not moved onto F#2.

Measure 26 still misses at the beat start. Its only heard beat is 104, sung E MIDI 39.98. Downbeat writes B4 B3 B3 G#3. Offbeat writes B4 B3 G#3 E3, so E is on the page after the beat start and still absent from the scored chord.

## Verdict

Beats 40 and 126 still miss sung class G on the current score. No legal one-slot, whole-note, or two-slot rewrite puts G on either beat. No repair was frozen. Held-out hymns and the song were not scored. No threshold was invented.

CLASS-32 already recorded that these beats had no legal single-part rewrite on the previous score. The current score still writes F#4, rest, A3, F#2 on both downbeats, and the same chord test still blocks every G placement.
