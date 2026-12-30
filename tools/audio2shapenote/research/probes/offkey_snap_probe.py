#!/usr/bin/env python3
"""Snap an out-of-key note to the nearest in-key pitch when the chord and leaps survive.

Does not edit the engine. The studio score has 17 notes outside E major.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import dev_leap_check as dev
import weak_leap_probe as weak
import explain_chord_probe as chord

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))


def repair(voices, fifths):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}

    def sounding(slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]

    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(slot) for slot in range(end)]
    moved = 0
    for slot, now in enumerate(grid):
        trial = list(now)
        changed = False
        for part, midi in enumerate(now):
            if midi is None or (midi % 12) in scale:
                continue
            lo, hi = RANGES[part]
            options = [cand for cand in range(lo, hi + 1) if cand % 12 in scale]
            if not options:
                continue
            cand = min(options, key=lambda item: (abs(item - midi), item))
            trial[part] = cand
            changed = True
        if not changed or any(m is None for m in trial):
            continue
        if not chord.satb(trial) or not v2.is_chord({m % 12 for m in trial}):
            continue
        prev = grid[slot - 1] if slot else None
        if prev and any(
            trial[p] != now[p] and prev[p] is not None
            and abs(trial[p] - prev[p]) >= 8 and abs(now[p] - prev[p]) < 8
            for p in range(4)
        ):
            continue
        grid[slot] = trial
        moved += 1
    return chord.rebuild(voices, grid), moved


def main():
    before, after = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = chord.decode_cached(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        fixed, moved = repair(base, report["sharps"])
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
              f"part {b['part_f1']:.1f}->{a['part_f1']:.1f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"leaps {b['leaps']}->{a['leaps']} moved {moved}", flush=True)
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(f"HOLDOUT frames {bm['frames']:.1f}->{am['frames']:.1f} part {bm['part_f1']:.1f}->{am['part_f1']:.1f} "
          f"clash {bm['clash']:.1f}->{am['clash']:.1f} leaps {bm['leaps']:.1f}->{am['leaps']:.1f}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    base = chord.voices_from_json(report)
    fixed, moved = repair(base, report["sharps"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = weak.bass_match(base, report["beat_seconds"])
    a_hit, _ = weak.bass_match(fixed, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(base, report)
    a_cls, _ = chord.class_cover(fixed, report)
    print(f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"class {b_cls}/{h_cls}->{a_cls}/{h_cls} bass {b_hit}/{heard}->{a_hit}/{heard} moved {moved}")
    ok = (am["frames"] + 1e-6 >= bm["frames"] and am["frames"] >= 93.0
          and a["clash"] <= 4.5 and a["leaps"] <= b["leaps"] and a_hit >= b_hit
          and (a["leaps"] < b["leaps"] or a_cls > b_cls))
    print("VERDICT", "KEEP" if ok else "REJECT")


if __name__ == "__main__":
    main()
