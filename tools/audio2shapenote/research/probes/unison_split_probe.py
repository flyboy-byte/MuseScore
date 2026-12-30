#!/usr/bin/env python3
"""Measure splitting a Lead/Baritone unison when another candidate still chords.

Does not change the engine. Held-out hymns decide whether the split stays.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import music
import v2
import dev_leap_check as dev
import weak_leap_probe as weak

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent


def decode_full(note, onset, times, fifths, beat_seconds):
    edges = list(np.arange(0, times[-1], v2.SLOT))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), fifths)
    net, threshold, smooth = v2.load_net(v2.find_model())
    prob = v2.predict(net, x).reshape(-1, v2.TOP, 4)
    weights = {**v2.WEIGHTS, "move": smooth, "leap": v2.WEIGHTS["leap"]}
    path = v2.viterbi(prob, cands, fifths, weights)
    sure = np.array([[prob[k, list(cands[k]).index(path[k, i]), i] for i in range(4)]
                     for k in range(len(path))])
    return path, sure, cands, prob, edges, threshold, onset, times


def split_unisons(path, sure, cands, prob, fifths):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    out = path.copy()
    kept = sure.copy()
    splits = 0
    for k in range(len(out)):
        if out[k, 1] != out[k, 2]:
            continue
        weaker = 1 if kept[k, 1] <= kept[k, 2] else 2
        order = np.argsort(prob[k, :, weaker])[::-1]
        for idx in order:
            midi = int(cands[k, idx])
            if midi == out[k, weaker]:
                continue
            trial = out[k].copy()
            trial[weaker] = midi
            pcs = {int(p) % 12 for p in trial}
            if not v2.is_chord(pcs):
                continue
            if any((int(p) % 12) not in scale for p in trial):
                continue
            if len(set(int(p) for p in trial)) < 4:
                continue
            out[k] = trial
            kept[k, weaker] = float(prob[k, idx, weaker])
            splits += 1
            break
    return out, kept, splits


def voices_from(path, sure, edges, threshold, onset, times, beat_seconds):
    notes = [(p, edges[k], edges[k + 1], int(path[k, p])) for k in range(len(path)) for p in range(4)]
    got = [n for n, q in zip(notes, sure.reshape(-1)) if q >= threshold]
    voices = v2.notes_to_grid(got, onset, times, beat_seconds, 2, 2)
    return v2.share_rhythm(voices, onset, times, beat_seconds, 2)


def unison_share(voices):
    end = max((su + du for v in voices for su, du, _ in v), default=0)
    both = same = 0
    lead = {s: m for su, du, m in voices[1] for s in range(su, su + du)}
    bari = {s: m for su, du, m in voices[2] for s in range(su, su + du)}
    tenor = {s: m for su, du, m in voices[0] for s in range(su, su + du)}
    bass = {s: m for su, du, m in voices[3] for s in range(su, su + du)}
    for s in range(end):
        if s in lead and s in bari and s in tenor and s in bass:
            both += 1
            if lead[s] == bari[s]:
                same += 1
    return 0.0 if both == 0 else 100 * same / both


def main():
    before_rows, after_rows = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        path, sure, cands, prob, edges, threshold, onset, times = decode_full(
            note, onset, times, report["sharps"], report["beat_seconds"])
        base = voices_from(path, sure, edges, threshold, onset, times, report["beat_seconds"])
        split, split_sure, nsplit = split_unisons(path, sure, cands, prob, report["sharps"])
        moved = voices_from(split, split_sure, edges, threshold, onset, times, report["beat_seconds"])
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(moved, report, truth)
        before_rows.append(b)
        after_rows.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
              f"part {b['part_f1']:.1f}->{a['part_f1']:.1f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"unison {unison_share(base):.1f}->{unison_share(moved):.1f} splits {nsplit}", flush=True)
    print("MEAN holdout")
    for label, rows in (("before", before_rows), ("after", after_rows)):
        print(f"  {label}: frames {np.mean([r['frames'] for r in rows]):.1f} "
              f"part {np.mean([r['part_f1'] for r in rows]):.1f} "
              f"clash {np.mean([r['clash'] for r in rows]):.1f}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    path, sure, cands, prob, edges, threshold, onset, times = decode_full(
        cache["note"], cache["onset"], cache["times"], report["sharps"], report["beat_seconds"])
    base = voices_from(path, sure, edges, threshold, onset, times, report["beat_seconds"])
    split, split_sure, nsplit = split_unisons(path, sure, cands, prob, report["sharps"])
    moved = voices_from(split, split_sure, edges, threshold, onset, times, report["beat_seconds"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(moved, report)
    bhit, heard = weak.bass_match(base, report["beat_seconds"])
    ahit, _ = weak.bass_match(moved, report["beat_seconds"])
    print(f"SONG before: leaps {b['leaps']} clash {b['clash']:.1f} unison {unison_share(base):.1f} "
          f"bass {bhit}/{heard}")
    print(f"SONG after:  leaps {a['leaps']} clash {a['clash']:.1f} unison {unison_share(moved):.1f} "
          f"bass {ahit}/{heard} splits {nsplit}")


if __name__ == "__main__":
    main()
