# Handoff: audio-to-shape-note (MuseScore fork)

**Status (2026-12-29): parked. The code and notes are all on GitHub; the local folder can be deleted.**
To get back to work: `tools/audio2shapenote/RESTORE.md` (clone, rebuild, unpack the private archive).

## Where the work stands

- The app converts a recording to an editable four-part shape-note score (`File > Open` runs
  `audio2shapenote.py --engine v2`). The command-line path `shape-note` adds `adjust.py` and `lyrics.py`.
- **The score still does not match the recording** (the one real test song, a men's quartet at 78 BPM): 1199 notes,
  sung pitch class in the written chord on 82.4% of 148 heard beats, bass matches 90/148, 218 of 218 lyric words placed.
  Numbers and their limits: `tools/audio2shapenote/GAPS.md`. How to measure: `AUDIT-PROCEDURE.md`.
- Nothing from the last rounds of searches was adopted. Verdicts: `research/probes/` (`EVENING.md` is the index).
- The 2026-11-28 model search gave +7.1 on new singers against a +10 gate, but sounded much better to Logan on
  their song. `v2.py` (`--engine v2`) uses a four-part model, `models/part-model.npz`. Details: `tools/audio2shapenote/lab/results/README.md`.
- Pushed commit when parked: see `git log -1`. The installed AppImage is still the 2026-11-26 build.

## If work resumes

1. Read `tools/audio2shapenote/GAPS.md`, then `research/README.md` (what to ask next).
2. Follow `RESTORE.md`.
3. The open question is where the extra note starts come from (`research/README.md`); weak measures were
   m.11, 43, 37, 27, 17 and 2.

## Logan's constraints

- Low on credits: be brief, no subagents unasked, do not wait on long jobs; run them locally and write results to files.
- Will not record voice tracks or hand-correct scores. The only thing to ask of Logan is listening.
- Bar (2026-11-27): "Notes don't fly around the scale. And they never make a complete off chord."
- Test locally, not in GitHub Actions. No side folders under `~/projects/`. Commit or push only when Logan says.
- Mark Claude's own ideas PROPOSED, not as Logan's decisions.

## Older notes (kept, scrubbed)

`research/HANDOFF-2026-12-24.md` (the previous leave-behind), `research/HANDOFF-history-2026-11.md`,
`research/AUDIT-2026-11-26.md` (the first audit).
