# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this checkout is

`flyboy-byte/MuseScore`, a fork of `musescore/MuseScore`, on `feature/audio-shape-note-poc`. The fork's work is
**recording → editable shape-note score**. Everything else is upstream MuseScore Studio (C++/Qt/QML, GPL-3.0).

- Current state, open work and the test recording: `HANDOFF.md` (local, excluded from git). Read it first.
- How the transcription engine works, its CLI, settings, accuracy and limits: `tools/audio2shapenote/README.md`.
- The clone is shallow (`--depth 25`, one branch, submodules at depth 1). For older history or `main`, fetch it
  explicitly (`git fetch --depth=N origin main`).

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
.venv/bin/python test_engine.py        # synthetic clips, must be exact
.venv/bin/python test_engine.py --audio recording.mp3 --tolerance 2   # timing drift on a real file
```

`test_engine.py` has no per-test flag; to run one check, call its function from the `__main__` block.

Measured quality (accuracy on hymns with known answers, and how hymn-like the real recording comes out): read
`tools/audio2shapenote/lab/README.md` first, and run `python3 lab.py run` there after any engine change.

Headless conversion through the real app (both variables are needed, or the app forces xcb):

```sh
QT_QPA_PLATFORM=offscreen MU_QT_QPA_PLATFORM=offscreen build.install/bin/mscore* -o song.mscz song.wav
```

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

1. `src/importexport/audioimport/` registers a reader for audio suffixes. `NotationAudioReader` finds the engine
   script and a Python (setting → env var → `.venv` locations → PATH), runs it with `QProcess` into a temp dir,
   delegates the resulting MusicXML to the `musicxml` reader, then sets every standard staff to the shape-note
   scheme and resets per-note heads so shapes follow later edits. `audioimportoptions.*` builds the argument list
   and is unit tested.
2. `tools/audio2shapenote/` does the transcription: vocal isolation → Basic Pitch → clean-up → one global tempo →
   part assignment → key/meter/pickup → MusicXML. `score_review.py` is a separate compare/apply tool the app does
   not call.

The module's CMake installs only the engine files it lists into `<resources>/audio2shapenote/`; the AppImage job
in `.github/workflows/check_audio_import.yml` copies its own, longer list. A new engine file needs adding to both.

## CI and contributing

- `check_audio_import.yml` runs on pushes to `feature/audio-shape-note*` (and on PRs): unit tests, engine tests,
  headless conversion with expected part and note counts, and a Linux AppImage build.
- Anything headed upstream follows `AI_POLICY.md`: the human reviews and understands it, AI help is disclosed with
  an `Assisted-by:` trailer (not `Co-Authored-By:`), and the PR template's CLA and AI boxes apply.
