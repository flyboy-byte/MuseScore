# Pitch / multi-singer engines for this machine (2026-12-24)

Checked on Logan's Arch box. Goal: a published pitch or multi-singer method that can run locally and might hear four gospel-quartet lines better than the current Basic Pitch ONNX + numpy part model. Do not use Cantoria. Do not paste published lyrics. Do not edit engine files. Do not install torch. Do not download anything over 200 MB.

Vocal stem: `tools/audio2shapenote/lab/out/audio-import-run/vocals.wav`  
Duration 158.27 s, 44.1 kHz stereo PCM. Disk 15 G free. Thread cap 4.

The current engine already turns the mix into overlapping note events, then assigns four parts. A 2026-12-24 spectrum audit on this stem (`LOOP.md`) found Basic Pitch's top-8 covering 95.5% of written pitches versus raw CQT top-8 at 68.7%. So a new method has to beat a polyphonic CNN on fused choir, not a blank slate.

## Already installed

| Tool | Status |
| --- | --- |
| engine venv | `tools/audio2shapenote/.venv`, Python 3.12.14. **basic-pitch 0.4.0**, librosa 1.0.1, onnxruntime 1.32.0, numpy, scipy, soundfile, pretty_midi, mir_eval. **No** torch, tensorflow, tflite_runtime, crepe, torchcrepe, essentia, omnizart, mt3, aubio, madmom. |
| Basic Pitch weights | Same ICASSP 2022 NMP, three formats: `nmp.onnx` 228 KB (what the engine runs), `nmp.tflite` 200 KB, TF `saved_model.pb` 1.1 MB. **Not a second architecture.** |
| vocal separator | `models/UVR-MDX-NET-Voc_FT.onnx` 64 MB. Instrument/vocal, not SATB. |
| part model | `models/part-model.npz` 127 KB, numpy. |
| librosa pitch | `librosa.pyin` (Mauch & Dixon 2014, monophonic) and `librosa.piptrack` (STFT peak picker, many peaks). Already used for the listen Bass check. |
| `.lyrics-venv` | faster-whisper + onnxruntime. **No** pitch packages. |
| system Python 3.14 | No crepe / essentia / omnizart / mt3 / torch / librosa / onnxruntime. |
| vamp-simple-host | Installed. Plugins: SDK examples only (amplitude, tempo, percussion, spectrum, centroid, zero-cross). **No** Melodia, pYIN, or Silvet. |
| praat, aubio, sonic-annotator, essentia | Missing. No `libaubio` / `libessentia`. |
| HuggingFace cache | faster-whisper-base and an NSFW detector. **No** CREPE, MT3, SPICE, or choir models. |
| other ONNX on disk | UVR vocal, Basic Pitch NMP, focusfence image nets, silero VAD. **No** CREPE / RMVPE / MT3 / SATB separator. |

## Candidates

| Engine | Run here without torch? | Size (stay ≤200 MB) | License | Four concurrent pitches? | Verdict |
| --- | --- | --- | --- | --- | --- |
| **Basic Pitch** (Spotify, Bittner et al. ICASSP 2022) | **Yes. Already in the engine.** ONNX via onnxruntime. | `nmp.onnx` **228 KB** | Apache-2.0 | Yes. Polyphonic note events. | Current method. 10 s slice (below) already returns several overlapping notes. |
| **librosa.piptrack** | **Yes. Already installed.** | none | ISC (librosa) | Many STFT peaks, not singer tracks. | Ran on the slice. Mean 6.8 peaks/frame. Same harmonic-fusion failure as the rejected CQT audit. |
| **librosa.pyin** | **Yes. Already installed.** | none | ISC; method Mauch & Dixon 2014 | **No. One F0.** | Ran on the slice. One pitch. Already rejected as a Bass lock. |
| **Essentia MultiPitchMelodia / MultiPitchKlapuri** | Yes, C++ wheel, no neural runtime. **Not installed.** | `essentia` cp312 manylinux **13.8 MB** (2.1b6.dev1389). Do **not** install `essentia-tensorflow` (291 MB). | **AGPL-3.0-only** (lab only; do not ship in GPL-3.0-only MuseScore) | **Yes, by design.** Melodia contours or Klapuri multi-F0. | **Recommend as the next trial.** Only no-torch multi-F0 that fits the cap. |
| **Cuesta et al. Late/Deep multi-F0** (ISMIR 2020, vocal ensembles) | **No.** Keras weights need TensorFlow. tensorflow-cpu 2.22 Linux wheel is **~294 MB**, over the cap. Original repo pins TF 1.15. | Weights `exp3multif0.pkl` **15.3 MB**. MIT code. | MIT (code); paper CC BY 4.0 | Yes. Trained on a cappella quartets. Scientifically the closest paper. | Best method on paper. **Blocked here** by TensorFlow size. No ONNX export on disk. Do not fetch TF. |
| **DeepSalience** (Bittner et al. ISMIR 2017) | **No.** Keras `.h5` + TensorFlow. | `multif0.h5` **1.67 MB** | MIT | Yes, general multi-F0 salience. Not choir-specific. | Tiny weights, still needs TF. Skip until an ONNX conversion exists. |
| **CREPE tiny/full ONNX** | Yes, onnxruntime + numpy. **Not on disk.** | tiny **2.0 MB**, full **89 MB** | MIT (Kim 2018 / torchcrepe / ONNX ports) | **No. One F0.** | Fine as a monophonic tuner. Will not hear four lines. Do not spend the trial on this. |
| **SPICE** (Google) | Needs TFLite or TF Hub. `tflite_runtime` is missing. | TFLite **8.73 MB** | TFLite variant Apache-2.0; some Hub cards CC BY-NC 4.0 | **No. Dominant pitch of one singer.** Authors warn it fails on polyphonic audio. | Skip. |
| **Omnizart vocal** | Package wants TensorFlow ≥2.5. A `vocal_semi@model.onnx` exists (109.5 MB) but the app is TF. | ONNX **109.5 MB**; TF wheel over cap | MIT | Melody (VOCANO), not SATB. | Skip under the TF rule. |
| **MT3** (Magenta) | JAX/T5X, not torch, but not installed. Official notebook: **not trained on singing.** | T5-small ~60–94 M params; checkpoints from GCS. tensorflow-cpu-class size. | Apache-2.0 code | Multi-*instrument*, not choir F0. | Skip. Wrong domain and too heavy. |
| **Silvet** (Benetos & Dixon; Vamp) | Host is here; **plugin is not.** | Linux x64 binary **1.65 MB** | GPL-2.0-or-later | Polyphonic notes from instrument templates. **No vocal templates.** Authors: poor on voices. | Cheap if wanted. Unlikely to beat Basic Pitch on this stem. |
| **Petermann et al. SATB C-U-Net** | **No. PyTorch.** | ~10 M params; Drive checkpoints. | Research release | Four SATB stems, then pitch-track each. | The right *kind* of method. Banned by the torch rule. BS-RoFormer ONNX is 310–641 MB, over cap, and is vocal/instrument not SATB. |

Cantoria is CC BY-NC. Do not download or train on it for shipped weights.

## Slice that was actually run

Window: **10–20 s** of `vocals.wav` (singing, RMS 0.196). Threads 4. No full-song reconversion. Temp file `slice-10s.wav`.

| Method | Time | More than one pitch? | Detail |
| --- | --- | --- | --- |
| librosa.piptrack | 1.01 s | **Yes** (peaks, not parts) | 862 frames. Mean 6.82 peaks, max 11. 100% of frames had ≥2 peaks, 97.7% had ≥4. Harmonic mush. |
| librosa.pyin | 0.53 s | **No** | 172/862 frames voiced. 5 unique MIDI bins across the slice. Simultaneous count is always 1. |
| Basic Pitch ONNX, `melodia_trick=False` | 0.19 s | **Yes** | 78 notes. Mean 2.13 overlapping notes, max 5. ≥2 notes on 60.1% of 20 ms frames, ≥4 on 22.8%. Example MIDI: t=1s `[42, 52, 61]`, t=9s `[47, 52, 56]`. |

None of crepe, torchcrepe, essentia, omnizart, mt3, or a second Basic Pitch-like ONNX was present, so those were not run.

## Recommended next trial

**Essentia `MultiPitchMelodia` (and, on the same wheel, `MultiPitchKlapuri`) on a 10 s slice of this vocal stem, in a throwaway lab venv, 4 threads.**

Why this, not CREPE or Cuesta:

1. It is a published **multi-F0** method (Salamon & Gómez 2012, plus Klapuri), not another monophonic tracker.
2. The cp312 Linux wheel is **13.8 MB**, no torch, no TensorFlow, under the 200 MB cap.
3. The engine Python is 3.12, which is the wheel that PyPI actually serves.
4. CREPE / SPICE / pyin return one F0. The slice already showed that.
5. Cuesta Late/Deep is the paper that matches gospel quartet audio, but TensorFlow is over the download cap. Leave it parked until someone publishes those 15 MB weights as ONNX.
6. AGPL-3.0-only: install beside the lab, never into the shipped engine venv, never into the AppImage.

Expectation, stated in advance: this stem is harmonically fused, and a CQT-peak method already lost to Basic Pitch. If Melodia returns four stable contours that cover the written lines better than Basic Pitch's overlapping notes, keep going. If it returns one melody plus octave ghosts, stop. Do not retune past that.

Install (lab only, not done in this survey):

```sh
cd <repo>/tools/audio2shapenote
python3 -m venv lab/out/audio-import-run/.pitch-venv
lab/out/audio-import-run/.pitch-venv/bin/pip install essentia==2.1b6.dev1389
# then MultiPitchMelodia on slice-10s.wav, AUDIO2SHAPENOTE_THREADS=4
```

Do not `pip install essentia-tensorflow`. Do not install torch. Do not fetch Cuesta until TensorFlow is allowed or an ONNX graph exists.
