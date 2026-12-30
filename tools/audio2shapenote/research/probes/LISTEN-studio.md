# Listen check: studio score vs Passed All Sorrow

Date: 2026-12-24. Current score is the 19:40 reconversion, 1197 notes. Listen re-run 20:04 uses beat-window chroma. The 18:32 numbers below are the older 1209-note score and are not the current result.

Current listen: key E major, lag -49, chroma 0.825, sung class in the written chord 78.4% of 148, Bass within 1.5 semitones 58.8%. Measure 19 window chroma on heard beats is 0.907. Measures 23 and 26 still miss the sung class completely. The score does not match the recording.

## Older 18:32 pass

Files:
- Recording: `Doyle Lawson & Quicksilver - Passed All Sorrow - (original Kbps).mp3` (158.27 s)
- Vocals: `vocals.wav` (158.27 s)
- Score audio: `passed-studio.mp3` (154.59 s)
- Score report: `passed-studio.json` (E major, 78 BPM, 4/4, pickup 1, Tenor/Lead/Baritone/Bass, 1209 notes)
- Listen tool: `tools/audio2shapenote/listen.py`

This is a measurement pass: `listen.py`, pyin on the vocal stem, vocal energy and chroma occupancy, spectrograms, and full-mix chroma against the score audio. It is not a headphone listen.

## Verdict

The studio page is in the same key as the recording and follows the same broad harmony after a 1.14 s lead-in offset. It is not a faithful transcription of the sung lines.

On the recording's own beat times, the monophonic tracker sits on a bass-range line. After the 18:32 reconversion that line matches the written Bass within 1.5 semitones on **57.4% of 148 heard beats**. The earlier 56.8% was the 18:05 score. On most misses the written Bass fundamental is louder in the vocal stem than the pitch this tracker followed, so the tracker is not a clean answer key. Median absolute error is **0.58 semitones**, but **26 beats miss by 10 or more semitones**, usually because the tracker is on E2 while the page writes E3, G#3, B3, or A3.

The recording looks and measures like a quartet singing together, with phrase breaths. Call-and-response is not supported. "The bass is the strongest tracked line" is supported. "The bass sings the lead while the others answer" is not supported by this audio.

`listen.py` was corrected on 2026-12-24 so vocal pitch is sampled on the recording beat times. The earlier 26.5% Bass match came from applying the score-audio chroma lag a second time. After the fix, the written Bass is within 1.5 semitones on **56.8%** of heard beats, and Bass is the closest part on **46.6%**.

## 1. `listen.py` after the timing fix

Command used the recording, `passed-studio.mp3`, `--report passed-studio.json`, and `--vocals vocals.wav`. Output: `passed-studio.listen.fixed.txt` and `passed-studio.listen.fixed.json`. Vocal pitch is sampled on `beat_seconds`. The **-49** frame lag is used only to line score-audio chroma up with the recording.

| Item | Measured |
|---|---|
| Recording key | E major |
| Score audio key | E major |
| Written key | E major |
| Alignment | lag **-49 frames**, chroma **0.827** |
| Sung pitch in the written chord | **77.0% of 148 heard beats** |
| Closest part, Tenor / Lead / Baritone / Bass | **0.0% / 2.7% / 11.5% / 48.0%** |
| Written part within 1.5 semitones | **0.0% / 2.7% / 14.9% / 57.4%** |
| Tracked pitch median | MIDI **40.5** |
| Closest part | Bass |

These now match the beat-aligned comparison in section 2. The score render starts at **0.023 s**. The recording's vocal energy starts at **1.184 s**. First written beat is **1.289 s**. Chroma lag **-49 frames** is **1.14 s**, which lines the score audio up with that lead-in. That lag stays on the chroma comparison. Full-mix chroma versus score audio has the same **-49** lag, chroma **0.818**.

## 2. Tracked vocal pitch vs written Bass

Method: pyin on `vocals.wav` (`fmin=70`, `fmax=700`, hop 512). For each beat, take the median voiced MIDI in `[beat_seconds[i], beat_seconds[i+1])`. Match if a Bass note is sounding and `|sung - written| <= 1.5` semitones. Octave errors count as misses. pyin follows one line, usually the strongest; it is not the whole quartet.

| Item | Measured |
|---|---|
| Heard beats | **148** of 196 beat spans |
| Bass match within 1.5 semitones | **84 / 148 = 56.8%** |
| Median / mean Bass distance | **0.58 / 3.68** semitones |
| Sung pitch class in the written chord | **77.0%** of 148 heard beats |
| Tenor / Lead / Baritone / Bass match | **0.0% / 2.7% / 16.2% / 56.8%** |
| Closest written part | Bass **111**, Baritone **31**, Lead **5**, none **1** |
| Heard-beat median sung MIDI | **40.5** (E2) |
| Sung within 1.5 of MIDI 40 | **68 / 148** |
| Written Bass is E2 | **57** heard beats |
| Misses of 10+ semitones | **26** |
| Correlation of sung MIDI vs written Bass MIDI | **0.173** |

Whole-track pyin, including silence: voiced fraction **0.535**, median MIDI **42.08**, p10 **39.98**, p90 **51.78**. The tracked line lives in bass range. Lead and Tenor medians on the page are MIDI **59** and **64**.

The 56.8% figure is pulled up by long E2 pedals that the page also writes as E2 (measures 3, 5, 7, 12, 13, 18, 34, 45, 46). The contour correlation stays low because the misses are large.

### Worst Bass measures

Times are recording seconds of the first heard beat in that measure.

| Measure | Time | Bass match | Heard | Sung | Written Bass |
|---|---|---|---|---|---|
| 19 | 58.21 s | 0% | 3 | E E E | B3 F#3 B2 |
| 26 | 81.29 s | 0% | 1 | E | G#3 |
| 27 | 82.83 s | 0% | 3 | E E E | F#2 A2 G#2 |
| 28 | 85.14 s | 0% | 4 | B E E E | E2 B2 E3 G#3 |
| 29 | 89.75 s | 0% | 2 | E E (MIDI 51.8, 51.9) | E2 E2 |
| 48 | 146.67 s | 0% | 3 | A E E | E3 E3 E3 |
| 1 | 4.37 s | 0% | 1 | E | F#2 |
| 2 | 5.13 s | 0% | 2 | F# C# | A2 E2 |
| 8 | 23.60 s | 0% | 3 | E F# B | B2 E2 G#2 |
| 23 | 71.29 s | 0% | 1 | F# | A2 |
| 30 | 91.29 s | 25% | 4 | B B C# E | E2 G#2 C#3 E3 |
| 20 | 60.52 s | 33.3% | 3 | E E A | E3 E2 E2 |
| 31 | 94.37 s | 33.3% | 3 | G# G# E | E3 B2 E2 |
| 40 | 122.06 s | 33.3% | 3 | E E E | G#3 E3 G#3 |
| 43 | 131.29 s | 33.3% | 3 | B G# E | A2 B2 E2 |
| 49 | 149.75 s | 33.3% | 3 | E G# G# | E2 E2 E2 |

**16 of 49** measures have Bass match below 50%. Recurring failure: the tracker holds E2 while the page lifts the Bass to E3, G#3, F#3, B3, or A3. Measure 29 is the opposite octave: the tracker jumps to E3 while the page stays on E2.

The fixed `listen.py` weak-measure list is about the sung pitch class missing from the written chord: m.1, 11, 27, 31, 43, 33, 14, 2, 17, 42. Measure 1 hears E while the page writes F#2, F#3, and F#4. That list is a chord check. The Bass-match table above is the line check.

## 3. Four parts together, or call and response?

Claim checked against the audio: the track is a cappella, the bass sings the lead, and the texture is call-and-response.

**A cappella: supported.** Full-mix RMS and vocal-stem RMS correlate at **0.991**, lag 0. The mix is essentially the vocal stem.

**Four parts together: supported.** Vocal energy is present from **1.18 s** to about **150 s**. Active vocal frames: **82.4%**. Gaps of 0.25 s or more are phrase breaths (0.26–0.79 s), one section break at **65.64 s lasting 1.76 s**, and the ending silence after **150.26 s**. Spectrograms from 0–40, 40–80, 80–120, and 120–end show stacked harmonics through the sung phrases, not a single line alternating with a group. On singing frames from 1.2–150 s, chroma occupancy is **>= 3 pitch classes on 76.6%** of frames and **<= 2 on 23.4%**. Low-occupancy stretches of 0.4 s or more are short (0.42–0.91 s) and usually still loud. Mean occupancy on active vocal frames: **3.85**. Mean harmonic peak count in 80–1000 Hz: **6.31**.

**Score simultaneous notes:** 4 parts on **176 / 196** beats (**89.8%**), 3+ parts on **96.4%**, 1 part on **0%**. The page writes a quartet texture almost throughout. That matches the recording's continuous stacked spectrum. It does not prove the written pitches are the sung pitches.

**Call-and-response: not supported.** There is no alternating pattern of a solo call and a tutti answer. Energy dips are breaths and one mid-song break. Occupancy does not drop to a single line for phrase-length stretches.

**Bass sings the lead: only the weaker half is supported.** pyin follows a bass-range line, and that line is closest to written Bass on 111 of 148 heard beats. The spectrogram still shows upper voices at the same times. A monophonic tracker locking onto the bass does not show that the other parts are answering.

## 4. Full-mix chroma vs score audio, per measure

Chroma is from the full recording, not the vocal stem. Score audio is shifted by the mix lag of **-49 frames**. Cosine similarity is averaged every 0.25 s inside each measure.

| Item | Lagged mix vs score | Unlagged |
|---|---|---|
| Mean | **0.817** | **0.738** |
| Median | **0.812** | **0.754** |
| Min / max | **0.706 / 0.917** | **0.603 / 0.851** |

Controls on the lagged full-song chroma: time-reversed score **0.700**, score rolled +1 s **0.741**, score pitch-shifted +1 semitone **0.550**. Alignment and key both matter. Absolute chroma stays high because both sides are E-major vocal harmony, so chroma is a coarse same-song check.

Measures that disagree most, lagged mix chroma below **0.78**:

| Measure | Time | Mix chroma |
|---|---|---|
| 33 | 100.52 s | **0.706** |
| 32 | 97.44 s | **0.737** |
| 11 | 32.83 s | **0.739** |
| 38 | 115.90 s | **0.772** |
| 44 | 134.37 s | **0.773** |
| 10 | 29.75 s | **0.775** |
| 13 | 38.98 s | **0.777** |
| 15 | 45.13 s | **0.777** |

Highest lagged measures: m.3 **0.917** at 8.21 s, m.25 **0.905** at 75.90 s, m.29 **0.896** at 88.21 s. Measure 29 can have high chroma and still miss the Bass by an octave.

Without the 1.14 s lag, the weakest mix-chroma measures are m.11 and m.32 at **0.603**, m.17 **0.616**, m.16 **0.619**.

## Same song?

Same key: yes, E major on the recording, the score audio, and the page.

Same recording, after lining up the score render: mix chroma median **0.812**, better than the time-reverse and +1 s controls, and far better than a 1-semitone pitch shift.

Same sung Bass line: only in part. **56.8%** of heard beats match within 1.5 semitones, contour correlation **0.173**, and 16 measures are below 50% Bass match. The page often writes a moving or octave-high Bass while the tracked line stays on E2.

Hymn-likeness of the page (clash 4.5%, together 90%) describes the writing. Those numbers are not a match to this recording.

The studio score is a four-part E-major page of this a cappella quartet recording. It is not close enough, beat by beat, to treat as the same sung song.

## Artifacts

- `passed-studio.listen.fixed.txt` / `.json` — `listen.py` after the timing fix
- `passed-studio.listen.rerun.txt` / `.json` — earlier `listen.py` rerun, before the timing fix
- `passed-studio.pyin.npz` — vocal pyin
- `passed-studio.analysis.json` — lagged analysis, texture, mix chroma
- `passed-studio.bass-correct.json` — Bass comparison on recording beat times
- `spec-vocals-*.png`, `spec-score-0-40.png`, `energy-occupancy.png`
