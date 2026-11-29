# Results log

Saved copies of long runs (everything else a run writes stays in `../out/`, which git ignores). Newest first.

## 2026-11-28 model search (`train.py`): gate not passed

96 rounds, 6.1 h. Cantoria (singers never used for choosing), combined score:

| approach | notes found | notes correct | combined |
|---|---:|---:|---:|
| current engine | 60.7 | 59.4 | 59.9 |
| best model | 73.4 | 60.4 | 66.1 |
| best three averaged | 74.6 | 61.2 | 67.1 |

Gate was +10 over the current engine; got +7.1. The engine is unchanged. Do not rerun the search to get past the gate:
each run looks at Cantoria again. Off-chord notes, leaps and a real men's recording were not measured with the model.
The trained weights stay local (`../out/train/model.npz`); rebuild them with `train.py`.

Files: `2026-11-28-model-search.md` (report), `2026-11-28-model-search-trials.jsonl` (every round).

## 2026-11-28 overnight settings run (`night.py`): adopt nothing

74,601 jobs, 758 setting combinations. The best combination gained 4 points on held-out synthetic hymns and lost about
10 on real singers. `drop_slivers.min_len=0.22` and `onset=0.4` each gained under 1 point on real singers (3 songs).

File: `2026-11-28-overnight-settings.md`.

## Data credits

Choral Singing Dataset (Cuesta et al.), CC BY 4.0, zenodo.org/records/1286570: training and choosing.
Cantoria, CC BY-NC 4.0, zenodo.org/records/5878677: testing only, never in shipped weights.
