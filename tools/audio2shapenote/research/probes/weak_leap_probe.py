#!/usr/bin/env python3
"""Measure holding a weak leap destination. Does not change the engine.

A leap of 8+ semitones is refused when the destination slot's model sure is
below 0.3, and the previous pitch is kept. Held-out hymns and the real song
are both scored. Tuning hymns are not used to choose the floor.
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

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
FLOOR = 0.3


def decode_path(note, onset, times, fifths, beat_seconds):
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
    notes = [(p, edges[k], edges[k + 1], int(path[k, p])) for k in range(len(path)) for p in range(4)]
    got = [n for n, q in zip(notes, sure.reshape(-1)) if q >= threshold]
    voices = v2.notes_to_grid(got, onset, times, beat_seconds, 2, 2)
    return voices, sure, edges, onset, times


def sure_at(sure, edges, seconds, part):
    k = int(np.searchsorted(edges, seconds, side="right") - 1)
    k = max(0, min(len(sure) - 1, k))
    return float(sure[k, part])


def hold_weak(voices, sure, edges, beat_seconds, floor=FLOOR):
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)
    out = []
    held = 0
    for part, notes in enumerate(voices):
        written = []
        for su, du, midi in notes:
            midi = int(midi)
            if written:
                prev = written[-1]
                leap = abs(midi - prev[2]) >= 8
                gap = su - (prev[0] + prev[1])
                if leap and gap <= 4:
                    mid = (at[su] + at[min(su + 1, len(at) - 1)]) / 2
                    if sure_at(sure, edges, mid, part) < floor:
                        midi = prev[2]
                        held += 1
            if written and written[-1][2] == midi and written[-1][0] + written[-1][1] == su:
                written[-1][1] += du
            else:
                written.append([su, du, midi])
        out.append([tuple(n) for n in written])
    return out, held


def real_leaps(voices):
    count = 0
    for notes in voices:
        for a, b in zip(notes, notes[1:]):
            gap = b[0] - (a[0] + a[1])
            if gap > 4:
                continue
            if abs(b[2] - a[2]) >= 8:
                count += 1
    return count


def score_voices(voices, report, truth=None):
    parts = [[[su / 2, du / 2, m] for su, du, m in v] for v in voices]
    look = music.plausibility(parts, report["sharps"])
    row = {"clash": look["clash"], "leap_pct": look["big_leap"], "leaps": real_leaps(voices),
           "notes": sum(len(v) for v in voices)}
    if truth is not None:
        acc = music.accuracy(truth, dev.grid_seconds(voices, report["beat_seconds"]))
        row["frames"] = acc["frames"]
        row["part_f1"] = acc["part_f1"]
    return row


def bass_match(voices, beat_seconds):
    pyin = np.load(SONG / "passed-studio.pyin.npz")
    midi = pyin["midi"]
    sr, hop = 22050, 512
    beats = np.asarray(beat_seconds, float)
    bass = voices[3]
    heard = hit = 0
    for i, t in enumerate(beats[:-1]):
        a = int(round(t * sr / hop))
        b = int(round(beats[i + 1] * sr / hop))
        window = midi[max(0, a):max(0, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        sung = float(np.median(window))
        heard += 1
        half = i * 2
        written = next((m for su, du, m in bass if su <= half < su + du), None)
        if written is not None and abs(written - sung) <= 1.5:
            hit += 1
    return hit, heard


def main():
    rows = {"before": [], "after": []}
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        voices, sure, edges, onset, times = decode_path(
            note, onset, times, report["sharps"], report["beat_seconds"])
        shared = v2.share_rhythm(voices, onset, times, report["beat_seconds"], 2)
        held, nheld = hold_weak(voices, sure, edges, report["beat_seconds"])
        shared_held = v2.share_rhythm(held, onset, times, report["beat_seconds"], 2)
        before = score_voices(shared, report, truth)
        after = score_voices(shared_held, report, truth)
        rows["before"].append(before)
        rows["after"].append(after)
        print(f"{hymn['name']}: frames {before['frames']:.1f}->{after['frames']:.1f} "
              f"part {before['part_f1']:.1f}->{after['part_f1']:.1f} "
              f"clash {before['clash']:.1f}->{after['clash']:.1f} held {nheld}", flush=True)
    print("MEAN holdout")
    for label in ("before", "after"):
        frames = np.mean([r["frames"] for r in rows[label]])
        part = np.mean([r["part_f1"] for r in rows[label]])
        clash = np.mean([r["clash"] for r in rows[label]])
        print(f"  {label}: frames {frames:.1f} part {part:.1f} clash {clash:.1f}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    voices, sure, edges, onset, times = decode_path(
        cache["note"], cache["onset"], cache["times"], report["sharps"], report["beat_seconds"])
    shared = v2.share_rhythm(voices, onset, times, report["beat_seconds"], 2)
    held, nheld = hold_weak(voices, sure, edges, report["beat_seconds"])
    shared_held = v2.share_rhythm(held, onset, times, report["beat_seconds"], 2)
    before = score_voices(shared, report)
    after = score_voices(shared_held, report)
    bhit, bheard = bass_match(shared, report["beat_seconds"])
    ahit, aheard = bass_match(shared_held, report["beat_seconds"])
    print(f"SONG before: leaps {before['leaps']} clash {before['clash']:.1f} "
          f"bass {bhit}/{bheard} notes {before['notes']}")
    print(f"SONG after:  leaps {after['leaps']} clash {after['clash']:.1f} "
          f"bass {ahit}/{aheard} notes {after['notes']} held {nheld}")


if __name__ == "__main__":
    main()
