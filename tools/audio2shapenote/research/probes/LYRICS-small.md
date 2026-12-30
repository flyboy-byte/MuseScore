# Whisper small lyric trial

Date: 2026-12-24 21:41. Trial only. Default model stays `base`. `words.json` was not replaced. Engine files were not edited.

Command:

```sh
.lyrics-venv/bin/python lyrics.py lab/out/audio-import-run/vocals.wav \
  -o lab/out/audio-import-run/words-small.json --model small
```

The small weights downloaded to the Hugging Face cache (model.bin 462M). Transcription wrote 170 words. The base draft has 218 words. Both start at 0.78 s. Base ends at 146.62 s; small ends at 145.54 s.

Placement of the small draft on the current studio MusicXML: 170 of 170 words, 158 Lead, 9 Tenor, 3 Baritone. Output: `passed-studio.lyrics-small.musicxml`.

## What changed against the base draft

Small is closer on several phrases the base draft missed: it hears an older/darker opening world, later chorus lines with harm rather than heart, and a master phrase closer to the published wording. It still misses other published phrases, and it still hears heart in the first chorus.

Small also drops repeated chorus words. Base hears the title line four times in the first chorus, at 26.48, 28.08, 29.54, and 30.76 s. Small hears that line once, at 26.52 s. A score that places every sung repeat needs those words.

## Verdict

Not adopted. Small is not clearly better for placing words on the page, because the repeated chorus lines drop out. The shipped draft stays `words.json` from Whisper base. A later trial can rerun small with voice-activity filtering off, to see whether the repeats return.
