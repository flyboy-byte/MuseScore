#!/usr/bin/env python3
"""Write a missing class only when Basic Pitch and the part model agree.

The class is not taken from pyin. Basic Pitch must hear it at or above 0.35
and inside its top 4 classes, and one head must score that pitch at least
0.10 above the pitch already written. Chord, order, and leaps still have to
survive. Frozen before scoring. Does not edit the engine.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("MKL_NUM_THREADS", "4")

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import dev_leap_check as dev
import weak_leap_probe as weak
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import model_margin_probe as margin

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
BP_FLOOR = 0.35
RANK_MAX = 4
MODEL_MARGIN = 0.10


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def agree_cover(voices, note, times, beat_seconds, fifths, cands, prob):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    ranges = ((55, 81), (50, 72), (43, 67), (36, 55))
    beats = np.asarray(beat_seconds, float)
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(voices, slot) for slot in range(end)]
    moved = 0

    def order_ok(trial):
        heard = [m for m in trial if m is not None]
        return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))

    def head_prob(slot, head, midi):
        if slot >= len(cands) or midi not in list(cands[slot]):
            return 0.0
        return float(prob[slot, list(cands[slot]).index(midi), head])

    for beat in range(len(beats) - 1):
        slot = beat * 2
        if slot >= end:
            break
        now = list(grid[slot])
        if sum(m is not None for m in now) < 2:
            continue
        i, j = np.searchsorted(times, [beats[beat], beats[beat + 1]])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        best = {}
        for k, strength in enumerate(bp):
            p = (21 + k) % 12
            best[p] = max(best.get(p, 0.0), float(strength))
        ranked = [p for p, _ in sorted(best.items(), key=lambda kv: -kv[1])]
        have = {int(m) % 12 for m in now if m is not None}
        placed = False
        for rank, pc in enumerate(ranked[:RANK_MAX], start=1):
            if pc in have or pc not in scale or best.get(pc, 0.0) < BP_FLOOR:
                continue
            offers = []
            for head in range(4):
                if now[head] is None:
                    continue
                lo, hi = ranges[head]
                chosen_p = head_prob(slot, head, int(now[head]))
                for midi in range(lo, hi + 1):
                    if midi % 12 != pc:
                        continue
                    gain = head_prob(slot, head, midi) - chosen_p
                    if gain >= MODEL_MARGIN:
                        offers.append((gain, head, midi))
            offers.sort(reverse=True)
            for _gain, head, midi in offers:
                trial = list(now)
                trial[head] = midi
                heard = [m for m in trial if m is not None]
                if len(heard) < 2 or not order_ok(trial) or not v2.is_chord({int(m) % 12 for m in heard}):
                    continue
                prev = grid[slot - 1] if slot else None
                nxt = grid[slot + 1] if slot + 1 < len(grid) else None
                if prev and prev[head] is not None and abs(midi - prev[head]) >= 8 and abs(now[head] - prev[head]) < 8:
                    continue
                if nxt and nxt[head] is not None and abs(midi - nxt[head]) >= 8 and abs(now[head] - nxt[head]) < 8:
                    continue
                now = trial
                placed = True
                break
            if placed:
                break
        if placed:
            grid[slot] = now
            moved += 1

    out = []
    for part in range(4):
        notes = []
        for su, du, midi_n in voices[part]:
            start, cur = su, int(midi_n)
            for slot in range(su, su + du):
                want = int(grid[slot][part]) if slot < len(grid) and grid[slot][part] is not None else cur
                if want != cur:
                    if slot > start:
                        notes.append((start, slot - start, cur))
                    start, cur = slot, want
            notes.append((start, su + du - start, cur))
        covered = set()
        for su, du, _m in notes:
            covered.update(range(su, su + du))
        slot = 0
        while slot < len(grid):
            midi_n = grid[slot][part]
            if midi_n is None or slot in covered:
                slot += 1
                continue
            start = slot
            while slot < len(grid) and grid[slot][part] == midi_n and slot not in covered:
                slot += 1
            notes.append((start, slot - start, int(midi_n)))
        out.append(sorted(notes, key=lambda n: n[0]))
    return out, moved


def main():
    before, after = [], []
    hymn_moved = 0
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = rank3.decode_current(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        cands, prob = margin.model_tables(note, onset, times, report["sharps"], report["beat_seconds"])
        fixed, moved = agree_cover(base, note, times, report["beat_seconds"], report["sharps"], cands, prob)
        hymn_moved += moved
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
              f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} moved {moved}", flush=True)
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
          f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f} moved {hymn_moved}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    base = chord.voices_from_json(report)
    cands, prob = margin.model_tables(cache["note"], cache["onset"], cache["times"],
                                      report["sharps"], report["beat_seconds"])
    fixed, moved = agree_cover(base, cache["note"], cache["times"], report["beat_seconds"],
                               report["sharps"], cands, prob)
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = weak.bass_match(base, report["beat_seconds"])
    a_hit, _ = weak.bass_match(fixed, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(base, report)
    a_cls, _ = chord.class_cover(fixed, report)
    print(f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"Bass {b_hit}/{heard}->{a_hit}/{heard} class {b_cls}/{h_cls}->{a_cls}/{h_cls} moved {moved}")
    frames_hold = am["frames"] + 1e-9 >= 94.03 - 0.02 and am["frames"] >= 93.0
    keep = frames_hold and a["clash"] <= 4.5 and a["leaps"] <= b["leaps"] and a_hit >= b_hit and a_cls > b_cls
    print(f"GATES frames {am['frames']:.2f} clash {a['clash']} leaps {a['leaps']} "
          f"bass {a_hit} class {a_cls} KEEP={keep}")


if __name__ == "__main__":
    main()
