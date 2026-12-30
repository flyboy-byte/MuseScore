#!/usr/bin/env python3
"""Restore a pitch class the page already writes on both neighboring half-beats.

This does not follow pyin. A one-slot hole is filled from the neighboring
written MIDI when SATB order, the chord, and leaps survive. Frozen before
scoring. Does not edit the engine. Does not reconvert the MP3.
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

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def neighbor_hold(voices):
    ranges = ((55, 81), (50, 72), (43, 67), (36, 55))
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(voices, slot) for slot in range(end)]
    moved = 0

    def order_ok(trial):
        heard = [m for m in trial if m is not None]
        return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))

    for slot in range(1, end - 1):
        now = list(grid[slot])
        if all(m is None for m in now):
            continue
        prev, nxt = grid[slot - 1], grid[slot + 1]
        prev_cls = {}
        next_cls = set()
        for m in prev:
            if m is not None:
                prev_cls.setdefault(int(m) % 12, int(m))
        for m in nxt:
            if m is not None:
                next_cls.add(int(m) % 12)
        have = {int(m) % 12 for m in now if m is not None}
        holes = [pc for pc in prev_cls if pc in next_cls and pc not in have]
        if not holes:
            continue
        changed = False
        for pc in holes:
            want = prev_cls[pc]
            silent = [p for p in range(4) if now[p] is None]
            sounding_parts = [p for p in range(4) if now[p] is not None]
            # Prefer the part that held this class on the previous half-beat.
            holder = next((p for p in range(4) if prev[p] is not None and int(prev[p]) % 12 == pc), None)
            order = []
            if holder is not None:
                order.append(holder)
            order += [p for p in silent + sounding_parts if p not in order]
            placed = False
            for part in order:
                lo, hi = ranges[part]
                options = [m for m in range(lo, hi + 1) if m % 12 == pc]
                if not options:
                    continue
                cand = want if lo <= want <= hi else min(options, key=lambda m: abs(m - want))
                trial = list(now)
                trial[part] = cand
                heard = [m for m in trial if m is not None]
                if len(heard) < 2 or not order_ok(trial) or not v2.is_chord({int(m) % 12 for m in heard}):
                    continue
                if now[part] is not None:
                    if prev[part] is not None and abs(cand - prev[part]) >= 8 and abs(now[part] - prev[part]) < 8:
                        continue
                    if nxt[part] is not None and abs(cand - nxt[part]) >= 8 and abs(now[part] - nxt[part]) < 8:
                        continue
                else:
                    if prev[part] is not None and abs(cand - prev[part]) >= 8:
                        continue
                    if nxt[part] is not None and abs(cand - nxt[part]) >= 8:
                        continue
                now = trial
                placed = True
                break
            if placed:
                changed = True
        if changed:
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
        fixed, moved = neighbor_hold(base)
        hymn_moved += moved
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
              f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"leaps {b['leaps']}->{a['leaps']} moved {moved}", flush=True)
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
          f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f} moved {hymn_moved}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    base = chord.voices_from_json(report)
    fixed, moved = neighbor_hold(base)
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
