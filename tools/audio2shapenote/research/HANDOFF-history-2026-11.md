# Handoff history (superseded; current state is in HANDOFF.md)

Status (2026-11-28, ~23:00): session closed out. The searched model sounds much better to Logan on their song but is
not in the engine. All lab code and result logs are committed and pushed (see `git log`); engine code last changed in
`e45e3ec`. Local only: this file, `AUDIT.md`, `lab/out/` (datasets, runs, weights, `listen/` outputs). `AGENTS.md`
is untracked, not made by this Claude session, left alone. **Next step if resumed: shared rhythm** (first section; the
full note is in `lab/results/README.md`). Control page service stopped; start with `python3 lab/ui.py --open`.
"Nothing committed" in older sections is out of date. Read newest first; older next-step lists are superseded.

Read next: `AUDIT.md` (findings, tags, fix log). Engine docs: `tools/audio2shapenote/README.md`.

## Model on Logan's song (2026-11-28 ~22:30) — newest

Logan listened (audio only, notes file not opened): "thats much better at least in audio." Claude viewed page 1 of
both: the model's reads more evenly, but parts often have different rhythms (parts start together 66% vs 96% in real
hymns), with some odd leaps and stray accidentals. PROPOSED (Claude), not agreed: line up the parts' rhythm in
`lab/spikes/listen.py`, then decide about putting the model in the engine as an option (that overrides the +10 gate,
Logan's call; record the reason).

`python3 lab/train.py listen FILE` (about 4 min) writes `lab/out/listen/{current,model}.{musicxml,mscz,mp3}`; code in
`lab/spikes/listen.py` plus the `listen` command in `train.py`, **not committed**. "Passed All Sorrow", current engine
vs best three models: non-chord 21.9% vs 4.5% (real hymns 3.1), outside key 4.9 vs 1.6, 6th+ leaps 15.7 vs 7.5 (1.3),
all parts sounding 58.8 vs 91.2, notes 813 vs 1068. No answer key: the decoder penalises non-chords and off-key notes,
so those gains do not show the notes are right. Logan's ear decides. G2 leap target (<5%) is not met.

## Model search result (finished 2026-11-28 15:16)

Gate **not passed**. Cantoria combined: current engine 59.9, best model 66.1 (+6.2), best three averaged 67.1 (+7.1;
found 74.6 vs 60.7, correct 61.2 vs 59.4); gate was +10. 96 rounds; best on CSD 72.9 (optimistic). Full:
`tools/audio2shapenote/lab/out/train/REPORT.md`, weights `out/train/model.npz`. Engine unchanged. Don't rerun the
search to get past the gate. Off chords, leaps and Logan's song were not measured with this model.
PROPOSED (Claude), not agreed: render "Passed All Sorrow" with the model, outside the engine, for Logan to compare by
ear. The "search running" section below is finished.

## Owner constraint (2026-11-28) — do not re-ask

Logan: will not record separate voice tracks ("nooone would ever do that") or hand-correct scores ("i dont know how.
nor have time"). Plan nothing that needs data or fixing work from them; listening to a result is the only thing to ask.
This also weakens the earlier "highlight doubtful notes for fixing" fallback, which relies on them editing.
PROPOSED (Claude), untested: learn chord and voice-leading patterns from public domain hymn scores to replace the
hand-set penalties, after reading the search report; score it on real singers.

## Model search running (started 2026-11-28 ~09:12, 6 h, ends ~15:15)

Owner is very low on credits: read only `tools/audio2shapenote/lab/out/train/REPORT.md` when done (or
`python3 lab/train.py status`). Harness: `lab/train.py` (`start|stop|status|smoke`), card "Model search" in the page at
http://127.0.0.1:8765 (user service `shapenote-ui`). Gate: +10 combined over the current engine on Cantoria. If not
passed, PROPOSED (Claude): keep the current engine and build doubtful-note highlighting instead. Nothing committed.

## New-singer test (2026-11-28) — newest result

G3 **not met**: on Cantoría (downloaded to `lab/out/datasets/cantoria/`, non-commercial, test only) the network with
real training data scores 59.5 combined against 59.9 for the current engine; recall 75 vs 61, precision 50 vs 59.
Details in `DESIGN.md`. PROPOSED (Claude), not agreed: add a rest state, pick its threshold on the Choral Singing
Dataset, then rerun `lab/spikes/cantoria_eval.py`.

## Overnight run finished (2026-11-28 08:38)

`tools/audio2shapenote/lab/out/night/20261128-024138/NIGHT.md`: 74,601 jobs, 0 failed, 758 setting combinations.

| | held-out synthetic | real singers (12 mixes, 3 songs) |
|---|---:|---:|
| default | 59.3 | 56.5 |
| best combination | 63.4 | 46.8 |
| `drop_slivers.min_len=0.22` | 60.5 | 57.3 |
| `onset=0.4` | 61.9 | 57.2 |

Conclusion (Claude): **adopt no combination**; tuning settings is not the way forward. The two singles are tiny gains,
within noise on 3 real songs. Nothing in the engine was changed. Mixed choirs are detected as mixed only 27% of the
time (`auto`). Runner bugs found and fixed after the first pass (progress-writer race: 70 automatic restarts, 11 false
failures, combination check skipped); `results.before-fix.jsonl` and `NIGHT.first.md` keep the first pass.

## Real-singer result (2026-11-27) — read before DESIGN's older tables

On 12 real quartet mixes (Choral Singing Dataset, CC BY, in `lab/out/datasets/csd/`), combined score: current engine
56.5, rules decoder 57.0, network trained on synthetic only 48.8, network with real singing from the other two pieces
68.1 (same singers, so optimistic). More synthetic songs stopped helping after ~124. Next, not agreed: a test with
different singers (Cantoría, CC BY-NC, test only, ask Logan before downloading). Logan (2026-11-27) is interested in
making the UI part of the fork once the engine is "locked in" (owner's idea, not a decision).

## Engine v2 design (2026-11-27)

Logan: "Don't run it yet, but do design the engine". Read `tools/audio2shapenote/DESIGN.md`. Summary: choosing the four
notes jointly from the model's raw activations scored 69.5% (rules) and 87.9% (small trained network) against 50.1% for
the current engine on held-out synthetic hymns, **with timing and key given**; on the real song the network is unsure,
so real-singer performance is unproven. Everything there is PROPOSED (Claude); next is build-order step 1, not agreed.
Overnight runner `lab/night.py` is built and fault-tested but **has not been run** (see `lab/README.md` for what is
untested). Do not start it without Logan.
Control page: `lab/ui.py`. The 3-song rehearsal suggests `remove_harmonics` deletes real top-part notes (coverage 96%
to 80% overall, 96% to 66% for the top part); not checked on more songs.

## Lab pipeline (2026-11-27)

Owner (2026-11-27): wants scripts that do the work with minimal credits, with logs a stronger session can take over.
Built `tools/audio2shapenote/lab/` (untracked, not committed). Read its `README.md`, then `lab/out/LATEST.md`.

Baseline `20261127-175559`, unchanged engine, synthetic singers on 17 hymns:

- right note and part: 57% tuning set, 67% held out; right note in any part: 80% / 82%
- choir type right (all are mixed): 44%; all four parts found: 78% (tuning set)
- key 100%, tempo 100%, meter 88% (tuning set)

First sweep: `--onset 0.2` gained 11 points on the tuning set and lost 0.7 on the held-out set, so not adopted.

PROPOSED (Claude, 2026-11-27) order: (1) fix mixed/male detection (`detect_ensemble`, median pitch cut at MIDI 60);
(2) find why parts drop out; (3) the chord-by-chord pass. MCP server later, for editing an open score.

## Owner's verdict and the real-music comparison (2026-11-27)

Logan on the engine's output: "It don't look like a real song... Notes don't fly around the scale. And they never make
a complete off chord". Treat that as the bar (owner, 2026-11-27).

Measured: 18 public-domain gospel-era hymns (Open Hymnal ABC, standard notation) against the fixed engine on
"Passed All Sorrow". Full table: `reference-hymns/comparison.txt` (excluded from git, with the data, scripts and a
1920 Vaughan seven-shape songbook scan, `vaughan1920.pdf`; pages 6 and 11 were read by eye).

| | hymns | engine |
| --- | --- | --- |
| time with 3+ parts that is not a recognised chord | 3.4% | 21.9% |
| notes outside the key | 0.8% | 4.9% |
| top part leaps of a 6th or more (all parts) | 2% (0-2%) | 23% (6-23%) |
| time all four parts sound | 99% | 59% |
| note attacks shared by all four | 96% | 57% |

Even where all four parts start together, 23% of the time is a non-chord (`where.py`), so wrong pitches are part of
it, not only staggered timing. Onsets are duple (concentration 0.385 at 2 per beat, 0.162 at 3), so not a swing/triplet
grid problem. The hymns measure plausibility only; they say nothing about whether a note matches the recording.

Rerun: any Python with `pyarrow`, from `reference-hymns/`:
`python -I compare.py openhymnal.parquet <engine.musicxml>`

PROPOSED (Claude, 2026-11-27), not agreed: a chord-aware pass in the engine (one chord per change chosen from audio
evidence and the key, shared rhythm unless the evidence says otherwise, penalty on leaps), tested on audio rendered
from these hymns (known truth) plus the real song. This would replace item 1 of "Next" as the first job.

## Verify before relying on this

- `git status`: expect a clean tree except untracked `CLAUDE.md` `tools/audio2shapenote/lab/` and
  `tools/audio2shapenote/DESIGN.md` (none committed). `HANDOFF.md`, `AUDIT.md`, the MP3 and the two `.mscz` are excluded via
  `.git/info/exclude`. `git log -1` should be `e45e3ec`, same as `origin/feature/audio-shape-note-poc`.
- Engine tests: `cd tools/audio2shapenote && .venv/bin/python test_shapes.py && .venv/bin/python test_engine.py`
  (about 2 min; last run 2026-11-26 all passing).

## Done this session (2026-11-26)

- Shallow clone of the branch and submodules; `CLAUDE.md` written.
- Audit (`AUDIT.md`). Main findings: tempo search broken for non-whole BPM; the MP3 drift test can't detect it;
  accuracy is only measured on two perfect synthetic clips; `score_review.py` patches the reference, not the
  transcription, and never uses audio; scores can't be mapped back to the audio.
- Tempo fix: whole-piece fine search, float `--bpm`, a tracked tempo used only when a steady grid fits poorly.
  Synthetic benchmark went from 1/10 to 9/10 cases at 100%. Two tempo cases were added to `test_engine.py`.
- Stray-note fix: notes where the original mix is silent are dropped. That removes the v2 Tenor tail note.
- The report now maps beats to audio time (`first_note_seconds`, `beat_seconds`, `tempo_model`).

## The real recording

Files in this checkout's root: the "Passed All Sorrow" MP3 (158.3 s), `... (original Kbps).mscz` (**original** engine
output) and `... v2_.mscz` (**v2** engine output).

| | tempo | Tenor ends | other parts end | notes |
| --- | --- | --- | --- | --- |
| original `.mscz` | 78 | 165.4 s | 155.0–158.5 s | 879 |
| v2 `.mscz` | 78 | 155.8 s | 148.8–150.4 s | 851 |
| HEAD engine rerun here | 78 | 155.8 s | 148.8–150.4 s | 811 notes in report |
| fixed engine | 78.0, steady | ~147 s | ~150–152 s | 813 notes in report |

(End times from the score at 78 BPM; the `.mscz` counts are noteheads per `mscx_summary.py`, the report counts are
engine notes, so they are not directly comparable.) The HEAD rerun reproduces v2's end times exactly, so v2 is what
the branch produces. The song really is a steady ~78.00 BPM, which matches the band's beat to within 15–28 ms; its
rhythm problems are not tempo. No reference score exists, so pitch and part accuracy are still unmeasured.

## Decisions (do not re-ask)

- CHOSEN (owner, 2026-11-26): test locally, not in Actions; Actions for the AppImage and final checks; big runs go
  through scripts. Why, his words: "the issue the project was having i think is doing all the testing in the cloud".
- CHOSEN (owner, 2026-11-26): don't make side folders like `musescore-recordings/`; keep extra files in the project
  ("dont enforce too hard"). Also in global `~/.claude/CLAUDE.md` as a preference.
- CHOSEN (owner, 2026-11-26): tempo fix before the import freeze. Claude proposed it; Logan replied "fix and assess".
- Logan doesn't want Claude waiting on long CI runs ("Waste of time to wait"): hand him the run link and move on.

## Next — PROPOSED (Claude, 2026-11-26), order not agreed

1. ~~Commit the fix~~ — DONE: `e45e3ec`, pushed, AppImage built (run 45866505491). Waiting on Logan's listening
   notes. A local headless check through the app needs a C++ build; none done on this machine (Qt 6.12.0 here, CI
   6.11.2).
2. A truth-based regression: grow the synthetic benchmark (reverb, instruments under the voices to exercise
   separation, four parts) and get a reference score for one real song.
3. Keep the report with the imported score, so a saved `.mscz` can be mapped to its audio.
4. The import freeze (`notationaudioreader.cpp:152`); suggested design in `AUDIT.md` finding 6.
5. MCP server and skill: edits go to the generated score, using audio evidence (`AUDIT.md` finding 5).

## Open / not yet done

- Half/double-time confusion (a steady 117.3 BPM melody comes out at 58.65).
- The app's tempo setting is integer-only (C++); the engine accepts fractions.
- Dependencies are unpinned and the vocal model has no checksum.

## This machine

- Engine venv: `tools/audio2shapenote/.venv` (Python 3.12 via `uv`; librosa 1.0.1, music21 10.5.2, basic-pitch 0.4.0,
  onnxruntime 1.32.0). Vocal model in `tools/audio2shapenote/models/`. Both gitignored.
- Full real-song run: about 3 minutes on CPU, most of it vocal isolation.
- No `/usr/bin/time` on this machine; use `date +%s`.
