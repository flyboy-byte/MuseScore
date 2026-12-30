#!/usr/bin/env python3
"""Print slots around class-miss beats that have two-part leap-drop candidates."""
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
import weak_leap_probe as weak
import class15_diag as d

SONG = Path(__file__).resolve().parent


def show(voices, slots):
    for s in slots:
        now = d.sounding(voices, s)
        print(f"  slot {s:3d} beat {s/2:5.1f} [{d.fmt_satb(now)}] ok={int(d.slot_ok(now))}")


def rewrite_many(voices, items):
    after = voices
    for part, idx, pitch in items:
        after = d.rewrite_note(after, part, idx, pitch)
    return after


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    print("current slots 228-240")
    show(voices, range(228, 241))

    print("\nTenor note index at 234", d.note_at(voices[0], 234))
    print("Lead note index at 234", d.note_at(voices[1], 234))
    print("Baritone note index at 234", d.note_at(voices[2], 234))
    print("Bass note index at 234", d.note_at(voices[3], 234))

    t_idx, t_note = d.note_at(voices[0], 234)
    print("\n--- one-part whole Tenor -> B3 ---")
    after = d.rewrite_note(voices, 0, t_idx, 59)
    show(after, range(228, 241))
    print("leaps", weak.real_leaps(after), "legal", d.note_legal(voices, 0, t_idx, 59))

    print("\n--- one-part whole Tenor -> B4 ---")
    after = d.rewrite_note(voices, 0, t_idx, 71)
    show(after, range(228, 241))
    print("leaps", weak.real_leaps(after), "legal", d.note_legal(voices, 0, t_idx, 71))

    print("\n--- one-part whole Baritone -> B2 ---")
    b_idx, _ = d.note_at(voices[2], 234)
    after = d.rewrite_note(voices, 2, b_idx, 47)
    show(after, range(228, 241))
    print("leaps", weak.real_leaps(after), "legal", d.note_legal(voices, 2, b_idx, 47))

    print("\n--- two-part Tenor E4 Lead B3 ---")
    l_idx, _ = d.note_at(voices[1], 234)
    after = rewrite_many(voices, [(0, t_idx, 64), (1, l_idx, 59)])
    show(after, range(228, 241))
    print("leaps", weak.real_leaps(after))

    print("\n--- two-part Tenor E4 Baritone B2 ---")
    after = rewrite_many(voices, [(0, t_idx, 64), (2, b_idx, 47)])
    show(after, range(228, 241))
    print("leaps", weak.real_leaps(after))

    print("\n--- two-part Tenor E4 Bass B2 ---")
    s_idx, _ = d.note_at(voices[3], 234)
    after = rewrite_many(voices, [(0, t_idx, 64), (3, s_idx, 47)])
    show(after, range(228, 241))
    print("leaps", weak.real_leaps(after))

    print("\n--- two-part Tenor B3 Lead ? ---")
    # if Tenor can take B3, one-part would already work
    print("note_legal Tenor B3", d.note_legal(voices, 0, t_idx, 59))
    print("note_legal Tenor B4", d.note_legal(voices, 0, t_idx, 71))
    print("note_legal Tenor E4", d.note_legal(voices, 0, t_idx, 64))
    print("note_legal Lead B3", d.note_legal(voices, 1, l_idx, 59))
    print("note_legal Bari B2", d.note_legal(voices, 2, b_idx, 47))
    print("note_legal Bass B2", d.note_legal(voices, 3, s_idx, 47))

    # Why one_part_search missed leap drop: apply_part whole from slot 234
    print("\n--- apply_part whole Tenor B3 from slot 234 ---")
    after, kind = d.apply_part(voices, 0, 234, 59, True)
    print("kind", kind, "leaps", weak.real_leaps(after), "down", d.fmt_satb(d.sounding(after, 234)))
    show(after, range(228, 241))

    print("\ncurrent 146 slots 289-296")
    show(voices, range(289, 297))
    print("current 170 slots 337-344")
    show(voices, range(337, 345))


if __name__ == "__main__":
    main()
