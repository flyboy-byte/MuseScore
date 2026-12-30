# Audio-to-shape-note gaps

Status (2026-12-24, 22:45 MST): the current Passed All Sorrow score still does not match the recording. The 22:50 hymn comparison below adds a diagnosis only. See the [research guide](research/README.md) for the next investigation.
This file is the tracked gap list. A clone can read it. Local evening reports under `lab/out/` are gitignored.

Evidence tags: **TESTED** = measured in this audit or re-read from a measurement file written the same evening · **READ** = from code or a tracked doc · **INFERRED** = reasoning, not remeasured · **REFUTED** = a report claimed it and the check disagreed.

## Finished state

The work is finished only when all of these are true:

1. A recording sent to the engine returns a shape-note score a listener can match to the song. Notes stay on the sung line. Parts do not leap around the scale. The parts do not make a complete off chord.
2. The command-line pipeline still runs notes, then `adjust.py`, then `lyrics.py`.
3. A later person or agent can read `AGENTS.md`, this file, and `AUDIT-PROCEDURE.md` and see what is open, how to remeasure it, and which repairs were already rejected.

Item 1 is open. Sung pitch class is in the written chord on 122/148 heard beats (82.4%).

## Current score, remeasured 2026-12-24 22:14, with a follow-up audit at 22:21

These numbers are from the local score `lab/out/audio-import-run/passed-studio.json`. That file is gitignored. A clone cannot remeasure the song unless the recording and the local caches are present; `RESTORE.md` says how to get them back.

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
| Listen lag and chroma | lag -50 frames, chroma 0.824, vocal stem against the score audio | TESTED |
| Written part within 1.5 semitones | Tenor 0.0%, Lead 2.7%, Baritone 11.5%, Bass 60.8% | TESTED |
| Pyin median on the vocal stem | 42.08 MIDI; listen text reports 40.5 | TESTED |
| Lyrics | 218/218 words: 203 Lead, 11 Tenor, 4 Baritone | TESTED |
| Lyric tags | 203 on `passed-studio.lyrics.musicxml`; `passed-studio.musicxml` has 0 lyric tags | TESTED |
| Weak listen measures | m.11, m.43, m.37, m.27, m.17, m.2 | TESTED |
| Measures with a whole-beat class miss | 21; the weak-measure list prints 6 of them | TESTED |
| JSON notes vs MusicXML noteheads | 1199 notes; MusicXML and the `.mscz` have 1221 noteheads and 44 tie tags | TESTED |
| Eighth notes | 999/1199 (83.3%) | TESTED |
| Adjacent same-pitch notes | 579/1195 consecutive same-voice pairs (48.5%) | TESTED |
| Clash half-beats | 17; first at beat 27.0, measure 7. Clash 4.5 is duration-weighted | TESTED |
| Lead silent | 27/392 half-beats | TESTED |
| Lead=Baritone unison | 86 half-beats | TESTED |
| Off-key notes | 15 (1.3%) | TESTED |
| Rare-only chords | 20 half-beats pass `is_chord` only through the rare shapes | TESTED |
| Offbeat class | 113/138 second-half windows, from the song pyin cache | TESTED |
| Measure 19 window chroma | 0.907; class miss 0/3 heard beats | TESTED |
| Page card | not a chord 4.5%, outside the key 1.3%, leaps of a 6th+ 1.2%, all parts 90.3%, together 89.7% | TESTED |
| `passed-studio.*` identical to `passed-octave.*` | json, musicxml, mscz, mp3, lyrics, listen | TESTED |
| Pipeline tests | `test_shapes.py` ok; `test_adjust.py` ok; `test_lyrics.py` 218/218 | TESTED |

The 22:14 rows are the score card, listen, lyrics, and pipeline tests. The 22:21 rows are the follow-up audit: class-miss measures, MusicXML noteheads, eighth notes, repeated pitches, clash half-beats, Lead silence, unisons, off-key notes, rare chords, offbeat class, and measure 19 chroma. Offbeat class used `passed-studio.pyin.npz`. That cache's whole-beat class is also 122/148.

`passed-studio.json` still names `passed-octave.musicxml` in its `output` field. The `.mscz` contains `passed-octave.mscx`. The two JSON files are otherwise the current score. Count engine notes from the JSON. MusicXML pitch count includes tied continuations.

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

Beats 68, 154, and 178 start near B. The downbeat half then moves to A on 68 and 154, and to A# on 178. Whole-beat pyin on all three is G. Remeasured 2026-12-24 22:26: Bass F#2 to A2 on any one of those beats keeps class 122 and drops Bass match 90 to 89. Baritone C#4 to A2 on beat 68 keeps class 122 and Bass 90, and raises leaps 14 to 16. The first four attack frames are B. Basic Pitch loudest class is B. Vocal CQT loudest class is A#. The engines disagree, so pyin alone is not the match.

On all nine real downbeat misses, Basic Pitch and vocal CQT disagree on the loudest class. Report names are local: `DOWNBEAT-nine.md`. The numbers above were remeasured from the score caches.

Beat 43 Bass C#3 to A2 raises class to 123 and Bass to 91, and raises leaps 14 to 15. Only 3 of 17 downbeat frames are voiced. Written C#4 stays louder than A2.

Beat 85 Baritone E3 to G#3 raises class to 123 and keeps leaps at 14. The half is nearly silent. Basic Pitch still prefers written E2.

Beat 150 starts on D. The half median is E. Whole-beat pyin is G. Lead D4 to E4 raises leaps 14 to 15 and leaves class at 122.

### G-05. Fourteen real leaps remain, and leap-count drops have failed the heard-pitch test — TESTED

A real leap is a consecutive pitch change of 8 or more semitones, with a gap of at most 4 half-beat slots.

The 14 leaps, named by the source-note beat, are Tenor 115, Baritone 59.5, 142, 145.5, 169.5, and Bass 41.5, 71, 77, 133.5, 134.5, 157, 158.5, 185, 191. `adjust.py show` prints the destination beat of the same leaps: Tenor 118, Baritone 60.5, 142.5, 146, 170, and Bass 42.5, 72, 77.5, 134, 135, 158, 159, 185.5, 192. Both lists are the same 14 leaps.

A heard-source rewrite would drop leaps 14 to 12, but Basic Pitch still prefers the written Baritone pitches. Not adopted.

Bass beat 41.5 A2 to E3 drops leaps 14 to 13 and keeps the numeric gates. Basic Pitch and vocal CQT still prefer G3 by a wide margin. Writing G3 is legal and leaves leaps at 14. Not adopted.

A leap-count drop that leaves the heard pitch unwritten is not a match.

### G-06. Inner parts do not carry the tracked line — TESTED

The listen check's closest part is Bass. Tenor and Lead almost never sit within 1.5 semitones of the tracker. There is no separate answer key for the four sung parts on this recording. The owner will not record separate voice tracks.

### G-07. Lyrics are placed, and the transcript is still a draft — TESTED

`test_lyrics.py` placed 218 of 218 words from the local Whisper base draft. Counting `<lyric>` tags gives 203 and looks like missing words. Count words inside the lyric text.

The published lyric text differs from the Whisper draft. Do not paste the copyrighted lyric into the repo. Whisper small produced 170 words and was not adopted. `setup_engine.py` does not create `.lyrics-venv` or install faster-whisper. No tracked script creates that environment.

The base draft has 218 words. Three of those words have zero duration: starts 30.76, 32.38, and 109.26. One word starts at 0.78 s, before the first note at 1.277 s. Placement still reports 218/218. A placed word is not evidence that the draft time is a sung syllable.

### G-08. File > Open writes notes only — READ

`NotationAudioReader` runs `audio2shapenote.py` with `--engine v2`. It does not run `pipeline.py`, `adjust.py`, `lyrics.py`, or `listen.py`. The report is written into a `QTemporaryDir` and deleted after MusicXML import. A score saved from MuseScore has no link back to the recording.

The command-line path `shape-note` does run the three stages. That is a different entry point from File > Open. `pipeline.py` never calls `listen.py`. `adjust.py show` reprints the newest sidecar among `.listen.json`, `.listen.fixed.json`, and `.listen.window.json`. It does not rerun `listen.py`. On 2026-12-24 22:20 the newest sidecar was `passed-studio.listen.fixed.json`, and `adjust.py show` printed 82.4%. `passed-studio.listen.window.txt` is stale: 78.4%, lag -49, chroma 0.825.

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

The part model was trained on synthetic hymns and the Choral Singing Dataset (CC BY 4.0). Cantoria is CC BY-NC and was used only to test. Do not train shipped weights on Cantoria. The 2026-11-28 Cantoria gate was +10; the search got +7.1. Putting v2 in the app overrides that gate. The reader change is in commit `26cfa391`. The override is still not recorded as an owner decision in a tracked file.

On this machine, `~/.local/share/audio2shapenote/` holds a `.venv` and the vocal ONNX only. It has no engine scripts and no `part-model.npz`. MuseScore preferences point `audioImport/enginePath` and `audioImport/pythonExecutable` at this checkout. A user-folder install from `setup_engine.py --user` does not place the v2 weights.

### G-10. CI does not test the current engine path — READ

`check_audio_import.yml` runs `test_shapes.py` and `test_engine.py`. `test_engine.py` passes `--engine classic`. Headless conversion uses the app, which now passes `--engine v2`, then falls back to classic when weights are absent. Expected counts remain melody 12 notes and chorale 32 notes.

CI does not run `test_adjust.py`, `test_lyrics.py`, `pipeline.py`, `studio.py`, or `listen.py`. Engine tests import the checkout under `tools/audio2shapenote/`. The app conversion uses the installed copy. A missing install file can fall back to classic and still meet the classic note count.

The CI direct engine call passes no `--engine` flag, so the command-line default `auto` applies. `auto` uses v2 only when the part model is present. The expected chorale count is 32, the classic count. If weights were present, that same call could write the v2 count, 33, and fail the classic expectation.

### G-11. Adjustment and lyric tests need local fixtures — READ

`test_adjust.py` requires `lab/out/audio-import-run/passed-studio.json` and the listen file beside it. `test_lyrics.py` requires `words.json`, `passed-studio.musicxml`, and `passed-studio.json`. Those files are gitignored. A clone cannot run those two tests.

### G-12. Packaged installs omit the listen check and the `shape-note` wrapper — READ

CMake installs `audio2shapenote.py`, `separate.py`, `v2.py`, `studio.py`, `adjust.py`, `lyrics.py`, `pipeline.py`, `setup_engine.py`, and `requirements.txt`. The AppImage job copies those plus README and the older tests. Neither list includes `listen.py` or `shape-note`.

The AppImage `HOW_TO_RUN.txt` tells a user to run `setup_engine.py --user` and open a recording. It does not say that v2 needs `part-model.npz`, that File > Open skips lyrics, or that `shape-note` is a separate command-line path.

### G-13. The installed AppImage on this machine is the 2026-11-26 build — TESTED

Path: `/home/logan/Applications/MuseScore-Studio-5.0.0.261126171-x86_64_d8bd2f5c13dc01060e018fd0045fbcd9.AppImage`, mtime 2026-11-26. This checkout's reader now drains the engine, keeps the window alive, caps threads at 4, and passes `--engine v2` and `--progress`. Those reader changes need a rebuild before File > Open uses them. This AppImage has only the xcb Qt plugin. Forcing `QT_QPA_PLATFORM=offscreen` fails. Render with `xvfb-run` and `APPIMAGE_EXTRACT_AND_RUN=1`.

There is no local `build.install/` tree and no local `mscore` binary. Headless conversion on this machine uses the 2026-11-26 AppImage.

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

- HANDOFF status says 1199 notes and 82.4%. A later HANDOFF paragraph still quotes the 18:32 score, 77.0% and 63 real leaps, and now labels that paragraph historical. The page-card table at the top is the current 21:58 card.
- An older HANDOFF line said a chorale open wrote 35 notes, the v2 count. Remeasured 2026-12-24 22:14: classic 32, v2 33, missing weights 32. The 35-note claim is REFUTED as a current number. The local HANDOFF line was corrected at 22:21.
- The current listen file is `passed-studio.mp3`. It matches `passed-octave.mp3` and differs from `passed-v2d.mp3`.
- Several KEEP reports say the engine was not edited. Later LOOP entries record the engine change and the reconversion.
- `LEAP-14.md` says KEEP, leaps 14 to 13. The later match search did not adopt that rewrite.
- Mixed-class and attack-mode rejects were scored on the 81.1% score, not the 82.4% score.
- `passed-studio.listen.window.txt` still reports 78.4%. The current listen text is `passed-studio.listen.fixed.txt`, 82.4%.
- A late audit said measure 19 window chroma is 0.897. Remeasured with the `listen.py` rule, which skips beats with no voiced frames: measure 19 window chroma is 0.907. The 0.897 figure is REFUTED.

This tracked file is the clone's current record. Local reports stay useful on this machine only after their status lines are checked against a fresh remeasure.

### G-16. The listen weak-measure list hides most class misses — TESTED

`listen.py` flags a measure only when sung-missing is at least 35% or window chroma is below 0.55, and it prints at most 12 measures. On the current score that rule prints m.11, m.43, m.37, m.27, m.17, and m.2.

Whole-beat class is missing on 26 heard beats. Those misses fall in 21 measures: 2, 8, 9, 10, 11, 14, 15, 16, 17, 22, 24, 27, 30, 32, 37, 38, 39, 42, 43, 44, and 45. Fifteen of those measures are absent from the printed weak list: 8, 9, 10, 14, 15, 16, 22, 24, 30, 32, 38, 39, 42, 44, and 45.

A clean weak-measure list is not a match. Measure 19 is not a class miss. Its window chroma on the current score is 0.907.

### G-17. The page is mostly eighth notes and repeated pitches — TESTED

999 of 1199 notes are eighth notes. 579 of 1195 consecutive same-voice pairs repeat the same pitch. The shared-syllable rewrite writes a held pitch again on the next attack. This audit did not measure the eighth-note share of a real hymn page. Do not treat 83.3% as a hymn comparison.

Lead is silent on 27 of 392 half-beats. Lead and Baritone are the same pitch on 86 half-beats. 15 notes are outside E major.

### G-18. Twenty half-beats count as chords only because of the rare shapes — TESTED

`v2.is_chord` accepts major, minor, and dominant-seventh shapes, and also diminished, augmented, half-diminished, major-seventh, and diminished-seventh shapes when three or more pitch classes are sounding. On the half-beat grid, 343 half-beats match a common shape, 20 match only a rare shape, and 17 fail both. Clash 4.5 counts the 17. It does not count the 20.

The owner bar is that the parts should never make a complete off chord. This audit did not ask the owner whether those 20 rare chords are acceptable. Do not treat clash 4.5 as proof that every written sonority is a plain chord.

### G-19. Listen chroma follows the vocal stem when `--vocals` is passed — TESTED

The evening listen command passes `--vocals vocals.wav`. `listen.py` then loads that stem for both pitch and chroma. Remeasured 2026-12-24 22:20: vocal-stem alignment is lag -50, chroma 0.824. The same score audio against the full recording is lag -50, chroma 0.818. Quote which audio the chroma number used.

### G-20. `DESIGN.md` still describes classic as the default — READ

The top of `DESIGN.md` says the decoder is now in `v2.py` and the app passes `--engine v2`. Later in the same file, the 2026-11-27 proposal still says classic stays the default until the gates pass, and the 2026-11-28 search note still says the classic engine stays. The command-line default is now `auto`: v2 when the part model is present. The app passes `--engine v2`.

### G-21. The excess of short notes has no established cause — READ

The local 2026-12-24 22:50 report `HYMN-eighth.md` extends G-17. It reports 722/2129 eighth notes in eight decoded hymns and 515/1998 in their reference pages. The song has 999/1199. The song's same-pitch pair share falls inside the hymn range, and pairs may cross rests. The report compares different music to the song. It gives no target duration distribution. See [the December review](research/2026-12-24-review.md) for the comparison and [R1](research/investigations.md) for how to distinguish actual articulation from added boundaries.

Local `LOOP.md` records an earlier onset merge at floor 0.5 as REJECTED. Shared starts fell from 90.0 to 67.3 even though eighths fell and hymn frames stayed at 93.0. Preserve that failure. A blanket merge would risk losing real syllables.

### G-22. The hymn cache unit heuristic can miss Hz values — READ

The 22:50 report identifies a raw median of 78.12 Hz for Savior, Like a Shepherd Lead Us. The local `rank3_cover_probe.load_pyin` converts only when the median exceeds 80. A cache named `midi` can therefore be read in the wrong units. The reported duration comparison uses decoded notes and reference durations independently of that cached pitch array. The impact on other historical probes that consumed this cache is unknown. Trace the actual reader before relying on an affected comparison. No gate has been recalculated here.

### G-23. Hymn frame coverage cannot verify attacks or releases — READ

In [lab/music.py](lab/music.py), `accuracy` counts reference sounding frames with the matching part and pitch. Splitting a held pitch into adjacent notes can preserve every frame. Extra sound during reference rests is outside that denominator. The note F1 checks pitch and onset with optional part matching, without directly checking release time. Report onset, release and rest errors alongside existing gates when diagnosing rhythm. See [V1](research/investigations.md).

## Measurement traps

- Hymn caches under `lab/out/audio-import-run/dev-cache/<name>/pyin.npz` store pyin Hz in the `midi` field. `rank3_cover_probe.load_pyin` converts a cache whose median is above 80. That heuristic misses some Hz arrays (G-22). The song cache median is about 42 and must stay unconverted.
- Do not apply listen chroma lag to vocal pitch samples. `beat_seconds` are recording times.
- Whole-beat median can smear a pitch change inside the beat. Check the downbeat half-beat before rewriting.
- If CQT and Basic Pitch disagree, pyin alone is not the match.
- Current-engine probes must use `rank3_cover_probe.decode_current`, which ends with `follow_heard_bass_class`. `explain_chord_probe.decode_cached` still uses old 0.2 s slots and stops at `follow_louder_bass`.
- `test_engine.py --audio` checks length drift. It does not prove the notes match the song.
- A page-card gain is not a listen gain.
- Count notes from the JSON report. MusicXML and `.mscz` noteheads include tied continuations. The current score has 1199 JSON notes and 1221 noteheads.
- `listen.py` weak measures are not the class-miss list. Read G-16.
- Leap beats in this file are source-note beats. `adjust.py show` prints destination beats.
- When `--vocals` is passed, listen chroma is the vocal stem against the score audio.
- `adjust.py show` reprints a sidecar listen file. Check that file's time and percentage before trusting the printed listen line.
- A MusicXML file with no `<lyric>` tags can still be the current notes. Lyrics are on the `.lyrics.musicxml` file.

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
- Nine-downbeat rewrite search from 2026-12-24 22:24. Verdict NO RULE. On every one of those halves, Basic Pitch and vocal CQT disagree on the loudest class.
- Doubled-part peak cover from 2026-12-24 22:24. Eight in-key moves keep the old pitch written and keep clash 4.5, Bass 90/148, class 122/148, and leaps 14. Real leaps do not fall. Not adopted.
- `DOUBLE-peak.md` finished 2026-12-24 22:28, verdict REJECTED. Its looser freeze printed 30 survivors, including 14 off-key G3 moves. Combined apply wrote G3 on 10 halves and left leaps at 14. Held-out frames rose 94.05 to 94.08 after one It Is Well move. That hymn move was not shown safe against the printed hymn. Do not adopt the 30-row table.
- Timing shift from 2026-12-24 22:32. Verdict NO RULE. Every written-grid shift lowers class. Pyin window -1 raises the raw count only by changing the heard set.
- Smear-beat offbeats from 2026-12-24 22:32. Verdict NO RULE. Of the 14 whole-beat misses that already write the downbeat class, 8 offbeats already write the offbeat class. The 6 missing offbeat classes have no rewrite that both engines support.
- Agreeing offbeat class from 2026-12-24 22:34. Verdict NO RULE. Bass beat 31 E2 to F#2 keeps the song gates and does not move hymns. Not adopted. Beats 40 and 126 hear G#2 and have no legal G# chord.
- G# offbeat chord from 2026-12-24 22:38. Verdict NO RULE. Bass A2 to G#2 on beats 40 and 126 writes the heard pitch and raises clash 4.5 to 5.0. The legal G# rewrite keeps the song gates, and Basic Pitch does not prefer the upper G# octaves. An independent audit at 22:37 rejected the same three-beat rewrite.
- Chord-block survey from 2026-12-24 22:41. Verdict NO RULE. 278 voiced halves, 42 missing the heard class, 4 with pyin and both engines agreeing. The only legal one-part write is Bass beat 31 E2 to F#2, already left out. Blocked halves are 40.5, 126.5, and 174.5. No agreeing downbeat. An independent audit the same minute confirmed those counts.
- Engine-agree survey from 2026-12-24 22:41. Verdict NO RULE. Basic Pitch and CQT name the same missing class on 12 halves. Seven legal one-part writes keep class 122, Bass 90, leaps 14, and clash 4.5. They do not write a half-beat pitch that pyin and both engines all support. Hymns were not scored. Not adopted. An independent audit at 22:43 confirmed those counts.
- Bass octave survey from 2026-12-24 22:43. Verdict NO RULE. 43 beats write the sung class and miss Bass by more than 1.5 semitones: 14 octave misses and 29 other-class misses. No one-slot rewrite kept the gates and the engine check. An independent report matched those one-slot counts. Five moves have both engines preferring the destination, and each raises leaps above 14. Rewriting the held Bass E2 on beats 115 and 116 to E3 raises Bass 90 to 92 and raises leaps 14 to 15. Not adopted.
- Weak-measure diagnosis from 2026-12-24 22:45. Verdict NO RULE. The six listen weak measures contain 11 class-miss beats, all already on the known list. Downbeat misses: 7, 43, 68, 107. Smear beats: 44, 67, 145, 146, 169, 170. Silent downbeat: 106.
- Bass F#2 to A2 on beats 68, 154, and 178. Bass match falls 90 to 89.
- Whisper small. Default stays `base`.
- Synthetic songs added only to make a metric move.

## What a clone can and cannot verify

A clone can read the engine, the app reader, the tests that do not need the local score, this gap list, and `AUDIT-PROCEDURE.md`.

A clone cannot see `HANDOFF.md`, `lab/out/`, the test recording, `models/part-model.npz`, the vocal stem, or the current MusicXML. Without those, it cannot remeasure 82.4%, 122/148, Bass 90/148, or the 14 leaps. It also cannot run v2 until the part model is present.

## Next repair

The next note change has to move the written parts toward the recording. The late searches found no rewrite to adopt: one-part peak cover, doubled-part peak cover, the nine downbeat class misses, a half-beat timing shift, the offbeats where pyin, Basic Pitch, and CQT agree, the chord-block survey, the halves where Basic Pitch and CQT agree on a missing class, the Bass octave misses, and the six listen weak measures.

The next proposed work is [boundary diagnosis](research/investigations.md) on the unchanged score. This leaves pitch adoption rules intact.

A later repair still has to write the pitch heard at the downbeat, keep the current gates, and leave Basic Pitch and CQT preferring the new pitch. On the nine remaining downbeat misses, those two engines currently disagree on the loudest class. Do not adopt a survivor that only raises whole-beat class, only drops a leap count, or only follows the whole-beat median.

`DOUBLE-peak.md` finished at 22:28 with verdict REJECTED. Do not adopt its 30-row survivor table. The tighter parent count is eight in-key moves, and those also leave real leaps at 14. The It Is Well move, Baritone D#4 to C4, used the song key for its `in_key` flag. It Is Well is C# major, so that flag is not a hymn-key test. The move was still not shown safe against the printed hymn.
