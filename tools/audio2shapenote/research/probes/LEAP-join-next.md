# Join-next leap rewrite

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted.

Probe: `leap_join_next_probe.py`  
Diagnosis: `LEAP-21.md`  
Score: `passed-studio.json`, 1197 notes. Real leaps 21.  
Hymn path: `rank3_cover_probe.decode_current`, then the repair.  
Song path: `explain_chord_probe.voices_from_json`, then the repair.  
Pyin: `rank3_cover_probe.load_pyin`.

## Frozen rule

Rewrite a one-slot real-leap destination onto the following same-part pitch when the source-to-next interval is under 8 semitones, destination-beat Basic Pitch supports the following pitch more than the destination, the rewrite keeps SATB order and a legal chord on every slot of the destination note, and the real-leap count falls. Do not move Bass off a pitch that already matches pyin within 1.5 semitones. Do not rewrite a Bass E2/E3 octave leap. Apply one fire at a time.

This is not an unheard-destination hold, not a sung-class leap hold, not a pair-hold, and not an octave fold.

## Gates

ADOPT only if held-out frames stay at or above 94.05, song clash stays at or below 4.5, real leaps fall below 21, Bass stays at or above 87/148, and sung class stays at or above 117/148.

## Result

| | Before | After |
|---|---:|---:|
| Held-out frames | 94.05 | 94.05 |
| Held-out part F1 | 90.31 | 90.31 |
| Held-out clash | 2.60 | 2.60 |
| Held-out leaps | 2.88 | 2.88 |
| Song clash | 4.5 | 4.5 |
| Song real leaps | 21 | **16** |
| Song Bass | 87/148 | 87/148 |
| Song sung class | 117/148 | 117/148 |
| Song notes | 1197 | 1197 |
| Hymn notes moved | | 0 |
| Song notes moved | | 5 |

Held-out hymns did not move.

Song fires:

- Lead beat 119.5 C#4 to B3
- Baritone beat 155.0 E3 to B3
- Baritone beat 69.0 E3 to B3
- Baritone beat 179.0 E3 to B3
- Bass beat 150.0 D3 to A2

## Verdict

**KEEP.** Held-out frames stayed 94.05 and hymns did not move. Song clash stayed 4.5, real leaps fell 21 to 16, Bass stayed 87/148, and sung class stayed 117/148.

Re-run of `leap_join_next_probe.py` at 20:37 matched that score. `v2.join_leap_next` on the same voices matched the probe. Reconverted `passed-join` at 20:41: 1197 notes, leaps 16, class 117/148, Bass 87/148, clash 4.5. Only those five notes differ from the leaping-class score. Listen class stayed 79.1%. Lyrics 218/218. Promoted to `passed-studio`.
