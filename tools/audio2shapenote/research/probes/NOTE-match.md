# NOTE-match: spectrum-explained chord rewrite

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted.

Probe: `lab/out/audio-import-run/explain_chord_probe.py`  
Score: `passed-studio.json` (E major, 78 BPM, 4/4, pickup 1, 1209 notes)  
Stem: `vocals.wav` with cached `vocals.cqt.npz` (C2, 48 bins) and `v2-cache.npz`

## Method

The vocal stem is harmonically fused. Peak picking, cancellation, and envelope groups already failed, so this rewrite treats each beat’s CQT as a mix of four harmonic series instead of a set of peaks.

Two operators, left to right, on a copy of the current notes. Parameters were frozen before scoring.

**A. Bass harmonic ownership.** For each full-ensemble half-beat, score the written Bass, its octaves, and the previous Bass (MIDI 36–55, in key, SATB order, still a chord). Score is matching-pursuit explanation of the CQT: lowest source claims its overtones first (weights 1, 1/2, 1/3, 1/4, 1/5). Subtract 0.15 for a new sixth-or-wider leap; add 0.02 for holding the previous pitch; keep the written pitch unless another candidate beats it by 0.01. This is not octave fold (the spectrum has to prefer the other pitch), not louder-bin Bass, and not pyin.

**B. Chroma-class cover.** From the same CQT window, take the top 3 pitch classes with energy at least 0.30 of the chroma peak. If one is in key, missing from the written chord, and Basic Pitch hears it at ≥0.25, give it to the part with the cheapest leap that keeps SATB order, a chord, no new sixth-or-wider leap, and does not drop the explanation score by more than 0.01. Does not require a doubled part (that requirement is why missing-class repair on a doubled part only moved 20 slots and gained one sung-class beat).

Not a retune of: weak-leap hold, unison split, staff reassignment, lowest-BP Bass, audio lock, stereo peel, weak-support swap, onset merge, slow Bass contour, raw CQT peaks, cancellation, envelopes, phrase chroma repeats, pyin Bass lock, or doubled-part class repair.

## Song, before → after

Heard beats stay 148. Lead=Baritone is full-ensemble half-beats where Lead MIDI equals Baritone MIDI.

| Metric | Before | After |
|---|---:|---:|
| Sung pitch class in the written chord | **114 / 148 = 77.0%** | **117 / 148 = 79.1%** |
| Bass match within 1.5 semitones | **85 / 148 = 57.4%** | **69 / 148 = 46.6%** |
| Real leaps (8+ st, gap ≤ 2 quarters) | **63** | **44** |
| Clash (not a chord %) | **4.0** | **2.9** |
| Lead=Baritone unison | **18.2%** (65 / 357) | **16.2%** (58 / 357) |
| Bass moves / chroma inserts / scored slots | — | 110 / 20 / 357 |

Leaps and clash improved. Sung class barely moved (+3 beats). Bass match fell 16 beats because operator A rewrote Bass on 110 of 357 slots, not only at leaps. The lower octave often explains E3 as an overtone of E2, so ownership pulled Bass down even when the page (and pyin) had the upper octave.

## Held-out hymns

Eight holdout fixtures, decoded from cached activations with the current engine (`hold_wide_baritone`, `give_missing_unison`, `follow_louder_bass`), then the same rewrite. Means:

| Metric | Before | After |
|---|---:|---:|
| Frames | **93.7** | **90.4** |
| Part F1 | 89.9 | 86.2 |
| Clash | 2.6 | 2.4 |
| Real leaps | 3.2 | 2.9 |

Worst drop: It Is Well, frames 93.8 → 84.8, 61 Bass moves. The Bass operator walked the line on hymns too.

## Gates

- Held-out frames ≥ 93.0: **90.4, fail**
- Song clash ≤ 4.5: **2.9, pass**
- Real leaps fall: **63 → 44, pass**
- Bass match does not fall: **85/148 → 69/148, fail**

## Verdict

**REJECT.** Do not put this in the engine. Harmonic ownership on every slot is the failure mode: it cuts leaps by dragging Bass onto the lower octave that owns the overtones, which also drags Bass off the tracked line and off hymn truth.

## Next method if this fails

**Leap-destination harmonic pick, not a whole-line Bass rewrite.**

Only when a written part already leaps 8+ semitones, choose among {previous pitch, written destination, destination±12} by the same harmonic-template score, with SATB and chord guards. Leave every non-leap slot alone. That targets the 63 real leaps (27 of them Bass) without the 110-slot Bass wander that killed match and holdout frames.

Chroma-class cover stays unused as a follow-on until that leap-only pick is measured. On this run it inserted 20 song slots and only moved sung class 114/148 → 117/148, so it is not enough by itself to put the sung pitch into the chord.

## Follow-on measurements, 2026-12-24 19:20

Insert-only chroma cover (`--insert-only`): held-out frames stayed 93.7, part F1 89.9 to 89.8, song clash 4.0 to 3.7, leaps 63 to 66, Bass 85/148, sung class 114/148 to 116/148. **REJECT** because leaps rose.

Louder-fundamental Bass leap hold (`bass_leap_loud_probe.py`): held-out frames stayed 93.7. Song leaps 63 to 61, clash stayed 4.0, Bass match 85/148 to 80/148. **REJECT**.

Leap-destination harmonic pick (`leap_dest_probe.py`): held-out frames 93.7 to 93.0, song leaps 63 to 55, clash 4.0 to 3.7, Bass 85/148 to 82/148, sung class unchanged at 114/148. **REJECT**. A Basic Pitch guard then blocked every hymn move; the song moved 1 slot and leaps stayed 63. **REJECT**.

None of these go into `v2.py`. The score still does not match the recording.
