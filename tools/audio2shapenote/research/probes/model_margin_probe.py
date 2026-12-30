#!/usr/bin/env python3
"""Let a head take a candidate the part model scores clearly higher.

On several class misses the model probability of the sung-class pitch beats
the pitch Viterbi wrote, and the chord and leap costs kept the lower pitch.
This probe switches a head when another candidate beats the chosen pitch by
0.15 and the chord, order, and leaps survive. It does not read pyin.
Frozen before scoring. Does not edit the engine.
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
MARGIN = 0.15


def model_tables(note, onset, times, fifths, beat_seconds):
    beats = np.asarray(beat_seconds, float)
    edges = list(np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), fifths)
    net, threshold, smooth = v2.load_net(v2.find_model())
    prob = v2.predict(net, x).reshape(-1, v2.TOP, 4)
    return cands, prob


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def apply_margin(voices, cands, prob, margin=MARGIN):
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(voices, slot) for slot in range(end)]
    moved = 0

    def order_ok(trial):
        heard = [m for m in trial if m is not None]
        return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))

    def head_prob(slot, head, midi):
        if midi is None or slot >= len(cands):
            return 0.0
        cand = list(cands[slot])
        if midi not in cand:
            return 0.0
        return float(prob[slot, cand.index(midi), head])

    for slot in range(min(end, len(cands))):
        now = list(grid[slot])
        if all(m is None for m in now):
            continue
        offers = []
        cand = list(cands[slot])
        for head in range(4):
            if now[head] is None:
                continue
            chosen_p = head_prob(slot, head, int(now[head]))
            for midi in cand:
                midi = int(midi)
                if midi == int(now[head]):
                    continue
                gain = float(prob[slot, cand.index(midi), head]) - chosen_p
                if gain >= margin:
                    offers.append((gain, head, midi))
        offers.sort(reverse=True)
        changed = False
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
            changed = True
            break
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
        cands, prob = model_tables(note, onset, times, report["sharps"], report["beat_seconds"])
        fixed, moved = apply_margin(base, cands, prob)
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
    cache = np.load(SONG / "v2-cache.npz")
    base = chord.voices_from_json(report)
    cands, prob = model_tables(cache["note"], cache["onset"], cache["times"], report["sharps"], report["beat_seconds"])
    fixed, moved = apply_margin(base, cands, prob)
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = weak.bass_match(base, report["beat_seconds"])
    a_hit, _ = weak.bass_match(fixed, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(base, report)
    a_cls, _ = chord.class_cover(fixed, report)
    print(f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"Bass {b_hit}/{heard}->{a_hit}/{heard} class {b_cls}/{h_cls}->{a_cls}/{h_cls} moved {moved}")
    frames_hold = am["frames"] + 1e-9 >= 94.03 - 0.02 and am["frames"] >= 93.0
    keep = (frames_hold and a["clash"] <= 4.5 and a["leaps"] <= b["leaps"]
            and a_hit >= b_hit and (a_cls > b_cls or a["leaps"] < b["leaps"] or am["frames"] > bm["frames"] + 0.02))
    print(f"GATES frames {am['frames']:.2f} clash {a['clash']} leaps {a['leaps']} "
          f"bass {a_hit} class {a_cls} KEEP={keep}")


if __name__ == "__main__":
    main()
