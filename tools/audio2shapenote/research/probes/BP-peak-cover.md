# Basic Pitch peak cover on the 82.4% score

Date: 2026-12-24 22:11. Diagnosis only. This pass did not edit `v2.py`, `studio.py`, `adjust.py`, `lyrics.py`, `pipeline.py`, `audio2shapenote.py`, or `shape-note`. MP3 not reconverted. Nothing committed. Hymns not scored.

Score: `passed-studio.json`, identical to `passed-octave.json`. Voices: `explain_chord_probe.voices_from_json`. Pyin: `rank3_cover_probe.load_pyin` on `passed-studio.pyin.npz` (median 42.08, already MIDI). Listen chroma lag is not applied to pyin. Basic Pitch: `v2-cache.npz`, MIDI of bin k is 21+k. Vocal CQT: `vocals.cqt.npz`, bin 0 = MIDI 36. Half-beat windows come from JSON `beat_seconds`. Current decoder path remains `rank3_cover_probe.decode_current`, which ends with `follow_heard_bass_class`.

A peak is a local maximum of the half-beat mean Basic Pitch note curve. A peak is covered when some written pitch on that half-beat is within 1 semitone of the peak MIDI. Pyin class-in-chord is not a full match test: the tracker follows one line, usually Bass.

Rejected families were not remeasured: pyin leap hold, CLASS-15, CLASS-14, offbeat pull, broad other-part unison fallback, CLASS-far, two-part class rewrite, mixed-downbeat rewrite, attack-mode Bass rewrite, rank 2-3 class cover, chroma cover, loudest-CQT class cover, Lead-rest class fill, heard-source leap rewrite, Bass 41.5 A2 to E3.

Probe: `bp_peak_cover_diag.py`. Log: `bp-peak-cover-diag.log`. Listen remeasure: `bp-peak-cover.listen.txt`.

## Remeasured score

| | Remeasured |
|---|---:|
| Notes | 1199 |
| Whole-beat class | 122/148 |
| Bass match | 90/148 |
| Real leaps | 14 |
| Clash | 4.5 |
| Listen sung class in the written chord | 82.4% of 148 |

`listen.py` on the existing recording and `passed-studio.mp3` again reports lag -50, chroma 0.824, and 82.4%. Beat 39 writes `F#4 C#4 A3 D2`. The 26 whole-beat class misses are unchanged.

## Cover fractions

392 half-beats. A half-beat with no peak at the floor counts as covered.

| Floor | Half-beats fully covered | Fraction | Half-beats with at least one peak | Of those, fully covered | Missing half-beats | Missing peaks |
|---|---:|---:|---:|---:|---:|---:|
| 0.35 | 262/392 | **66.8%** | 359 | 229/359 (63.8%) | 130 | 149 |
| 0.45 | 323/392 | **82.4%** | 292 | 223/292 (76.4%) | 69 | 74 |

At 0.35, 50 of the 149 missing peaks are octave ghosts of a written class. Vocal CQT agrees with 97 of the 149. At 0.45, 19 of 74 missing peaks are octave ghosts, and CQT agrees with 43.

The rendered score can keep the tracked class inside the chord and still omit another singer's peak. That is why class-in-chord 82.4% does not mean the quartet matches.

## Worst 12 half-beats

Ranked by missing-peak count, then strongest missing Basic Pitch value. CQT agrees when the missing peak's half-beat CQT is at least the loudest written pitch, or louder than the nearest written pitch.

| Half | Time | Written SATB | Listen | Missing peaks | CQT agrees |
|---:|---:|---|---|---|---|
| 157 | 122.058 | E4 E4 B3 E2 | match | G#3 0.758; E5 0.568 | yes; yes |
| 71 | 55.904 | E4 E4 B3 E2 | match | G#3 0.691; E5 0.533 | yes; yes |
| 181 | 140.519 | E4 E4 B3 E2 | match | G#3 0.681; E5 0.522 | yes; yes |
| 102 | 79.750 | B3 G#3 E3 E3 | unheard | E2 0.556; B2 0.489 | no; no |
| 43.5 | 34.751 | E4 C#4 C#4 A2 | class miss | B2 0.415; G3 0.540 | yes; yes |
| 129.5 | 100.904 | E4 C#4 C#4 A2 | match | B2 0.421; G3 0.523 | yes; yes |
| 180.5 | 140.135 | E4 E4 B3 E2 | match | A3 0.520; E5 0.377 | yes; yes |
| 156.5 | 121.674 | E4 E4 B3 E2 | match | A3 0.520; E5 0.391 | yes; yes |
| 93 | 72.827 | G#3 G#3 B2 B2 | class miss | E2 0.456; E3 0.510 | no; no |
| 188.5 | 146.288 | E4 B3 B3 E3 | match | E2 0.488; A3 0.350 | no; no |
| 70.5 | 55.520 | E4 E4 B3 E2 | match | A3 0.487; E5 0.386 | yes; yes |
| 121 | 94.366 | G#4 C#4 C#4 E3 | match | A3 0.487; F#4 0.392 | yes; yes |

The repeated `E4 E4 B3 E2` halves write E and B while Basic Pitch and CQT also hear G#3 or A3, and often E5. Moving Baritone B3 onto G#3 uncovers B3, which Basic Pitch still hears at 0.53 to 0.71 on halves 71, 157, and 181. That rewrite is not a match.

Half 43.5 is a class miss. Bass A2 CQT is 3.031 and B2 CQT is 3.566. Pyin on that half is 44.98 A. Basic Pitch prefers B2 0.415 over A2 0.329, and CQT still hears A2. G3 is off-key. No one-part rewrite of that half keeps the heard A2 and writes both missing peaks.

## Where the missing peaks sit

Missing peaks do not cluster on class-miss beats. Most sit on beats the listen check already calls a match.

| Floor | Class-miss beats | Listen-match beats | Unheard beats |
|---|---|---|---|
| 0.35 | 19/52 halves, 22 peaks, CQT agrees 16 | **75/244 halves, 87 peaks, CQT agrees 57** | 36/96 halves, 40 peaks, CQT agrees 24 |
| 0.45 | 8/52 halves, 9 peaks, CQT agrees 6 | **44/244 halves, 47 peaks, CQT agrees 27** | 17/96 halves, 18 peaks, CQT agrees 10 |

At 0.35, 87 of 149 missing peaks (58%) are on listen-match beats, and 22 (15%) are on class-miss beats. The listen check can call a beat a match while another Basic Pitch peak is absent from the written chord.

## Candidate rewrite

Song gates for a freeze: clash <= 4.5, Bass >= 90/148, class >= 122/148, and real leaps do not rise unless the rewrite puts the class heard at the attack onto the page. Basic Pitch and vocal CQT must both prefer the missing peak. A rewrite that leaves Basic Pitch still preferring the written pitch is not a match. If CQT and Basic Pitch disagree, pyin alone is not the match.

99 one-part rewrites write a missing peak that Basic Pitch and CQT both prefer over the pitch being left. 65 of those keep the song gates. None is a match:

- Many move Bass off E2 or B2 while that written peak is still at or above 0.35, so the missing-peak count does not fall.
- Many lift a doubled part onto the missing peak while the other copy stays. That is the broad other-part unison fallback, and `give_missing_unison` already lifts a doubled part onto an in-key peak at or above 0.45.
- Off-key G3 peaks against written E and C# are real in Basic Pitch and CQT, and they stay off the E-major page.
- Half 49.5 and 135.5 Baritone E3 to G#3: Basic Pitch E3 is about 0.15, vocal CQT E3 is about 0.83. The two sources disagree, so pyin is not the match.
- Half 33.5 Lead C#4 to B3 is the cleanest remaining audio case: Basic Pitch 0.101 to 0.565, CQT 0.279 to 0.903. Class stays 122, Bass 90, leaps 14, clash 4.5. A one-slot rewrite that leaves those numbers unchanged is not frozen.
- Combined application of the looser gate survivors only raises 0.35 cover from 262/392 to 272/392 and leaves class 122/148.

No rewrite writes a missing peak that Basic Pitch and CQT both prefer, keeps the song gates, and is a match of the half-beat. Hymns were not scored.

## Verdict

**NO RULE.**

The current score still misses the recording. On 130 of 392 half-beats at least one Basic Pitch peak at or above 0.35 is more than 1 semitone from every written pitch. Those missing peaks sit mostly on beats the listen check already calls a match, so class-in-chord 122/148 is not a full quartet test. No candidate rewrite survived the match gates. The engine was not edited, and the MP3 was not reconverted.
