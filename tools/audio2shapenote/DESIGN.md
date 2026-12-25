# Engine v2: choose the four parts together

Status (2026-11-27): design, with feasibility experiments run, including on real singers.
Later note (2026-12-24): a joint four-part decoder is now in `v2.py`, and the app passes `--engine v2`.
The command-line default is `auto`: v2 when the part model is present. Sentences below that say classic stays the default are the 2026-11-27 proposal and the 2026-11-28 search note.
This file is still the 2026-11-27 design note. Current gaps are in `GAPS.md`.
Newest search result (2026-11-28): model search +7.1 on new singers, short of +10 (below, and
`lab/results/README.md`).
Author: Claude (every choice below is PROPOSED until Logan agrees). Owner's bar (2026-11-27): "Notes don't fly around
the scale. And they never make a complete off chord".

## Why the current engine cannot get there

It turns the neural model's output into separate note events, filters them with fixed thresholds, then deals the
survivors out to parts. A note lost at a threshold cannot come back, and nothing considers the chord.

The information is there before the thresholds: on the test hymns the true pitch is among the 9 strongest pitches of
its eighth-note slot 99.7–100% of the time.

## Evidence

Measure: share of each part's sounding time with the correct pitch. Synthetic men's-quartet audio, current engine told
the choir type and part count. Held-out = 8 hymns never used for training or tuning.

| Approach | quartet | rough | by part, top → bass (quartet) |
|---|---:|---:|---|
| Current engine | 50.1 | 49.6 | 67 / 33 / 27 / 73 |
| A. Joint decoder with hand-set rules | 69.5 | 68.3 | 81 / 52 / 52 / 93 |
| B. Small trained network + joint decoder | **87.9** | **85.4** | 98 / 76 / 80 / 98 |

- B's network: 124 other hymns, 368k examples, two layers of 128, about 30 s of training in numpy (6 min to prepare
  data), 254 KB. No GPU and no new dependency.
- Chord and key penalties cut non-chord time from about 3% to 1.6% with no loss of accuracy (B). Printed hymns: ~3%.
- Repeated notes are recoverable: the model's onset output separates a re-struck note from a held one with AUC 0.95.
- The inner two parts are the remaining weakness; they share a range and cross.

**What these numbers do not show**

1. **Timing was given.** The spikes used the true beat grid and the true key. The current engine estimated both
   (it got tempo and key right on tuning hymns), so the comparison favours the new approach somewhat.
2. **One synthetic voice.** Training and test audio come from the same synthesizer. On the real recording the network
   is unsure (mean probability about 0.5 on three parts), puts the two middle parts in unison 44% of the time and leaps
   11% of the time, against 3% for the rules decoder. Non-chord time there: network 4.1%, rules 3.3%, current 21.9%.
3. **No rests.** Both spikes force four sounding parts in every slot.
4. Only the men's voicing was tested, and no real recording with an answer key exists yet.

So: the joint approach is supported; **B working on real singers is not yet shown.**

Rerun: `lab/spikes/decode.py` (A), `lab/spikes/learn.py` (B), `lab/spikes/diag.py` (comparison), with the engine
`.venv`. The scripts are experiments, not engine code. The trained spike model is `lab/out/spike-model.npz`.

## Real singers (added 2026-11-27, supersedes the synthetic ranking above)

Data: Choral Singing Dataset (Cuesta et al., CC BY 4.0, zenodo.org/records/1286570): 3 pieces, mixed choir; 12
one-singer-per-part quartet mixes. Its MIDI lines up with the single-singer tracks (strongest pitch matches 71–93%).
No approach was given timing or key; all were told mixed choir and four parts. Recall = share of true part-time at the
right pitch; precision = share of the system's part-time that is right.

| Approach | recall | precision | combined | same, printed hymns synthetic* |
|---|---:|---:|---:|---:|
| Current engine | 54.7 | 58.9 | 56.5 | 64.4 |
| Rules decoder | 63.7 | 51.9 | 57.0 | 81.7 |
| Network, synthetic training only | 54.5 | 44.4 | **48.8** | 92.8 |
| Network, synthetic + real singing | 76.2 | 62.0 | **68.1** | – |

\* 8 held-out hymns, combined score; there the decoders were given timing and key.

- **Synthetic results do not transfer.** The network that led on synthetic audio is worse than the current engine on
  real singers, and the rules decoder only ties it.
- **A little real singing changes that:** trained on 8 mixes from two pieces and tested on the third, the network gains
  12 points combined over the current engine, 68 on each of the three pieces.
- Limits: the same sixteen singers appear in training and test pieces; three classical pieces; mixed voices, not a
  men's gospel quartet. A test with different singers is still needed.
- Precision is held down partly because the decoders cannot rest a part.
- The earlier tables report recall only, which favours decoders that always sound four parts.

**Do more songs help?** (held-out synthetic quartet hymns, network)

| training | same voice | unseen synthetic voice |
|---|---:|---:|
| 15 hymns | 82.6 | 79.4 |
| 31 hymns | 84.1 | 82.9 |
| 62 hymns | 85.9 | 83.8 |
| 124 hymns | 87.1 | 84.3 |
| 124 hymns + 160 Bach chorales | 86.5 | 83.8 |

More synthetic scores have stopped helping. The shortage is real singing with an answer key.

| Real-singing source | Licence | Size | Use |
|---|---|---|---|
| Choral Singing Dataset (downloaded) | CC BY 4.0 | 0.9 GB | train and test; credit required |
| Cantoría | CC BY-NC 4.0 | 0.9 GB | local test only (different singers) |
| Dagstuhl ChoirSet 1.2.2 | CC BY-NC-SA 4.0 | 5.1 GB | local test only |

PROPOSED (Claude): weights shipped in the fork are trained only on data whose licence allows redistribution, so the
non-commercial sets are never training data. Scripts: `lab/spikes/csd_data.py`, `csd_eval.py`, `curve.py`.

## New singers: gate G3 not met (2026-11-28)

Cantoría (CC BY-NC 4.0, test only), 14 recordings, setup fixed before the run: trained on synthetic hymns plus all of
the Choral Singing Dataset. Answer key from two automatic pitch trackers where they agree (75–84% of frames).
Script: `lab/spikes/cantoria_eval.py`.

| Approach | recall | precision | combined |
|---|---:|---:|---:|
| Current engine | 60.7 | 59.4 | 59.9 |
| Rules decoder | 70.1 | 46.4 | 55.4 |
| Network, synthetic only | 65.3 | 43.0 | 51.4 |
| Network, + other real singers | 75.2 | 49.9 | 59.5 |

- The +11.6 on the Choral Singing Dataset came from familiar singers. On new singers the network **ties** the current
  engine (better on most songs, much worse on a few).
- Real training data still carries over to new singers: +8 combined over synthetic-only.
- The network finds far more true notes (recall +14.5) but claims more false ones (precision −9.5). Likely cause,
  unverified: it cannot rest. Silence is the next thing to build; choose its threshold on the Choral Singing Dataset,
  not on Cantoría, which has now been looked at once.

## Design

```
audio → vocal isolation → activations ─┐
          │                            ├→ part scorer → joint decoder → notes → key / meter → MusicXML + report
          └→ beat clock → slot grid ───┘   (network or rules)
```

| Stage | What it does | Reuses |
|---|---|---|
| 1 Isolation | as now (`separate.py`) | unchanged |
| 2 Activations | Basic Pitch `note` and `onset` arrays, not its note events | same model |
| 3 Grid | one clock for the song, cut into eighth slots (16ths where onsets demand) | `Clock`, `choose_clock` |
| 4 Key | estimate from activations weighted over the song, before decoding | `pick_key` |
| 5 Part scorer | per slot: probability that each part sings each candidate pitch, or is silent | new, `parts.py` |
| 6 Decoder | Viterbi over four-note voicings: scorer + chord + key + smooth lines | new, `decode.py` |
| 7 Rhythm | join slots into notes; split where onset evidence says re-struck; parts share attacks unless evidence differs | new |
| 8 Meter, pickup | from where chords change and all parts attack together | replaces `estimate_meter` input |
| 9 Output | MusicXML with shapes as now; report adds a confidence per note | `build_score` |

Decisions inside it:

- **Two scorers behind one interface.** Rules (A) needs no training and is the fallback; the network (B) is used when
  its weights are present. Both feed the same decoder, so each can be measured alone.
- **Silence is a state** each part can be in, scored from total activation and the network's silence output, so solo
  lines and echo passages survive. This is untested and the first thing to build.
- **Chord rules are penalties, not bans.** A strong passing note can still win.
- **Confidence is kept.** Low-confidence notes are listed in the report (later: coloured in the score), so a person
  or a later session fixes the doubtful 10% instead of reading everything.
- **Unchanged outside:** same command line, same files, so the MuseScore importer needs no change. New flag
  `--engine classic|v2`, classic as default until the gates pass.

## Making B survive real singers

In order of expected value:

1. **Varied training audio:** several synthesizers and vowels, per-part timbre, room, noise, leftover instruments,
   pitch scoops, and slot edges jittered like a real beat grid. Male, mixed and 3-part voicings.
2. **Real multitrack singing with aligned notes** for training and, separately held back, for testing. Candidate:
   Dagstuhl ChoirSet (the engine README already uses one of its mixes). Licences and fit are **unchecked**.
3. Context across more slots (a small convolution over time) if the inner parts stay weak.
4. One-time hints from the user (key, which part has the tune, voicing) as inputs.

## Gates, fixed before building

| Gate | Must hold | Today |
|---|---|---|
| G1 | v2 with **estimated** timing and key, held-out synthetic quartet: ≥ 75% | 50% classic |
| G2 | real song: non-chord < 8%, leaps of a 6th+ < 5%, and Logan says it reads and sounds like a song | 21.9%, 15.7% |
| G3 | real singers never trained on: v2 beats classic by ≥ 10 points combined | **not met** (2026-11-28): −0.4, see below |

No claim about real recordings before G3. Held-out songs are never trained on. If neither A nor B passes G3, the
classic engine stays the default.

### Model search result (2026-11-28)

With a rest state and 96 rounds of search (`lab/train.py`), on Cantoria: current engine 59.9, best model 66.1, best
three averaged 67.1 (found 74.6 against 60.7, correct 61.2 against 59.4). **+7.1, so the +10 gate is not passed** and
the classic engine stays. PROPOSED (Claude), untested: learn chord and voice-leading patterns from public-domain hymn
scores in place of the hand-set penalties.

### Real recording with the searched model (2026-11-28)

Non-chord 4.5% (current 21.9%), leaps of a 6th+ 7.5% (15.7%), parts start together 66% (real hymns 96%). The owner
says it sounds much better; G2 is not met on leaps, and the score has not been judged by them. Next, PROPOSED (Claude):
shared rhythm across the four parts (`lab/results/README.md`).

## Build order

1. `decode.py` + rules scorer + silence state, behind `--engine v2`; score in the lab with estimated timing (G1).
2. Rhythm joining and re-struck notes; meter and pickup from the decoded chords. Check G2 and listen.
3. Add the real-singing test to the lab, plus a second set with different singers (G3 harness).
4. Training pipeline mixing synthetic and real singing; replace the knob sweep in `night.py` with it.
5. Make the network the scorer only if it passes G3; the real-singer results say rules alone will not.

Steps 1–2 are one focused session. Step 4 is where an overnight run pays off.
