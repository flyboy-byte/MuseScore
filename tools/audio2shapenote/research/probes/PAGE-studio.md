# Page check: studio score vs classic, Passed All Sorrow

Date: 2026-12-24. Written notes only. No reconversion, no engine run.

Scored with `lab/music.py` `parse_xml` + `plausibility`, the same measures as `lab.py score`.
Tied notes are merged, so note counts match the lab card. Printed hymns below are the 17 lab hymns.

Files:

- Classic: `lab/out/listen/current.musicxml` (813 notes after ties; same 855 written heads as `passed-all-sorrow.mscz`)
- Older lab model: `lab/out/listen/model.musicxml`
- Studio: `lab/out/audio-import-run/passed-studio.musicxml` (and `passed-studio.json`: 78 BPM, E major, 4/4, pickup 1, male quartet)

Page 1 is the MuseScore layout of `passed-studio.mscz`: pickup (measure 0) through measure 11.

## Measured card

| measure | classic | old model | studio | real hymns |
|---|---:|---:|---:|---:|
| not a chord % | 21.9 | 4.5 | 4.5 | 3.1 |
| outside the key % | 4.9 | 1.6 | 1.4 | 0.9 |
| leaps of a 6th+ % (lab, repeats count as moves) | 15.7 | 7.5 | 5.5 | 1.3 |
| all parts sounding % | 58.8 | 91.2 | 92.0 | 99.1 |
| parts start together % | 57.1 | 66.3 | 90.0 | 96.1 |
| notes (ties merged) | 813 | 1068 | 1205 | |

Studio is closer than classic on every card line. Shared attacks rose from 57.1 to 90.0. Clash stayed at the old model's 4.5.

The 5.5 leap figure is the lab percentage. Studio has 514 same-pitch neighbours out of 1199 consecutive moves, so repeats pull that percentage down. Real pitch-change leaps are counted next.

## Real leaps of a sixth or more

A real leap is a consecutive move in one part, gap of at most two quarters, where the pitch actually changes by 8 semitones or more.

| part | classic | old model | studio | studio share of pitch changes |
|---|---:|---:|---:|---:|
| Tenor | 41 | 8 | 7 | 4.6% |
| Lead | 11 | 5 | 9 | 5.4% |
| Baritone | 35 | 29 | 22 | 10.7% |
| Bass | 38 | 38 | 28 | 17.5% |
| all parts | 125 | 80 | 66 | 9.6% |

Studio real-leap count: 66. Same 66 pitches as the pre-rewrite v2 score. Sizes: 16 minor sixths, 8 major sixths, 7 minor sevenths, 1 major seventh, 18 octaves, 16 larger than an octave.

Worst studio leaps:

| part | measures | pitches | interval |
|---|---|---|---|
| Bass | 32 | A3 → D2 | 19 down |
| Bass | 39 | E2 → B3 | 19 up |
| Baritone | 32 | G#2 → C#4 | 17 up |
| Bass | 31–32 | E2 → A3 | 17 up |
| Baritone | 11 | C#4 → A2 | 16 down |
| Baritone | 33 | C#4 → A2 | 16 down |
| Baritone | 45 | C#4 → A2 | 16 down |
| Bass | 10 | E2 → G#3 | 16 up |
| Bass | 37 | E2 → G#3 | 16 up |
| Bass | 10 | A3 → F#2 | 15 down |
| Bass | 38 | A3 → F#2 | 15 down |
| Baritone | 17 | C#4 → B2 | 14 down |
| Baritone | 39 | C#4 → B2 | 14 down |
| Baritone | 10 | A3 → G#2 | 13 down |
| Baritone | 10–11 | G#2 → A3 | 13 up |
| Baritone | 32 | A3 → G#2 | 13 down |

Bass also writes the octave E2 ↔ E3 fourteen times. Lead's nine leaps are mostly G#3 ↔ E4.

## Unisons on the studio score

Time-weighted, while all four parts are sounding (178.5 quarters).

| pair | % of full time |
|---|---:|
| Tenor = Lead | 18.5 |
| Tenor = Baritone | 0.6 |
| Tenor = Bass | 0.0 |
| Lead = Baritone | 21.0 |
| Lead = Bass | 0.0 |
| Baritone = Bass | 11.5 |
| any pair unison | 48.7 |
| three parts on one pitch | 0.6 |

Classic on this song: every pair 0.0. Old model: Lead = Baritone 23.2, any pair 49.4. Printed hymns: inner parts equal about 0.8% of full time. Studio still parks Lead and Baritone on the same pitch about one fifth of the time.

## What page 1 still shows

Measures 0–11, 289 written notes:

- Eighth notes: 249 / 289 = 86.2%. Whole studio score: 1020 / 1224 = 83.3%. Classic page 1: 61.7%. Printed hymns: 25.8% eighths.
- Holds of a half or longer: 4. Lead m8 G#3 half; Baritone m8 E3 dotted half; Bass m4 B2 dotted half; Bass m8 E2 half tied. Tenor has none. Whole score: 24 half-or-longer notes.
- Leaps starting on page 1: 12. Tenor G#3 → E4 in m2–3 and again in m6. Baritone m9 C#3 → B3, m10 A3 → G#2, m10–11 G#2 → A3, m11 C#4 → A2, then G#2 → E3 into m12. Bass m7 E2 → C#3, m10 E2 → G#3 and A3 → F#2, m11 A2 → G3 and G3 → B2. Lead has none on this page.
- Unisons on page 1, full-ensemble time 41 quarters: Lead = Baritone 26.8%, Tenor = Lead 17.1%, Baritone = Bass 7.3%, any pair 50.0%.
- Bass writes E2 on 35 of 74 notes. Measures 1, 3, and 5 are almost only repeated E2 eighths, then F#2 G#2.
- Rests: Tenor and Lead drop out for a half rest in m8; Lead also rests in m10–11. Baritone and Bass stay in.
- No lyrics.

The four parts do attack together more often than on the classic page, and the opening systems no longer look like four unrelated sketches. The page is still a grid of beamed eighths, with the bass sitting on E2 and the inner parts doubling.

## Judgment

The studio score is closer to a quartet score than the classic score. Clash, key, shared attacks, and real leap counts all moved toward the printed hymns.

It does not yet look like a song. Page 1 is still an eighth-note transcription: few holds, Lead and Baritone on the same pitch about a quarter of the time, and bass and baritone still jumping an octave or more. A reader can follow four staves. A singer would not take this for a finished shape-note page.
