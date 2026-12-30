#!/usr/bin/env python3
"""At a real leap only, keep the previous pitch or an octave of the destination
when that choice explains the CQT better. Non-leap slots stay put.

Does not edit the engine. Follow-on to the rejected whole-line Bass rewrite.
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
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))


def repair(voices, cqt, cqt_times, beat_seconds, fifths, note=None, times=None):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)

    def sounding(slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]

    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(slot) for slot in range(end)]
    moved = 0
    for slot in range(1, end):
        now, prev = list(grid[slot]), grid[slot - 1]
        if any(m is None for m in now) or any(m is None for m in prev):
            continue
        t0 = at[min(slot, len(at) - 1)]
        t1 = at[min(slot + 1, len(at) - 1)]
        a, b = np.searchsorted(cqt_times, [t0, t1])
        if b <= a:
            continue
        spec = cqt[:, a:b].mean(axis=1)
        changed = False
        for part in range(4):
            if abs(now[part] - prev[part]) < 8:
                continue
            lo, hi = RANGES[part]
            cands = []
            for cand in (prev[part], now[part], now[part] - 12, now[part] + 12):
                cand = int(cand)
                if cand in cands or not lo <= cand <= hi or (cand % 12) not in scale:
                    continue
                cands.append(cand)
            best, best_score = now[part], None
            for cand in cands:
                trial = list(now)
                trial[part] = cand
                if not chord.satb(trial) or not v2.is_chord({m % 12 for m in trial}):
                    continue
                score = chord.explain(spec, trial)
                if cand == now[part]:
                    score += 0.01
                if note is not None and cand != now[part]:
                    i, j = np.searchsorted(times, [t0, t1])
                    bp = note[i:max(j, i + 1)].mean(axis=0)
                    if float(bp[cand - 21]) + 1e-6 < float(bp[now[part] - 21]):
                        continue
                if best_score is None or score > best_score:
                    best, best_score = cand, score
            if best != now[part]:
                now[part] = best
                changed = True
        if changed:
            grid[slot] = now
            moved += 1
    return chord.rebuild(voices, grid), moved


def main():
    before, after = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = chord.decode_cached(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        cqt_z = np.load(SONG / "dev-cache" / hymn["name"] / "cqt.npz")
        fixed, moved = repair(base, cqt_z["cqt"], cqt_z["times"], report["beat_seconds"], report["sharps"],
                              note, times)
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
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    cache = np.load(SONG / "v2-cache.npz")
    base = chord.voices_from_json(report)
    fixed, moved = repair(base, cqt_z["cqt"], cqt_z["times"], report["beat_seconds"], report["sharps"],
                          cache["note"], cache["times"])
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
