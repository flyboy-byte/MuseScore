# Results log

Saved copies of long runs (everything else a run writes stays in `../out/`, which git ignores). Newest first.

Later note (2026-12-24): this log stops at 2026-11-28. The current song score, gates, and open gaps are in
`../../GAPS.md`. The engine now has a v2 decoder in `../../v2.py`.

## 2026-11-28 model on the real recording: sounds much better, rhythm not shared

`train.py listen FILE`, best three models averaged, against the current engine on the real men's song:

| measure | current engine | model | real hymns |
|---|---:|---:|---:|
| not a chord | 21.9 | 4.5 | 3.1 |
| outside the key | 4.9 | 1.6 | 0.9 |
| leaps of a 6th+ | 15.7 | 7.5 | 1.3 |
| all parts sounding | 58.8 | 91.2 | 99.1 |
| parts start together | 57.1 | 66.3 | 96.1 |
| notes | 813 | 1068 | |

Owner listened (audio only): "thats much better at least in audio." There is no answer key, and the decoder penalises
non-chords and off-key notes, so those two gains do not show the notes are right.

**Open: shared rhythm.** Page 1 of the score (the only page looked at) reads more evenly, but the four parts often
have different notes and rests. PROPOSED (Claude), not built: make the parts attack together. Take attack points from
all four parts per beat (for example where at least two parts, or a strong onset, agree), move or merge the other
parts' note starts to them, and keep a held note where a part has no new pitch. Do it in `spikes/listen.py`; check
that "parts start together" rises without the chord and leap numbers or the sound getting worse.

After that, adding the model to the app as an option would override the +10 gate: the owner's call, to be recorded with
the reason. The leap target in `../../DESIGN.md` (G2, under 5%) is not met either.

## 2026-11-28 model search (`train.py`): gate not passed

96 rounds, 6.1 h. Cantoria (singers never used for choosing), combined score:

| approach | notes found | notes correct | combined |
|---|---:|---:|---:|
| current engine | 60.7 | 59.4 | 59.9 |
| best model | 73.4 | 60.4 | 66.1 |
| best three averaged | 74.6 | 61.2 | 67.1 |

Gate was +10 over the current engine; got +7.1. Do not rerun the search to get past the gate:
each run looks at Cantoria again. The real men's recording was measured afterwards (section above).
The trained weights stay local (`../out/train/model.npz`); rebuild them with `train.py`.

Files: `2026-11-28-model-search.md` (report), `2026-11-28-model-search-trials.jsonl` (every round).

## 2026-11-28 overnight settings run (`night.py`): adopt nothing

74,601 jobs, 758 setting combinations. The best combination gained 4 points on held-out synthetic hymns and lost about
10 on real singers. `drop_slivers.min_len=0.22` and `onset=0.4` each gained under 1 point on real singers (3 songs).

File: `2026-11-28-overnight-settings.md`.

## Data credits

Choral Singing Dataset (Cuesta et al.), CC BY 4.0, zenodo.org/records/1286570: training and choosing.
Cantoria, CC BY-NC 4.0, zenodo.org/records/5878677: testing only, never in shipped weights.
