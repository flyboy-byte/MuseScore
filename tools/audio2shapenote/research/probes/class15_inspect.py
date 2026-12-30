#!/usr/bin/env python3
"""Inspect two-part leap-dropping class rewrites on beats 117, 146, and 170."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault(
    "TMPDIR",
    "<repo>/tools/audio2shapenote/lab/out/audio-import-run/.tmp",
)

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import weak_leap_probe as weak
import class15_diag as d

SONG = Path(__file__).resolve().parent


def notes_around(voices, part, slot, radius=6):
    rows = []
    for su, du, m in voices[part]:
        if su + du >= slot - radius and su <= slot + radius:
            rows.append(f"{d.midi_name(m)}@{su}+{du}")
    return " ".join(rows)


def apply_desc_whole(voices, beat, moves):
    """moves: list of (part, pitch) rewritten as whole notes or fills."""
    after = voices
    slot = beat * 2
    for part, pitch in moves:
        after, _kind = d.apply_part(after, part, slot, pitch, True)
    return after


def score(voices, report, midi, beats):
    hit, heard, misses = d.miss_beats(voices, midi, beats)
    bass, _ = weak.bass_match(voices, report["beat_seconds"])
    clash = weak.score_voices(voices, report)["clash"]
    leaps = weak.real_leaps(voices)
    notes = sum(len(v) for v in voices)
    return hit, heard, bass, clash, leaps, notes, [r["beat"] for r in misses]


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    print("base", score(voices, report, midi, beats))

    for beat in (117, 146, 170):
        slot = beat * 2
        print(f"\n=== beat {beat} slot {slot} ===")
        print("down", d.fmt_satb(d.sounding(voices, slot)))
        print("off ", d.fmt_satb(d.sounding(voices, slot + 1)))
        print("prev", d.fmt_satb(d.sounding(voices, slot - 1)))
        print("next2", d.fmt_satb(d.sounding(voices, slot + 2)))
        print("next3", d.fmt_satb(d.sounding(voices, slot + 3)))
        for p in range(4):
            print(d.PARTS[p], notes_around(voices, p, slot))
        sung = d.beat_median(midi, beats, beat)
        print("sung", None if sung is None else f"{sung:.2f}", d.NAMES[int(round(sung)) % 12])

    candidates = [
        (117, [(0, 64), (1, 59)], "T E4 L B3"),  # E4 B3
        (117, [(0, 64), (2, 47)], "T E4 Bari B2"),
        (117, [(0, 64), (3, 47)], "T E4 Bass B2"),
        (146, [(0, 68), (2, 49)], "T G#4 Bari C#3"),
        (146, [(0, 68), (2, 50)], "T G#4 Bari D3"),
        (146, [(0, 68), (2, 51)], "T G#4 Bari D#3"),
        (146, [(0, 68), (2, 52)], "T G#4 Bari E3"),
        (146, [(2, 49), (3, 44)], "Bari C#3 Bass G#2"),
        (146, [(2, 50), (3, 44)], "Bari D3 Bass G#2"),
        (146, [(2, 51), (3, 44)], "Bari D#3 Bass G#2"),
        (146, [(2, 52), (3, 44)], "Bari E3 Bass G#2"),
        (170, [(0, 68), (2, 49)], "T G#4 Bari C#3"),
        (170, [(1, 56), (2, 49)], "L G#3 Bari C#3"),
        (170, [(2, 49), (3, 44)], "Bari C#3 Bass G#2"),
        (170, [(0, 68), (2, 52)], "T G#4 Bari E3"),
        (170, [(1, 56), (2, 52)], "L G#3 Bari E3"),
        (170, [(2, 52), (3, 44)], "Bari E3 Bass G#2"),
    ]
    print("\n=== candidate scores ===")
    for beat, moves, label in candidates:
        after = apply_desc_whole(voices, beat, moves)
        slot = beat * 2
        hit, heard, bass, clash, leaps, notes, miss = score(after, report, midi, beats)
        print(
            f"beat {beat} {label} class {hit}/{heard} Bass {bass} clash {clash} "
            f"leaps {leaps} notes {notes} down[{d.fmt_satb(d.sounding(after, slot))}] "
            f"off[{d.fmt_satb(d.sounding(after, slot+1))}] miss117={int(117 in miss)} "
            f"miss146={int(146 in miss)} miss170={int(170 in miss)}"
        )
        # show rewritten part notes
        for part, pitch in moves:
            print("   ", d.PARTS[part], notes_around(after, part, slot))
        # legality of neighboring slots
        for s in range(slot - 1, slot + 4):
            now = d.sounding(after, s)
            print(f"    slot {s} [{d.fmt_satb(now)}] ok={int(d.slot_ok(now))}")

    # Also try whole-note Baritone rewrite on 146/170 to G#3 plus another part,
    # which the search may have skipped if whole-note G#3 is illegal.
    print("\n=== Baritone to G#3 plus partner, whole notes ===")
    for beat in (146, 170):
        slot = beat * 2
        now = d.sounding(voices, slot)
        for part, pitch in ((0, 68), (1, 56), (3, 44), (3, 56)):
            after = apply_desc_whole(voices, beat, [(2, 59), (part, pitch)])
            hit, heard, bass, clash, leaps, notes, miss = score(after, report, midi, beats)
            print(
                f"beat {beat} Bari G#3 + {d.PARTS[part]} {d.midi_name(pitch)} "
                f"class {hit} Bass {bass} clash {clash} leaps {leaps} "
                f"down[{d.fmt_satb(d.sounding(after, slot))}] "
                f"ok={int(d.slot_ok(d.sounding(after, slot)))}"
            )


if __name__ == "__main__":
    main()
