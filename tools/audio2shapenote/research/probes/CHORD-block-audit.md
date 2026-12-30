# Chord-block survey audit

Date: 2026-12-24 22:41 MST. Independent remesure. Engine not edited. MP3 not reconverted. Nothing committed. `passed-studio.json` and `passed-octave.json` were not changed.

Probe: `chord_block_audit.py`. Log: `chord-block-audit.log`. Parent counts in `CHORD-block.md` and `chord-block.log` were not copied; every number below was recomputed from the caches.

## Verdict

**CONFIRMED.**

The remesured survey matches the parent measurement. Score files stayed identical.

| Check | Remeasured |
|---|---|
| JSON identity | identical, sha256 `a36c034210d578d26a110a52cfda5f78e8642c567f03e9c37e5074dc9f044c7c` |
| Notes | 1199 |
| Whole-beat class | 122/148 |
| Bass match | 90/148 |
| Real leaps | 14 |
| Clash | 4.5 |
| Pyin median | 42.07508, already MIDI, not converted |
| Score files after the audit | unchanged and still identical |

## Definitions used

- Song pyin loaded from `passed-studio.pyin.npz`. Median 42.08. Already MIDI.
- Half windows use JSON `beat_seconds`. Downbeat half is beat start to midpoint. Offbeat half is midpoint to next beat. Listen chroma lag was not applied.
- A half is voiced when that half's pyin median is finite.
- Heard class is `round(pyin median) mod 12`.
- Missing when that class is absent from sounding JSON pitches at slot `beat*2` or `beat*2+1`.
- Agree when Basic Pitch loudest class (`v2-cache.npz`, MIDI of bin k is 21+k) and vocal CQT loudest class (`vocals.cqt.npz`, bin 0 is MIDI 36) on that same half both equal the pyin class. Loudest class is the class of the strongest octave of each class. On every missing half, that matched the class of the single loudest bin.
- Legal one-part: some sounding part can move to the loudest Basic Pitch octave of that class, stay in Tenor 55-81, Lead 50-72, Baritone 43-67, Bass 36-55, keep high-to-low order, and make `v2.is_chord` true. Silent parts were not filled.
- Blocked: agree and no legal one-part move.

## Five counts

| Count | Remeasured | Parent |
|---|---:|---:|
| Voiced half-beats | 278 | 278 |
| Heard class missing from the written chord | 42 | 42 |
| Of those, both engines agree with the pyin class | 4 | 4 |
| Of those agreeing halves, a legal one-part write exists | 1 | 1 |
| Of those agreeing halves, no legal one-part write exists | 3 | 3 |

The 42 missing halves split as 17 downbeats and 25 offbeats.

## Extra checks

- No agreeing downbeat half exists. The four agreeing halves are all offbeats: 31.5, 40.5, 126.5, 174.5.
- The three blocked halves write F# with A and hear G#.
  - 40.5: F#4 rest A3 A2, pyin 43.98 G#, BP G#2 0.684, CQT G#2 3.209
  - 126.5: F#4 rest A3 A2, pyin 43.98 G#, BP G#2 0.676, CQT G#2 3.204
  - 174.5: F#4 D4 A3 A2, pyin 43.88 G#, BP G#2 0.588, CQT G#2 3.857
- Beat 31.5 is the only agreeing half with a legal one-part write: Bass E2 to F#2, from rest rest B2 E2 to rest rest B2 F#2. That half is agreeing and writable, so it is outside the blocked count. This audit did not adopt that rewrite.

## Why the three halves are blocked

Loudest Basic Pitch octave on all three is G#2 (MIDI 44).

On 40.5 and 126.5:

- Tenor F#4 to G#2 is below Tenor 55 and breaks order.
- Lead is silent. A Lead insert of G#2 is below Lead 50, and `{F#, A, G#}` is not a chord.
- Baritone A3 to G#2 stays in range and breaks high-to-low order against Bass A2. `{F#, A, G#}` is not a chord.
- Bass A2 to G#2 keeps order and leaves `{F#, A, G#}`, which `v2.is_chord` rejects.

On 174.5 the same G#2 target fails: Tenor and Lead G#2 are out of range, Baritone A3 to G#2 breaks order against Bass A2, and Bass A2 to G#2 leaves `{D, F#, A, G#}`, which is not a chord.

## Blocked list

40.5, 126.5, 174.5

The current score is unchanged.
