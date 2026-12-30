# Bass miss classification on the 19:40 half-beat score

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted. No models downloaded.

Probe: `lab/out/audio-import-run/bass_miss_half_probe.py`  
Score: `passed-studio.json` (reconverted 2026-12-24 19:40, E major, 78 BPM, 4/4, pickup 1, 1197 notes, engine v2)  
Caches: `vocals.wav` / `vocals.cqt.npz`, `v2-cache.npz`, `passed-studio.pyin.npz`

The 18:32 report `BASS-miss.md` (85/148, 63 misses) is stale. This score already has `follow_louder_bass` and `reassign_explained_bass`.

Heard beat: median voiced pyin MIDI in `[beat_seconds[i], beat_seconds[i+1])`, SR 22050 hop 512. Bass match: written Bass sounding and `|sung - written| <= 1.5`. Current score: **87 / 148**.

pyin is a weak Bass judge on this recording. It follows the lowest strong line. It is used only to name the 61 misses and to score the Bass-match gate. The repair does not move Bass onto the tracked pitch.

## 1. Distance classes

61 misses of 148 heard beats.

| Class | Rule | Count |
|---|---|---:|
| Octave | same pitch class, distance 9–15 st | **14** |
| Neighbour | distance 2–4 st | **20** |
| Other | remaining pitch disagreements | **27** |
| No Bass | no written Bass sounding | **0** |

Versus the 18:32 score: octave 10→14, neighbour 17→20, other 35→27, no-bass 1→0. Half-beat decoding plus the two kept Bass repairs changed the mix; they did not clear the line.

## 2. Flags on each miss

Thin chord: the four sounding parts have at most two pitch classes. Basic Pitch “hears” the tracked pitch when mean `note` activation in the beat window at `round(sung)` is at least 0.25 (MIDI bins 21–108). Another part “sings the tracked pitch” when Tenor, Lead, or Baritone is within 1.5 st of sung.

| Flag | Count |
|---|---:|
| Another written part sings the tracked pitch (within 1.5 st) | **8 / 61** |
| Another written part has the tracked pitch class (any octave) | **35 / 61** |
| Basic Pitch hears the tracked pitch (mean ≥ 0.25) | **21 / 61** |
| Written Bass CQT fundamental louder than tracked | **40 / 61** |
| Sounding chord thin (≤ 2 pitch classes) | **20 / 61** |
| Written Bass is a chord tone of that thin chord | **20 / 61** |
| Upper three parts thin | **37 / 61** |
| Bass is a chord tone of the upper-part chord | **59 / 61** |
| Bass pitch class already in an upper part | **38 / 61** |
| Thin-tone and Bass class already upper | **18 / 61** |
| Not other-sings and Basic Pitch does not hear tracked | **39 / 61** |
| Bass above G3 | **5 / 61** |
| Bass above G3 explained by an upper template | **0 / 61** |
| Bass MIDI unison with an upper part | **4 / 61** |
| Sung class already in the written chord | **41 / 61** |
| Approach leap ≥ 13 | **0 / 61** |
| Approach leap ≥ 8 | **1 / 61** |

### Three-flag cross

| Other part sings tracked | BP hears tracked | Bass chord tone of thin chord | Count |
|---|---|---|---:|
| yes | yes | yes | 5 |
| yes | yes | no | 2 |
| yes | no | yes | 1 |
| yes | no | no | 0 |
| no | yes | yes | 4 |
| no | yes | no | 10 |
| no | no | yes | 10 |
| no | no | no | **29** |

Largest bucket is still **29 / 61**. pyin tracked a pitch no other part is singing, Basic Pitch does not hear it, and the written chord already has three classes. On those beats the page should not follow pyin.

By distance class:

| Class | n | Other sings | BP hears | Thin-tone | Bass louder | High Bass |
|---|---:|---:|---:|---:|---:|---:|
| Octave | 14 | 4 | 8 | 5 | 10 | 0 |
| Neighbour | 20 | 1 | 8 | 7 | 12 | 0 |
| Other | 27 | 3 | 5 | 8 | 18 | 5 |

All five Bass notes above G3 are G#3, and all five are misses. None are “explained” by the upper templates: residual energy at G#3 stays after subtracting the upper three. `reassign_explained_bass` therefore does not fire (it also needs a leap of 13 or more, and none of these approaches are that wide). Dropping those G#3 notes to E3 would still be an octave miss against pyin’s E2, and moving them to E2 would follow a pitch Basic Pitch does not hear.

## 3. Measures 23 and 26

Pickup is one beat, then four-beat bars. Measure 23 is beats 89–92; measure 26 is beats 101–104.

### Measure 23, beat 91, 71.29 s

Heard **F#2** (MIDI 41.88). Written **C#4 / C#4 / A3 / A2**. Neighbour miss, 3.12 st.

- No other part sings F#2. Sung class F# is missing from the chord.
- Basic Pitch at F#2 is 0.101. Best F# bin is F#3 at 0.245, still under 0.25.
- Written Bass A2 is the loud fundamental: CQT 1.611 versus F#2 0.072, BP 0.400 versus 0.101. After subtracting the upper templates, residual at A2 is still 1.611.
- Previous Bass is G#2 (leap of 1).

The loud bass singer is on A, not F#. This is the 29-bucket: pyin tracked a pitch nobody sings and Basic Pitch does not hear. A Bass repair must not move A2 onto F#2.

### Measure 26, beat 104, 81.29 s

Heard **E2** (MIDI 39.98). Written **B4 / B3 / B3 / G#3**. Other miss, 16.02 st. Bass is above G3.

- Uppers are all B. Bass G#3 is not a unison with them. Sung class E is missing from the chord.
- Basic Pitch at E2 is 0.174. Best E bin is E4 at 0.360, so cover_tracked_class does not fire (G# at G#3 is stronger, 0.463).
- Written Bass G#3 is the loud fundamental: CQT 1.055 versus E2 0.199. Residual at G#3 after subtracting the B templates is still 1.055, so the high note is not “explained.”
- Previous Bass is E3 (leap of 4). E3 has BP 0.20 and CQT 0.538, quieter than G#3.

Moving Bass to E2 would follow pyin onto a weakly heard pitch. Moving to E3 would still miss the 1.5-st Bass gate (octave). This beat cannot raise Bass match without the rejected pyin lock.

## 4. Repair: beat-window Bass doubling switch

Not on the rejected list. Frozen after the counts above, before hymn scoring.

When Bass already doubles an upper-part class, and a **different** upper-part class has an E2–G3 octave whose beat-window CQT fundamental is louder than written Bass and whose Basic Pitch mean is at least 0.25, Bass switches to that doubling. SATB order, a remaining chord, and no new sixth-or-wider leap are required. The chord’s pitch-class set does not change.

This uses the **full beat** CQT, not the half-beat slot window `follow_louder_bass` uses, which is why G#2→B2 can win on the beat average when it loses on a single slot. It does not read pyin. It does not fold E2↔E3. It does not fire on measure 23 (F# is not an upper class) or measure 26 (Bass G# is not already an upper class).

Not octave fold, not pyin Bass lock, not louder-fundamental leap hold, not spectrum-explained Bass rewrite, not lowest Basic Pitch tone, not class-doubling triad fill, not `follow_louder_bass`, not `reassign_explained_bass`.

Song moved 9 Bass slots, all G#2 or E2 onto B2. Heard-beat gains were beats 56, 142, and 166 (G#2→B2 while pyin tracked B2 and Basic Pitch heard B2). Hymns moved 6 slots: It Is Well 1, Lily of the Valley 2, Pass Me Not 3.

## 5. Song, before → after

| Metric | Before | After |
|---|---:|---:|
| Held-out hymn frames | **94.03** | **93.94** |
| Part F1 | 90.29 | 90.16 |
| Song clash (not a chord %) | **4.5** | **4.5** |
| Real leaps (8+ st, gap ≤ 2 quarters) | **24** | **24** |
| Bass match within 1.5 st | **87 / 148** | **90 / 148** |
| Sung class in written chord | **116 / 148** | **116 / 148** |
| Notes | 1197 | 1197 |
| Bass slots moved | — | 9 |

## 6. Held-out hymns

Eight holdout fixtures in `lab/out/audio-import-run/dev-cache/` whose names are not to-god-be-the-glory, christ-arose, the-comforter-has-come, more-love-to-thee. Decoded from cached activations and CQT with the current engine path (half-beat slots, `hold_wide_baritone`, `give_missing_unison`, `follow_louder_bass`). `cover_tracked_class` and `reassign_explained_bass` did not move those hymns. Then the same Bass repair.

| Hymn | Frames | Part F1 | Clash | Leaps | Moved |
|---|---:|---:|---:|---:|---:|
| Whiter Than Snow | 97.90 → 97.90 | 95.40 | 0.0 | 3 | 0 |
| It Is Well | 92.10 → 92.00 | 84.20 → 83.80 | 2.5 | 5 | 1 |
| I Know Whom | 91.00 → 91.00 | 86.40 | 2.3 | 5 | 0 |
| Amazing Grace | 96.10 → 96.10 | 88.60 | 0.0 | 2 | 0 |
| Savior Like a Shepherd | 91.50 → 91.50 | 91.30 | 3.1 | 0 | 0 |
| Under His Wings | 95.50 → 95.50 | 94.60 | 5.8 | 3 | 0 |
| Lily of the Valley | 94.90 → 94.90 | 92.50 | 1.6 | 3 | 2 |
| Pass Me Not | 93.20 → 92.60 | 89.30 → 88.70 | 5.5 | 2 | 3 |
| **Mean** | **94.03 → 93.94** | **90.29 → 90.16** | **2.60** | **2.88** | |

Pass Me Not is the drop. The repair is legal SATB doubling on the hymn page, but it walks decoded Bass off the printed bass.

## 7. Gates

Frozen before measuring:

- Held-out frames ≥ 93.0 and not below 94.03: **93.94, fail**
- Song clash ≤ 4.5: **4.5, pass**
- Real leaps do not rise above 24: **24, pass**
- Bass match must rise above 87/148: **90/148, pass**
- Sung class must not fall below 116/148: **116/148, pass**

## Verdict

**REJECT.** Song Bass match rose 87/148 to 90/148 with clash, leaps, and sung class unchanged, but held-out frames fell 94.03 to 93.94. Do not put this in the engine.

The 29-miss bucket is still open. pyin still tracks a pitch Basic Pitch does not hear, on a chord that already has three classes. Measures 23 and 26 stay in that set: the loud Bass fundamental is the written note, not the tracked one. The five G#3 Bass notes are also still misses, and they cannot raise the 1.5-st Bass gate without following weakly heard E2.
