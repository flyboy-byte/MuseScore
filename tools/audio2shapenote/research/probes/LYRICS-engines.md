# Lyric engines for this machine (2026-12-24)

Checked on Logan's Arch box. Goal: transcribe the isolated vocal stem, get word times, later place those words on notes. Do not paste published lyrics. Do not use Cantoria weights.

## Correction, 2026-12-24 19:15

The survey below was written before the weights finished downloading. It is stale on that point.

- `faster-whisper` base is fully on disk. The blob `~/.cache/huggingface/hub/blobs/0c/0c4d8d814973160f53608ff0aa1618a90abbce9ed632bbc54930475ba82ce973` is 145217532 bytes.
- The lyric environment decodes with ffmpeg, because its `av` reader rejects `metadata_errors`.
- Full-stem transcription wrote `words.json`: 218 words, language en, model base.
- Placement on the Lead wrote `passed-studio.lyrics.musicxml`. The ordered rule placed 202 of 218 words. The other 16 start while the Lead is silent or the next Lead note is more than a beat away; they are listed in `passed-studio.lyrics.unplaced.json`.
- The transcript is a draft. Sung words are harder than speech.

Vocal stem: `tools/audio2shapenote/lab/out/audio-import-run/vocals.wav`  
Duration 158.27 s, 44.1 kHz stereo PCM. First second is nearly silent (RMS 58); singing starts ~1 s.

Engine README already lists lyrics as missing. Checkout `tools/audio2shapenote/lyrics.py` (uncommitted, 2026-12-24 19:07) is a separate transcribe-then-apply tool that looks for `.lyrics-venv` and `faster-whisper`. That venv was created during this survey; the Whisper weights are not finished.

## Already installed

| Tool | Status |
| --- | --- |
| ffmpeg | `/usr/sbin/ffmpeg` n9.1. No `whisper` filter. |
| espeak / espeak-ng | `/usr/sbin/espeak-ng` 1.52.0 (aeneas TTS backend). |
| cmake, g++ | cmake 4.5.2, g++ 16.2.1 (enough to build whisper.cpp). |
| engine venv | `tools/audio2shapenote/.venv`: librosa 1.0.1, onnxruntime 1.32.0, basic_pitch. **No** whisper, faster_whisper, vosk, aeneas, torch. |
| `.lyrics-venv` | Created 2026-12-24 19:07. Python 3.12.14. **faster-whisper 1.2.1**, ctranslate2 4.9.5, onnxruntime 1.32.0. **No torch.** |
| whisper.cpp / whisper-cli | Missing. |
| openai-whisper CLI | Missing. System Python 3.14 has no whisper. |
| vosk binary / Python | Missing. |
| aeneas, MFA (`mfa`) | Missing. No conda/mamba. |
| piper | Missing. |
| Kdenlive scripts | Wrappers only: `/usr/share/kdenlive/scripts/whisper/` imports `openai-whisper` (needs torch). `/usr/share/kdenlive/scripts/vosk/` imports `vosk`. Neither package nor model is installed. |
| Tokalot | `~/.local/opt/Tokalot/` ships `libwhisper.so` (linux-x64) and Whisper.net. GUI app, no CLI, no ggml/gguf weights. |
| ASR models on disk | **None usable.** `~/.cache/huggingface/hub/models--Systran--faster-whisper-base` is 2.6 MB of tokenizer/config files plus a download lock. Full `base` is ~145 MB. No ggml, vosk, or Whisper ONNX files. |

Disk: 15 G free. Do not fetch anything over 400 MB. Do not install torch. Cap CPU at 4 threads.

## Engines compared

| Engine | Run here without torch? | Model size (stay ≤400 MB) | License | Word times | Singing / lyrics | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| **faster-whisper** | Yes (CTranslate2 + int8 CPU). Already in `.lyrics-venv`. | `tiny` ~75 MB, **`base` ~145 MB**, `small` ~466–484 MB (**over cap**) | MIT (code and OpenAI Whisper weights) | Yes, `word_timestamps=True` | Best of the no-torch options. Spoken WER is low; on songs WER can be ~50%+, but **timestamps still land on the vocal**. | **Recommend.** Matches `lyrics.py`. |
| **whisper.cpp** | Yes. Pure C++, no Python. Not installed. cmake/g++ present. | ggml-tiny 75 MiB, **ggml-base.en 142 MiB** (~388 MB RAM), ggml-small 466 MiB (over cap) | MIT | Yes: `-ml 1` or `-sow -dtw base.en -ojf` | Same Whisper family. CPU-only, easy to thread-cap. | Best zero-Python fallback. |
| openai-whisper | **No.** Needs torch. Kdenlive's requirements pin it plus triton. | same sizes, fp32 | MIT | Yes | Same model, slower and banned here by the torch rule. | Skip. |
| Vosk | Yes (Kaldi). Not installed. | small-en-us-0.15 **40 MB**; full 0.22 is 1.8 G (over cap) | Apache-2.0 (API and small model) | Yes, `SetWords(True)` | Weak on singing. Maintainer has treated music as out of scope. | Cheap trial only. |
| wav2vec2 CTC (ONNX) | Yes, on the engine's onnxruntime. Weights not present. | int8 base-960h ~95–122 MB | Apache-2.0 | Frame times (~20 ms); word times if you CTC-align | Trained on read speech. Useful as a **forced aligner after** a transcript exists. Greedy CTC as ASR on gospel vocals will be noisy. | Aligner, not first ASR. |
| Montreal Forced Aligner | CPU GMM-HMM can run without torch; SpeechBrain extras want torch. Needs conda. | english_mfa acoustic ~88 MB, CC BY 4.0 | MFA MIT; English model CC BY 4.0 | Phone and word times | Needs a **known transcript**. Trained on read speech, not singing. Heavy install. | After we have words. |
| aeneas | Yes. ffmpeg + espeak-ng already here. | No neural weights (MFCC + DTW + espeak) | **AGPL-3.0** | Word mode exists (`--presets-word`) | Author: audio is assumed spoken; **not suitable for song captioning**. Needs known text. AGPL is a problem if this ever ships. | Do not ship. |

Cantoria is CC BY-NC. Do not download or train on it for shipped weights.

## Recommended engine

**faster-whisper `base` on CPU int8**, in `tools/audio2shapenote/.lyrics-venv`, 4 threads.

Reasons:

1. No torch.
2. Native word start/end.
3. `base` is ~145 MB, under the 400 MB cap. Do not use `small`.
4. Already imported in this checkout's `lyrics.py`.
5. Engine venv stays clean (lyrics stay in `.lyrics-venv`).

If that venv is unwanted, **whisper.cpp + ggml-base.en.bin** (142 MiB) is the same model family with a C CLI.

Forced alignment (MFA, aeneas, wav2vec2 CTC) is a second pass: it needs text we transcribed from the audio, not published lyrics pasted into the repo.

## Exact command for this vocal stem

Do not run until `Systran/faster-whisper-base` is fully on disk (~145 MB, not the current 2.6 MB stub).

```sh
cd <repo>
export AUDIO2SHAPENOTE_THREADS=4
export OMP_NUM_THREADS=4
export OPENBLAS_NUM_THREADS=4
export MKL_NUM_THREADS=4

# 20 s mono 16 kHz slice; skip the silent first second
ffmpeg -y \
  -i tools/audio2shapenote/lab/out/audio-import-run/vocals.wav \
  -ss 1 -t 20 -ac 1 -ar 16000 \
  tools/audio2shapenote/lab/out/audio-import-run/vocals-20s.wav

tools/audio2shapenote/.lyrics-venv/bin/python - <<'PY'
import json, os
from pathlib import Path
from faster_whisper import WhisperModel

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
threads = int(os.environ["AUDIO2SHAPENOTE_THREADS"])
stem = Path("tools/audio2shapenote/lab/out/audio-import-run")
wav = stem / "vocals-20s.wav"
out = stem / "vocals-20s.words.json"
txt = stem / "vocals-20s.txt"

model = WhisperModel("base", device="cpu", compute_type="int8", cpu_threads=threads)
segments, info = model.transcribe(str(wav), language="en", word_timestamps=True, vad_filter=True)
words, lines = [], []
for seg in segments:
    lines.append(seg.text.strip())
    for w in seg.words or []:
        t = w.word.strip()
        if t:
            words.append({"text": t, "start": round(w.start, 3), "end": round(w.end, 3)})
text = " ".join(lines).strip()
out.write_text(json.dumps({
    "source": str(wav),
    "language": info.language,
    "model": "base",
    "text": text,
    "words": words,
}, indent=2) + "\n")
txt.write_text(text + "\n")
print(f"words {len(words)}")
print(text)
print(f"wrote {out}")
print(f"wrote {txt}")
PY
```

Times in that JSON are relative to the slice (add 1.0 s for stem time). For the full 2:38 stem, drop `-ss 1 -t 20` and point at `vocals.wav`.

whisper.cpp equivalent, after a local build and `ggml-base.en.bin`:

```sh
export AUDIO2SHAPENOTE_THREADS=4 OMP_NUM_THREADS=4
whisper-cli \
  -m models/ggml-base.en.bin \
  -f tools/audio2shapenote/lab/out/audio-import-run/vocals-20s.wav \
  -t 4 -l en -sow -ml 1 \
  -oj -of tools/audio2shapenote/lab/out/audio-import-run/vocals-20s
```

`-ml 1` emits one word per cue. `-sow -dtw base.en -ojf` is the better token-timed JSON if that build has DTW.

## This run

**No transcript.** faster-whisper is installed, but `base` weights are not. Running it would download ~145 MB and fight the existing Hugging Face lock. Task said not to download a model.

Blocker: no completed ASR model on disk.

Expected outputs once the command above is allowed:

- `tools/audio2shapenote/lab/out/audio-import-run/vocals-20s.wav`
- `tools/audio2shapenote/lab/out/audio-import-run/vocals-20s.words.json`
- `tools/audio2shapenote/lab/out/audio-import-run/vocals-20s.txt`
