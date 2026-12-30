#!/usr/bin/env python3
"""Scan offbeat slots whose heard class is missing from the offbeat chord.

Diagnosis only. Does not edit the engine.
"""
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
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import class_downbeat_diag as diag

SONG = Path(__file__).resolve().parent
NAMES = diag.NAMES


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    note, times = cache["note"], cache["times"]
    beats = np.asarray(report["beat_seconds"], float)
    fifths = int(report["sharps"])
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    heard = miss = 0
    rows = []
    for beat in range(len(beats) - 1):
        off = diag.offbeat_median(midi, beats, beat)
        if off is None:
            continue
        heard += 1
        pc = int(round(off)) % 12
        slot = beat * 2 + 1
        now = diag.sounding(voices, slot)
        if pc in diag.pcs(now):
            continue
        miss += 1
        t0 = float(beats[beat])
        t1 = float(beats[beat + 1])
        mid = t0 + 0.5 * (t1 - t0)
        strength, midi_n = diag.bp_class(note, times, mid, t1, pc)
        rows.append((beat, off, pc, now, strength, midi_n, pc in scale))
    print(f"offbeat heard {heard} missing class {miss}", flush=True)
    for beat, off, pc, now, strength, midi_n, inkey in rows:
        print(
            f"OFF beat {beat} m.{diag.measure_of(beat, report.get('pickup', 1))} "
            f"off {off:.2f} {NAMES[pc]} SATB {diag.fmt_satb(now)} "
            f"halfBP {strength:.3f}@{diag.midi_name(midi_n)} inkey {inkey}",
            flush=True,
        )


if __name__ == "__main__":
    main()
