#!/usr/bin/env python3
"""Try a soft part-range penalty. Choose on tuning hymns, then read the real song."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import music
import v2
import dev_leap_check as dev

MIXED = [(59, 81), (53, 74), (48, 69), (40, 62)]
MALE = [(56, 74), (52, 70), (47, 66), (36, 58)]


def viterbi_range(prob, cands, fifths, w, ranges, beam=120):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    states, scores, backs = [], [], []
    for k in range(len(prob)):
        lp = np.log(prob[k] + 1e-5)
        best = [np.argsort(lp[:, i])[::-1][:5] for i in range(4)]
        grid = np.stack(np.meshgrid(*best, indexing="ij"), axis=-1).reshape(-1, 4)
        combos = cands[k][grid]
        em = sum(lp[grid[:, i], i] for i in range(4))
        mask = np.bitwise_or.reduce(1 << (combos % 12), axis=1)
        em = em - w["clash"] * ~v2.CHORD[mask] - w["offkey"] * np.isin(combos % 12, list(scale), invert=True).sum(1)
        if ranges and w.get("range", 0):
            outside = np.zeros(len(combos))
            for i, (lo, hi) in enumerate(ranges):
                outside += (combos[:, i] < lo) | (combos[:, i] > hi)
            em = em - w["range"] * outside
        keep = np.argsort(em)[::-1][:beam]
        combos, em = combos[keep], em[keep]
        if k:
            delta = np.abs(combos[:, None, :] - states[-1][None, :, :])
            cost = (w["move"] * np.minimum(delta, 12).sum(2)
                    + w["leap"] * (delta >= 8).sum(2))
            total = scores[-1][None, :] - cost
            b = total.argmax(1)
            em = em + total[np.arange(len(combos)), b]
            backs.append(b)
        states.append(combos)
        scores.append(em)
    path = [int(scores[-1].argmax())]
    for k in range(len(prob) - 1, 0, -1):
        path.append(int(backs[k - 1][path[-1]]))
    return np.array([states[k][i] for k, i in enumerate(path[::-1])])


def decode_range(note, onset, times, report, ranges, range_w):
    edges = list(np.arange(0, times[-1], v2.SLOT))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), report["sharps"])
    net, threshold, smooth = v2.load_net(v2.find_model())
    prob = v2.predict(net, x).reshape(-1, v2.TOP, 4)
    weights = {**v2.WEIGHTS, "move": smooth, "leap": v2.WEIGHTS["leap"], "range": range_w}
    path = viterbi_range(prob, cands, report["sharps"], weights, ranges)
    sure = np.array([[prob[k, list(cands[k]).index(path[k, i]), i] for i in range(4)]
                     for k in range(len(path))])
    notes = [(p, edges[k], edges[k + 1], int(path[k, p])) for k in range(len(path)) for p in range(4)]
    got = [n for n, q in zip(notes, sure.reshape(-1)) if q >= threshold]
    return v2.notes_to_grid(got, onset, times, report["beat_seconds"], 2, 2)


def hymn_mean(split, range_w):
    rows = []
    for hymn in [h for h in dev.HYMNS if h["split"] == split][:4 if split == "dev" else None]:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        voices = decode_range(note, onset, times, report, MIXED, range_w)
        got = dev.grid_seconds(voices, report["beat_seconds"])
        acc = music.accuracy(truth, got)
        parts = [[[su / 2, du / 2, m] for su, du, m in v] for v in voices]
        look = music.plausibility(parts, report["sharps"])
        rows.append((acc["frames"], acc["part_f1"], look["big_leap"], look["clash"]))
    return np.mean(rows, axis=0)


def real_song(range_w):
    here = Path(__file__).resolve().parent
    z = np.load(here / "v2-cache.npz")
    report = json.loads((here / "passed-v2.json").read_text())
    voices = decode_range(z["note"], z["onset"], z["times"], report, MALE, range_w)
    parts = [[[su / 2, du / 2, m] for su, du, m in v] for v in voices]
    return music.plausibility(parts, report["sharps"]), sum(len(p) for p in parts)


def main():
    print("tuning hymns, mixed ranges")
    for w in (0.0, 0.4, 0.8, 1.6):
        m = hymn_mean("dev", w)
        print(f"  range={w:.1f} frames={m[0]:5.1f} part_f1={m[1]:5.1f} leap%={m[2]:4.1f} clash={m[3]:4.1f}",
              flush=True)
    print("real song, male ranges")
    for w in (0.0, 0.4, 0.8, 1.6):
        look, n = real_song(w)
        print(f"  range={w:.1f} notes={n} clash={look['clash']} leap%={look['big_leap']} "
              f"full={look['all_parts']} together={look['together']}", flush=True)


if __name__ == "__main__":
    main()
