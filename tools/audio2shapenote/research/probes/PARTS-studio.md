# Passed All Sorrow: which staff carries the sung line

Date: 2026-12-24. Studio conversion `passed-studio.json` / `passed-studio.musicxml`.
Engine reported `v2`, ensemble `male`, parts Tenor, Lead, Baritone, Bass.
No full reconversion. Pitch check used the existing `vocals.wav` (first 20 s) and
the cached Basic Pitch arrays in `v2-cache.npz`.

## Answer

The opening moving line is on the upper staves, mainly Tenor and Lead. Bass holds
E2 through the first four beats, then walks. That does not match a bass-lead
reading of the page: the written Bass is the holding part at the start.

The monophonic vocal contour in the first 20 seconds does match written Bass
(yin MAE 2.5 semitones; Tenor 17.6, Lead 12.7, Baritone 10.2). That tracker
follows the lowest strong line. Basic Pitch’s lowest strong pitch also sits on
Bass (19 of 24 beats). So a bass-locked reading of the recording lands on the
Bass staff, while the moving written lines are higher.

The staff is decided in `v2.decode_slots` / `viterbi`: the part model emits four
fixed heads, index 0..3. `notes_to_grid` keeps those indices. `share_rhythm`
rewrites attacks and keeps each head’s pitch. `build_score` then names head 0..3
Tenor, Lead, Baritone, Bass. Classic `assign_voices` runs first and is replaced
when v2 succeeds. Nothing later moves a bass-range melody onto Lead.

A bass-lead melody stays on whichever head the model chose. If that head is 3,
it is written on Bass. If the model put the tune on head 0 or 1, it stays on
Tenor or Lead even when a monophonic tracker is hearing the bass.

## 1. Written parts from `passed-studio.json`

1205 notes. Pickup 1 beat, 4/4, 78 BPM, E major.

| Part | Notes | Median | Duration-weighted median | Range | Pitch changes |
|---|---:|---|---|---|---:|
| Tenor | 294 | E4 (64) | E4 | G#3–B4 (56–71) | 153 |
| Lead | 295 | B3 (59) | B3 | E3–F#4 (52–66) | 168 |
| Baritone | 313 | G#3 (56) | G#3 | G#2–C#4 (44–61) | 206 |
| Bass | 303 | G#2 (44) | G#2 | D2–B3 (38–59) | 160 |

These medians match the earlier measurement (Tenor E4, Lead B3, Baritone G#3,
Bass G#2). Tenor is highest in every four-part half-beat (357/357). Bass is
lowest in 316 of those slots; Baritone is lowest in 41.

Opening 8 beats, sampled every half beat (beat 0 is the pickup):

```
Tenor     G#3 G#3 B3  B3  E4  E4  C#4 E4  F#4 G#4 F#4 C#4 B3  G#3 G#3 G#3
Lead      E3  E3  G#3 B3  B3  B3  A3  G#3 F#3 B3  C#4 C#4 G#3 G#3 E3  E3
Baritone  B2  E3  G#3 G#3 G#3 G#3 A3  E3  F#3 G#3 A3  E3  G#3 G#3 E3  E3
Bass      E2  E2  E2  E2  E2  E2  E2  E2  F#2 G#2 A2  A2  G#2 B2  E2  E2
```

Half-beat pitch changes in those 8 beats: Tenor 10, Lead 9, Baritone 10, Bass 6.

## 2. Does v2 put a bass-lead melody on Bass or move it to Lead?

It stays on the model head that produced it. A bass-range line is written on
Bass only when head 3 chose those pitches. Nothing in this path moves that line
to Lead.

`decode_voices` (`v2.py` 229–242):

1. Basic Pitch activations.
2. `decode_slots` / `viterbi`: four pitches per 0.2 s slot, one per head.
   `viterbi` does not sort the four pitches high-to-low and does not apply the
   male ranges in `ENSEMBLES["male"]`.
3. `notes_to_grid` (160–182): `for part in range(4)`, keep notes whose part
   index matches. Grid, re-strike, and short-gap fill. No reassignment.
4. `share_rhythm` (204–226): “Keep each part's pitches.” Shared syllable
   attacks start a new note; the MIDI number is unchanged.

Check against this score, using cached activations and the studio
`beat_seconds` (not a new conversion): decoded half-beat pitches match the
written JSON 100% on all four parts. `notes_to_grid` vs `share_rhythm` sounding
pitch differs in 0 slots. Shared rhythm added re-strikes (Tenor 242→294 notes,
and the same kind of rise on the other parts) and left pitch alone.

`audio2shapenote.py` 744 still calls classic `assign_voices`, which deals notes
by range. Lines 756–770 replace that list with `decode_voices(...)` when v2
runs. `build_score` 605 zips `voices[i]` to `voice_set[i]`. For a male quartet
that is Tenor, Lead, Baritone, Bass.

Training labels are mixed, which is why a head can carry the wrong role:

- Synthetic choir: part 0 = soprano (melody), then alto, tenor, bass.
- Synthetic quartet (`lab/night.py` 129–131): part 0 = alto, part 1 = soprano
  down an octave (the lead melody), part 2 = tenor, part 3 = bass.
- Choral Singing Dataset: soprano, alto, tenor, bajo as parts 0..3.

On a male score, choir-style melody on head 0 is printed as Tenor. Quartet-style
melody on head 1 is printed as Lead. The decoder never repairs that by range.

## 3. Opening and measures 1, 2, 8, 31

MusicXML matches the JSON. Pickup is measure 0.

**Measure 0 (pickup).** Tenor G#3, Lead E3, Bass E2 hold. Baritone moves B2→E3.

**Measure 1.** Tenor and Lead move throughout. Tenor: B3 B3 E4 E4 C#4 E4 F#4 G#4.
Lead: G#3 B3 B3 B3 A3 G#3 F#3 B3. Baritone holds G#3 for two beats, then moves.
Bass holds E2 for three beats, then F#2 G#2. The moving line is Tenor and Lead.
Bass is the holding part.

**Measure 2.** All four parts move. Tenor F#4 C#4 B3 G#3. Lead C#4 G#3 E3.
Baritone A3 E3 G#3 E3 B2 E3. Bass A2 G#2 B2 E2.

**Measure 8.** Lead holds G#3 for a half note, then rests. Tenor B3 then E4,
then rest. Baritone holds E3, then B2. Bass moves B2 E2 G#2 B2. Here Bass is
one of the moving parts, and Lead is the holding part.

**Measure 31.** Lead, Baritone, and Bass all move. Tenor F#4 E4, rest, E4.
Lead C#4 E4 B3 C#4. Baritone A3 G#3 B2 E3 G#3. Bass E3 B2 F#2 E2.

Across the song, Baritone has the most pitch changes (206). Shared attacks make
note counts similar, so note count is a poor melody test. At the opening, the
moving line is not Bass.

## 4. First 20 seconds of `vocals.wav` vs each written part

`librosa.pyin` (same settings as `listen.py`) voiced only 141 of 862 frames.
Median of those frames: MIDI 40.3, E2. `listen.py` on the full song already
named Bass as the closest part (26.5% of heard beats).

A denser `yin` track, gated by RMS, first 20 seconds, one median per beat:

- 25 beats heard. Nearest written part within 1.5 semitones: Bass 15, Lead 2,
  Tenor 0, Baritone 0.
- MAE vs written: Bass 2.49, Baritone 10.24, Lead 12.72, Tenor 17.64.
- Gated yin median MIDI 43.7 (G#2), bass range, close to the earlier F#2 /
  MIDI 41–42 figure.

Beat-by-beat yin vs Bass is usually within a semitone (E2, F#2, G#2, B2). Lead
on those beats is E3–C#4, about an octave above the tracker.

The tracker is not the whole chord. At 1.75–2.00 s, yin reads E3, which is the
written Lead pickup/measure-1 pitch, while Bass is written E2. Basic Pitch at
2.00 s has E3, B2, G#3, and E2 together: the four written opening pitches are
in the vocal stem. Lowest strong Basic Pitch matches Bass on 19 of 24 beats.
Highest strong pitch matches Tenor on 8 and Lead on 9.

So the first 20 seconds support this split:

- The line a monophonic tracker follows is the written Bass.
- The opening chord also contains the written Lead and Tenor pitches.
- The written Bass at the opening is a held E2, while Tenor and Lead move.

## Why the written parts may not be the sung parts

The page is stacked like a male quartet, and the opening chord pitches are
present in `vocals.wav`. The mismatch risk is role, not register.

1. v2 chooses four heads jointly. Head index becomes the staff. Classic range
   assignment does not get the last word.
2. The model was trained with melody on head 0 (choir / CSD) and on head 1
   (quartet). On this male layout those heads print as Tenor and Lead.
3. `share_rhythm` cannot move a line to the Lead staff. Cache decode matches
   the written pitches exactly.
4. A monophonic tracker on this recording follows Bass. Matching that contour
   to Lead will fail even when Bass is correctly written, and it cannot show
   whether the lead melody was printed on Lead or on Tenor.

What this check does not show: which singer has the Doyle Lawson melody. There
is no answer key, and this pass did not reconvert or re-render the song.
