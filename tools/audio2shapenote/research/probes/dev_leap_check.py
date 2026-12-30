#!/usr/bin/env python3
"""Choose a leap penalty on tuning hymns only. Hold-out hymns are not read."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab")]
import music
import v2

HERE = Path(__file__).resolve().parent
HYMNS = json.loads((ROOT / "lab/out/data/hymns.json").read_text())
DEV = [h for h in HYMNS if h["split"] == "dev"][:4]
PY = ROOT / ".venv/bin/python"
ENGINE = ROOT / "audio2shapenote.py"


def classic_report(name):
    folder = HERE / "dev-cache" / name
    folder.mkdir(parents=True, exist_ok=True)
    report = folder / "report.json"
    wav = ROOT / "lab/out/data/audio" / f"{name}.wav"
    if not report.exists():
        xml = folder / "classic.musicxml"
        subprocess.run(
            [str(PY), str(ENGINE), str(wav), "-o", str(xml), "--report", str(report),
             "-q", "--separate", "off", "--ensemble", "mixed", "--voices", "4"],
            check=True,
        )
    return wav, json.loads(report.read_text())


def activations(name, wav):
    cache = HERE / "dev-cache" / name / "act.npz"
    if cache.exists():
        z = np.load(cache)
        return z["note"], z["onset"], z["times"]
    note, onset, times = v2.activations(wav)
    np.savez(cache, note=note, onset=onset, times=times)
    return note, onset, times


def truth_notes(hymn):
    score = music.parse_abc(hymn["abc"])
    sec = 60 / score["bpm"]
    truth = [(i, 0.5 + float(t) * sec, 0.5 + float(t + d) * sec, m)
             for i, part in enumerate(score["parts"]) for t, d, m in part]
    return truth, score


def grid_seconds(voices, beat_seconds):
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)
    got = []
    for part, notes in enumerate(voices):
        for su, du, midi in notes:
            end = min(su + du, len(at) - 1)
            if su < len(at) - 1 and end > su:
                got.append((part, float(at[su]), float(at[end]), int(midi)))
    return got


def decode(note, onset, times, report, leap, octave):
    edges = list(np.arange(0, times[-1], v2.SLOT))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), report["sharps"])
    net, threshold, smooth = v2.load_net(v2.find_model())
    prob = v2.predict(net, x).reshape(-1, v2.TOP, 4)
    weights = {**v2.WEIGHTS, "move": smooth, "leap": leap, "octave": octave}
    path = v2.viterbi(prob, cands, report["sharps"], weights)
    sure = np.array([[prob[k, list(cands[k]).index(path[k, i]), i] for i in range(4)]
                     for k in range(len(path))])
    notes = [(p, edges[k], edges[k + 1], int(path[k, p])) for k in range(len(path)) for p in range(4)]
    got = [n for n, q in zip(notes, sure.reshape(-1)) if q >= threshold]
    voices = v2.notes_to_grid(got, onset, times, report["beat_seconds"], 2, 2)
    return voices


def main():
    settings = [(0.8, 0.0), (1.6, 0.0), (1.6, 0.8), (3.2, 0.0)]
    totals = {s: [] for s in settings}
    for hymn in DEV:
        name = hymn["name"]
        wav, report = classic_report(name)
        note, onset, times = activations(name, wav)
        truth, score = truth_notes(hymn)
        print(f"{name}: key engine {report['sharps']} truth {score['fifths']} bpm {report['bpm']}", flush=True)
        for leap, octave in settings:
            voices = decode(note, onset, times, report, leap, octave)
            got = grid_seconds(voices, report["beat_seconds"])
            acc = music.accuracy(truth, got)
            parts = [[[su / 2, du / 2, m] for su, du, m in v] for v in voices]
            look = music.plausibility(parts, report["sharps"])
            totals[(leap, octave)].append((acc["frames"], acc["part_f1"], look["big_leap"], look["clash"]))
            print(f"  leap={leap:.1f} oct={octave:.1f} frames={acc['frames']:5.1f} "
                  f"part_f1={acc['part_f1']:5.1f} leap%={look['big_leap']:4.1f} clash={look['clash']:4.1f}",
                  flush=True)
    print("MEAN on 4 tuning hymns")
    for leap, octave in settings:
        rows = np.array(totals[(leap, octave)])
        m = rows.mean(axis=0)
        print(f"  leap={leap:.1f} oct={octave:.1f} frames={m[0]:5.1f} part_f1={m[1]:5.1f} "
              f"leap%={m[2]:4.1f} clash={m[3]:4.1f}")


if __name__ == "__main__":
    main()
