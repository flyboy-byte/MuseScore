#!/usr/bin/env python3
"""Confirm the tuning-hymn leap choice on held-out hymns. Does not choose a new value."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import music
import dev_leap_check as dev

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]


def main():
    settings = [(0.8, 0.0), (3.2, 0.0)]
    totals = {s: [] for s in settings}
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, score = dev.truth_notes(hymn)
        print(f"{hymn['name']}: key engine {report['sharps']} truth {score['fifths']}", flush=True)
        for leap, octave in settings:
            voices = dev.decode(note, onset, times, report, leap, octave)
            got = dev.grid_seconds(voices, report["beat_seconds"])
            acc = music.accuracy(truth, got)
            parts = [[[su / 2, du / 2, m] for su, du, m in v] for v in voices]
            look = music.plausibility(parts, report["sharps"])
            totals[(leap, octave)].append((acc["frames"], acc["part_f1"], look["big_leap"], look["clash"]))
            print(f"  leap={leap:.1f} frames={acc['frames']:5.1f} part_f1={acc['part_f1']:5.1f} "
                  f"leap%={look['big_leap']:4.1f} clash={look['clash']:4.1f}", flush=True)
    print("MEAN on held-out hymns")
    for leap, octave in settings:
        m = np.mean(totals[(leap, octave)], axis=0)
        print(f"  leap={leap:.1f} frames={m[0]:5.1f} part_f1={m[1]:5.1f} leap%={m[2]:4.1f} clash={m[3]:4.1f}")


if __name__ == "__main__":
    main()
