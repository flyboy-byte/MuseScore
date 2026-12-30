# Leap match search on the 82.4% score

Date: 2026-12-24 22:05. Probe only. Engine not edited. MP3 not reconverted. Hymns not scored. `v2.py` not edited.

Score: `passed-studio.json` after `follow_heard_bass_class`. 1199 notes. Whole-beat class 122/148. Bass 90/148. Real leaps 14. Clash 4.5.

A real leap is consecutive same-part notes, gap at most 4 half-beat slots, pitch change at least 8 semitones.

Voices loaded with `explain_chord_probe.voices_from_json`. Song pyin is `rank3_cover_probe.load_pyin` on `passed-studio.pyin.npz` (median 42.08, already MIDI), sampled on JSON `beat_seconds`. Listen chroma lag is not applied. Basic Pitch is `v2-cache.npz`, MIDI of bin k is 21+k. Vocal CQT is `vocals.cqt.npz`, bin 0 = MIDI 36. Half-beat windows are the first or second half of the JSON beat.

Current gates: held-out frames >= 94.05, clash <= 4.5, Bass >= 90/148, class >= 122/148, real leaps fall. A leap drop is a match only when the rewritten half-beat is not still preferred by Basic Pitch at the written pitch. If CQT and Basic Pitch disagree, pyin alone is not the match.

Rejected families were not remeasured: pyin leap hold, unheard-destination hold, sung-class leap hold, pair-hold, louder Bass leap hold, leap-destination pick, CLASS-15, CLASS-14. The frozen heard-source rewrite from `LEAP-14-bass.md` was not proposed again. Baritone source G#3 was not rewritten onto B2 at a half-beat that heard G#. The earlier `leap_prev_source_probe` rewrite of Baritone 142.5 was not adopted.

## Leap list

Half-beat values are on the start slot of the source note and the start slot of the destination note. Basic Pitch and vocal CQT are the mean of the written pitch on that half-beat.

| Part | Src beat | Dest beat | Source | Dest | Src half pyin | Src BP | Src CQT | Dest half pyin | Dest BP | Dest CQT |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|---:|
| Tenor | 115.0 | 118.0 | G#3 | B4 | 51.78 | 0.537 | 0.888 | 43.68 | 0.125 | 0.393 |
| Baritone | 59.5 | 60.5 | G#3 | A2 | 47.28 | 0.639 | 2.229 | 41.98 | 0.125 | 0.854 |
| Baritone | 142.0 | 142.5 | G#3 | B2 | 44.18 | 0.121 | 0.548 | 46.98 | 0.596 | 2.387 |
| Baritone | 145.5 | 146.0 | G#3 | B2 | 47.28 | 0.593 | 2.211 | 46.98 | 0.466 | 2.568 |
| Baritone | 169.5 | 170.0 | G#3 | B2 | 47.28 | 0.607 | 2.217 | 46.98 | 0.468 | 2.606 |
| Bass | 41.5 | 42.5 | A2 | G3 | - | 0.105 | 0.056 | - | 0.585 | 1.409 |
| Bass | 71.0 | 72.0 | E2 | E3 | 39.98 | 0.713 | 2.059 | 51.83 | 0.584 | 1.845 |
| Bass | 77.0 | 77.5 | E3 | E2 | 39.98 | 0.579 | 1.106 | 40.18 | 0.473 | 0.306 |
| Bass | 133.5 | 134.0 | E2 | E3 | 40.08 | 0.238 | 0.956 | 52.03 | 0.424 | 2.115 |
| Bass | 134.5 | 135.0 | E3 | E2 | 51.98 | 0.632 | 2.370 | - | 0.456 | 2.626 |
| Bass | 157.0 | 158.0 | E2 | E3 | 39.98 | 0.119 | 0.036 | 51.83 | 0.570 | 1.844 |
| Bass | 158.5 | 159.0 | E3 | E2 | 52.18 | 0.529 | 1.676 | - | 0.147 | 0.232 |
| Bass | 185.0 | 185.5 | E2 | E3 | 39.68 | 0.201 | 0.564 | 39.98 | 0.383 | 1.408 |
| Bass | 191.0 | 192.0 | E3 | E2 | 39.98 | 0.631 | 1.616 | 39.98 | 0.494 | 0.129 |

Tenor 1, Lead 0, Baritone 4, Bass 9.

Where the written pitch is not the Basic Pitch peak on that half-beat:

- Baritone 142.0 source G#3: Basic Pitch G#2 0.373 against written 0.121. Vocal CQT also prefers G#2, 1.394 against 0.548. Pyin 44.18 is G#2. Rewriting G#3 to G#2 is legal and leaves leaps at 14, because previous B3 still leaps into G#2.
- Bass 41.5 source A2, duration 2: half 41.5 Basic Pitch G3 0.747 against written A2 0.105; half 42.0 G3 0.493 against A2 0.098. Vocal CQT G3 1.768 and 1.153. Both halves are unvoiced in pyin.
- Bass 157.0 source E2, duration 2: half 157.0 Basic Pitch E3 0.159 against written E2 0.119. Vocal CQT on that half prefers G3 1.113. Pyin 39.98 still matches E2.
- Baritone 60.5 destination A2: Basic Pitch G2 0.165 and G#2 0.165 against written 0.125. Vocal CQT G2 2.401 against A2 0.854. Rewriting A2 to G2 or G#2 raises leaps 14 to 15.

CQT and Basic Pitch disagree on these leap half-beats. Pyin is not used as the match on them:

- Baritone 59.5 source: Basic Pitch G#3 0.639 against B2 0.593. Vocal CQT B2 3.144 against G#3 2.229.
- Baritone 60.0, the second half of that source note: Basic Pitch B2 0.483 against G#3 0.384. Vocal CQT B2 2.583.
- Baritone 145.5 source: Basic Pitch G#3 0.593 against B2 0.588. Vocal CQT B2 3.106 against G#3 2.211.
- Baritone 169.5 source: Basic Pitch G#3 0.607 against B2 0.600. Vocal CQT B2 3.126 against G#3 2.217.
- Bass 77.5 destination: Basic Pitch E2 0.473 against E3 0.256. Vocal CQT E3 0.803 against E2 0.306.
- Bass 159.0 destination: Basic Pitch E2 0.147 against E3 0.116. Vocal CQT E3 0.269 against E2 0.232.
- Bass 192.0 destination: Basic Pitch E2 0.494 against E3 0.480. Vocal CQT E3 1.323 against E2 0.129.

On Baritone 145.5 and 169.5, Basic Pitch still prefers the written G#3. That is the same source half-beat the heard-source rewrite would have moved onto B2.

## Search

Song-only. One-note source or destination rewrites, source+destination, destination+next, previous+source, a helper on another part, and neighborhood rewrites onto the Basic Pitch top pitches.

Gate-keeping leap drops that leave Basic Pitch still preferring the written pitch were not matches. That includes Tenor 115 G#3 to E4, Baritone 142 G#3 to E3/F3/F#3, Baritone 142.5/146/170 destination rewrites off B2, Baritone 145.5/169.5 source rewrites off G#3, Bass 42.5 destination rewrites off G3, and Bass octave-source rewrites onto B2 or A2.

The heard-source pair on Baritone 146 and 170 still drops leaps 14 to 12 and keeps clash 4.5, Bass 90, class 122. Previous halves 145 and 169 still have Basic Pitch and vocal CQT preferring written A3. Source halves 145.5 and 169.5 still have Basic Pitch preferring written G#3. Not re-proposed.

Bass 41.5 is the only leap where a rewrite drops a real leap, keeps the song gates, raises Basic Pitch and vocal CQT on both source half-beats, and moves toward the Basic Pitch peak:

| Half | Written A2 BP | E3 BP | G3 BP | Written A2 CQT | E3 CQT | G3 CQT |
|---:|---:|---:|---:|---:|---:|---:|
| 41.5 | 0.105 | 0.111 | 0.747 | 0.056 | 0.104 | 1.768 |
| 42.0 | 0.098 | 0.105 | 0.493 | 0.027 | 0.137 | 1.153 |

Bass A2 to E3: leaps 14 to 13, clash 4.5, Bass 90/148, class 122/148. Previous A2 to E3 is 7 semitones, so the previous note does not become a new leap. Destination G3 stays.

That rewrite is not a match. Basic Pitch and vocal CQT still hear G3 on both source half-beats, far above E3. Writing E3 leaves the pitch those two readings hear.

Writing the heard G3 on that source is legal and keeps Bass 90, but leaps stay 14: previous A2 then leaps into G3. Moving the previous A2 so the G3 source can drop the leap drops Bass 90 to 89. Previous half 41.0 pyin is 44.83, and Basic Pitch there is A2 0.538. Helper rewrites that put Baritone on G3 with Bass on G3 leave leaps at 14. Joining the following C#3 onto G3 after Bass A2 to E3 leaves leaps at 14, because G3 then leaps into the following A2.

Bass 157 source E2 to E3 is legal and leaves leaps at 14, and Bass falls 90 to 89. A previous-note repair that drops leaps is either illegal or also drops Bass to 89.

No other searched rewrite both drops a real leap, keeps the current song gates, and writes a pitch Basic Pitch prefers over the written pitch on every rewritten half-beat.

## Frozen rule

None. The Bass 41.5 A2 to E3 fire was not frozen. Hymns were not scored.

## Song numbers

Unchanged. Notes 1199. Class 122/148. Bass 90/148. Real leaps 14. Clash 4.5.

Diagnosis: `leap14_match_diag.py`, `leap14_match_focus.py`, `leap14_match_peak.py`. Logs: `leap14-match-diag.log`, `leap14-match-focus.log`, `leap14-match-peak.log`.

## Verdict

**NO RULE.** The 14 leaps are listed above. No repair drops a real leap, keeps the current gates, and writes the pitch Basic Pitch hears on the rewritten half-beat. Bass 41.5 A2 to E3 would drop leaps 14 to 13 and keep clash 4.5, Bass 90/148, and class 122/148, but Basic Pitch on those half-beats is G3 0.747 and 0.493 against E3 0.111 and 0.105. Hymns were not scored. `v2.py` was not edited. The MP3 was not reconverted.
