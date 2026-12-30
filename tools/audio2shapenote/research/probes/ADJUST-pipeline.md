# Adjustment pipeline: see a miss, change a decision, rewrite the score

Date: 2026-12-24. Proposal only. No engine edit, no reconversion, no MuseScore.

Product order: MP3 → shape-note sheet music → **readable adjustment** → lyrics later.
The engine already writes notes. Lyrics are not in this step. Logan will not
hand-correct in MuseScore. The adjustment step still has to exist as a command a
person can run: see what is wrong, change a setting or a note, rewrite MusicXML.

Current studio score (`passed-studio.*`, 18:32): E major, 78 BPM, 4/4, pickup 1,
male quartet, 1209 notes. Clash 4.0, leaps 5.2, real leaps 63, Lead=Baritone
unison 18.0%. Sung pitch in the written chord 77.0% of 148 heard beats. The page
is the same key and broad harmony as the recording. It is not a faithful
transcription. There is no reference score for this song.

## Current gap

Conversion is one shot. Hidden guesses land in MusicXML, the score card describes
the page, and `listen.py` can name disagreeing measures. Nothing in the tree then
lets a person change one of those guesses and rewrite the score without either
re-running Basic Pitch or clicking notes in MuseScore.

`score_review.py` does not fill that gap. It needs a second, trusted MusicXML.

---

## 1. Current path, audio to `.mscz`

Two entry points share the same engine. Both write MusicXML. Only the studio
command keeps the conversion report next to the score.

### Studio command (this checkout)

```
AUDIO2SHAPENOTE_THREADS=4 tools/audio2shapenote/shape-note song.mp3 \
    --voices 4 --ensemble male --no-open
```

| Step | File | What it writes |
|---|---|---|
| 1 | `tools/audio2shapenote/shape-note` | Shell wrapper. Prefers `tools/audio2shapenote/.venv/bin/python`, then `~/.local/share/audio2shapenote/.venv/bin/python`, then `python3`. Exec's `studio.py`. |
| 2 | `tools/audio2shapenote/studio.py` | Finds MuseScore (`MUSESCORE`, then `~/Applications/MuseScore*.AppImage`, then `mscore` on PATH). Calls the engine. Prints the score card. |
| 3 | `tools/audio2shapenote/audio2shapenote.py` | Vocal isolation (`separate.py` → temp `vocals.wav`), Basic Pitch, clean-up, one tempo, parts (`v2.py` when `--engine auto` and `models/part-model.npz` exist), key/meter/pickup, MusicXML. |
| 4 | MuseScore `-o` | `studio.py` `convert_to_mscz`: MusicXML → `.mscz`. Then `apply_shape_scheme` sets every staff to a dynamic scheme (7-shape Aikin by default) and clears per-note heads. |

On Passed All Sorrow the kept files are under
`tools/audio2shapenote/lab/out/audio-import-run/`:

| Output | Role |
|---|---|
| `passed-studio.musicxml` | Engine score. 1209 notes, syllable noteheads. |
| `passed-studio.json` | Conversion report. Keys: `output`, `events`, `voices`, `bpm`, `key`, `sharps`, `time_signature`, `pickup_beats`, `system`, `ensemble`, `separated`, `engine`, `audio_event_span_seconds`, `first_note_seconds`, `start_bpm`, `tempo_model`, `grid_misfit`, `beat_seconds`, `notes`. Each note is `{voice, beat, pitch, beats, shape}`. `(voice, beat)` is unique on this file (1209/1209). |
| `passed-studio.mscz` | MuseScore score after the shape scheme. |
| `passed-studio.mp3` | Render of that score (listen check). Not written by `studio.py` itself. |
| `vocals.wav` | Isolated stem, kept here from a lab run. The engine writes this only inside a temp dir and deletes it. `separated` in the report is `true`. |

`studio.py` score card (clash, off-key, leaps, all-parts, together) describes the
page. It does not say the notes match the recording.

### MuseScore File ▸ Open (or `mscore -o song.mscz song.wav`)

`OpenProjectScenario` / `ConverterController` → `NotationProject::load` →
`NotationAudioReader::read` (`src/importexport/audioimport/internal/notationaudioreader.cpp`).

The reader builds a temp dir, runs the engine into `transcription.musicxml` and
`report.json`, imports the MusicXML, then `applyNoteheadScheme`. The temp dir is
deleted. The person never sees the report. Arguments come from
`audioimportoptions.cpp`: `--system`, hardcoded `--engine v2`, `--progress`,
`--quiet`, and optionally `--voices`, `--ensemble`, `--time-sig`, `--bpm`.

`--app` on `shape-note` only starts MuseScore with `MUSESCORE_AUDIO2SHAPENOTE`
pointed at this checkout. It does not convert.

---

## 2. What `score_review.py` actually does

File: `tools/audio2shapenote/score_review.py`. Documented in the engine README
under "Match a transcription to an existing score."

```
.venv/bin/python score_review.py compare existing.musicxml transcription.musicxml -o review.json
.venv/bin/python score_review.py apply existing.musicxml review.json --select 1 3 -o patched.musicxml
```

`compare` DTW-aligns two MusicXML scores on a 12-class pitch profile, then lists
tentative pitch patches on uniquely named, non-transposing parts where a single
untied note disagrees. `apply` copies those selected pitches **onto the
reference score**, rewrites the shape syllable, and refuses if the reference
bytes have changed.

A person **cannot** use it without a reference score. The first argument is that
score. Passed All Sorrow has none. The tool never reads the recording, the
conversion report, or `listen.py`. It does not drop notes, change key or tempo,
or join repeats. A disagreement can be either score or an alignment error.

The AppImage copy list includes `score_review.py`. The module CMake install list
does not. The studio path never calls it.

---

## 3. Decisions the current engine hides

These are chosen during transcription and then frozen in MusicXML. Changing most
of them today means a full reconversion. Changing a written note today means
MuseScore, which Logan will not do.

| Decision | Who guesses | Exposed today | Frozen as |
|---|---|---|---|
| **Key** | Krumhansl–Schmuckler unless `--key SHARPS` | Engine CLI only. `studio.py` has no `--key`. MuseScore has no key setting. | `sharps` / `key` in the report; key signature and syllable shapes on every note. Passed All Sorrow: E major, 4 sharps. |
| **Tempo** | librosa + grid fit unless `--bpm` | `studio.py --bpm`, MuseScore `io/audioImport/tempo` (integers only). | `bpm` 78, `start_bpm` 77.8, `tempo_model` `steady`. Printed metronome is a whole number. `beat_seconds` is the recording clock. |
| **Meter / pickup** | Long notes and chord changes on downbeats unless `--time-sig` / `--pickup` | `studio.py --time-sig`. Pickup only on the engine, and only with a fixed meter. MuseScore has time signature, not pickup. | `4/4`, `pickup_beats` 1. |
| **Ensemble** | Pitch range unless `--ensemble` | `studio.py --ensemble`, MuseScore `io/audioImport/ensemble`. | `male` → Tenor, Lead, Baritone, Bass. Mixed would be Treble, Alto, Tenor, Bass. |
| **Voices** | Detect unless `--voices` | `studio.py --voices`, MuseScore `io/audioImport/voices`. | 4. v2 only runs at 4. |
| **Engine** | `auto` → v2 if `models/part-model.npz` exists, else classic | `studio.py --engine`. MuseScore source currently passes `--engine v2`. The installed 2026-11-26 AppImage does not. | Report `engine`: `v2`. Classic assignment is computed first and replaced. |
| **Vocal stem** | `separate auto` when instruments are present | `studio.py --separate`. MuseScore does not pass it. | Report `separated: true`. Stem is discarded with the engine temp dir. |
| **Grid, legato, onset/frame** | defaults `--grid 2`, `--legato 1`, `--onset 0.3`, `--frame 0.2` | Engine CLI only. | Eighth-note grid. Shared-syllable rewrite then reprints attacks. |
| **Note-level edits** | v2 decoder (`break_triples`, `hold_wide_baritone`, `give_missing_unison`, `follow_louder_bass`) plus classic clean-up | None. No drop, move, octave, or join command. | 1209 notes. 510 adjacent same-pitch neighbours could be joined. `(voice, beat)` identifies each note on this report. |

`listen.py` is the only current command that compares the recording to the
written notes. It does not rewrite anything.

---

## 4. PROPOSED command-line pipeline (no reference score)

A new script, `tools/audio2shapenote/adjust.py`, reads the conversion report and
rewrites MusicXML. It does not run Basic Pitch. It does not need a published
score. It uses `listen.py` when a vocal stem or the mix is present.

Work from `tools/audio2shapenote/`. Python is `.venv/bin/python`.

### 4.1 See the conversion

```
.venv/bin/python adjust.py show lab/out/audio-import-run/passed-studio.json
```

Prints the same card `studio.py` prints, then the hidden decisions as they
landed, then the reconvert command that would reproduce them:

```
engine     v2
parts      4  Tenor, Lead, Baritone, Bass  (male)
key        E major   (4 sharps; engine --key 4)
tempo      78 BPM  (start 77.8, steady)
meter      4/4   pickup 1
notes      1209
vocals     isolated   (stem not kept by the engine; look next to the report)
```

If `--listen-report` (a `listen.py --out` JSON) is given, also print that file's
`weak_measures`. Otherwise `show` does not invent disagreements.

### 4.2 See measures that disagree with the recording

```
.venv/bin/python adjust.py listen \
    RECORDING.mp3 \
    lab/out/audio-import-run/passed-studio.mp3 \
    --report lab/out/audio-import-run/passed-studio.json \
    --vocals lab/out/audio-import-run/vocals.wav \
    --out lab/out/audio-import-run/passed-studio.listen.json
```

This is `listen.py` with the same flags. Prefer `--vocals` when `vocals.wav`
exists next to the report (`separated` is true on this conversion). If the stem
is missing, call `listen.py` on the mix and say so. Do not reconvert to invent a
stem.

`listen.py` already names measures where sung pitch is missing from the written
chord (≥35%) or chroma is weak (<0.55). That list is the "what is wrong" view.
It is not an answer key: pyin follows one line, usually the strongest, often
Bass.

### 4.3 Rewrite MusicXML without reconverting

Identity rewrite, proof that the pipeline can rebuild the page from the report
alone:

```
.venv/bin/python adjust.py rewrite \
    lab/out/audio-import-run/passed-studio.json \
    -o lab/out/audio-import-run/passed-studio.adjusted.musicxml
```

Reuse `audio2shapenote.build_score`, `spell`, and `shape_degree`. Rebuild from
`notes` plus `voices`, `sharps`, `bpm`, `time_signature`, `pickup_beats`,
`system`, `ensemble`. Write a sibling `.json` next to the new MusicXML with the
same shape as the conversion report (`notes` updated, `beat_seconds` copied).

Tweaks, all optional, all explicit. MIDI pitches stay put unless a tweak names
that note.

```
.venv/bin/python adjust.py rewrite passed-studio.json \
    --key 3 \
    --bpm 72 \
    --drop Bass@19.0 \
    --move Lead@12.0:-1 \
    --octave Baritone@32.0:-1 \
    --join Lead@4.0 \
    -o passed-studio.adjusted.musicxml
```

| Tweak | Meaning | What must not change |
|---|---|---|
| *(none)* | Identity rebuild. | Every pitch, duration, voice, beat, key, tempo, meter. |
| `--key N` | Respell into N sharps (negative = flats). Recompute pitch names and syllable shapes. | MIDI of every note. Tempo, meter, onsets. |
| `--bpm N` | Written metronome only. | MIDI, durations, `beat_seconds`. This is not a re-grid. A new detected tempo is a reconversion (`shape-note --bpm`). |
| `--drop Voice@beat` | Delete that note. Rest fills the hole. | Every other note. |
| `--move Voice@beat:±semitones` | Shift that MIDI by 1 (or a small integer). Respell and reshape in the current key. | Every other note. |
| `--octave Voice@beat:±1` | Shift that MIDI by 12. | Every other note. |
| `--join Voice@beat` | If the next note in that voice is the same pitch and starts when this one ends, merge durations and drop the second. | MIDI of the kept note. Other parts. |

Note id is `Voice@beat` from the report (`Bass@19.0`). On `passed-studio.json`
those ids are unique. Refuse a tweak that does not match exactly one note.
Refuse `--join` when the neighbour is a different pitch or there is a gap.

A tweak file is allowed so the person can edit a list instead of a long argv:

```
.venv/bin/python adjust.py rewrite passed-studio.json --tweaks edits.json -o out.musicxml
```

```json
{
  "key": 4,
  "bpm": 78,
  "drop": ["Bass@19.0"],
  "move": ["Lead@12.0:-1"],
  "octave": ["Baritone@32.0:-1"],
  "join": ["Lead@4.0"]
}
```

### 4.4 Reconversion stays a separate, named step

Changing **voices**, **ensemble**, **engine**, **meter**, **pickup**, or the
**tempo grid** still requires the engine. `show` prints that command with the
current values filled in. Example for this score:

```
AUDIO2SHAPENOTE_THREADS=4 ./shape-note song.mp3 \
    --voices 4 --ensemble male --engine v2 --time-sig 4/4 --bpm 78 --no-open
```

Add `--key 4` when the engine CLI is used directly; `studio.py` does not pass
`--key` or `--pickup` today. That is a later studio change, not this script.

Do not fold reconversion into `adjust.py rewrite`. The point of rewrite is that
it is cheap, inspectable, and does not move pitches unless asked.

### 4.5 After rewrite, before lyrics

1. `adjust.py show` on the new report.
2. Render audio in MuseScore only if someone is going to listen (`shape-note`
   already knows how to write `.mscz`; this proposal does not start MuseScore).
3. `adjust.py listen` again if a new score MP3 exists.
4. Lyrics remain later. Shared-syllable attacks in v2 are a possible clock for
   them. This pipeline must not invent lyric text.

---

## 5. Files a later implementation should add

New files only. Do not edit the engine or `studio.py` in the same change as the
first proof, unless keeping `vocals.wav` is done as a follow-up.

| File | Role |
|---|---|
| `tools/audio2shapenote/adjust.py` | `show`, `listen`, `rewrite`. Imports `build_score` / `spell` / `shape_degree` / `ENSEMBLES` from `audio2shapenote.py`. Calls `listen.py` as a subprocess or by importing `main`. |
| `tools/audio2shapenote/test_adjust.py` | Plain script, no pytest, same style as `test_shapes.py`. Runs the checks below on `lab/out/audio-import-run/passed-studio.json` and a tiny synthetic report. Must not call the transcription engine. |

Later, once those two exist and the checks pass, add the new names to the
install lists (same rule as any new engine file):

- `src/importexport/audioimport/CMakeLists.txt` (`install(FILES …)`)
- `.github/workflows/check_audio_import.yml` (AppImage `cp` list)
- `tools/audio2shapenote/README.md` (a short "Adjust a draft" section)

Optional follow-up, not required for the identity proof: `studio.py` copies
`vocals.wav` next to the report when isolation ran, so `adjust.py listen` does
not depend on a leftover lab file.

Do not extend `score_review.py`. It is a reference-score patcher. This pipeline
is for recordings that have none.

---

## 6. Checks that prove it on `passed-studio.musicxml`

Fixture: `lab/out/audio-import-run/passed-studio.json` (1209 notes, E major,
78 BPM, 4/4, pickup 1). Read notes from the rewritten MusicXML the same way
`studio.py` `writing()` does, or by parsing with music21. Do not reconvert the
MP3. Do not start MuseScore.

1. **Identity.** `rewrite` with no tweaks. Note count 1209. Every
   `(voice, beat, midi, duration)` matches the report. Key 4 sharps, metronome
   78, 4/4, pickup 1. Shapes match the report. A second identity rewrite of the
   new report matches the first.
2. **Key respell.** `--key 3`. Every MIDI unchanged. Key signature is 3 sharps.
   At least one pitch name or shape changes (E major `G#` vs A major spelling).
3. **Tempo mark.** `--bpm 72`. Every MIDI and duration unchanged. Metronome is
   72. `beat_seconds` in the sibling JSON is copied, not rescaled.
4. **Drop.** `--drop Bass@19.0` (or another id that exists). 1208 notes. That
   `(voice, beat)` is gone. All other MIDI unchanged.
5. **Semitone.** `--move Lead@12.0:-1` (id must exist). That note's MIDI is
   original−1. 1208 other notes unchanged.
6. **Octave.** `--octave Baritone@32.0:-1` (id must exist). That note's MIDI is
   original−12. All others unchanged.
7. **Join.** Pick one of the 510 adjacent same-pitch pairs, `--join Voice@beat`
   on the earlier note. Count falls by 1. Kept MIDI is the same. Duration is the
   sum. A join on a pitch-change neighbour exits nonzero and writes nothing.
8. **Unknown id.** `--drop Lead@999` exits nonzero and writes no output.
9. **Listen wrapper.** With `vocals.wav` present, `adjust.py listen` returns 0
   and writes `weak_measures`. It does not write MusicXML. With `--vocals`
   omitted it still runs on the mix.
10. **No engine.** `test_adjust.py` does not import `v2`, does not call
    `audio2shapenote.run`, and does not read the MP3 except through the existing
    `listen.py` path in check 9.

Until those pass, this pipeline is not implemented. This file is the spec.
