# Model search: finished 2026-11-28 15:16

96 rounds in 6.1 h (this session).

## The test that counts: Cantoria, new singers

| approach | notes found | notes correct | combined | vs current |
|---|---:|---:|---:|---:|
| current engine | 60.7 | 59.4 | 59.9 | +0.0 |
| best model | 73.4 | 60.4 | 66.1 | +6.2 |
| best three averaged | 74.6 | 61.2 | 67.1 | +7.1 |

**Gate (+10 over current): not passed (+7.1).**
Each rerun of this search looks at Cantoria again, which slowly weakens it as a test.

## Best settings on the Choral Singing Dataset (used for choosing, so optimistic)

| combined | without rests | found | correct | rest threshold | settings |
|---:|---:|---:|---:|---:|---|
| 72.91 | 70.41 | 76.45 | 70.26 | 0.1 | hidden=128 real_share=0.5 steps=10000 rate=0.0015 dropout=0.15 decay=0.001 voices=1 smooth=0.08 |
| 72.9 | 70.49 | 76.45 | 70.15 | 0.1 | hidden=64 real_share=0.35 steps=18000 rate=0.0015 dropout=0.3 decay=0.0001 voices=1 smooth=0.08 |
| 72.87 | 70.3 | 76.35 | 70.19 | 0.1 | hidden=64 real_share=0.35 steps=18000 rate=0.0015 dropout=0.3 decay=0.0001 voices=1 smooth=0.08 |
| 72.73 | 70.39 | 75.7 | 70.48 | 0.1 | hidden=64 real_share=0.35 steps=18000 rate=0.0015 dropout=0.3 decay=1e-05 voices=1 smooth=0.08 |
| 72.56 | 70.0 | 75.82 | 70.13 | 0.1 | hidden=256 real_share=0.5 steps=10000 rate=0.0015 dropout=0.15 decay=0.001 voices=1 smooth=0.08 |
| 72.5 | 69.91 | 76.11 | 69.73 | 0.1 | hidden=128 real_share=0.5 steps=18000 rate=0.0015 dropout=0.15 decay=0.001 voices=2 smooth=0.08 |
| 72.5 | 70.02 | 75.8 | 70.04 | 0.1 | hidden=128 real_share=0.5 steps=18000 rate=0.0015 dropout=0.15 decay=0.001 voices=1 smooth=0.08 |
| 72.46 | 70.02 | 75.83 | 69.88 | 0.1 | hidden=128 real_share=0.5 steps=18000 rate=0.0015 dropout=0.15 decay=0.001 voices=1 smooth=0.08 |
