# Fork vs upstream

Assessed 2026-12-24 17:16 MST. Local git only. No rebase, merge, fetch, commit, or push was run from this assessment. The working tree was left dirty.

Correction, same day: GitHub compare of `c209bbee...39f4c6a8` reports **900** commits on upstream `main` since the fork point. The local counts below, 2458 and 599, are incomplete because this clone is still shallow. The first-parent chain of `upstream/main` stops at `c117dd61` on 2026-12-02.

## Fetch

`git fetch upstream main --deepen=50` started 2026-12-24 17:07 MST (pid 2882692). It finished at 17:13:15 MST with exit 0.

```
From https://github.com/musescore/MuseScore
 * branch              main       -> FETCH_HEAD
```

`FETCH_HEAD` is `39f4c6a8db064c7c9c96a3057f4346b61014ebeb`, branch `main`. After the fetch, `upstream/main` has 2471 reachable commits. `.git` grew from 187M to 321M. The new pack is `pack-3558a6db6aa1aaab29772a80eeaae3a618660b4d.pack` (133M, 2026-12-24 17:13). A leftover `tmp_pack_WOXXYK` (26M, 2026-12-24 16:57) is still in `.git/objects/pack/`; it was left in place.

The clone is still shallow (`git rev-parse --is-shallow-repository` is true; `.git/shallow` has 73 boundaries).

## Tips

| Ref | Commit | Date | Subject |
| --- | --- | --- | --- |
| HEAD (`feature/audio-shape-note-poc`) | `c27982515eef9ab60c9e84b57954da9c37960f63` | 2026-11-28 22:45:00 -0700 | Lab: score one recording with the searched model; log listening result |
| `origin/feature/audio-shape-note-poc` | `c27982515eef9ab60c9e84b57954da9c37960f63` | 2026-11-28 22:45:00 -0700 | Lab: score one recording with the searched model; log listening result |
| `upstream/main` | `39f4c6a8db064c7c9c96a3057f4346b61014ebeb` | 2026-12-24 17:40:45 +0200 | Merge pull request #36219 from RomanPudashkin/remove_legacy_vst_view |

HEAD matches origin. The branch is up to date with `origin/feature/audio-shape-note-poc`.

## Merge-base

```
git merge-base HEAD upstream/main
c209bbee0fbaac8095594ceaaf3c079b4abfe4cd
```

That commit is `Merge pull request #35671 from miiizen/keyListReference`, 2026-11-18 16:35:49 +0000, James Mizen. It is an ancestor of both HEAD and `upstream/main`. The first fork commit, `6ecf0c75`, has this commit as its parent.

`git rev-list --left-right --count HEAD...upstream/main` reports `20 2458`.

## Commits on the fork, not in upstream

20 commits. `git rev-list --count HEAD ^upstream/main` is 20. `git rev-list --count c209bbee..HEAD` is also 20.

```
c27982515eef9ab60c9e84b57954da9c37960f63 2026-11-28 22:45:00 -0700 Lab: score one recording with the searched model; log listening result
fb7f5f1144f6930def310979866405f3a344a960 2026-11-28 20:50:48 -0700 Engine lab, v2 design and 2026-11-28 results
e45e3ec22080ba9e78a1fce78b0f8b7f91bfcf9b 2026-11-26 10:15:27 -0700 Engine: find tempos that are not whole BPM; drop notes in silence
218e04105c7bda3cd007d69b5a33dc9950cd4d78 2026-11-22 06:32:40 -0700 Merge pull request #2 from flyboy-byte/codex/audio-timing-and-score-matching
a17a8288c203b3626174c383e41f0bf3cdcd14a9 2026-11-22 08:29:41 -0500 Prevent transcription timing drift and add score patch review
af4165524fcfad97065b50c14bbce66299c7f805 2026-11-21 13:45:07 -0700 Merge pull request #1 from flyboy-byte/codex/audio-import-validation
09c9b65161e3e6e1ef10a23533b01ace1c779a0b 2026-11-21 15:42:41 -0500 Support updating an existing audio engine installation
c21f498e58ed0218a01a4c5ecc1f393e3a8aa354 2026-11-21 15:19:23 -0500 Validate audio transcription and align MusicXML pickup measures
5cbe15c06fc30f2643193ff3caf13809ce7d2a47 2026-11-21 02:16:06 -0500 CI: retrigger (no run was created for 3ddadd5)
3ddadd55fdde9ceb2e2ab35d78d7f25304e1bb81 2026-11-21 01:23:59 -0500 Engine: handle a real men's quartet recording (vocal isolation, ensembles, overtones)
ae6501dc7347a3bf340490540b79b4ce1c38405f 2026-11-18 19:58:29 -0500 CI: tolerate known upstream ASan shutdown bug in Playback; still verify output
838a95f70b3d0fb3548797a0d2307009af745b62 2026-11-18 19:23:24 -0500 CI: capture AddressSanitizer stack; test the AppImage end to end
b6c0936a7ef8cbe1dada4158212a07f9ef70b7b2 2026-11-18 18:33:46 -0500 CI: surface mscore conversion errors as annotations; queue instead of cancel
bc61be98026dc0debe7fb967029be8de0caab62d 2026-11-18 17:40:10 -0500 CI: run the app headless like upstream vtests (MU_QT_QPA_PLATFORM=offscreen)
135d66af1fb0546da663265607a76e297da18a5f 2026-11-18 17:39:51 -0500 Linux AppImage build with audio import; fix --user engine location
34ecc41511504eb62284bb6a03f324201d27a105 2026-11-18 16:58:39 -0500 CI: keep engine test failures visible through tee (pipefail)
e7d11fec1041ef99fb5abf6f2c2f309df5b615a7 2026-11-18 16:58:27 -0500 CI: fix relative engine path (exit 127); report step results as notices
fe2faee7794e0591532c88c3cc3c8dbf924643cb 2026-11-18 15:24:53 -0500 CI: build MuseScore and verify audio import end to end
2d72df2493e281665c5febb0f19af239a43f3ba7 2026-11-18 14:06:12 -0500 Add audio import: open a recording as a shape-note score
6ecf0c75cdee03562e649e431ff68a522b3a3d2d 2026-11-18 13:14:17 -0500 Add audio2shapenote proof of concept (audio -> shape-note MusicXML)
```

Since the merge-base the fork changed 56 paths: the audio-import module, `tools/audio2shapenote/`, the CI workflow, `CLAUDE.md`, and small hooks in `CMakeLists.txt`, `SetupConfigure.cmake`, `src/app/CMakeLists.txt`, `src/app/app_config.h.in`, `src/app/appfactory.cpp`, `src/importexport/CMakeLists.txt`, and `src/project/internal/openprojectscenario.cpp`.

## Commits on upstream, not in the fork

GitHub compare, checked 2026-12-24: **900** commits on `upstream/main` since `c209bbee`. Use that count.

Raw shallow count: `git rev-list --count upstream/main ^HEAD` is **2458**. The same 2458 are `c209bbee..upstream/main`. Newest is the `upstream/main` tip. Oldest committer date in that set is 2026-05-05 19:47:40 +0200 (`[audio] added master track chain`).

This clone is still shallow, so 2458 overstates history that a full clone would treat as shared. Split of those 2458:

- **599** are descendants of the merge-base (`git rev-list --count --ancestry-path c209bbee..upstream/main`). None of the 599 are on HEAD. Committer dates run from 2026-11-18 19:27:10 +0100 (`Add missing text styles for jianpu`) to the 2026-12-24 tip. By month: 138 in 2026-11, 461 in 2026-12.
- **1859** are reachable from `upstream/main` and are not descendants of the merge-base. They entered the reachable set through merge side-parents. 1715 of the 2458 have committer dates before 2026-11-18.

First-parent history of `upstream/main` currently stops at the shallow boundary `c117dd61` (`Fix MSVC compiler warning`, 2026-12-02 16:41:02 +0200). There are 168 first-parent commits, all dated 2026-12. The merge-base is an ancestor of the tip, and it is not an ancestor of that oldest first-parent commit. The first-parent chain from 2026-12-02 back to the 2026-11-18 fork point is not fully present. A later deepen of `upstream/main` would fill that gap. That deepen was not run.

Full list of the raw 2458: `git log --oneline HEAD..upstream/main`.

Monthly committer-date counts of the raw 2458: 151 May, 89 June, 166 July, 292 August, 265 September, 375 October, 594 November, 526 December (2026).

## Audio-import files upstream

The fork's audio-import files are absent from `upstream/main` and from the merge-base.

Checked missing on `upstream/main`:

- `src/importexport/audioimport/` (including `internal/notationaudioreader.cpp`)
- `tools/audio2shapenote/` (including `audio2shapenote.py`)
- `.github/workflows/check_audio_import.yml`
- `CLAUDE.md`

`git ls-tree -r --name-only upstream/main -- src/importexport/audioimport tools/audio2shapenote .github/workflows/check_audio_import.yml` printed nothing.

Files edited on both sides since the merge-base:

| Path | Fork vs merge-base | Upstream vs merge-base |
| --- | --- | --- |
| `CMakeLists.txt` | +1 | 2 lines |
| `SetupConfigure.cmake` | +2 | 8 lines |
| `src/app/CMakeLists.txt` | +1 | 1 line removed |
| `src/app/appfactory.cpp` | +9 | 8 lines |
| `src/project/internal/openprojectscenario.cpp` | +4 / -1 | 230 lines |

The fork also edited `src/app/app_config.h.in` and `src/importexport/CMakeLists.txt`. Those two paths are unchanged on `upstream/main` since the merge-base.

## Dirty working tree

`git status` on 2026-12-24 17:16 MST:

Modified, unstaged (15 files, 235 insertions, 31 deletions):

- `.github/workflows/check_audio_import.yml`
- `CLAUDE.md`
- `src/importexport/audioimport/CMakeLists.txt`
- `src/importexport/audioimport/iaudioimportconfiguration.h`
- `src/importexport/audioimport/internal/audioimportconfiguration.cpp`
- `src/importexport/audioimport/internal/audioimportconfiguration.h`
- `src/importexport/audioimport/internal/audioimportoptions.cpp`
- `src/importexport/audioimport/internal/audioimportoptions.h`
- `src/importexport/audioimport/internal/notationaudioreader.cpp`
- `src/importexport/audioimport/tests/audioimport_tests.cpp`
- `tools/audio2shapenote/README.md`
- `tools/audio2shapenote/audio2shapenote.py`
- `tools/audio2shapenote/separate.py`
- `tools/audio2shapenote/test_engine.py`
- `tools/audio2shapenote/test_shapes.py`

Untracked (5 files):

- `AGENTS.md`
- `tools/audio2shapenote/listen.py`
- `tools/audio2shapenote/shape-note`
- `tools/audio2shapenote/studio.py`
- `tools/audio2shapenote/v2.py`

A rebase cannot start before those changes are preserved. The work tree and index are dirty, and untracked files are present. Git rebase needs a clean start, or an explicit stash of this work. These files were left untouched.

## Disk

Root filesystem `/dev/nvme0n1p4`: 338G size, 306G used, **15G free**, 96%. Byte-available reading at 17:16 MST: 16002969600 bytes. The deepen log recorded 16G free before the fetch and 15G after. `.git` is 321M.
