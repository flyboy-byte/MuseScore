# Audio-to-shape-note gaps

Status (2026-12-24, 22:15 MST): the current Passed All Sorrow score still does not match the recording.
This file is the tracked gap list. A clone can read it. Local evening reports under `lab/out/` are gitignored.

Evidence tags: **TESTED** = measured in this audit or re-read from a measurement file written the same evening · **READ** = from code or a tracked doc · **INFERRED** = reasoning, not remeasured · **REFUTED** = a report claimed it and the check disagreed.

## Finished state

The work is finished only when all of these are true:

1. A recording sent to the engine returns a shape-note score a listener can match to the song. Notes stay on the sung line. Parts do not leap around the scale. The parts do not make a complete off chord.
2. The command-line pipeline still runs notes, then `adjust.py`, then `lyrics.py`.
3. A later person or agent can read `AGENTS.md`, this file, and `AUDIT-PROCEDURE.md` and see what is open, how to remeasure it, and which repairs were already rejected.

Item 1 is open. Sung pitch class is in the written chord on 122/148 heard beats (82.4%).

## Current score, remeasured 2026-12-24 22:14

These numbers are from the local score `lab/out/audio-import-run/passed-studio.json`. That file is gitignored. A clone cannot remeasure the song unless the recording and the local caches are present.

| Check | Value | Tag |
|---|---|---|
| Notes | 1199 | TESTED |
| Key, tempo, meter | E major, 78 BPM, 4/4, pickup 1, male quartet, engine v2 | TESTED |
| Whole-beat class in the written chord | 122/148 | TESTED |
| Bass within 1.5 semitones of whole-beat pyin | 90/148 | TESTED |
| Real leaps | 14 | TESTED |
| Clash | 4.5 | TESTED |
| Held-out hymn frames, current decoder | 94.05, part F1 90.31 | TESTED |
| Listen class | 82.4% of 148 heard beats | TESTED |
| Listen lag and chroma | lag -50 frames, chroma 0.824 | TESTED |
| Written part within 1.5 semitones | Tenor 0.0%, Lead 2.7%, Baritone 11.5%, Bass 60.8% | TESTED |
| Pyin median on the vocal stem | 42.08 MIDI; listen text reports 40.5 | TESTED |
| Lyrics | 218/218 words: 203 Lead, 11 Tenor, 4 Baritone | TESTED |
| Lyric tags on the promoted MusicXML | 203 `<lyric>` tags; 13 notes carry two or more words | TESTED |
| Weak listen measures | m.11, m.43, m.37, m.27, m.17, m.2 | TESTED |
| Page card | not a chord 4.5%, outside the key 1.3%, leaps of a 6th+ 1.2%, all parts 90.3%, together 89.7% | TESTED |
| `passed-studio.*` identical to `passed-octave.*` | json, musicxml, mscz, mp3, lyrics, listen | TESTED |
| Pipeline tests | `test_shapes.py` ok; `test_adjust.py` ok; `test_lyrics.py` 218/218 | TESTED |

`passed-studio.json` still names `passed-octave.musicxml` in its `output` field. The two JSON files are otherwise the current score.

Listen disagreements, from the local listen text:

- m.11 at 32.8s, sung pitch missing 66.7%, heard A A G#
- m.43 at 131.3s, sung pitch missing 66.7%, heard B G# E
- m.37 at 112.8s, sung pitch missing 66.7%, heard B G# E
- m.27 at 82.8s, sung pitch missing 66.7%, heard E E E
- m.17 at 51.3s, sung pitch missing 50.0%, heard A A A# G
- m.2 at 5.1s, sung pitch missing 50.0%, heard F# C#

## Product gaps

### G-01. The score does not match the recording — TESTED

Owner bar (2026-11-27): the score should look like a real song, notes should not fly around the scale, and the parts should never make a complete off chord. The later check is whether a listener can match the score to the song.

Current listen class is 82.4%. Nine real downbeat class misses remain: beats 7, 43, 68, 85, 93, 107, 150, 154, and 178. A recount of those misses found no rewrite that writes the attack class and keeps Bass at 90/148.

Do not treat the page card as a match. Clash 4.5 and leaps of a sixth 1.2% describe the writing. They do not say the notes are the sung notes.

### G-02. Class-in-chord is not a four-part match — TESTED

Pyin on this song follows one line, usually Bass. Written parts within 1.5 semitones of that tracker: Tenor 0.0%, Lead 2.7%, Baritone 11.5%, Bass 60.8%. A beat can keep the tracked class inside the chord and still omit another singer.

### G-03. Basic Pitch peaks are still missing, mostly on listen-match beats — TESTED

Read from `lab/out/audio-import-run/bp-peak-cover.json`, written 2026-12-24 22:10. This audit read the JSON. It did not rerun the peak detector.

| Floor | Half-beats fully covered | Missing halves | Missing peaks |
|---|---:|---:|---:|
| 0.35 | 262/392 (66.8%) | 130 | 149 |
| 0.45 | 323/392 (82.4%) | 69 | 74 |

At floor 0.45, 44 of the 69 missing halves are beats the listen check already calls a match. Only 8 missing halves sit on class-miss beats. The probe printed 99 Basic Pitch and CQT preferring moves and 65 gate survivors. The audit verdict is NO RULE. Match survivors: 0.

A later repair has to cover a missing peak and still write the pitch heard at the downbeat, without making the line leap. Following the whole-beat median against the downbeat is not a match. Raising the leap count is not a match.

### G-04. The remaining class misses have no adopted rewrite — TESTED

On the 82.4% score, the 26 whole-beat misses are beats 7, 31, 35, 40, 43, 44, 55, 59, 64, 67, 68, 85, 93, 106, 107, 117, 126, 145, 146, 150, 154, 167, 169, 170, 174, and 178.

Fourteen of those already write the downbeat class: 35, 40, 44, 59, 64, 67, 117, 126, 145, 146, 167, 169, 170, and 174. Putting the whole-beat class onto those downbeats would raise the whole-beat metric and move the downbeat off the pitch heard at the attack.

Beats 40 and 126 hear F# on the downbeat half, already written. The whole-beat median rounds to G. G against written F# and A is not a legal chord.

Beats 68, 154, and 178 start near A or B while the whole-beat median is G. An attack-mode rewrite of Bass from F#2 to B2 was scored on the earlier 81.1% score and dropped Bass match. Do not treat that older reject as a fresh measurement of the 82.4% score, and do not adopt it without a new freeze.

### G-05. Fourteen real leaps remain, and leap-count drops have failed the heard-pitch test — TESTED

A real leap is a consecutive pitch change of 8 or more semitones, with a gap of at most 4 half-beat slots.

The 14 leaps are Tenor 115, Baritone 59.5, 142, 145.5, 169.5, and Bass 41.5, 71, 77, 133.5, 134.5, 157, 158.5, 185, 191.

A heard-source rewrite would drop leaps 14 to 12, but Basic Pitch still prefers the written Baritone pitches. Not adopted.

Bass beat 41.5 A2 to E3 drops leaps 14 to 13 and keeps the numeric gates. Basic Pitch and vocal CQT still prefer G3 by a wide margin. Writing G3 is legal and leaves leaps at 14. Not adopted.

A leap-count drop that leaves the heard pitch unwritten is not a match.

### G-06. Inner parts do not carry the tracked line — TESTED

The listen check's closest part is Bass. Tenor and Lead almost never sit within 1.5 semitones of the tracker. There is no separate answer key for the four sung parts on this recording. The owner will not record separate voice tracks.

### G-07. Lyrics are placed, and the transcript is still a draft — TESTED

`test_lyrics.py` placed 218 of 218 words from the local Whisper base draft. Counting `<lyric>` tags gives 203 and looks like missing words. Count words inside the lyric text.

The published lyric text differs from the Whisper draft. Do not paste the copyrighted lyric into the repo. Whisper small produced 170 words and was not adopted. `setup_engine.py` does not create `.lyrics-venv` or install faster-whisper.

### G-08. File > Open writes notes only — READ

`NotationAudioReader` runs `audio2shapenote.py` with `--engine v2`. It does not run `pipeline.py`, `adjust.py`, `lyrics.py`, or `listen.py`. The report is written into a `QTemporaryDir` and deleted after MusicXML import. A score saved from MuseScore has no link back to the recording.

The command-line path `shape-note` does run the three stages. That is a different entry point from File > Open.

### G-09. A clone or a packaged app cannot run the v2 score that this machine measured — TESTED

`models/part-model.npz` is 129290 bytes and gitignored. It is byte-identical to local `lab/out/train/model.npz`. `setup_engine.py` downloads the vocal-isolation model. It does not download or train the part model. CMake and the AppImage job do not install `models/`.

The app passes `--engine v2`. If the weights are missing, `audio2shapenote.py` prints `warning: v2 weights missing; keeping the classic assignment` and writes the classic score. The conversion still exits 0.

Measured 2026-12-24 22:14 on the synthetic chorale, `--voices 4 --ensemble mixed --separate off`:

| Run | Report engine | Notes |
|---|---|---:|
| `--engine classic` | classic | 32 |
| `--engine v2` with local weights | v2 | 33 |
| `--engine v2` with weights hidden | classic | 32 |

CI still expects chorale 32 notes. That expectation matches the classic fallback. It does not show that v2 ran.

HANDOFF's older note that a chorale open wrote 35 notes is not the current v2 count. Current v2 chorale is 33 notes. REFUTED as a current number.

The part model was trained on synthetic hymns and the Choral Singing Dataset (CC BY 4.0). Cantoria is CC BY-NC and was used only to test. Do not train shipped weights on Cantoria. The 2026-11-28 Cantoria gate was +10; the search got +7.1. Putting v2 in the app overrides that gate. That override is in the uncommitted reader (`--engine v2`) and is not recorded as an owner decision in a tracked file.

### G-10. CI does not test the current engine path — READ

`check_audio_import.yml` runs `test_shapes.py` and `test_engine.py`. `test_engine.py` passes `--engine classic`. Headless conversion uses the app, which now passes `--engine v2`, then falls back to classic when weights are absent. Expected counts remain melody 12 notes and chorale 32 notes.

CI does not run `test_adjust.py`, `test_lyrics.py`, `pipeline.py`, `studio.py`, or `listen.py`. Engine tests import the checkout under `tools/audio2shapenote/`. The app conversion uses the installed copy. A missing install file can fall back to classic and still meet the classic note count.

### G-11. Adjustment and lyric tests need local fixtures — READ

`test_adjust.py` requires `lab/out/audio-import-run/passed-studio.json` and the listen file beside it. `test_lyrics.py` requires `words.json`, `passed-studio.musicxml`, and `passed-studio.json`. Those files are gitignored. A clone cannot run those two tests.

### G-12. Packaged installs omit the listen check and the `shape-note` wrapper — READ

CMake installs `audio2shapenote.py`, `separate.py`, `v2.py`, `studio.py`, `adjust.py`, `lyrics.py`, `pipeline.py`, `setup_engine.py`, and `requirements.txt`. The AppImage job copies those plus README and the older tests. Neither list includes `listen.py` or `shape-note`.

### G-13. The installed AppImage on this machine is the 2026-11-26 build — TESTED

Path: `/home/logan/Applications/MuseScore-Studio-5.0.0.261126171-x86_64_d8bd2f5c13dc01060e018fd0045fbcd9.AppImage`, mtime 2026-11-26. This checkout's reader now drains the engine, keeps the window alive, caps threads at 4, and passes `--engine v2` and `--progress`. Those reader changes need a rebuild before File > Open uses them. This AppImage has only the xcb Qt plugin. Forcing `QT_QPA_PLATFORM=offscreen` fails. Render with `xvfb-run` and `APPIMAGE_EXTRACT_AND_RUN=1`.

### G-14. Tracked orientation docs lagged the engine — READ, corrected in this commit

Before this audit:

- `CLAUDE.md` said the engine the app runs does not use the joint four-part model. The app now passes `--engine v2`.
- `DESIGN.md` still said the design is not built into the engine.
- `lab/results/README.md` still said the engine is unchanged after the 2026-11-28 search, and that trained weights stay local.
- `AGENTS.md` was untracked and repeated the classic pipeline description.
- `lab/README.md` still starts from `out/LATEST.md`, which is older than the current score.

The current decoder is in `v2.py`. `DESIGN.md` remains the 2026-11-27 design note. It is not the current engine description.

### G-15. Local evening reports contradict each other — TESTED

`HANDOFF.md`, the local root `AUDIT.md`, and `lab/out/` are local. A clone cannot see them. The tracked procedure is `AUDIT-PROCEDURE.md`. On this machine they still contain older numbers beside the current status line. The contradictions that would send a later local session to redo work:

- HANDOFF status says 1199 notes and 82.4%. Later HANDOFF paragraphs still quote 77.0%, 63 real leaps, 1209 notes, and weak measures 23 and 26.
- HANDOFF later paragraphs still say 203 of 218 words were placed and 15 stayed unplaced. Current placement is 218/218 words on 203 lyric tags.
- HANDOFF still says the listen MP3 is the same audio as `passed-v2d.mp3`. The current listen file is `passed-studio.mp3`, identical to `passed-octave.mp3`.
- Several KEEP reports say the engine was not edited. Later LOOP entries record the engine change and the reconversion.
- `LEAP-14.md` says KEEP, leaps 14 to 13. The later match search did not adopt that rewrite.
- Mixed-class and attack-mode rejects were scored on the 81.1% score, not the 82.4% score.
- `EVENING.md` said `LOOP.md` still opened with the older 93.0 gates. `LOOP.md` gates were rewritten at 22:08 to the current floors.

This tracked file is the clone's current record. Local reports stay useful on this machine only after their status lines are checked against a fresh remeasure.

## Measurement traps

- Hymn caches under `lab/out/audio-import-run/dev-cache/<name>/pyin.npz` store pyin Hz in the `midi` field. `rank3_cover_probe.load_pyin` converts a cache whose median is above 80. The song cache median is about 42 and must stay unconverted.
- Do not apply listen chroma lag to vocal pitch samples. `beat_seconds` are recording times.
- Whole-beat median can smear a pitch change inside the beat. Check the downbeat half-beat before rewriting.
- If CQT and Basic Pitch disagree, pyin alone is not the match.
- Current-engine probes must use `rank3_cover_probe.decode_current`, which ends with `follow_heard_bass_class`. `explain_chord_probe.decode_cached` still uses old 0.2 s slots and stops at `follow_louder_bass`.
- `test_engine.py --audio` checks length drift. It does not prove the notes match the song.
- A page-card gain is not a listen gain.

## Current gates

A decoder change is adopted only when all of these hold:

- Held-out hymn frames stay at or above 94.05.
- Song clash stays at or below 4.5.
- Bass match stays at or above 90/148.
- Whole-beat class stays at or above 122/148.
- Real leaps fall, unless the rewrite puts the class heard at the attack onto the page.
- The rewritten half-beat is not still preferred by Basic Pitch at the old pitch.
- If CQT and Basic Pitch disagree, pyin alone is not the match.
- A class-only gain that leaves real leaps unchanged is not adopted, except that attack-class exception.

The older floor of held-out frames 93.0 is no longer enough.

## Do not remeasure unless the score changes

These were measured and left out. A later agent should not spend a cycle repeating them on the same 82.4% score.

- Model search and settings sweep from 2026-11-28. Cantoria gate +7.1, short of +10.
- Lab-only pitch methods, not shipped: Essentia, PawCT, PagCT, Cuesta multif0, band-pass Basic Pitch, Basic Pitch contour.
- Broad rewrites that raised song class and dropped held-out frames: rank 2-3 class cover, chroma cover, offbeat pull, neighbor hold, one-slot hole fill, full half-beat observation window, model-margin switch.
- Class rewrites that passed older numeric gates and still missed the attack: CLASS-15, CLASS-14, CLASS-far, two-part class rewrite, mixed-downbeat rewrite, attack-mode Bass rewrite.
- Leap families already rejected on this score: pyin leap hold, heard-source leap rewrite, Bass 41.5 A2 to E3.
- Peak-cover gate survivors from 2026-12-24 22:10.
- Whisper small. Default stays `base`.
- Synthetic songs added only to make a metric move.

## What a clone can and cannot verify

A clone can read the engine, the app reader, the tests that do not need the local score, this gap list, and `AUDIT-PROCEDURE.md`.

A clone cannot see `HANDOFF.md`, `lab/out/`, the test recording, `models/part-model.npz`, the vocal stem, or the current MusicXML. Without those, it cannot remeasure 82.4%, 122/148, Bass 90/148, or the 14 leaps. It also cannot run v2 until the part model is present.

## Next repair

The next note change has to move the written parts toward the recording. Covering a missing Basic Pitch peak is the open measurement. The rewrite still has to write the pitch heard at the downbeat, keep the current gates, and leave Basic Pitch and CQT preferring the new pitch. Do not adopt a survivor that only raises whole-beat class, only drops a leap count, or only follows the whole-beat median.
