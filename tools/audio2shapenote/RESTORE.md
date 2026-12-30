# Restore: what is not in git, and how to get it back

Written 2026-12-29 when the local checkout (2.1 GB) was cut to about 1 GB. GitHub holds all the code and documents. Everything
below is either rebuilt by a command or kept in one private file that is **not** on GitHub (it holds a commercial
recording, its transcriptions and its lyrics).

## 1. Get the code (a few MB, not 600 MB)

The engine work needs only `tools/audio2shapenote/`, not the C++ tree:

```sh
git clone --depth 1 --filter=blob:none --sparse -b feature/audio-shape-note-poc \
  https://github.com/flyboy-byte/MuseScore.git musescore
cd musescore
git sparse-checkout set tools/audio2shapenote
```

For the app itself (build, unit tests) use a full clone: see the root `CLAUDE.md`. That is about 600 MB.

## 2. Rebuild the Python environments (deleted 2026-12-29; about 1 GB, 10 minutes, needs network)

```sh
cd tools/audio2shapenote
python3 setup_engine.py                 # .venv, packages, and the 65 MB vocal model (models/UVR-MDX-NET-Voc_FT.onnx)
python3 -m venv .lyrics-venv            # lyrics only; optional
.lyrics-venv/bin/pip install faster-whisper==1.2.1
```

Python 3.12 was used (3.14 is the system default now; if a package will not install, use `uv venv --python 3.12`).
The first lyrics run downloads a Whisper model (`base`, about 150 MB) into `~/.cache/huggingface`.
`models/part-model.npz` (129 KB, the four-part model) **is** in git; without it `--engine v2` falls back to classic.

## 3. Files that are only in the private archive

`tools/audio2shapenote/private/musescore-local-files-2026-12-29.tar.zst` (69 MB, checksum in `SHA256SUMS` beside it).
The folder `private/` is git-ignored, so it exists only on Logan's computer: **a fresh clone does not have it**, and
deleting the project folder deletes it. It is not for GitHub: it holds copyrighted audio.

| In the archive | Needed for |
|---|---|
| the "Passed All Sorrow" MP3 and the two MuseScore exports (repo root) | the one real test recording |
| `lab/out/audio-import-run/` (scores, `words.json`, listen reports, MP3 renders) | `test_adjust.py`, `test_lyrics.py`, `GAPS.md` numbers, `AUDIT-PROCEDURE.md` |
| `lab/out/listen/`, `train/`, `night/`, `ledger.jsonl` | 2026-11-28 model-search outputs and logs |
| `reference-hymns/` (1920 Vaughan seven-shape scan, Open Hymnal table) | comparison of real hymns with engine output |
| the old local `HANDOFF.md`, `AUDIT.md` | also committed, scrubbed, under `research/` |

Unpack from the repository root:

```sh
sha256sum -c tools/audio2shapenote/private/SHA256SUMS --ignore-missing   # run inside private/ if this complains
tar --zstd -xf tools/audio2shapenote/private/musescore-local-files-2026-12-29.tar.zst \
  --exclude=HANDOFF.md --exclude=AUDIT.md --exclude=HANDOFF-history.md   # the archive's old copies; git has the new ones
```

Without the archive, everything else still works. Only the song-specific tests and numbers in `GAPS.md` cannot be rerun
(they say so). Their reports are copied, without lyrics, into `research/probes/`.

## 4. Regenerable, never worth keeping

| Was | Size | Rebuild |
|---|---:|---|
| `lab/out/audio-import-run/{dev-cache,vocals.wav,v2-cache.npz}` | 92 MB | rerun the pipeline on the recording (about 3 min) |
| `lab/out/data/` hymn audio | 5.8 GB | `cd lab && python3 lab.py setup` |
| `lab/out/datasets/` Choral Singing Dataset (CC BY 4.0, credit Cuesta et al.) | 3.2 GB | commands below |
| Cantoria (CC BY-NC 4.0, test only) | in the 3.2 GB | same |
| `lab/out/spikes/` activation caches | 2.6 GB | rerun the scripts in `lab/spikes/`; the numbers are in `lab/results/README.md` |
| `_deps/` (CMake downloads) | 19 MB | rebuilt by the app build |
| `lab/out/night/` raw jobs | 196 MB | not needed; each run's summary is in `lab/results/overnight-*.md` |

```sh
cd tools/audio2shapenote/lab
mkdir -p out/datasets/csd out/datasets/cantoria
curl -L -o out/datasets/csd/csd.zip https://zenodo.org/records/1286570/files/ChoralSingingDataset.zip
curl -L -o out/datasets/cantoria/cantoria.zip https://zenodo.org/records/5878677/files/CantoriaDataset_v1.0.0.zip
```

Do not rerun the 2026-11-28 settings sweep or model search to chase the +10 gate; see `lab/results/README.md`.

## 5. Other things on this computer that are not part of the repo

- Also deleted 2026-12-29 and rebuilt by `setup_engine.py`: `models/UVR-MDX-NET-Voc_FT.onnx`.
- `~/.local/share/audio2shapenote/` (about 900 MB): the engine copy the installed app uses. Safe to delete; the app's
  `File > Open` then needs `python3 setup_engine.py --user` again.
- `~/Applications/MuseScore-Studio-5.0.0.2611...AppImage` (the 2026-11-26 CI build). Rebuild from the Actions run or
  `build.cmake`.
