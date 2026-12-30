# Evening workflow: 2026-12-24

Status (2026-12-24, 22:45 MST): the current score still does not match the recording. This is the leave-behind.
Pushed record: commits `26cfa391` and `e9a5173b`. Tracked gaps: `tools/audio2shapenote/GAPS.md`.
Listen class is still 82.4%. The late searches adopted nothing.
Nine downbeat misses: `DOWNBEAT-nine.md`, verdict NO RULE. Doubled-part parent count: `DOUBLE-peak-parent.md`, verdict NO RULE. `DOUBLE-peak.md` finished at 22:28, verdict REJECTED. Do not adopt its 30-row table.

This file is the local evening record. A clone cannot see it. The tracked gap list
is `tools/audio2shapenote/GAPS.md`. The audit procedure is `tools/audio2shapenote/AUDIT-PROCEDURE.md`.
`HANDOFF.md` is the short local resume. `LOOP.md` is the attempt log.

Logan asked on 2026-12-24 to commit and push, with docs other agents can audit.
Do not rebase over a dirty tree.

## Finished state

The work is finished only when all of these are true:

1. A recording sent to the engine returns a shape-note score a listener can match
   to the song. Notes stay on the sung line. Parts do not leap around the scale.
   The parts do not make a complete off chord.
2. `pipeline.py` still runs notes, then `adjust.py`, then `lyrics.py`.
3. A later person or agent can read this file, `HANDOFF.md`, and `LOOP.md` and see
   what was tried, when, why, and what the measurement showed.

The current score fails item 1. Sung pitch class is in the written chord on
122/148 heard beats (82.4%). Listen file: `passed-studio.mp3`.

## Read, in this order

1. `<repo>/HANDOFF.md`
2. This file
3. `LOOP.md`
4. The report named by the last `LOOP.md` entry
5. `tools/audio2shapenote/README.md` for the command line

## Current score

Verified 2026-12-24 22:07 by `leap14_match_verify.py`. Log: `leap14-match-verify.log`.

| Check | Value |
|---|---|
| Files | `passed-studio.json` is identical to `passed-octave.json` |
| Notes | 1199 |
| Key, tempo, meter | E major, 78 BPM, 4/4, pickup 1, male quartet |
| Whole-beat class in the written chord | 122/148 |
| Bass within 1.5 semitones of whole-beat pyin | 90/148 |
| Real leaps | 14 |
| Clash | 4.5 |
| Held-out hymn frames | 94.05, last scored when `follow_heard_bass_class` was adopted |
| Listen class | 82.4% of 148 heard beats |
| Listen lag | -50 frames, chroma 0.824 |
| Bass within 1.5 semitones, listen | 60.8% |
| Lyrics | 218/218 words on the promoted score. 203 `<lyric>` tags, because 13 notes carry two or more words. Transcript is still a draft. |

Listen disagreements, from `passed-studio.listen.fixed.txt`: measures 11, 43, 37,
27, 17, and 2.

Pyin on this song follows one line, median MIDI 40.5, usually Bass. Tenor, Lead,
and Baritone match that tracker on only a few percent of beats. Class-in-chord is
the listen check. It is not a four-part match.

## How to resume a cycle

Work in `tools/audio2shapenote/`. Engine Python is `.venv/bin/python`.
`python3.12` is not on PATH. Cap threads at 4. Put temp files on the project disk:

```sh
export AUDIO2SHAPENOTE_THREADS=4 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
export TMPDIR=<repo>/tools/audio2shapenote/lab/out/audio-import-run/.tmp
mkdir -p "$TMPDIR"
```

`/tmp` is a small tmpfs. Do not delete `/tmp/claude-1000`.

1. Remeasure the current score before trusting a report. Load voices with
   `explain_chord_probe.voices_from_json`. Load song pyin with
   `rank3_cover_probe.load_pyin` on `passed-studio.pyin.npz`. That cache is already
   MIDI, median about 42. Hymn caches under `lab/out/audio-import-run/dev-cache/`
   store Hz in the `midi` field; `load_pyin` converts a cache whose median is above 80.
2. Probe the current decoder with `rank3_cover_probe.decode_current`. It ends with
   `follow_heard_bass_class`. Do not use `explain_chord_probe.decode_cached` or
   `class_gap_half_probe.decode_current` as the current path. Those stop earlier
   and still use 0.2 s slots.
3. Freeze the rule and the gates in a report before scoring hymns.
4. Adopt only when the rewritten half-beat audio prefers the new pitch. If Basic
   Pitch still prefers the written pitch, the rewrite is not a match. If CQT and
   Basic Pitch disagree, pyin alone is not the match. A leap-count drop that leaves
   the heard pitch unwritten is not a match.
5. If the song gates pass, score the 8 held-out hymns. Frames must stay at or above
   94.05. Hymns should not move unless the report says why a moved hymn note is safe.
6. Re-run the same probe. Adopt only if the second run matches the first.
7. Edit `v2.py` `decode_voices`, reconvert, render, listen, and promote the new
   files to `passed-studio.*` only when the reconverted score matches the probe.
8. Update this file, `HANDOFF.md`, and `LOOP.md` with the time, the reason, the
   numbers, and the verdict.

Reconvert:

```sh
cd <repo>/tools/audio2shapenote
AUDIO2SHAPENOTE_THREADS=4 TMPDIR=lab/out/audio-import-run/.tmp \
  .venv/bin/python studio.py \
  "<repo>/Doyle Lawson & Quicksilver - Passed All Sorrow - (original Kbps).mp3" \
  --voices 4 --ensemble male --engine v2 --no-open \
  -o lab/out/audio-import-run/passed-trial.mscz \
  --keep-vocals lab/out/audio-import-run/vocals-trial.wav
```

Render. This AppImage has only the xcb Qt plugin, so do not set
`QT_QPA_PLATFORM=offscreen`:

```sh
APP="~/Applications/MuseScore-Studio-5.0.0.261126171-x86_64_d8bd2f5c13dc01060e018fd0045fbcd9.AppImage"
export APPIMAGE_EXTRACT_AND_RUN=1
unset QT_QPA_PLATFORM MU_QT_QPA_PLATFORM
xvfb-run -a "$APP" -o passed-trial.mp3 passed-trial.musicxml
```

Listen. `--out` writes JSON. Capture the text report from stdout:

```sh
.venv/bin/python listen.py RECORDING.mp3 passed-trial.mp3 \
  --report passed-trial.json --vocals vocals-trial.wav \
  --out passed-trial.listen.json | tee passed-trial.listen.txt
```

Do not apply the listen chroma lag to vocal pitch samples. `beat_seconds` are
recording times.

## Gates now

- Held-out hymn frames stay at or above 94.05.
- Song clash stays at or below 4.5.
- Bass match stays at or above 90/148.
- Whole-beat class stays at or above 122/148.
- Real leaps fall, unless the rewrite puts the class heard at the attack onto the
  page. That exception was used for `cover_downbeat_class`, `lift_other_unison`,
  `follow_downbeat_bass`, and `follow_heard_bass_class`.
- The rewritten half-beat must not still be preferred by Basic Pitch at the old pitch.
- A class-only gain that leaves real leaps unchanged is not adopted, except that
  attack-class exception.

`LOOP.md` gates were rewritten at 22:08 to these floors. Use the gates in this section.

## Decoder tail

`v2.py` `decode_voices` ends with:

`notes_to_grid` → `share_rhythm` → `hold_wide_baritone` → `give_missing_unison` →
`follow_louder_bass` → `cover_tracked_class` → `reassign_explained_bass` →
`hold_loud_leap` → `rewrite_leaping_class` → `join_leap_next` →
`rewrite_leap_source` → `join_leap_helper` → `cover_downbeat_class` →
`lift_other_unison` → `follow_downbeat_bass` → `follow_heard_bass_class`

Heads 0–3 print as Tenor, Lead, Baritone, Bass for a male quartet.
A real leap is a consecutive pitch change of 8 or more semitones, with a gap of
at most 4 half-beat slots.

## What the evening changed

Times are MST on 2026-12-24. Each kept change was reconverted and promoted to
`passed-studio`. Earlier copies remain under the names in the third column.

| Time | Change | Why | Result | Verdict |
|---|---|---|---|---|
| 19:40 reconversion | Half-beat slots, rank-1 class cover, then Bass explained-unison reassignment | 0.2 s slots left 63 real leaps, and Bass was leaving unisons by wide leaps | Frames 94.03. Song leaps 24. Class 116/148. Bass 87/148. Listen class 78.4%. | KEPT |
| 20:06 | Lyric placement when Lead is silent | Chorus words that start in a Lead rest had nowhere to go | 218/218 placed: 203 Lead, 11 Tenor, 4 Baritone. | KEPT |
| 20:12 | `hold_loud_leap` | A leap left the loudest vocal class | Leaps 24 to 22. Frames 94.03 to 94.05. Report time 20:12. | KEPT |
| 20:29 | `rewrite_leaping_class` | A leaping note could take the sung class | Leaps 22 to 21. Class 116 to 117. Listen 79.1%. Report time 20:29. | KEPT |
| 20:42 | `join_leap_next` | The next note could absorb the leap | Leaps 21 to 16. Bass stayed 87. Report time 20:42. | KEPT |
| 20:50 | `rewrite_leap_source` | The source note could step toward the destination | Leaps 16 to 15. Report time 20:50. | KEPT |
| 21:02 | `join_leap_helper` | Another part could take the leap step | Leaps 15 to 14. Class stayed 117. Report time 21:02. | KEPT |
| 21:15 | `cover_downbeat_class` | Measures 23 and 26 missed the class heard at the attack | Class 117 to 119. Listen 80.4%. Leaps stayed 14. Report time 21:15. | KEPT |
| 21:24 | `lift_other_unison` | `give_missing_unison` tried Lead and never tried Baritone | Class 119 to 120. Listen 81.1%. Fire: Baritone beat 79 C#4 to A3. Report time 21:24. | KEPT |
| 21:38 | `follow_downbeat_bass` | Downbeat Bass missed the pitch pyin heard at the attack | Bass 87 to 89. Class 120 to 121. Listen 81.8%. Fires: beats 125 and 149. Report time 21:38. | KEPT |
| 21:58 | `follow_heard_bass_class` | Beat 39 heard D, and D was strong on another octave | Bass 89 to 90. Class 121 to 122. Listen 82.4%. Fire: Bass beat 39 E2 to D2. 1199 notes. Report time 21:52, reconversion 21:58. | KEPT |

The kept reports are `LEAP-loud-hold.md`, `CLASS-32-repair.md`, `LEAP-join-next.md`,
`LEAP-16.md`, `LEAP-15.md`, `CLASS-downbeat-bp.md`, `CLASS-unison-other.md`,
`BASS-downbeat-pyin.md`, and `CLASS-bass-octave.md`.

## What was measured and left out

Do not remeasure these unless the score changes and the report says the old
measurement no longer applies.

- Model and separator trials, lab only, not shipped: Essentia, PawCT, PagCT,
  Cuesta multif0, band-pass Basic Pitch. Reports: `PITCH-trial.md`,
  `PAWCT-trial.md`, `PAGCT-trial.md`, `MODEL-search.md`, `MULTIF0-song.md`,
  `BANDPASS-trial.md`.
- Broad rewrites that raised song class and dropped held-out frames: rank 2-3
  class cover, chroma cover, offbeat pull, neighbor hold, one-slot hole fill,
  full half-beat observation window, model-margin switch.
- Class rewrites that passed the old numeric gates and still missed the attack:
  `CLASS-15.md`, `CLASS-14.md`.
- Mixed-class downbeat rewrite: class fell 120 to 119. `CLASS-mixed-downbeat.md`.
- Attack-mode Bass rewrite of beats 68, 154, and 178, F#2 to B2: Bass match fell.
  `CLASS-attack-mode.md`.
- Whisper small: 170 words against the base draft's 218. Default stays `base`.
  `LYRICS-small.md`.
- Heard-source leap rewrite on the 82.4% score: leaps would fall 14 to 12, but
  Basic Pitch still prefers the written Baritone pitches. `LEAP-heard-source.md`.
- Remaining class misses on the 82.4% score: no rewrite writes the attack class
  and keeps Bass at 90/148. `CLASS-remain-824.md`.
- Leap match search on the 82.4% score: `LEAP-14-match.md`, remeasured 22:07.
- Basic Pitch peak cover on the 82.4% score: NO RULE. At floor 0.45, 323/392 half-beats cover every peak. Missing peaks sit mostly on beats the listen check already calls a match. The probe printed 65 gate survivors. The audit rejected them: most leave class and leaps unchanged, beat 117 follows the whole-beat median against the downbeat, and Baritone beat 154 writes A2 and adds two leaps. Report: `BP-peak-cover.md`.

## 22:07 leap remeasure

The 14 real leaps are Tenor 115, Baritone 59.5, 142, 145.5, 169.5, and Bass 41.5,
71, 77, 133.5, 134.5, 157, 158.5, 185, 191.

A one-note search of every leap source and destination found 41 legal rewrites
that drop leaps to 13 and keep clash 4.5, Bass 90/148, and class 122/148.
Forty of those leave Basic Pitch preferring the written pitch.

The remaining rewrite is Bass beat 41.5, A2 to E3. It is legal. Leaps fall 14 to
13. Clash stays 4.5. Bass stays 90. Class stays 122. Basic Pitch and vocal CQT
both prefer E3 over the written A2 on both source half-beats. Both still prefer
G3, and by a wide margin:

| Half | A2 BP | E3 BP | G3 BP | A2 CQT | E3 CQT | G3 CQT |
|---:|---:|---:|---:|---:|---:|---:|
| 41.5 | 0.105 | 0.111 | 0.747 | 0.056 | 0.104 | 1.768 |
| 42.0 | 0.098 | 0.105 | 0.493 | 0.027 | 0.137 | 1.153 |

Writing the heard G3 is legal and keeps Bass 90, but leaps stay 14: the previous
Bass A2 then leaps into G3. No move of that previous A2 keeps the gates after G3
is written. Previous half-beat 41.0 still has Basic Pitch A2 at 0.538.

Verdict: NO RULE. Bass 41.5 A2 to E3 is not adopted. It drops a leap and leaves
the pitch Basic Pitch and CQT hear unwritten.

## Pipeline check, 22:08

On the current `passed-studio` files:

- `test_shapes.py` printed `ok`.
- `test_adjust.py` printed `ok`. The review still reads listen class 82.4%, and the weak measures are still m.11, m.43, m.37, m.27, m.17, and m.2.
- `test_lyrics.py` placed 218 of 218 words: 203 Lead, 11 Tenor, 4 Baritone.

Those tests show the adjustment and lyric stages still run. They do not show that the notes match the song.

## 22:10 peak-cover measurement

Pyin class is not a four-part match. On this score, 69 of 392 half-beats still
miss a Basic Pitch peak of at least 0.45. 44 of those missing halves are beats
where the listen check already finds the sung class in the chord. A later repair
has to say which peak is missing, and it has to check the downbeat, not only the
whole-beat class. Report: `BP-peak-cover.md`.

## Still open

- The score does not match the recording. Class is 82.4%. Nine real downbeat
  class misses remain: beats 7, 43, 68, 85, 93, 107, 150, 154, and 178.
- Half-beat Basic Pitch peaks of at least 0.45 are fully covered on 323/392
  half-beats. The uncovered peaks are mostly on beats the class check already
  calls a match.
- Beats 40 and 126 hear F# on the downbeat half, already written. The whole-beat
  median rounds to G. G against written F# and A is not a legal chord.
- Beats 68, 154, and 178 start near B. The half then moves to A on 68 and 154,
  and to A# on 178. Whole-beat pyin is G. Bass F#2 to A2 drops Bass match 90 to 89.
  On all nine downbeat misses, Basic Pitch and vocal CQT disagree on the loudest class.
- Fourteen real leaps remain. No checked rewrite drops one and writes the pitch
  Basic Pitch hears.
- The lyric text is a Whisper base draft. It is not the published lyric.
- Logan has not been asked to treat the current render as matching the song.
- The AppImage is the 2026-11-26 build. A rebuild is what puts the unfrozen
  reader into the app. Disk was about 12G free at 22:05.
- Upstream rebase has not started. The pushed branch is `e9a5173b`. Later leave-behind notes are local until a commit is asked for.
- `DOUBLE-peak.md` finished at 22:28, verdict REJECTED. Parent count remains `DOUBLE-peak-parent.md`. The agent freeze printed 30 survivors, including off-key G3. Combined apply left leaps at 14. Held-out frames 94.05 to 94.08 after one It Is Well move that was not shown safe. Do not adopt.
- Timing shift at 22:32: NO RULE. Zero shift is the best 148-beat alignment. Report: `TIMING-shift.md`.
- Offbeat agreement at 22:34: NO RULE. Beat 31 Bass E2 to F#2 keeps the song gates and does not move hymns, and it was not adopted. Beats 40 and 126 hear G#2 with no legal G# chord. Report: `OFFBEAT-agree.md`.
- G# chord check at 22:38: NO RULE. Bass A2 to G#2 writes the heard pitch and raises clash. The legal G# rewrite keeps the gates and loses the Basic Pitch check on the upper parts. Report: `GSHARP-chord.md`.
- Chord-block survey at 22:41: NO RULE. 278 voiced halves, 42 missing the heard class, 4 agreeing. Blocked halves are only 40.5, 126.5, and 174.5. An independent audit confirmed the counts. Reports: `CHORD-block.md`, `CHORD-block-audit.md`.
- Engine-agree survey at 22:41: NO RULE. Both engines name a missing class on 12 halves. The legal writes keep the numeric gates and do not match the half-beat pyin, except the beat 31 move already left out. An independent audit confirmed the counts. Reports: `ENGINE-agree.md`, `ENGINE-agree-audit.md`.
- Bass octave survey at 22:43: NO RULE. 43 beats write the sung class and miss Bass by more than 1.5 semitones. The moves that both engines support raise real leaps. Reports: `BASS-octave-parent.md`, `BASS-octave.md`.
- Weak-measure diagnosis at 22:45: NO RULE. The six listen weak measures contain 11 known class-miss beats and no new miss. Report: `WEAK-measure-parent.md`.

## Do not

- Rerun the 2026-11-28 model search or the settings sweep.
- Train shipped weights on Cantoria. CSD is CC BY and needs credit.
- Ship Essentia, PawCT, PagCT, or multif0.
- Add synthetic songs.
- Use more than 4 threads for one conversion.
- Treat a hymn-like score card as proof that the notes match the recording.
