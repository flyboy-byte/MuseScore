#!/usr/bin/env python3
"""Put the tracked pitch class into the chord when Basic Pitch already hears it.

The written chord keeps the sung class on 114/148 beats. On 22 of the 34
misses a part can take that class without breaking order, chord, or leaps.
Earlier repairs inserted the strongest absent class, which is often not the
tracked class. This probe inserts the tracked class itself.

Does not edit the engine. Does not reconvert the MP3.
Parameters frozen before scoring: BP floor 0.25, in key, all four parts
sounding, weakest current Basic Pitch support moves first.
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
FLOOR = 0.25
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))
SR, HOP = 22050, 512


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def beat_class(pyin, beats, slot):
    beat = slot // 2
    if beat >= len(beats) - 1:
        return None
    a = int(round(beats[beat] * SR / HOP))
    b = int(round(beats[beat + 1] * SR / HOP))
    window = pyin[max(0, a):max(0, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return int(round(float(np.median(window)))) % 12


def repair(voices, note, times, beat_seconds, fifths, pyin):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(voices, slot) for slot in range(end)]
    moved = 0
    for slot, now in enumerate(grid):
        if any(m is None for m in now):
            continue
        pc = beat_class(pyin, beats, slot)
        if pc is None or pc not in scale:
            continue
        if any(int(m) % 12 == pc for m in now):
            continue
        t0 = at[min(slot, len(at) - 1)]
        t1 = at[min(slot + 1, len(at) - 1)]
        i, j = np.searchsorted(times, [t0, t1])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        heard = max((float(bp[m - 21]) for m in range(36, 84) if m % 12 == pc), default=0.0)
        if heard < FLOOR:
            continue
        order = sorted(range(4), key=lambda p: float(bp[int(now[p]) - 21]))
        placed = False
        for part in order:
            lo, hi = RANGES[part]
            options = [m for m in range(lo, hi + 1) if m % 12 == pc]
            if not options:
                continue
            cand = min(options, key=lambda m: abs(m - now[part]))
            trial = list(now)
            trial[part] = cand
            if not chord.satb(trial) or not v2.is_chord({int(m) % 12 for m in trial}):
                continue
            prev = grid[slot - 1] if slot else None
            nxt = grid[slot + 1] if slot + 1 < len(grid) else None
            if prev and prev[part] is not None and abs(cand - prev[part]) >= 8 and abs(now[part] - prev[part]) < 8:
                continue
            if nxt and nxt[part] is not None and abs(cand - nxt[part]) >= 8 and abs(now[part] - nxt[part]) < 8:
                continue
            grid[slot] = trial
            moved += 1
            placed = True
            break
        if not placed:
            continue
    return chord.rebuild(voices, grid), moved


def hymn_class_cover(voices, report, pyin):
    beats = np.asarray(report["beat_seconds"], float)
    hit = heard = 0
    for i in range(len(beats) - 1):
        pc = beat_class(pyin, beats, i * 2)
        if pc is None:
            continue
        heard += 1
        now = sounding(voices, i * 2)
        if any(m is not None and int(m) % 12 == pc for m in now):
            hit += 1
    return hit, heard


def main():
    before, after = [], []
    class_b = class_a = class_h = 0
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = chord.decode_cached(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        pyin = np.load(SONG / "dev-cache" / hymn["name"] / "pyin.npz")["midi"]
        fixed, moved = repair(base, note, times, report["beat_seconds"], report["sharps"], pyin)
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        bc, bh = hymn_class_cover(base, report, pyin)
        ac, _ = hymn_class_cover(fixed, report, pyin)
        class_b += bc
        class_a += ac
        class_h += bh
        before.append(b)
        after.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
              f"part {b['part_f1']:.1f}->{a['part_f1']:.1f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"leaps {b['leaps']}->{a['leaps']} class {bc}/{bh}->{ac}/{bh} moved {moved}", flush=True)
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(f"HOLDOUT frames {bm['frames']:.1f}->{am['frames']:.1f} part {bm['part_f1']:.1f}->{am['part_f1']:.1f} "
          f"clash {bm['clash']:.1f}->{am['clash']:.1f} leaps {bm['leaps']:.1f}->{am['leaps']:.1f} "
          f"class {class_b}/{class_h}->{class_a}/{class_h}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    base = chord.voices_from_json(report)
    pyin = np.load(SONG / "passed-studio.pyin.npz")["midi"]
    fixed, moved = repair(base, cache["note"], cache["times"], report["beat_seconds"], report["sharps"], pyin)
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = weak.bass_match(base, report["beat_seconds"])
    a_hit, _ = weak.bass_match(fixed, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(base, report)
    a_cls, _ = chord.class_cover(fixed, report)
    print(f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"class {b_cls}/{h_cls}->{a_cls}/{h_cls} bass {b_hit}/{heard}->{a_hit}/{heard} moved {moved}")
    frames_ok = am["frames"] >= 93.7
    clash_ok = a["clash"] <= 4.5
    leaps_ok = a["leaps"] <= b["leaps"]
    bass_ok = a_hit >= b_hit
    class_ok = a_cls > b_cls
    keep = frames_ok and clash_ok and leaps_ok and bass_ok and class_ok and a["leaps"] < b["leaps"]
    # leaps must fall to KEEP under the standing gate; equal is not enough
    print("VERDICT", "KEEP" if keep else "REJECT",
          f"frames_ok={frames_ok} clash_ok={clash_ok} leaps_fall={a['leaps'] < b['leaps']} "
          f"bass_ok={bass_ok} class_ok={class_ok}")


if __name__ == "__main__":
    main()
