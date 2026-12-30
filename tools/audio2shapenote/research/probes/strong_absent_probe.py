#!/usr/bin/env python3
"""Give a missing in-key class to the weakest part when Basic Pitch hears it strongly.

Does not edit the engine. Unlike the rejected doubled-part repair, the part that
moves does not have to be a unison. Unlike insert-only chroma cover, the class
comes from Basic Pitch, not CQT chroma, and the floor is 0.35.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import dev_leap_check as dev
import weak_leap_probe as weak
import explain_chord_probe as chord

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
FLOOR = 0.35
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))


def repair(voices, note, times, beat_seconds, fifths):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)

    def sounding(slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]

    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(slot) for slot in range(end)]
    moved = 0
    for slot, now in enumerate(grid):
        if any(m is None for m in now):
            continue
        t0, t1 = at[min(slot, len(at) - 1)], at[min(slot + 1, len(at) - 1)]
        i, j = np.searchsorted(times, [t0, t1])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        present = {int(m) % 12 for m in now}
        best = None
        for midi in range(36, 84):
            pc = midi % 12
            if pc not in scale or pc in present:
                continue
            strength = float(bp[midi - 21])
            if strength < FLOOR:
                continue
            if best is None or strength > best[0]:
                best = (strength, pc)
        if best is None:
            continue
        pc = best[1]
        weakest = min(range(4), key=lambda p: float(bp[int(now[p]) - 21]))
        lo, hi = RANGES[weakest]
        options = [midi for midi in range(lo, hi + 1) if midi % 12 == pc]
        if not options:
            continue
        cand = min(options, key=lambda midi: abs(midi - now[weakest]))
        trial = list(now)
        trial[weakest] = cand
        if not chord.satb(trial) or not v2.is_chord({m % 12 for m in trial}):
            continue
        prev = grid[slot - 1] if slot else None
        nxt = grid[slot + 1] if slot + 1 < len(grid) else None
        if prev and prev[weakest] is not None and abs(cand - prev[weakest]) >= 8 and abs(now[weakest] - prev[weakest]) < 8:
            continue
        if nxt and nxt[weakest] is not None and abs(cand - nxt[weakest]) >= 8 and abs(now[weakest] - nxt[weakest]) < 8:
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
        fixed, moved = repair(base, note, times, report["beat_seconds"], report["sharps"])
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
    cache = np.load(SONG / "v2-cache.npz")
    base = chord.voices_from_json(report)
    fixed, moved = repair(base, cache["note"], cache["times"], report["beat_seconds"], report["sharps"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = weak.bass_match(base, report["beat_seconds"])
    a_hit, _ = weak.bass_match(fixed, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(base, report)
    a_cls, _ = chord.class_cover(fixed, report)
    print(f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"class {b_cls}/{h_cls}->{a_cls}/{h_cls} bass {b_hit}/{heard}->{a_hit}/{heard} moved {moved}")
    ok = am["frames"] >= 93.0 and a["clash"] <= 4.5 and a["leaps"] < b["leaps"] and a_hit >= b_hit
    print("VERDICT", "KEEP" if ok else "REJECT")


if __name__ == "__main__":
    main()
