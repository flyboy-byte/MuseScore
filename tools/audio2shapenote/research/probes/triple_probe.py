#!/usr/bin/env python3
"""Measure breaking a three-part unison. Two-part unisons stay. Does not edit the engine."""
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


def break_triples(path, sure, cands, prob, fifths):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    out = path.copy()
    kept = sure.copy()
    splits = 0
    for k in range(len(out)):
        counts = {}
        for midi in out[k]:
            counts[int(midi)] = counts.get(int(midi), 0) + 1
        triple = next((m for m, n in counts.items() if n >= 3), None)
        if triple is None:
            continue
        members = [i for i in range(4) if int(out[k, i]) == triple]
        weaker = min(members, key=lambda i: kept[k, i])
        order = np.argsort(prob[k, :, weaker])[::-1]
        for idx in order:
            midi = int(cands[k, idx])
            if midi == triple:
                continue
            trial = out[k].copy()
            trial[weaker] = midi
            if sum(int(p) == midi for p in trial) >= 3:
                continue
            pcs = {int(p) % 12 for p in trial}
            if not v2.is_chord(pcs):
                continue
            if any((int(p) % 12) not in scale for p in trial):
                continue
            out[k] = trial
            kept[k, weaker] = float(prob[k, idx, weaker])
            splits += 1
            break
    return out, kept, splits


def triple_slots(path):
    n = 0
    for row in path:
        counts = {}
        for midi in row:
            counts[int(midi)] = counts.get(int(midi), 0) + 1
        if any(v >= 3 for v in counts.values()):
            n += 1
    return n


def main():
    before_rows, after_rows = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        path, sure, cands, prob, edges, threshold, onset, times = uni.decode_full(
            note, onset, times, report["sharps"], report["beat_seconds"])
        base = uni.voices_from(path, sure, edges, threshold, onset, times, report["beat_seconds"])
        fixed, fixed_sure, splits = break_triples(path, sure, cands, prob, report["sharps"])
        moved = uni.voices_from(fixed, fixed_sure, edges, threshold, onset, times, report["beat_seconds"])
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(moved, report, truth)
        before_rows.append(b)
        after_rows.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
              f"clash {b['clash']:.1f}->{a['clash']:.1f} triples {triple_slots(path)}->{triple_slots(fixed)} "
              f"splits {splits}", flush=True)
    print("MEAN holdout")
    for label, rows in (("before", before_rows), ("after", after_rows)):
        print(f"  {label}: frames {np.mean([r['frames'] for r in rows]):.1f} "
              f"clash {np.mean([r['clash'] for r in rows]):.1f}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    path, sure, cands, prob, edges, threshold, onset, times = uni.decode_full(
        cache["note"], cache["onset"], cache["times"], report["sharps"], report["beat_seconds"])
    base = uni.voices_from(path, sure, edges, threshold, onset, times, report["beat_seconds"])
    fixed, fixed_sure, splits = break_triples(path, sure, cands, prob, report["sharps"])
    moved = uni.voices_from(fixed, fixed_sure, edges, threshold, onset, times, report["beat_seconds"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(moved, report)
    bhit, heard = weak.bass_match(base, report["beat_seconds"])
    ahit, _ = weak.bass_match(moved, report["beat_seconds"])
    print(f"SONG before: leaps {b['leaps']} clash {b['clash']:.1f} triples {triple_slots(path)} bass {bhit}/{heard}")
    print(f"SONG after:  leaps {a['leaps']} clash {a['clash']:.1f} triples {triple_slots(fixed)} "
          f"bass {ahit}/{heard} splits {splits}")


if __name__ == "__main__":
    main()
