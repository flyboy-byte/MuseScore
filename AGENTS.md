# AGENTS.md

This file tells a later agent how to work in this checkout, how to audit the audio-to-shape-note work, and where the open gaps are.

## What this checkout is

`flyboy-byte/MuseScore`, a fork of `musescore/MuseScore`, on `feature/audio-shape-note-poc`. The fork's work is
**recording → editable shape-note score**. Everything else is upstream MuseScore Studio (C++/Qt/QML, GPL-3.0).

The score is finished only when a listener can match it to the recording. Notes should stay on the sung line. Parts should not leap around the scale. The parts should not make a complete off chord.

## Read, in this order

1. This file.
2. `tools/audio2shapenote/GAPS.md` — current score, open gaps, gates, and repairs already rejected.
3. `tools/audio2shapenote/AUDIT-PROCEDURE.md` — how to remeasure and how to write an audit.
4. `tools/audio2shapenote/README.md` — engine command line, settings, and limits.
5. `HANDOFF.md` if it exists. It is local and excluded from git. Check its numbers against a fresh remeasure.
6. `tools/audio2shapenote/lab/results/README.md` — 2026-11-28 measurements. Older than the current score.

For research planning, lessons from the 2026-12-24 swarm, and comparisons across male quartets, start at
[the research guide](tools/audio2shapenote/research/README.md). Its proposed investigations leave the gates in GAPS.md unchanged.

The clone is shallow (`--depth 25`, one branch, submodules at depth 1). For older history or `main`, fetch it
explicitly (`git fetch --depth=N origin main`).

## Current state a clone can trust

As of 2026-12-24 22:45 MST, the local Passed All Sorrow score has 1199 notes, sung class in the written chord on 122/148 heard beats (82.4%), Bass match 90/148, 14 real leaps, clash 4.5, and held-out hymn frames 94.05. Lyrics from the local draft are placed 218/218. The score still does not match the recording. The listen weak-measure list prints 6 measures. Whole-beat class is missing in 21 measures. The last rewrite searches adopted nothing, including the doubled-part report that finished REJECTED, the timing-shift check, the agreeing-offbeat check, the G# offbeat chord check, the chord-block survey, the engine-agree survey, the Bass octave survey, and the weak-measure diagnosis. `GAPS.md` is the leave-behind.

Those song files, the recording, the part-model weights, and `lab/out/` are not in git. `GAPS.md` records the numbers and the gaps. A clone cannot remeasure the song until those local files are present.

## Audit rules

- Remeasure before trusting a report.
- Tag findings TESTED, READ, INFERRED, or REFUTED.
- Turn each confirmed self-audit finding into a gap in `GAPS.md`.
- File > Open runs `audio2shapenote.py`. `shape-note` runs notes, review, and lyrics. Audit those paths separately.
- `--engine v2` falls back to classic when `models/part-model.npz` is missing, and the conversion still succeeds. Read the report `engine` field.
- Class-in-chord is not a four-part match. Pyin on the test song follows one line, usually Bass.
- Count lyric words, not `<lyric>` tags.
- Count engine notes from the JSON report. MusicXML noteheads include ties.
- The listen weak-measure list is not the list of class misses.
- `adjust.py show` reprints a sidecar listen file. It does not rerun `listen.py`.
- A leap-count drop is not a match if Basic Pitch still prefers the written pitch.
- Do not rerun rejected repairs listed in `GAPS.md` unless the score has changed.
- Do not paste copyrighted lyrics into the repo.

## Working constraints

- The owner will not record separate voice tracks or hand-correct scores. The check to ask for is listening.
- Test locally.
- One conversion uses 4 CPU threads (`AUDIO2SHAPENOTE_THREADS`).
- Do not rerun the model search or the settings sweep. Do not add synthetic songs.
- Do not train shipped weights on Cantoria (CC BY-NC). CSD is CC BY and needs credit.
- Commit or push only when asked.
- Do not rebase over a dirty tree.

## Build

Needs both submodules (`muse/` = muse_framework, `muse_deps/` = dependency recipes):
`git submodule update --init --recursive --depth 1`. CI builds with Qt 6.11.2 on Ubuntu 24.04.

```sh
cmake -P build.cmake -DCMAKE_BUILD_TYPE=Release        # configure + build; add `run` to start, `clean` to reset
./ninja_build.sh -t installdebug                       # debug build in build.debug/, installed to build.install/
./ninja_build.sh -t compile_commands                   # for clangd (.clangd points at build/compile_commands)
```

App plus unit tests, as the audio-import CI does it (`build_utest.sh` itself expects the CI toolchain in
`~/build_tools`):

```sh
MUSESCORE_BUILD_CONFIGURATION=utest MUSESCORE_BUILD_UNIT_TESTS=ON MUSESCORE_DOWNLOAD_SOUNDFONT=OFF \
  ./ninja_build.sh -t installdebug
```

## Test

C++ (GoogleTest, one executable per module, registered with ctest):

```sh
cd build.debug
export QT_QPA_PLATFORM=minimal:enable_fonts ASAN_OPTIONS=detect_leaks=0:new_delete_type_mismatch=0
ctest -V -R audioimport --no-tests=error
ninja iex_audioimport_tests                            # rebuild just this module's tests
./src/importexport/audioimport/tests/iex_audioimport_tests --gtest_filter='AudioImport_Reader.*'
```

Engine (plain scripts, no pytest; run inside `tools/audio2shapenote/`):

```sh
python3 setup_engine.py                # creates .venv, installs deps, downloads the ~65 MB vocal model
.venv/bin/python test_shapes.py        # shape logic only
.venv/bin/python test_engine.py        # synthetic clips, classic engine, must be exact
.venv/bin/python test_adjust.py        # needs the local passed-studio score
.venv/bin/python test_lyrics.py        # needs the local words and score
.venv/bin/python test_engine.py --audio recording.mp3 --tolerance 2   # timing drift on a real file
```

`test_engine.py` has no per-test flag; to run one check, call its function from the `__main__` block.
`test_engine.py` passes `--engine classic`. It does not prove that v2 ran.

Measured quality: read `tools/audio2shapenote/AUDIT-PROCEDURE.md` and `GAPS.md` first. `lab.py run` is the older hymn lab. After an engine change, also remeasure the current song gates in `GAPS.md`.

Headless conversion through a local install of this tree (both variables are needed, or the app forces xcb):

```sh
QT_QPA_PLATFORM=offscreen MU_QT_QPA_PLATFORM=offscreen build.install/bin/mscore* -o song.mscz song.wav
```

The 2026-11-26 AppImage on the development machine has only the xcb plugin. Render that AppImage with `xvfb-run` and `APPIMAGE_EXTRACT_AND_RUN=1`, and do not force offscreen.

The ASan debug build can report a `heap-use-after-free` in `Playback::~Playback` at exit, after the output is
written. It is upstream's, and CI tolerates it.

## Format

C++ under `src/` follows `muse/tools/codestyle/uncrustify_muse.cfg`; CI fails on any diff.
`cmake -P muse/tools/codestyle/format_dir.cmake src/importexport/audioimport` formats a directory in place.
`./hooks/install.sh` adds a pre-commit formatter (needs a system `uncrustify`).

## Architecture

**Modules.** The app is `muse/framework/` (UI shell, settings, audio, IoC, test harness) plus MuseScore modules in
`src/`. A module is a setup class with `registerExports` / `resolveImports` / `onInit`; services are interfaces
resolved through IoC. Adding one touches: the option in `CMakeLists.txt`, per-configuration overrides in
`SetupConfigure.cmake`, the define in `src/app/app_config.h.in`, `add_to_link_if_exists` in
`src/app/CMakeLists.txt`, and **both** module lists in `src/app/appfactory.cpp` (GUI and console). Order in
`src/CMakeLists.txt` is dependency order; disabled modules are replaced by `src/stubs/`.

**Opening a non-MuseScore file.** `OpenProjectScenario` (GUI) or `ConverterController` (`-o`) →
`NotationProject::load` → `doImport` → the `INotationReader` registered for the suffix. `read()` is synchronous and
fills an existing `MasterScore`, so both the GUI and headless paths go through the same call. The open dialog has its
own hard-coded extension lists in `src/project/internal/openprojectscenario.cpp`.

**Audio import** is two halves joined by a subprocess:

1. `src/importexport/audioimport/` registers a reader for audio suffixes. `NotationAudioReader` finds
   `audio2shapenote.py` and a Python (setting → env var → `.venv` locations → PATH), runs it with `QProcess` into a
   temp dir, passes `--engine v2`, delegates the resulting MusicXML to the `musicxml` reader, then sets every standard
   staff to the shape-note scheme and resets per-note heads so shapes follow later edits. `audioimportoptions.*` builds
   the argument list and is unit tested. The temp report is deleted after import.
2. `tools/audio2shapenote/` does the transcription. Classic path: vocal isolation → Basic Pitch → clean-up → one
   global tempo → part assignment → key/meter/pickup → MusicXML. v2 keeps classic timing and key, then chooses the four
   pitches in `v2.py`. `pipeline.py` is the command-line path: notes, then `adjust.py`, then `lyrics.py`.
   `listen.py` compares a recording with a rendered score. `score_review.py` is a separate compare/apply tool the app
   does not call.

The module's CMake installs only the engine files it lists into `<resources>/audio2shapenote/`; the AppImage job
in `.github/workflows/check_audio_import.yml` copies its own, longer list. A new engine file needs adding to both.
`models/part-model.npz` is not in either list.

## CI and contributing

- `check_audio_import.yml` runs on pushes to `feature/audio-shape-note*` (and on PRs): unit tests, classic engine tests,
  headless conversion with expected part and note counts, and a Linux AppImage build.
- Those expected counts are the classic synthetic counts. They do not prove that v2, lyrics, or listen ran.
- Anything headed upstream follows `AI_POLICY.md`: the human reviews and understands it, AI help is disclosed with
  an `Assisted-by:` trailer (not `Co-Authored-By:`), and the PR template's CLA and AI boxes apply.
