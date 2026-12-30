#!/usr/bin/env python3
"""Diagnose measures 23 and 26, where the sung class never enters the chord."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import explain_chord_probe as chord
import rank3_cover_probe as rank3

SONG = Path(__file__).resolve().parent
NAMES = "C C# D D# E F F# G G# A A# B".split()
PARTS = ("T", "L", "Bari", "Bass")
BASE = 36
SR, HOP = 22050, 512


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def class_rank(cqt, times, t0, t1):
    mask = (times >= t0) & (times < t1)
    mag = cqt[:, mask].mean(axis=1) if np.any(mask) else np.zeros(cqt.shape[0])
    best = {}
    for i, value in enumerate(mag):
        pc = (BASE + i) % 12
        best[pc] = max(best.get(pc, 0.0), float(value))
    ranked = sorted(best, key=best.get, reverse=True)
    return ranked, best


def bp_classes(note, times, t0, t1):
    i, j = np.searchsorted(times, [t0, t1])
    row = note[i:max(j, i + 1)].mean(axis=0)
    best = {}
    for k, val in enumerate(row):
        midi = 21 + k
        pc = midi % 12
        best[pc] = max(best.get(pc, 0.0), float(val))
    ranked = sorted(best, key=best.get, reverse=True)
    return ranked, best, row


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    z = np.load(SONG / "vocals.cqt.npz")
    cqt, ctimes = np.abs(z["cqt"]), z["times"]
    cache = np.load(SONG / "v2-cache.npz")
    note, ntimes = cache["note"], cache["times"]
    pickup = 1
    # measure = 1 + floor((beat - pickup) / 4) after pickup; beat 0 is pickup
    for measure in (23, 26):
        start_beat = pickup + (measure - 1) * 4
        print(f"\n=== measure {measure} beats {start_beat}-{start_beat+3} ===")
        for beat in range(start_beat, start_beat + 4):
            t0, t1 = float(beats[beat]), float(beats[beat + 1])
            a = int(round(t0 * SR / HOP))
            b = int(round(t1 * SR / HOP))
            window = midi[max(0, a):max(a + 1, b)]
            voiced = window[np.isfinite(window)]
            sung = float(np.median(voiced)) if len(voiced) else None
            slot = beat * 2
            now = sounding(voices, slot)
            off = sounding(voices, slot + 1)
            ranked, loud = class_rank(cqt, ctimes, t0, t1)
            bp_ranked, bp, row = bp_classes(note, ntimes, t0, t1)
            pcs = [None if m is None else NAMES[int(m) % 12] for m in now]
            print(
                f"beat {beat} t {t0:.2f}-{t1:.2f} sung "
                f"{'none' if sung is None else f'{sung:.1f}/{NAMES[int(round(sung))%12]}'} "
                f"voiced {len(voiced)}/{len(window)}"
            )
            print(
                "  down "
                + " ".join(
                    f"{PARTS[i]}:{'r' if now[i] is None else NAMES[int(now[i])%12]+str(int(now[i])//12-1)}"
                    for i in range(4)
                )
            )
            print(
                "  off  "
                + " ".join(
                    f"{PARTS[i]}:{'r' if off[i] is None else NAMES[int(off[i])%12]+str(int(off[i])//12-1)}"
                    for i in range(4)
                )
            )
            print(
                "  cqt "
                + " ".join(f"{NAMES[pc]}:{loud[pc]:.3f}" for pc in ranked[:5])
            )
            print(
                "  bp  "
                + " ".join(f"{NAMES[pc]}:{bp[pc]:.2f}" for pc in bp_ranked[:6])
            )
            if sung is not None:
                pc = int(round(sung)) % 12
                print(
                    f"  sung class {NAMES[pc]} cqt rank {ranked.index(pc)+1} "
                    f"bp rank {bp_ranked.index(pc)+1} bp {bp[pc]:.2f}"
                )
                # strongest BP MIDI of that class
                opts = [(21 + k, float(row[k])) for k in range(len(row)) if (21 + k) % 12 == pc]
                opts.sort(key=lambda x: -x[1])
                print("  bp midi " + " ".join(f"{NAMES[m%12]}{m//12-1}:{v:.2f}" for m, v in opts[:4]))


if __name__ == "__main__":
    main()
