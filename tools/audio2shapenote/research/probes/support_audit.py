#!/usr/bin/env python3
"""How often each written pitch is actually present in the vocal activations."""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
report = json.loads((ROOT / "passed-studio.json").read_text())
cache = np.load(ROOT / "v2-cache.npz")
note, times = cache["note"], cache["times"]
beats = np.asarray(report["beat_seconds"], float)
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi_of(name):
    letter, rest, alter = name[0], name[1:], 0
    while rest[:1] in "-#":
        alter += -1 if rest[0] == "-" else 1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + STEP[letter] + alter


def support(midi, t0, t1):
    i, j = np.searchsorted(times, [t0, t1])
    if j <= i or not (21 <= midi <= 108):
        return 0.0
    return float(note[i:j, midi - 21].mean())


voices = report["voices"]
print("voice  notes  supported>=0.25  supported>=0.40  median support")
for voice in voices:
    rows = []
    for n in report["notes"]:
        if n["voice"] != voice:
            continue
        t0 = float(np.interp(n["beat"], np.arange(len(beats)), beats))
        t1 = float(np.interp(n["beat"] + n["beats"], np.arange(len(beats)), beats))
        rows.append(support(midi_of(n["pitch"]), t0, t1))
    arr = np.array(rows)
    print(f"{voice:8} {len(arr):5}  {100*np.mean(arr>=0.25):5.1f}%  {100*np.mean(arr>=0.40):5.1f}%  {np.median(arr):.3f}")

# On each beat, how many of the four strongest activation pitches appear in the written chord.
hit = total = 0
missing_examples = []
for i, t0 in enumerate(beats[:-1]):
    t1 = beats[i + 1]
    written = []
    for n in report["notes"]:
        if n["beat"] <= i < n["beat"] + n["beats"] - 1e-6:
            written.append(midi_of(n["pitch"]))
    if len(written) < 3:
        continue
    frame_i, frame_j = np.searchsorted(times, [t0, t1])
    if frame_j <= frame_i:
        continue
    mean = note[frame_i:frame_j].mean(axis=0)
    strong = [int(k + 21) for k in np.argsort(mean)[::-1][:4] if mean[k] >= 0.30]
    if not strong:
        continue
    total += 1
    covered = sum(any(abs(p - w) <= 0 for w in written) for p in strong)
    # pitch-class cover, since octave errors are common
    written_pc = {w % 12 for w in written}
    pc_hit = sum((p % 12) in written_pc for p in strong)
    hit += pc_hit / len(strong)
    if pc_hit <= 1 and len(missing_examples) < 8:
        missing_examples.append((round(float(t0), 2), strong, written, round(pc_hit / len(strong), 2)))

print(f"beats scored {total}")
print(f"mean share of strong pitches whose pitch class is written {100*hit/total:.1f}%")
print("weak beats:")
for row in missing_examples:
    print(" ", row)
