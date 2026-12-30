# Multi-pitch / choral transcription model search

Date: 2026-12-24. Lab only. Engine `v2.py` was not edited. The shipped engine venv was not changed. Nothing was committed.

Already tried and not rerun: Essentia MultiPitchMelodia and MultiPitchKlapuri; PawCT `pawct-base`; PagCT; band-pass Basic Pitch; raw CQT peaks. Basic Pitch remains the current pitch front end.

Cantoria is CC BY-NC and was not used to train anything. No AGPL tool was added.

## Verdict list

| Candidate | License (code / weights) | Verdict |
| --- | --- | --- |
| Cuesta Late/Deep multif0 | MIT / MIT, weights in the repo, 15.3 MB | **CONTINUE** after the 10–20 s slice; full-song lab measurement is the next step |
| Cuesta VOAS voice assignment | MIT / MIT, 2.5–5.6 MB | **STOP** — needs a salience map; not run on this slice |
| Cuesta U-Net-Harm streaming | no license / weights not in the repo | **STOP** |
| DeepSalience multif0 | MIT / MIT, `multif0.h5` 1.7 MB | **STOP** — mixed-instrument salience, not choir-trained; Cuesta is the choir model from the same family |
| Timbre-Trap | MIT / weights downloadable, 11.4 MB, weight license not stated separately | **STOP** — trained on URMP instruments, not four singers |
| Yu & Duan NoteTranscription | no license / no weights published | **STOP** |
| M0TET | MIT / CC BY-NC 4.0, ~78 MB | **STOP** — weights not redistributable; trained on Cantoria |
| VESPA | MIT / CC BY-NC 4.0 | **STOP** — separator built on M0TET; same weight license |
| Schramm PLCA + HMM | project page 404; no public weights found | **STOP** |
| MT3 | Apache-2.0 / checkpoint license not separately stated; PyTorch port ~176 MB | **STOP** — multi-instrument, not four choir parts; CPU path is the JAX/T5 stack |
| YourMT3+ | GPL-3.0 code / Apache-2.0 tag on HF, checkpoint ~536 MB | **STOP** — over 200 MB |
| MuScriptor small | MIT / CC BY-NC 4.0, 412 MB | **STOP** — over 200 MB and non-commercial weights |
| Omnizart vocal | MIT / checkpoints on GitHub releases, vocal model ~109 MB | **STOP** — monophonic vocal melody |
| jckuan A-Cappella-Transcription | no license | **STOP** — Basic Pitch plus band-pass, already tried |
| choir-solfa | MIT | **STOP** — Basic Pitch front end, not a new multi-pitch model |
| PawCT / PagCT | Apache-2.0 / MIT checkpoints | **STOP** — already tried 2026-12-24 |

No candidate is proposed for the engine. Cuesta Late/Deep stays lab-only.

## Search notes

### Cuesta Late/Deep multif0 — tried

- Paper: Cuesta, McFee, Gómez, “Multiple F0 Estimation in Vocal Ensembles using Convolutional Neural Networks,” ISMIR 2020. https://archives.ismir.net/ismir2020/paper/000254.pdf
- Code: https://github.com/helenacuesta/multif0-estimation-polyvocals
- Code license: MIT. Weights license: MIT, same repo. `models/exp3multif0.pkl` is 15,253,760 bytes and downloads from GitHub.
- Training data named in the paper: Choral Singing Dataset, Dagstuhl ChoirSet, ESMUC Choir Dataset, Bach Chorales, Barbershop Quartets, remixed one singer per part, with pitch shift and reverb. Cantoria is not in that list.
- Dataset licenses, checked 2026-12-24: Dagstuhl ChoirSet CC BY-NC-SA 4.0; ESMUC CC BY-NC 4.0; CSD Zenodo record 2649950 lists CC BY-NC 4.0. The lab README credits a later CSD record, zenodo.org/records/1286570, as CC BY 4.0. The released weights themselves are MIT.
- Output: mixed F0 list per frame, not SATB note tracks.
- CPU: small CNN, hop 256 at 22.05 kHz. Published peak threshold 0.5 for `model3`.
- Lab use: MIT allows it. Shipping the weights is a separate question because several training sets are non-commercial.

### Cuesta VOAS

- Paper: Cuesta & Gómez, TISMIR 2022. https://github.com/helenacuesta/voas-vocal-quartets
- MIT code and MIT weights `voas_cnn.h5` (2.5 MB) and `voas_clstm.h5` (5.6 MB).
- Input is a polyphonic salience map. Output is four SATB contours. Trained on the synthetic SSCS set built from public-domain scores.
- Not run. The published front end is Late/Deep, and that slice already covered the written notes worse than Basic Pitch.

### Cuesta U-Net-Harm

- https://github.com/helenacuesta/multipitch-streaming-vocals
- Would output four pitch contours. Repo has no license. README says the models are not in the repo and points at an external download. Weights were not treated as available.

### DeepSalience

- Bittner et al., ISMIR 2017. https://github.com/rabitt/ismir2017-deepsalience
- MIT. `predict/weights/multif0.h5` is 1,674,736 bytes. Published multif0 peak threshold 0.3.
- Trained on MedleyDB plus pop multitracks. Output is a mixed pitch list. CPU-feasible, weights redistributable, lab use allowed. Not choir-specific. Not run, because the choir retrain of this family was the slice trial.

### Timbre-Trap

- Cwitkowitz et al., ICASSP 2024. https://github.com/sony/timbre-trap
- Code MIT. Weights `tt-orig.pt` 11.4 MB on the Hugging Face space `cwitkowitz/timbre-trap`. No separate weight license found.
- Trained on URMP. Output is pitch salience / multi-pitch, not SATB notes. CPU-feasible. Not run.

### Yu & Duan NoteTranscription

- ISMIR 2024. https://github.com/ella-granger/NoteTranscription
- Repo has no license file. No checkpoint in the tree. Training set YouChorale also has no license file. Output would be a merged note sequence. Cannot download weights. Lab trial not possible.

### M0TET

- Koh & Dong, arXiv:2612.08680. https://github.com/Junst/M0TET
- Code MIT. Weights https://huggingface.co/solbon1212/m0tet CC BY-NC 4.0. `linear/model.safetensors` is part of a 78,176,412-byte F32 checkpoint.
- Trained on jaCappella, ACappellaSet, Cantoria, a Korean ensemble set, and solo voices. Cantoria is in the training list.
- Output: up to 5 F0 tracks, not SATB names. 19.5M parameters, CPU possible.
- Non-commercial weights are not redistributable for a shipped engine. Not run.

### VESPA

- arXiv:2612.13907. https://github.com/Junst/VESPA
- Code MIT. Separation-head weights CC BY-NC 4.0. Depends on M0TET. Outputs per-singer audio and F0. Same license stop as M0TET.

### Schramm, McLeod, Steedman, Benetos

- ISMIR 2017 / Applied Sciences 2017. PLCA multi-pitch plus HMM voice assignment. Outputs SATB pitches.
- Supporting page `http://inf.ufrgs.br/~rschramm/projects/music/musingers` returned 404 on 2026-12-24. No GitHub weights found.

### MT3, YourMT3+, MuScriptor

- MT3: https://github.com/magenta/mt3 Apache-2.0. Multi-instrument note events. PyTorch ports are listed at about 176 MB. Not a four-singer model. Not run.
- YourMT3+: code GPL-3.0. Main checkpoint about 536 MB, over the 200 MB cap. YouChorale note F1 in the PawCT table is far below PagCT.
- MuScriptor small: 102,968,832 F32 parameters, `model.safetensors` 411,888,600 bytes. Weights CC BY-NC 4.0 and gated. Over 200 MB.

### Omnizart, jckuan, choir-solfa

- Omnizart vocal writes one vocal melody. MIT. Not four simultaneous singers.
- jckuan/A-Cappella-Transcription has no license and runs Basic Pitch on band-passed ranges. That front end was already stopped.
- d-beloved/choir-solfa is MIT and also hears notes with Basic Pitch.

## Slice trial: Cuesta Late/Deep

Stop rule written before the run: `MULTIF0-stop-rule.md`. Followed exactly. Threshold 0.5 was not retuned.

- Slice: `slice-10s.wav`, 10–20 s of `vocals.wav`. The file was already present. The MP3 was not reconverted.
- Weights: `.multif0/exp3multif0.pkl`, published `model3`, 15,253,760 bytes, MIT. Keras 3 `load_weights` refused the `.pkl` name. h5py load into the rebuilt TF2 `model3` succeeded. All 100 checkpoint tensors matched the loaded layers.
- Lab venv: `.multif0-venv`, Python 3.12, TensorFlow CPU 2.22.1. Engine `.venv` was not used. Nothing was installed into `tools/audio2shapenote/.venv`.
- Features: published HCQT settings (22.05 kHz, hop 256, fmin 32.7 Hz, 6 octaves, 60 bins/octave, harmonics 1–5, log magnitude, phase difference), computed with librosa 1.0.1.
- Input layout: pumpp `HCQTPhaseDiff` returns `(frames, bins, harmonics)` = `(861, 360, 5)`. Published `predict_on_audio.py` then does `transpose(1, 2, 0)` and `transpose(0, 1, 3, 2)`, which yields `(1, 360, 861, 5)`. That is the tensor `model3` expects: saved `harm1` kernels are `(70, 3)` and `distribution` is `(360, 1)`, so axis 1 is frequency and axis 2 is time.
- Probe: `multif0_slice_trial.py`. Numbers: `multif0-slice.json`.
- Score: `passed-studio.json`, 83 written notes overlap 10–20 s.
- Cover is the duration-weighted share of written-note time, as the stop rule defines it. A written note is covered on a frame if any model F0 rounds to that MIDI. Basic Pitch covers a written note on a frame when that MIDI has activation >= 0.25.

The model writes a mixed pitch list. Simultaneous parts below means distinct rounded MIDI pitches in a frame.

| Check | Result |
| --- | ---: |
| Weights loaded | yes |
| Frames | 861 |
| Silent frames | 196 (22.8%) |
| Median pitches / frame | 3 |
| Frames with at least 3 pitches | 61.1% |
| Max pitches | 5 |
| Written-note cover | 53.8% |
| Basic Pitch cover, floor 0.25 | 61.5% |
| Extra frame-notes | 579 |
| Extra notes that are octave ghosts of Basic Pitch | 79 (13.6%) |

The two stop clauses did not fire: share of frames with at least 3 pitches is 0.611 (> 0.5), extra notes are not zero, and the octave-ghost rate is 0.136 (< 0.5). Cover of the written notes is recorded above and is not a stop clause.

**CONTINUE.** This is lab-only and is not shipped. Do not retune the 0.5 threshold. Do not put this model in the engine. The next step is a full-song lab measurement. The full song was not run.
