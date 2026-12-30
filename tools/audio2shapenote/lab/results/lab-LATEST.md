# Shape-note lab: run 20261224-193317

Label: (none) · engine e7bf423ccbd4 · git c2798251+changes · options `default` · 284 s
Baseline: 20261127-175559 (baseline e45e3ec)

## Hymns, tuning set (known answers), 9 case(s), all %

| measure | now | vs baseline | vs previous | want |
|---|---:|---:|---:|---|
| right note, right part | 72.5 | +15.4 better | +10.4 better (3 shared) | high |
| right note, any part | 86.0 | +5.7 better | +4.9 better (3 shared) | high |
| time each part is correct | 75.4 | +23.5 better | +18.4 better (3 shared) | high |
| key right | 100.0 | same | same (3 shared) | high |
| meter right | 87.5 | same | same (3 shared) | high |
| tempo right | 100.0 | same | same (3 shared) | high |
| found all four parts | 77.8 | same | same (3 shared) | high |
| choir type right (mixed) | 44.4 | same | same (3 shared) | high |
| not a chord | 2.3 | -3.3 better | -1.8 better (3 shared) | low |
| outside the key | 1.1 | -0.5 better | -0.7 better (3 shared) | low |
| leaps of a 6th+ | 2.2 | -3.4 better | -2.3 better (3 shared) | low |
| all parts sounding | 92.2 | +43.8 better | +37.3 better (3 shared) | high |
| parts start together | 91.4 | +36.5 better | +28.8 better (3 shared) | high |

## Hymns, held-out set (never tune on these), 8 case(s), all %

| measure | now | vs baseline | vs previous | want |
|---|---:|---:|---:|---|
| right note, right part | 90.3 | +23.7 better | +14.3 better (3 shared) | high |
| right note, any part | 91.9 | +9.5 better | +5.2 better (3 shared) | high |
| time each part is correct | 94.0 | +34.2 better | +24.2 better (3 shared) | high |
| not a chord | 2.6 | -5.7 better | -6.6 better (3 shared) | low |

## Real recording (no answer key: looks only), 1 case(s), all %

| measure | now | vs baseline | vs previous | want |
|---|---:|---:|---:|---|
| not a chord | 4.5 | -17.4 better | - | low |
| outside the key | 1.3 | -3.6 better | - | low |
| leaps of a 6th+ | 2.2 | -13.5 better | - | low |
| all parts sounding | 90.3 | +31.5 better | - | high |
| parts start together | 89.9 | +32.8 better | - | high |

## Worst tuning-set cases

- the-comforter-has-come: 21.3% (tempo x1.0) → `python3 lab.py show the-comforter-has-come 1 9 14`
- blessed-assurance: 25.4% (tempo x1.0) → `python3 lab.py show blessed-assurance 9 17 3`
- christ-arose: 80.6% (tempo x0.999) → `python3 lab.py show christ-arose 17 7 19`

Hymn audio is synthetic singers, so real-recording accuracy will be lower than these numbers.
Outputs: `lab/out/cache/<folder>/`, folder per case in `lab/out/runs/20261224-193317.json`.
