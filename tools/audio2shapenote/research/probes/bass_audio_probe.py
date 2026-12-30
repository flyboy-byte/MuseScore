#!/usr/bin/env python3
"""Measure replacing Bass with the lowest strong Basic Pitch tone.

The other three parts stay. A replacement is kept only when the four pitches
still make a chord. Does not edit the engine.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import dev_leap_check as dev
import unison_split_probe as uni
import weak_leap_probe as weak

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
FLOOR = 0.35


def lowest_strong(note, times, start, end, floor=FLOOR):
    i, j = np.searchsorted(times, [start, end])
    if j <= i:
        return None
    mean = note[i:j].mean(axis=0)
    strong = np.where(mean >= floor)[0]
    if len(strong) == 0:
        return None
    return int(strong[0] + 21)


def repair_bass(path, note, times, edges, fifths):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    out = path.copy()
    changed = 0
    for k in range(len(out)):
        low = lowest_strong(note, times, edges[k], edges[k + 1])
        if low is None or low == int(out[k, 3]):
            continue
        if low > int(out[k, 2]):
            continue
        trial = out[k].copy()
        trial[3] = low
        pcs = {int(p) % 12 for p in trial}
        if not v2.is_chord(pcs):
            continue
        if any((int(p) % 12) not in scale for p in trial):
            continue
        out[k] = trial
        changed += 1
    return out, changed


def main():
    before_rows, after_rows = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        path, sure, cands, prob, edges, threshold, onset, times = uni.decode_full(
            note, onset, times, report["sharps"], report["beat_seconds"])
        base = uni.voices_from(path, sure, edges, threshold, onset, times, report["beat_seconds"])
        fixed, changed = repair_bass(path, note, times, edges, report["sharps"])
        repaired = uni.voices_from(fixed, sure, edges, threshold, onset, times, report["beat_seconds"])
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(repaired, report, truth)
        before_rows.append(b)
        after_rows.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
              f"part {b['part_f1']:.1f}->{a['part_f1']:.1f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"changed {changed}", flush=True)
    print("MEAN holdout")
    for label, rows in (("before", before_rows), ("after", after_rows)):
        print(f"  {label}: frames {np.mean([r['frames'] for r in rows]):.1f} "
              f"part {np.mean([r['part_f1'] for r in rows]):.1f} "
              f"clash {np.mean([r['clash'] for r in rows]):.1f}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    path, sure, cands, prob, edges, threshold, onset, times = uni.decode_full(
        cache["note"], cache["onset"], cache["times"], report["sharps"], report["beat_seconds"])
    base = uni.voices_from(path, sure, edges, threshold, onset, times, report["beat_seconds"])
    fixed, changed = repair_bass(path, cache["note"], cache["times"], edges, report["sharps"])
    repaired = uni.voices_from(fixed, sure, edges, threshold, onset, times, report["beat_seconds"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(repaired, report)
    bhit, heard = weak.bass_match(base, report["beat_seconds"])
    ahit, _ = weak.bass_match(repaired, report["beat_seconds"])
    print(f"SONG before: leaps {b['leaps']} clash {b['clash']:.1f} bass {bhit}/{heard}")
    print(f"SONG after:  leaps {a['leaps']} clash {a['clash']:.1f} bass {ahit}/{heard} changed {changed}")


if __name__ == "__main__":
    main()
