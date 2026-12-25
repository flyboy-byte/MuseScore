# Shape-note lab: take over from here

Local scripts that test the transcription engine and write short reports, so a session spends its credits on the
engine and not on running things and reading output. No AI is used by any script.

## Start (cheap)

1. Read `../GAPS.md` and `../AUDIT-PROCEDURE.md`. `out/LATEST.md` is the older lab page. Read `out/SWEEP.md` if it exists.
2. Do not read engine logs, MusicXML or report JSON whole. Use `show` for the measures that are wrong.
3. After a change to the engine: `python3 lab.py run --label "what changed"`, then read the new `LATEST.md`.

## Commands

| Command | Does | Time on Logan's PC |
|---|---|---|
| `python3 lab.py setup` | fetch the hymns and render them to audio (first time only, needs network) | seconds |
| `python3 lab.py run --quick` | 6 hymns | ~20 s |
| `python3 lab.py run` | 17 hymns and every recording in the repo root | ~3 min |
| `python3 lab.py sweep onset=0.2,0.45 frame=0.1,0.3` | try every combination, check the winner on held-out hymns | ~25 s per combination |
| `python3 lab.py show CASE 9 17` | known notes next to engine notes for those measures | instant |
| `python3 lab.py baseline` | make the last run the one to beat | instant |
| `python3 lab.py score FILE` | judge a `.mscz` / `.musicxml`; audio goes through the installed MuseScore | seconds, minutes for audio |
| `python3 lab.py selftest` | the scoring code checks itself | seconds |

Needs the engine environment (`../setup_engine.py`). Results are cached on engine code, audio and options; delete
`out/cache/` after upgrading Python packages. MuseScore is found in `~/Applications`, or set `MSCORE`.

## Control page (`ui.py`)

`python3 ui.py --open` serves http://127.0.0.1:8765 (this computer only): memory and processor use, sliders for the
overnight run's limits, start/stop, safety test, progress and both reports. Tested 2026-11-27: page, refusals,
`Check settings` and `Safety test`; **Start and Stop have not been pressed for real.**

## Overnight runner (`night.py`)

`faulttest` · `start --hours 9` · `status` · `stop` · `report`. All 253 four-voice hymns, plus the real-singer mixes
when `out/datasets/csd/csd.zip` is present; a systemd user service capped at 5 GB and 9 cores, resumable. Tested
2026-11-28: fault test passes; a rehearsal completed every phase and resumed by itself after a forced kill. Results in
`out/night/<run>/NIGHT.md`. Trust a setting only if the REAL SINGERS and held-out tables both improve. It tunes the
current engine; see `../DESIGN.md` for the replacement design. Do not edit `night.py` during a run.

## Model search (`train.py`)

`start --hours 6` · `status` · `stop` · `smoke` · `listen FILE`. Searches settings for the joint four-part model (`../DESIGN.md`),
chooses on the Choral Singing Dataset and tests the winners once on Cantoria. A systemd user service, resumable, with
its own card in the control page. Needs both datasets in `out/datasets/` (`csd/csd.zip`, `cantoria/cantoria.zip`).
Output: `out/train/REPORT.md` and `model.npz`.
`listen FILE` (about 4 min, needs a finished search) retrains the best three and writes `out/listen/current.musicxml`
and `model.musicxml` for that recording (`spikes/listen.py`); judge them with `lab.py score`. Past results: `results/README.md`.

## Reading the numbers

- **Hymn cases have an answer key.** The audio is made from public-domain gospel hymns by four synthetic singers with
  vibrato, loose starts and a small room. Real singers are harder, so treat the percentages as an upper bound.
- **Real recordings have no answer key.** Their numbers say only whether the result looks like a hymn. Output can look
  perfect and be the wrong song.
- A change is good when the held-out hymns improve and the real recording does not get worse. Listen before calling it
  done.
- Never tune on the held-out hymns, and never move a hymn between the sets to make a number look better.
- `all parts sounding` is low even on synthetic audio (about 50% against 99% in the printed hymns): the engine drops
  notes or leaves gaps.

## Files

`lab.py` pipeline and commands · `music.py` score reading and metrics · `out/` everything generated (ignored by git):
`LATEST.md`, `SWEEP.md`, `ledger.jsonl` (one line per run, the history), `runs/`, `cache/`, `data/`.
`train.py` model search · `night.py` overnight runner · `spikes/` design experiments · `results/` saved run logs.

## Not built

An MCP server. For batch work a script costs fewer credits than MCP tools, whose definitions are loaded into every
session. It becomes worth building to let a session edit a score that is open in MuseScore.
