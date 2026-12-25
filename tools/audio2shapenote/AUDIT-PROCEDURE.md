# How to audit the audio-to-shape-note work

Read this after `AGENTS.md` and `GAPS.md`. This file is the procedure. `GAPS.md` is the current gap list.

Local files `HANDOFF.md` and `lab/out/` are useful on the machine that has the recording. They are not in git. If a local report disagrees with a fresh measurement, the measurement wins. Write the disagreement into `GAPS.md`.

## What to audit

1. Does the current score match the recording?
2. Do notes, adjustment, and lyrics still run?
3. Can a clone, and a packaged app, actually run the engine the docs describe?
4. Did a claimed repair write the pitch the audio still hears?
5. Are the tracked docs telling the truth a clone can check?

The owner will not record separate voice tracks or hand-correct the score. Listening is the check. An agent can compare the recording, the vocal stem, and a rendered score with `listen.py`. That comparison is evidence. It is not a substitute for the owner's listen.

## Constraints

- Test locally.
- One conversion uses 4 CPU threads. Set `AUDIO2SHAPENOTE_THREADS=4`.
- Do not rerun the 2026-11-28 model search or the settings sweep.
- Do not add synthetic songs to move a metric.
- Do not train shipped weights on Cantoria.
- Do not ship Essentia, PawCT, PagCT, or Cuesta multif0.
- Do not paste copyrighted lyrics into the repo.
- Do not commit the recording, wav stems, venvs, models, or `lab/out/`.
- Engine Python on the development machine is `tools/audio2shapenote/.venv/bin/python`. `python3.12` may be absent from PATH.

## Read, in this order

1. `AGENTS.md`
2. `tools/audio2shapenote/GAPS.md`
3. This file
4. `tools/audio2shapenote/README.md`
5. `src/importexport/audioimport/internal/notationaudioreader.cpp` and `audioimportoptions.cpp`
6. `tools/audio2shapenote/v2.py` `decode_voices`
7. Local `HANDOFF.md` and `lab/out/audio-import-run/EVENING.md` only if those files exist on this machine

## Remeasure the current score

Work in `tools/audio2shapenote/`. Put temp files on the project disk if `/tmp` is a small tmpfs.

```sh
export AUDIO2SHAPENOTE_THREADS=4 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
.venv/bin/python test_shapes.py
.venv/bin/python test_adjust.py
.venv/bin/python test_lyrics.py
.venv/bin/python adjust.py show lab/out/audio-import-run/passed-studio.json
```

`test_adjust.py` and `test_lyrics.py` need the local score. If those files are missing, say so. Do not invent the song numbers.

Then check identity and the listen text:

```sh
cmp lab/out/audio-import-run/passed-studio.json lab/out/audio-import-run/passed-octave.json
# listen text is captured from stdout; --out writes JSON
.venv/bin/python listen.py RECORDING.mp3 lab/out/audio-import-run/passed-studio.mp3 \
  --report lab/out/audio-import-run/passed-studio.json \
  --vocals lab/out/audio-import-run/vocals.wav
```

Count lyric words, not `<lyric>` tags. Two words can share one note. Count engine notes from the JSON. The current MusicXML has more noteheads than the JSON because ties split notes.

`adjust.py show` reprints the newest listen sidecar. It does not rerun `listen.py`. If the printed listen line is the audit evidence, rerun `listen.py` and say whether `--vocals` was passed. With `--vocals`, chroma is the vocal stem against the score audio.

The weak-measure list is not the class-miss list. A measure can miss the sung class and still stay off that list.

For session coordination and cross-song comparisons see the [research guide](research/README.md). For adoption use [current gates](GAPS.md#current-gates). Class count and listen class below express the same proportion. The note count identifies the baseline.

Recorded baseline on 2026-12-24:

- notes 1199
- whole-beat class 122/148
- Bass within 1.5 semitones 90/148
- real leaps 14
- clash 4.5
- listen class 82.4%
- held-out hymn frames 94.05

Load song pyin from `passed-studio.pyin.npz`. That cache is already MIDI. Hymn caches under `dev-cache/` can store Hz in a field named `midi`. Verify the producing code and units before comparison. Convert confirmed Hz to MIDI once and preserve unvoiced values. A median above 80 is an incomplete heuristic (G-22). If units are unresolved, flag that comparison and avoid drawing a pitch conclusion from it.

Probe the current decoder with `rank3_cover_probe.decode_current`. It ends with:

`cover_downbeat_class` → `lift_other_unison` → `follow_downbeat_bass` → `follow_heard_bass_class`

Do not use `explain_chord_probe.decode_cached` or `class_gap_half_probe.decode_current` as the current path.

## Check that v2 actually ran

```sh
.venv/bin/python -c "import v2; print(v2.find_model())"
```

If that prints `None`, a four-part conversion with `--engine v2` falls back to classic and still exits 0. Read the report `engine` field. `classic` means the measured v2 score was not produced.

On the synthetic chorale, current local counts are classic 32 notes and v2 33 notes. CI still expects 32. A CI pass does not prove v2 ran.

## Check the app path separately from the command line

File > Open and `mscore -o` run `audio2shapenote.py`. They do not run `pipeline.py`. `shape-note song.mp3` runs notes, then `adjust.py`, then `lyrics.py` when `.lyrics-venv` exists.

After an app conversion, the JSON report is deleted with the temp dir. A saved `.mscz` cannot be mapped back to audio time unless the report was kept some other way.

## Adopt or reject a repair

Freeze the rule and the gates in a report before scoring hymns.

Adopt only when:

- the rewritten half-beat audio prefers the new pitch
- Basic Pitch does not still prefer the written pitch
- CQT and Basic Pitch do not disagree
- the current gates in `GAPS.md` hold
- a second run of the same probe matches the first
- the reconverted score matches the probe

A leap-count drop is not a match if the heard pitch stays unwritten. Writing a pitch slightly above the old one is not a match if Basic Pitch and CQT still hear a different, louder pitch. A class-only gain that leaves real leaps unchanged is not adopted, except when the rewrite puts the class heard at the attack onto the page.

If the song gates pass, score the 8 held-out hymns. Frames must stay at or above 94.05.

## Write the audit down

Every audit report should say:

- the date and time
- the score file and whether it matches the previous promoted score
- the numbers, each tagged TESTED, READ, INFERRED, or REFUTED
- the command or probe
- the verdict: KEEP, REJECTED, NO RULE, or GAP
- what a later auditor should remeasure

Turn each confirmed self-audit finding into a gap in `GAPS.md`. Do not leave the only copy of a gap in a gitignored report.

## Self-audit questions

Ask these before calling a cycle done:

1. Did I remeasure the current score, or did I trust a status line?
2. Did v2 run, or did the engine fall back to classic?
3. Did the rewrite write the pitch heard at the downbeat?
4. Did Basic Pitch or CQT still prefer the old pitch?
5. Did I count lyric words or lyric tags?
6. Did I use the current decoder tail?
7. Can a clone see the evidence I am citing?
8. Does File > Open do what the README says `shape-note` does?
9. Did a page-card improvement get reported as a match to the song?
10. Did I treat the weak-measure list as the full set of class misses?
11. Did I count JSON notes or MusicXML noteheads?
12. Did the listen line come from a fresh `listen.py` run or from a sidecar file?
13. Is the finished state still open?

If item 1 of the finished state in `GAPS.md` is still false, the work is not finished.
