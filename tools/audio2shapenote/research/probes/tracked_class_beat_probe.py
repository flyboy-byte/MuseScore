#!/usr/bin/env python3
"""Beat-level tracked-class cover, including a silent part.

The half-beat repair missed most downbeat class misses because Basic Pitch
hears the tracked class across the beat, not always inside the downbeat
half. This probe reads Basic Pitch over the whole beat. If a part is silent
and the tracked class is in key and heard, that part may take the class.

Frozen before scoring: BP floor 0.25, in key, beat window, silent fill
allowed only when the new note keeps order and a chord.
Does not edit the engine. Does not reconvert the MP3.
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
import tracked_class_probe as baseprobe

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
FLOOR = 0.25
RANGES = baseprobe.RANGES


def order_ok(trial):
    sounding = [m for m in trial if m is not None]
    return all(sounding[i] >= sounding[i + 1] for i in range(len(sounding) - 1))


def repair(voices, note, times, beat_seconds, fifths, pyin):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [baseprobe.sounding(voices, slot) for slot in range(end)]
    moved = 0
    for slot, now in enumerate(grid):
        pc = baseprobe.beat_class(pyin, beats, slot)
        if pc is None or pc not in scale:
            continue
        if any(m is not None and int(m) % 12 == pc for m in now):
            continue
        beat = slot // 2
        if beat >= len(beats) - 1:
            continue
        i, j = np.searchsorted(times, [beats[beat], beats[beat + 1]])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        heard = max((float(bp[m - 21]) for m in range(36, 84) if m % 12 == pc), default=0.0)
        if heard < FLOOR:
            continue
        sounding_parts = [p for p in range(4) if now[p] is not None]
        silent_parts = [p for p in range(4) if now[p] is None]
        # Prefer a silent part, then the sounding part with the weakest support.
        silent_parts.sort()
        sounding_parts.sort(key=lambda p: float(bp[int(now[p]) - 21]))
        placed = False
        for part in silent_parts + sounding_parts:
            lo, hi = RANGES[part]
            options = [m for m in range(lo, hi + 1) if m % 12 == pc]
            if not options:
                continue
            anchor = now[part] if now[part] is not None else (lo + hi) // 2
            cand = min(options, key=lambda m: abs(m - anchor))
            trial = list(now)
            trial[part] = cand
            heard_now = [m for m in trial if m is not None]
            if len(heard_now) < 2:
                continue
            if not order_ok(trial) or not v2.is_chord({int(m) % 12 for m in heard_now}):
                continue
            prev = grid[slot - 1] if slot else None
            nxt = grid[slot + 1] if slot + 1 < len(grid) else None
            if now[part] is not None:
                if prev and prev[part] is not None and abs(cand - prev[part]) >= 8 and abs(now[part] - prev[part]) < 8:
                    continue
                if nxt and nxt[part] is not None and abs(cand - nxt[part]) >= 8 and abs(now[part] - nxt[part]) < 8:
                    continue
            else:
                if prev and prev[part] is not None and abs(cand - prev[part]) >= 8:
                    continue
                if nxt and nxt[part] is not None and abs(cand - nxt[part]) >= 8:
                    continue
            grid[slot] = trial
            moved += 1
            placed = True
            break
        if not placed:
            continue
    out = chord.rebuild(voices, grid)
    for part in range(4):
        covered = set()
        for su, du, _midi in out[part]:
            covered.update(range(su, su + du))
        extra = []
        slot = 0
        while slot < len(grid):
            midi = grid[slot][part]
            if midi is None or slot in covered:
                slot += 1
                continue
            start = slot
            while slot < len(grid) and grid[slot][part] == midi and slot not in covered:
                slot += 1
            extra.append((start, slot - start, int(midi)))
        if extra:
            out[part] = sorted(out[part] + extra, key=lambda n: n[0])
    return out, moved


def main():
    before, after = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        voices = chord.decode_cached(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        pyin = np.load(SONG / "dev-cache" / hymn["name"] / "pyin.npz")["midi"]
        fixed, moved = repair(voices, note, times, report["beat_seconds"], report["sharps"], pyin)
        b = weak.score_voices(voices, report, truth)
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
          f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    voices = chord.voices_from_json(report)
    pyin = np.load(SONG / "passed-studio.pyin.npz")["midi"]
    fixed, moved = repair(voices, cache["note"], cache["times"], report["beat_seconds"], report["sharps"], pyin)
    b = weak.score_voices(voices, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = weak.bass_match(voices, report["beat_seconds"])
    a_hit, _ = weak.bass_match(fixed, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(voices, report)
    a_cls, _ = chord.class_cover(fixed, report)
    print(f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"class {b_cls}/{h_cls}->{a_cls}/{h_cls} bass {b_hit}/{heard}->{a_hit}/{heard} "
          f"notes {b['notes']}->{a['notes']} moved {moved}")
    frames_ok = am["frames"] + 1e-9 >= bm["frames"] and am["frames"] >= 93.0
    clash_ok = a["clash"] <= 4.5
    leaps_ok = a["leaps"] < b["leaps"]
    bass_ok = a_hit >= b_hit
    class_ok = a_cls > b_cls
    keep = frames_ok and clash_ok and leaps_ok and bass_ok and class_ok
    print("VERDICT", "KEEP" if keep else "REJECT",
          f"frames_ok={frames_ok} clash_ok={clash_ok} leaps_fall={leaps_ok} "
          f"bass_ok={bass_ok} class_ok={class_ok}")


if __name__ == "__main__":
    main()
