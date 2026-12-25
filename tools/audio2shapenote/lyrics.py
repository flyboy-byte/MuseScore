#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Transcribe the words, then put them on the score.

    python3 lyrics.py vocals.wav -o words.json
    python3 lyrics.py --apply words.json score.musicxml --report score.json -o score.lyrics.musicxml

Transcription and note writing stay separate. This step only hears the words
and places each word on the Lead note that is sounding when the word starts.
When Lead is silent, the word goes on the highest part that is sounding.
"""
import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def lyrics_python():
    local = HERE / ".lyrics-venv" / "bin" / "python"
    if local.is_file():
        return local
    return None


def load_audio(path, sr=16000):
    """Decode with ffmpeg. The lyric environment's audio reader rejects some files."""
    import subprocess
    import numpy as np
    raw = subprocess.check_output(
        ["ffmpeg", "-nostdin", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
        stderr=subprocess.DEVNULL)
    return np.frombuffer(raw, np.float32)


def transcribe(wav, out, model_name="base"):
    py = lyrics_python()
    if py is None:
        raise SystemExit(
            "no lyric engine yet. Create tools/audio2shapenote/.lyrics-venv and install faster-whisper.")
    os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
    # Run inside the lyric environment so the note engine stays free of that install.
    if Path(sys.executable).resolve() != py.resolve():
        os.execv(str(py), [str(py), str(Path(__file__).resolve()), str(wav), "-o", str(out),
                           "--model", model_name])

    from faster_whisper import WhisperModel

    threads = int(os.environ.get("AUDIO2SHAPENOTE_THREADS", "4"))
    model = WhisperModel(model_name, device="cpu", compute_type="int8", cpu_threads=threads)
    segments, info = model.transcribe(load_audio(wav), word_timestamps=True, vad_filter=True)
    words = []
    lines = []
    for segment in segments:
        lines.append(segment.text.strip())
        for word in segment.words or []:
            text = word.word.strip()
            if text:
                words.append({"text": text, "start": round(word.start, 3), "end": round(word.end, 3)})
    payload = {
        "source": str(wav),
        "language": info.language,
        "model": model_name,
        "text": " ".join(lines).strip(),
        "words": words,
    }
    Path(out).write_text(json.dumps(payload, indent=2) + "\n")
    print(f"words     {len(words)}")
    print(f"language  {info.language}")
    print(payload["text"])
    print(f"wrote {out}")
    return 0


def beat_at(seconds, beat_seconds):
    if seconds <= beat_seconds[0]:
        return 0.0
    for i in range(len(beat_seconds) - 1):
        if beat_seconds[i] <= seconds < beat_seconds[i + 1]:
            span = beat_seconds[i + 1] - beat_seconds[i]
            frac = 0 if span <= 0 else (seconds - beat_seconds[i]) / span
            return i + frac
    return float(len(beat_seconds) - 1)


def part_spans(part):
    notes = [n for n in part.recurse().notes if n.isNote]
    spans = []
    for note in notes:
        # music21 offsets are quarter lengths from the start of the part, including pickup.
        start = float(note.getOffsetInHierarchy(part))
        spans.append((start, start + float(note.quarterLength), note))
    return spans


def note_at(spans, target):
    for start, end, note in spans:
        if start - 1e-6 <= target < end - 1e-6:
            return note
    # A rest: take the next note only if it begins within half a beat.
    for start, end, note in spans:
        if start + 1e-6 >= target and start - target <= 0.5:
            return note
    return None


def apply_words(words_path, musicxml, report_path, output, part_name):
    from music21 import converter

    words = json.loads(Path(words_path).read_text())["words"]
    report = json.loads(Path(report_path).read_text())
    beats = report["beat_seconds"]
    score = converter.parse(str(musicxml))
    by_name = {(p.partName or ""): p for p in score.parts}
    if part_name not in by_name:
        names = ", ".join(p.partName or "?" for p in score.parts)
        raise SystemExit(f"no part named {part_name}. Parts: {names}")

    # Lead carries the words. When Lead is silent, the syllable is still being
    # sung, so the word goes on the highest part that is sounding.
    order = [part_name] + [name for name in (report.get("voices") or []) if name != part_name]
    spans = {name: part_spans(by_name[name]) for name in order if name in by_name}
    if not spans.get(part_name):
        raise SystemExit(f"{part_name} has no notes")
    placed = 0
    moved = 0
    skipped = []
    where = {}
    for word in words:
        target = beat_at(float(word["start"]), beats)
        chosen = None
        chosen_part = None
        for name in order:
            if name not in spans:
                continue
            note = note_at(spans[name], target)
            if note is not None:
                chosen = note
                chosen_part = name
                break
        if chosen is None:
            skipped.append(word["text"])
            continue
        # Two words can start inside one short note. Keep both on that note
        # so the later words do not slide onto the next syllable.
        chosen.lyric = word["text"] if not chosen.lyric else f"{chosen.lyric} {word['text']}"
        placed += 1
        where[chosen_part] = where.get(chosen_part, 0) + 1
        if chosen_part != part_name:
            moved += 1
    score.write("musicxml", fp=str(output))
    print(f"placed    {placed} of {len(words)} words")
    for name in order:
        if name in where:
            print(f"  {name:10s} {where[name]}")
    if moved:
        print(f"moved     {moved} words off {part_name} where that part is silent")
    side = Path(output).with_suffix(".unplaced.json")
    if skipped:
        print(f"unplaced  {len(skipped)}  (no part is sounding, and the next entrance is later)")
        side.write_text(json.dumps({"part": part_name, "words": skipped}, indent=2) + "\n")
        print(f"wrote {side}")
    elif side.exists():
        side.unlink()
    print(f"wrote {output}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Transcribe lyrics, or apply a word list to a score")
    ap.add_argument("source", nargs="?", help="vocal audio, or words.json when applying")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--model", default="base")
    ap.add_argument("--apply", action="store_true", help="source is words.json and the next argument is MusicXML")
    ap.add_argument("musicxml", nargs="?")
    ap.add_argument("--report", help="conversion report with beat_seconds")
    ap.add_argument("--part", default="Lead")
    a = ap.parse_args(argv)

    if a.apply:
        if not a.source or not a.musicxml or not a.report:
            raise SystemExit("--apply needs words.json, MusicXML, and --report")
        return apply_words(a.source, a.musicxml, a.report, a.output, a.part)
    if not a.source:
        raise SystemExit("give a vocal recording")
    return transcribe(Path(a.source), Path(a.output), a.model)


if __name__ == "__main__":
    sys.exit(main())
