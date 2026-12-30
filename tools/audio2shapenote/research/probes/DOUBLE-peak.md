# Doubled-part move onto a missing Basic Pitch peak

Date: 2026-12-24 22:28 MST. Diagnosis only. Frozen before scoring.
This pass does not edit `v2.py`, `studio.py`, `adjust.py`, `lyrics.py`,
`pipeline.py`, `audio2shapenote.py`, or `shape-note`. MP3 is not reconverted.
Model search and rejected repairs are not rerun.

Score under test: `passed-studio.json`. Voices: `explain_chord_probe.voices_from_json`.
Pyin: `rank3_cover_probe.load_pyin` on `passed-studio.pyin.npz` (already MIDI).
Listen chroma lag is not applied to pyin. Basic Pitch: `v2-cache.npz`, MIDI of
bin k is 21+k. Vocal CQT: `vocals.cqt.npz`, bin 0 = MIDI 36. Half-beat windows
come from JSON `beat_seconds`. Current decoder path remains
`rank3_cover_probe.decode_current`. `explain_chord_probe.decode_cached` is not
the current path.

`BP-peak-cover.md` already rejected one-part rewrites that move a part off a
pitch Basic Pitch still hears. This pass does not repeat that search.

## Frozen rule

Question: when two parts write the same pitch on a half-beat, and a Basic Pitch
peak at or above 0.45 is more than 1 semitone from every written pitch, can one
of the doubled parts move onto that missing peak while the other copy keeps the
old pitch?

A peak is a local maximum of the half-beat mean Basic Pitch note curve. A peak
is missing when every written pitch on that half-beat is more than 1 semitone
away. Doubled means at least two sounding parts write the same MIDI on that
half-beat. The candidate rewrite moves exactly one of those doubled parts onto
the missing peak MIDI. A held note that spans the half-beat is split so only
that half-beat changes.

CQT agrees the missing peak is present when the missing peak's half-beat CQT is
at least the loudest written pitch, or louder than the nearest written pitch.

A candidate survives only if all of these hold:

- the old pitch stays written by the other doubled part
- the missing peak's Basic Pitch value is at least 0.45
- vocal CQT at the missing peak is at least the CQT of the pitch being left, or
  CQT agrees the missing peak is present
- the new chord is legal under `v2.is_chord`
- the moved part stays inside its voice range if `v2` has ranges; otherwise
  ranges were not checked. `v2` male ranges used here: Tenor 55-81, Lead 50-72,
  Baritone 43-67, Bass 36-55
- real leaps do not rise
- clash stays <= 4.5, Bass match stays >= 90/148, whole-beat class stays
  >= 122/148
- the moved half-beat does not create a new real leap

A real leap is a consecutive same-part move with a gap of at most two quarters
and a pitch change of 8 semitones or more.

Half 33.5 Lead C#4 to B3 is remeasured and is not adopted.
`BP-peak-cover.md` said Basic Pitch 0.101 to 0.565 and CQT 0.279 to 0.903, with
class, Bass, leaps, and clash unchanged. This pass remeasures that half and says
whether the old C#4 is still heard.

Verdict is KEEP, REJECTED, or NO RULE. KEEP only if a survivor passes the song
gates, the audio checks, and held-out hymn frames stay at or above 94.05.
Hymns are not scored unless a survivor passes the song gates and the audio
checks.

Probe: `DOUBLE-peak.py`. Log: `DOUBLE-peak.log`. JSON: `DOUBLE-peak.json`.

## Hymn application, frozen before hymn scoring

Song scoring found survivors, so hymns are scored. Each held-out hymn is
decoded with `rank3_cover_probe.decode_current`. Hymn Basic Pitch comes from
`dev-cache/<name>/act.npz`. Hymn CQT comes from `dev-cache/<name>/cqt.npz`.
On each half-beat, collect doubled-part moves that pass the local frozen
gates: old pitch stays written, missing-peak Basic Pitch at least 0.45, CQT
check, `v2.is_chord`, `v2` ranges, real leaps do not rise, and the moved
half-beat creates no new real leap. The Passed All Sorrow floors 122/148 and
90/148 stay song-only. Apply at most one move per half-beat: strongest
missing-peak Basic Pitch, then a move that keeps high-to-low order, then
Baritone, Lead, Tenor, Bass. Held-out frames must stay at or above 94.05.
Hymns should not move unless a moved hymn note is safe.

## Scoring

Song scan started after the rule freeze. Hymn scoring had not started when
the hymn application above was frozen.

A first scan used `class_downbeat_diag.apply_part`, which rewrites a whole
held note when that note starts on the tested half-beat. That disagrees with
the frozen split rule. The numbers below are the rescoring after the rewrite
was corrected to split a held note and change only the tested half-beat.

### Remeasured score

| | Remeasured |
|---|---:|
| Notes | 1199 |
| Whole-beat class | 122/148 |
| Bass match | 90/148 |
| Real leaps | 14 |
| Clash | 4.5 |
| Listen sung class in the written chord | 82.4% of 148 |
| Pyin median | 42.08 |
| Identical to `passed-octave.json` | yes |

`decode_current` still ends with `lift_other_unison`, `follow_downbeat_bass`,
`follow_heard_bass_class`. Peak cover at Basic Pitch floor 0.45 remains
323/392 half-beats: 69 half-beats still miss a peak of at least 0.45.

172 of 392 half-beats have a doubled pitch. 53 of those also miss a Basic
Pitch peak of at least 0.45. 122 doubled-part moves were tested. 30 survived
the frozen gates. 92 failed.

### Survivors

Every survivor leaves class 122/148, Bass 90/148, real leaps 14, and clash
4.5. Leap change is 0 on every row. Hymns were scored after these survivors
passed the song gates and the audio checks.

| Half | Part | Old | New | BP old→new | CQT old→new | Leap change | In E major | Order kept |
|---:|---|---|---|---|---|---:|---|---|
| 7 | Baritone | E3 | B2 | 0.482→0.608 | 1.908→2.690 | 0 | yes | yes |
| 8 | Baritone | E3 | B2 | 0.305→0.567 | 1.815→1.989 | 0 | yes | yes |
| 21.5 | Lead | A3 | E3 | 0.449→0.647 | 1.548→2.281 | 0 | yes | no |
| 21.5 | Baritone | A3 | E3 | 0.449→0.647 | 1.548→2.281 | 0 | yes | yes |
| 41.5 | Lead | C#4 | G3 | 0.534→0.747 | 0.888→1.768 | 0 | no | no |
| 41.5 | Baritone | C#4 | G3 | 0.534→0.747 | 0.888→1.768 | 0 | no | yes |
| 42 | Baritone | C#4 | G3 | 0.386→0.493 | 0.650→1.153 | 0 | no | yes |
| 43 | Baritone | C#4 | G3 | 0.459→0.676 | 0.901→1.884 | 0 | no | yes |
| 43.5 | Lead | C#4 | G3 | 0.384→0.540 | 0.951→2.169 | 0 | no | no |
| 43.5 | Baritone | C#4 | G3 | 0.384→0.540 | 0.951→2.169 | 0 | no | yes |
| 67.5 | Baritone | C#4 | G3 | 0.567→0.555 | 1.361→2.277 | 0 | no | yes |
| 91.5 | Baritone | A3 | E3 | 0.251→0.517 | 0.659→1.618 | 0 | yes | yes |
| 99 | Baritone | F#3 | D#3 | 0.572→0.490 | 1.385→1.497 | 0 | yes | yes |
| 106 | Baritone | A3 | C#3 | 0.555→0.523 | 1.188→1.347 | 0 | yes | yes |
| 121 | Lead | C#4 | A3 | 0.410→0.487 | 0.804→1.020 | 0 | yes | no |
| 121 | Baritone | C#4 | A3 | 0.410→0.487 | 0.804→1.020 | 0 | yes | yes |
| 127.5 | Lead | C#4 | G3 | 0.519→0.746 | 0.865→1.774 | 0 | no | no |
| 127.5 | Baritone | C#4 | G3 | 0.519→0.746 | 0.865→1.774 | 0 | no | yes |
| 128 | Baritone | C#4 | G3 | 0.355→0.463 | 0.644→1.142 | 0 | no | yes |
| 129 | Baritone | C#4 | G3 | 0.458→0.671 | 0.876→1.868 | 0 | no | yes |
| 129.5 | Lead | C#4 | G3 | 0.387→0.523 | 0.974→2.161 | 0 | no | no |
| 129.5 | Baritone | C#4 | G3 | 0.387→0.523 | 0.974→2.161 | 0 | no | yes |
| 153.5 | Baritone | C#4 | G3 | 0.560→0.554 | 1.341→2.277 | 0 | no | yes |
| 162 | Lead | B3 | G#3 | 0.336→0.456 | 0.753→1.646 | 0 | yes | no |
| 162 | Baritone | B3 | G#3 | 0.336→0.456 | 0.753→1.646 | 0 | yes | yes |
| 162.5 | Lead | A3 | F#3 | 0.518→0.454 | 1.557→1.806 | 0 | yes | no |
| 162.5 | Baritone | A3 | F#3 | 0.518→0.454 | 1.557→1.806 | 0 | yes | yes |
| 175.5 | Tenor | E4 | C#4 | 0.475→0.502 | 0.721→1.002 | 0 | yes | no |
| 175.5 | Lead | E4 | C#4 | 0.475→0.502 | 0.721→1.002 | 0 | yes | yes |
| 183.5 | Baritone | B3 | G#3 | 0.383→0.566 | 0.886→1.620 | 0 | yes | yes |

Best in-key audio cases, where Basic Pitch and CQT both rise and order holds:
half 7 Baritone E3 to B2, half 21.5 Baritone A3 to E3, half 91.5 Baritone A3
to E3, half 183.5 Baritone B3 to G#3, half 175.5 Lead E4 to C#4. Strongest
off-key audio cases: half 41.5 and 127.5 Baritone C#4 to G3.

Fourteen survivors write G3, which is outside E major. Six survivors break
high-to-low order. Five survivors leave Basic Pitch preferring the old pitch:
halves 67.5, 99, 106, 153.5, and 162.5. The old pitch stays written, so that
preference is expected under this rule. No survivor drops a real leap.

Nearest misses that passed the audio, chord, and range checks failed because
they raise real leaps: 24 such moves, including half 33.5 Baritone E3 to B3
and the `E4 E4 B3 E2` halves 71, 157, and 181.

### Combined song apply

Applying one surviving move per half-beat, with the hymn tie-break, moved 21
song half-beats. Class stayed 122/148, Bass 90/148, real leaps 14, clash 4.5.
Notes rose 1199 to 1203 because held notes were split. Ten of the 21 moves
write G3.

### Hymns

Hymns were scored.

| Hymn | Frames | Part F1 | Moved |
|---|---|---|---:|
| Whiter Than Snow | 97.90→97.90 | 95.40→95.40 | 0 |
| It Is Well With My Soul | 92.10→92.30 | 84.20→84.40 | 1 |
| I Know Whom I Have Believed | 91.20→91.20 | 86.80→86.80 | 0 |
| Amazing Grace | 96.10→96.10 | 88.60→88.60 | 0 |
| Savior Like a Shepherd Lead Us | 91.50→91.50 | 91.30→91.30 | 0 |
| Under His Wings | 95.50→95.50 | 94.40→94.40 | 0 |
| The Lily of the Valley | 94.90→94.90 | 92.50→92.50 | 0 |
| Pass Me Not, O Gentle Savior | 93.20→93.20 | 89.30→89.30 | 0 |
| Held-out mean | **94.05→94.08** | 90.31→90.34 | 1 |

The hymn move is It Is Well half 23, Baritone D#4 to C4, Basic Pitch 0.730.
The hymn is C# major, so C4 is in that key. The probe's `in_key` flag used
the song's E-major scale and is not a hymn-key test. Frames rose, but the
moved hymn note was not shown to be safe against the printed hymn, and the
evening rule leaves hymn notes unmoved unless that safety is shown.

### Half 33.5 remeasure

Half 33.5, 27.058–27.443 s, writes `G#4 C#4 E3 E3`. Only Lead writes C#4, so
this half is not a doubled-C#4 case. The doubled pitch on that half is E3.
Baritone E3 to B3 fails because real leaps rise 14 to 15.

Lead C#4 to B3 remesures as Basic Pitch 0.101 to 0.565 and CQT 0.279 to
0.903. Class stays 122, Bass 90, leaps 14, clash 4.5. After the move the
page writes `G#4 B3 E3 E3`, and C#4 is no longer written.

The old C#4 is not still heard at the 0.45 Basic Pitch floor: C#4 Basic Pitch
is 0.101. Vocal CQT at C#4 is 0.279, below B3 at 0.903, and CQT does not
agree that C#4 is present. Half-beat pyin is 40.03, nearest E2. This rewrite
is not adopted.

## Verdict

**REJECTED.**

Thirty doubled-part moves pass the frozen song gates and audio checks, and
held-out frames stay at 94.08. The rule is still rejected: no survivor drops
a real leap, fourteen survivors write off-key G3, six break high-to-low
order, the combined song apply writes G3 on ten halves, and It Is Well moves
one hymn note. Half 33.5 Lead C#4 to B3 is not a doubled-part rewrite and is
not adopted. The engine was not edited, and the MP3 was not reconverted.
The current score still does not match the recording.
