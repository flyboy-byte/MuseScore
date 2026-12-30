# Remaining 14 real leaps after follow_downbeat_bass

Date: 2026-12-24 21:45. Probe only. Engine not edited. MP3 not reconverted. Hymns not scored.

Score: `passed-studio.json` after `follow_downbeat_bass`, 1198 notes, E major, 78 BPM, 4/4, pickup 1. `weak_leap_probe.real_leaps` = 14. Clash 4.5. Bass 89/148. Whole-beat sung class 121/148. Held-out hymn frames baseline 94.05. Listen class 81.8%.

A real leap is consecutive same-part notes, gap at most 4 half-beat slots, pitch change at least 8 semitones.

Voices loaded with `explain_chord_probe.voices_from_json`. Pyin is `passed-studio.pyin.npz`, loaded with `rank3_cover_probe.load_pyin` (median 42.08, already MIDI), sampled on JSON `beat_seconds`. Basic Pitch is `v2-cache.npz`, MIDI of bin k is 21+k. Listen chroma lag is not applied. Hymn decode path, if needed later, is `rank3_cover_probe.decode_current`, which ends with `cover_downbeat_class`, `lift_other_unison`, and `follow_downbeat_bass`.

Promotions still present: Baritone beat 79 A3, Bass beat 125 D2, Bass beat 149 D2.

## Leap list

Destination Basic Pitch is the mean note activation of the written destination on the destination beat. Source-on-dest Basic Pitch is the same window at the source pitch. Pyin at destination is the whole-beat median. Dest half is the destination half-beat median.

| Part | Slot | Beat | Source | Dest | Pyin dest | Dest half | Dest BP | Src-on-dest BP | Src BP |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|
| Tenor | 236 | 118.0 | G#3 (56) | B4 (71) | 46.88 | 43.68 | 0.129 | 0.107 | 0.611 |
| Baritone | 121 | 60.5 | G#3 (56) | A2 (45) | 44.38 | 41.98 | 0.137 | 0.244 | 0.386 |
| Baritone | 285 | 142.5 | G#3 (56) | B2 (47) | 46.58 | 46.98 | 0.440 | 0.113 | 0.113 |
| Baritone | 292 | 146.0 | G#3 (56) | B2 (47) | 44.38 | 46.98 | 0.284 | 0.232 | 0.364 |
| Baritone | 340 | 170.0 | G#3 (56) | B2 (47) | 44.38 | 46.98 | 0.285 | 0.238 | 0.372 |
| Bass | 85 | 42.5 | A2 (45) | G3 (55) | - | - | 0.539 | 0.098 | 0.321 |
| Bass | 144 | 72.0 | E2 (40) | E3 (52) | 52.08 | 51.83 | 0.569 | 0.117 | 0.540 |
| Bass | 155 | 77.5 | E3 (52) | E2 (40) | 40.08 | 40.18 | 0.333 | 0.418 | 0.418 |
| Bass | 268 | 134.0 | E2 (40) | E3 (52) | 51.98 | 52.03 | 0.528 | 0.145 | 0.484 |
| Bass | 270 | 135.0 | E3 (52) | E2 (40) | - | - | 0.475 | 0.148 | 0.528 |
| Bass | 316 | 158.0 | E2 (40) | E3 (52) | 52.08 | 51.83 | 0.550 | 0.105 | 0.112 |
| Bass | 318 | 159.0 | E3 (52) | E2 (40) | - | - | 0.266 | 0.121 | 0.550 |
| Bass | 371 | 185.5 | E2 (40) | E3 (52) | 39.98 | 39.98 | 0.272 | 0.178 | 0.178 |
| Bass | 384 | 192.0 | E3 (52) | E2 (40) | 39.98 | 39.98 | 0.638 | 0.491 | 0.606 |

Tenor 1, Lead 0, Baritone 4, Bass 9. Destination half-beat already matches the written destination within 1.5 semitones on 8/14.

## Changed since LEAP-14.md?

No. The 14 leaps are the same parts, beats, sources, and destinations as the LEAP-14.md table. Later promotions moved Baritone beat 79, Bass beat 125, and Bass beat 149. None of those slots is a remaining leap source or destination, and no leap was added or removed.

## Search

Rejected families were not remeasured: pyin leap hold, unheard-destination hold, sung-class leap hold, pair-hold, louder Bass leap hold, leap-destination pick, CLASS-15, CLASS-14. Join-next, `rewrite_leap_source`, and `join_leap_helper` are already in the engine.

Song-only search on this score:

- Destination rewrite toward the destination half-beat: Tenor beat 118 B4 to C#4, D4, or D#4 drops leaps and drops class 121 to 120. Those pitches are still 17 or more semitones from dest-half 43.68. Basic Pitch also falls.
- Source rewrite toward the source half-beat drops leaps on Baritone 142.5, 146, and 170, and keeps song class, Bass, and clash. None of those targets is within 1.5 semitones of the source half-beat, and Basic Pitch falls. Baritone 60.5 source rewrites drop class 121 to 120.
- Destination or source rewrite onto the loudest in-range vocal CQT pitch: 0 leap drops that also stay on the heard half-beat.
- Destination rewrite gated on dest-beat onset: 0 hits. Source onset rewrite Bass beat 158 E2 to B2 drops leaps and drops Bass 89 to 88. Source half there is 39.98, so B2 leaves the heard E2.
- Helper destination rewrite toward dest-half: 0 hits.
- Destination+next chain that moves dest toward dest-half: 29 hits, 0 keep destination Basic Pitch.
- One-slot dest or source rewrite that drops leaps and keeps Basic Pitch: 0.
- Previous+source rewrite that leaves a heard destination: Baritone 142.5 still fires, previous B3 to F#3 and source G#3 to B2. Destination B2 matches dest-half 46.98. Source half at 142.0 is 44.18, class G#. Rewriting that G#3 onto B2 writes B on a half-beat that heard G#. That fire is not a match.

Bass beats 77.5 and 192 have source-half pyin within 1.5 of the destination, but rewriting the source onto that destination and the previous note onto its own half-beat breaks `v2.is_chord` or SATB order.

## Frozen repair

When a real-leap source half-beat pyin median is within 1.5 semitones of the written destination, and the destination half-beat already matches that destination within 1.5 semitones:

- leave the destination
- rewrite the source onto the destination
- if the previous same-part note would then leap into the rewritten source by 8 or more semitones across a gap of at most 4 half-beat slots, rewrite that previous note onto the in-range pitch within 1.5 semitones of its own half-beat median, preferring the pitch closest to that median
- keep high-to-low SATB order and `v2.is_chord` on every rewritten note
- real leaps must fall
- clash stays at or below 4.5
- Bass stays at or above 89/148
- whole-beat class stays at or above 121/148

Apply one fire at a time. Prefer the largest leap drop, then the earlier slot. Repeat while a fire remains.

This repair does not hold a destination, does not rewrite a destination away from the pitch heard on that half-beat, and does not rewrite a source whose half-beat is not already the destination pitch.

Song application, before any hymn score: two fires.

| Beat | Previous | Source | Dest stays | Prev half | Src half | Dest half |
|---:|---|---|---|---:|---:|---:|
| 146.0 | A3 to A2 | G#3 to B2 | B2 | 45.13 | 47.28 | 46.98 |
| 170.0 | A3 to A2 | G#3 to B2 | B2 | 44.98 | 47.28 | 46.98 |

After both fires: leaps 14 to 12, clash 4.5, Bass 89/148, class 121/148.

On those previous and source half-beats, vocal CQT and Basic Pitch still give the written A3 and G#3 a higher reading than A2 and B2. The freeze uses pyin half-beat pitch, which is the listen tracker named for this diagnosis.

Gates if scored later: held-out frames >= 94.05, clash <= 4.5, real leaps below 14, Bass >= 89/148, class >= 121/148. Hymn decode is `rank3_cover_probe.decode_current`. Hymn pyin is `rank3_cover_probe.load_pyin`. Hymns were not scored here.

Diagnosis: `leap14_bass_diag.py`, log `leap14-bass-diag.log`.

Frozen before hymn scoring.

## Verdict

**KEEP candidate.** The 14 leaps did not change. The frozen heard-source repair drops song leaps 14 to 12 and keeps clash 4.5, Bass 89/148, class 121/148, SATB order, and `v2.is_chord`. Hymn frames were not measured. `v2.py` was not edited. The MP3 was not reconverted.
