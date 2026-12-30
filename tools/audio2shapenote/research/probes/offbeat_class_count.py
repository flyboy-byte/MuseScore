#!/usr/bin/env python3
"""Count class misses whose offbeat already writes the sung class."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import explain_chord_probe as chord
import rank3_cover_probe as rank3

SONG = Path(__file__).resolve().parent
NAMES = "C C# D D# E F F# G G# A A# B".split()
SR, HOP = 22050, 512


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def pcs(now):
    return {int(m) % 12 for m in now if m is not None}


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    scale = {(7 * report["sharps"] + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    miss = off_has = prev_has = both = in_key = 0
    rows = []
    for beat in range(len(beats) - 1):
        a = int(round(float(beats[beat]) * SR / HOP))
        b = int(round(float(beats[beat + 1]) * SR / HOP))
        window = midi[max(0, a):max(a + 1, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        pc = int(round(float(np.median(window)))) % 12
        slot = beat * 2
        if slot + 1 >= end:
            break
        down = sounding(voices, slot)
        off = sounding(voices, slot + 1)
        prev = sounding(voices, slot - 1) if slot else [None] * 4
        if pc in pcs(down):
            continue
        miss += 1
        keyed = pc in scale
        in_key += int(keyed)
        oh = pc in pcs(off)
        ph = pc in pcs(prev)
        off_has += int(oh)
        prev_has += int(ph)
        both += int(oh and ph)
        rows.append((beat, NAMES[pc], keyed, oh, ph, down, off, prev))
    print(f"misses {miss} in_key {in_key} offbeat_has {off_has} prev_has {prev_has} both {both}")
    for beat, name, keyed, oh, ph, down, off, prev in rows:
        if oh or ph:
            def fmt(now):
                return " ".join("-" if m is None else f"{NAMES[int(m)%12]}{int(m)//12-1}" for m in now)
            print(
                f"beat {beat:3d} {name} key {int(keyed)} off {int(oh)} prev {int(ph)} "
                f"down[{fmt(down)}] off[{fmt(off)}] prev[{fmt(prev)}]"
            )


if __name__ == "__main__":
    main()
