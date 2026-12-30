#!/usr/bin/env python3
"""List the 24 remaining real leaps on the 19:40 score. Measurement only."""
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
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
BASE = 36
SR, HOP = 22050, 512


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def loudest_class(cqt, times, t0, t1):
    mask = (times >= t0) & (times < t1)
    if not np.any(mask):
        return None
    mag = cqt[:, mask].mean(axis=1)
    best = {}
    for i, value in enumerate(mag):
        pc = (BASE + i) % 12
        best[pc] = max(best.get(pc, 0.0), float(value))
    return max(best, key=best.get)


def beat_median(midi, beats, beat):
    if beat < 0 or beat >= len(beats) - 1:
        return None
    a = int(round(float(beats[beat]) * SR / HOP))
    b = int(round(float(beats[beat + 1]) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    z = np.load(SONG / "vocals.cqt.npz")
    cqt, times = np.abs(z["cqt"]), z["times"]
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(voices, slot) for slot in range(end)]

    rows = []
    for p, notes in enumerate(voices):
        for a, b in zip(notes, notes[1:]):
            gap = b[0] - (a[0] + a[1])
            if gap > 4 or abs(b[2] - a[2]) < 8:
                continue
            dest_slot = b[0]
            src_slot = a[0] + a[1] - 1
            dest_beat = dest_slot // 2
            src_beat = src_slot // 2
            sung = beat_median(midi, beats, dest_beat)
            sung_pc = None if sung is None else int(round(sung)) % 12
            t0 = float(beats[dest_beat]) if dest_beat < len(beats) - 1 else float(beats[-1])
            t1 = float(beats[dest_beat + 1]) if dest_beat + 1 < len(beats) else t0
            loud = loudest_class(cqt, times, t0, t1)
            src_t0 = float(beats[src_beat]) if src_beat < len(beats) - 1 else float(beats[-1])
            src_t1 = float(beats[src_beat + 1]) if src_beat + 1 < len(beats) else src_t0
            src_loud = loudest_class(cqt, times, src_t0, src_t1)
            now = list(grid[dest_slot])
            hold = list(now)
            hold[p] = a[2]
            hold_ok = (
                order_ok(hold)
                and v2.is_chord({int(m) % 12 for m in hold if m is not None})
            )
            pyin_hit = sung is not None and abs(b[2] - sung) <= 1.5
            rows.append({
                "part": PARTS[p],
                "slot": dest_slot,
                "beat": dest_slot / 2,
                "src": a[2],
                "dst": b[2],
                "iv": abs(b[2] - a[2]),
                "dur": b[1],
                "sung": sung,
                "sung_pc": sung_pc,
                "dst_is_sung": sung_pc is not None and (b[2] % 12) == sung_pc,
                "src_is_sung": sung_pc is not None and (a[2] % 12) == sung_pc,
                "loud": loud,
                "dst_is_loud": loud is not None and (b[2] % 12) == loud,
                "src_is_loud": src_loud is not None and (a[2] % 12) == src_loud,
                "src_loud": src_loud,
                "hold_ok": hold_ok,
                "pyin_hit": pyin_hit,
            })

    print(f"leaps {len(rows)}")
    for r in rows:
        sung = "none" if r["sung"] is None else f"{r['sung']:.1f}"
        print(
            f"{r['part']:9s} beat {r['beat']:6.1f} {NAMES[r['src']%12]}{r['src']//12-1}"
            f"->{NAMES[r['dst']%12]}{r['dst']//12-1} iv {r['iv']:2d} dur {r['dur']} "
            f"sung {sung} dst_sung {int(r['dst_is_sung'])} src_sung {int(r['src_is_sung'])} "
            f"loud {None if r['loud'] is None else NAMES[r['loud']]} "
            f"dst_loud {int(r['dst_is_loud'])} src_loud {int(r['src_is_loud'])} "
            f"hold_ok {int(r['hold_ok'])} pyin_hit {int(r['pyin_hit'])}"
        )
    n = len(rows)
    print(
        "counts",
        f"dst_sung {sum(r['dst_is_sung'] for r in rows)}/{n}",
        f"src_sung {sum(r['src_is_sung'] for r in rows)}/{n}",
        f"dst_loud {sum(r['dst_is_loud'] for r in rows)}/{n}",
        f"src_loud {sum(r['src_is_loud'] for r in rows)}/{n}",
        f"hold_ok {sum(r['hold_ok'] for r in rows)}/{n}",
        f"pyin_hit {sum(r['pyin_hit'] for r in rows)}/{n}",
        f"candidate {sum((not r['dst_is_loud']) and r['src_is_loud'] and r['hold_ok'] for r in rows)}/{n}",
    )


if __name__ == "__main__":
    main()
