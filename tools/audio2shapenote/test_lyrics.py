#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Checks that transcribed words land on the score. No lyric model."""
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import lyrics

RUN = HERE / "lab" / "out" / "audio-import-run"
WORDS = RUN / "words.json"
XML = RUN / "passed-studio.musicxml"
REPORT = RUN / "passed-studio.json"


def main():
    for path in (WORDS, XML, REPORT):
        if not path.is_file():
            raise SystemExit(f"missing fixture {path}")
    words = json.loads(WORDS.read_text())["words"]
    assert len(words) == 218
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "lyrics.musicxml"
        code = lyrics.apply_words(WORDS, XML, REPORT, out, "Lead")
        if code != 0:
            raise SystemExit("lyric apply failed")
        from music21 import converter
        score = converter.parse(str(out))
        placed = 0
        by_part = {}
        for part in score.parts:
            name = part.partName or "?"
            count = 0
            for note in part.recurse().notes:
                if note.lyric:
                    count += len(note.lyric.split())
            by_part[name] = count
            placed += count
        assert placed == 218, placed
        assert by_part.get("Lead", 0) == 203, by_part
        assert by_part.get("Tenor", 0) + by_part.get("Baritone", 0) == 15, by_part
        assert not out.with_suffix(".unplaced.json").exists()
    print("test_lyrics: 218 words placed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
