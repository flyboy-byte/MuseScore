#!/usr/bin/env python3
"""Copy a sung class from the offbeat back onto the downbeat of the same beat.

On the leap-hold score, 11 of 32 class misses already write the sung class
on the offbeat. This probe does not use the previous beat, so it is not the
rejected one-slot hole fill. Frozen before scoring. Does not edit the engine.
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
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))
SR, HOP = 22050, 512


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def pull_offbeat(voices, midi, beat_seconds, fifths):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(voices, slot) for slot in range(end)]
    fires = []
    for beat in range(len(beats) - 1):
        a = int(round(float(beats[beat]) * SR / HOP))
        b = int(round(float(beats[beat + 1]) * SR / HOP))
        window = midi[max(0, a):max(a + 1, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        pc = int(round(float(np.median(window)))) % 12
        if pc not in scale:
            continue
        slot = beat * 2
        if slot + 1 >= len(grid):
            break
        now = list(grid[slot])
        off = grid[slot + 1]
        if any(m is not None and int(m) % 12 == pc for m in now):
            continue
        held = [int(m) for m in off if m is not None and int(m) % 12 == pc]
        if not held:
            continue
        want = held[0]
        prev = grid[slot - 1] if slot else None
        placed = False
        silent = [p for p in range(4) if now[p] is None]
        sounding_parts = [p for p in range(4) if now[p] is not None]
        for part in silent + sounding_parts:
            lo, hi = RANGES[part]
            options = [m for m in range(lo, hi + 1) if m % 12 == pc]
            if not options:
                continue
            # Prefer the offbeat MIDI when that part can sing it.
            if lo <= want <= hi:
                cand = want
            else:
                anchor = now[part] if now[part] is not None else (lo + hi) // 2
                cand = min(options, key=lambda m: abs(m - anchor))
            trial = list(now)
            trial[part] = cand
            heard = [m for m in trial if m is not None]
            if len(heard) < 2 or not order_ok(trial) or not v2.is_chord({int(m) % 12 for m in heard}):
                continue
            if now[part] is not None:
                if prev and prev[part] is not None and abs(cand - prev[part]) >= 8 and abs(now[part] - prev[part]) < 8:
                    continue
                if abs(cand - off[part]) >= 8 and off[part] is not None and abs(now[part] - off[part]) < 8:
                    continue
            else:
                if prev and prev[part] is not None and abs(cand - prev[part]) >= 8:
                    continue
                if off[part] is not None and abs(cand - off[part]) >= 8:
                    continue
            grid[slot] = trial
            fires.append((beat, part, cand))
            placed = True
            break
        if not placed:
            continue
    return chord.rebuild(voices, grid), fires


def bass_match(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    bass = voices[3]
    heard = hit = 0
    for i in range(len(beats) - 1):
        a = int(round(float(beats[i]) * SR / HOP))
        b = int(round(float(beats[i + 1]) * SR / HOP))
        window = midi[max(0, a):max(a + 1, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        heard += 1
        sung = float(np.median(window))
        slot = i * 2
        written = next((m for su, du, m in bass if su <= slot < su + du), None)
        if written is not None and abs(written - sung) <= 1.5:
            hit += 1
    return hit, heard


def class_cover(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    hit = heard = 0
    for i in range(len(beats) - 1):
        a = int(round(float(beats[i]) * SR / HOP))
        b = int(round(float(beats[i + 1]) * SR / HOP))
        window = midi[max(0, a):max(a + 1, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        heard += 1
        sung = int(round(float(np.median(window)))) % 12
        half = i * 2
        now = sounding(voices, half)
        if any(m is not None and int(m) % 12 == sung for m in now):
            hit += 1
    return hit, heard


def main():
    print(
        "FROZEN: on a heard beat, if the in-key sung class is missing from the "
        "downbeat and already written on the offbeat of that same beat, copy it "
        "onto one legal part. Previous-beat holes are not used.",
        flush=True,
    )
    before, after = [], []
    hymn_moved = 0
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = rank3.decode_current(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        midi = rank3.load_pyin(SONG / "dev-cache" / hymn["name"] / "pyin.npz", wav)
        fixed, fires = pull_offbeat(base, midi, report["beat_seconds"], report["sharps"])
        hymn_moved += len(fires)
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(
            f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
            f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} clash {b['clash']:.1f}->{a['clash']:.1f} "
            f"leaps {b['leaps']}->{a['leaps']} moved {len(fires)}",
            flush=True,
        )
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(
        f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
        f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f} moved {hymn_moved}",
        flush=True,
    )

    report = json.loads((SONG / "passed-leap.json").read_text())
    midi = rank3.load_pyin(SONG / "passed-leap.pyin.npz", SONG / "vocals-leap.wav")
    base = chord.voices_from_json(report)
    fixed, fires = pull_offbeat(base, midi, report["beat_seconds"], report["sharps"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = bass_match(base, report["beat_seconds"], midi)
    a_hit, _ = bass_match(fixed, report["beat_seconds"], midi)
    b_cls, h_cls = class_cover(base, report["beat_seconds"], midi)
    a_cls, _ = class_cover(fixed, report["beat_seconds"], midi)
    print(
        f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
        f"Bass {b_hit}/{heard}->{a_hit}/{heard} class {b_cls}/{h_cls}->{a_cls}/{h_cls} moved {len(fires)}",
        flush=True,
    )
    for beat, part, cand in fires:
        print(f"  fire beat {beat} part {part} midi {cand}", flush=True)
    frames_ok = am["frames"] + 1e-9 >= 94.05
    clash_ok = a["clash"] <= 4.5
    leaps_fall = a["leaps"] < b["leaps"]
    bass_ok = a_hit >= b_hit
    class_ok = a_cls > b_cls
    print(
        f"GATES frames {am['frames']:.2f} clash {a['clash']} leaps {a['leaps']} "
        f"bass {a_hit} class {a_cls} leaps_fall {leaps_fall} "
        f"ADOPT={frames_ok and clash_ok and leaps_fall and bass_ok and class_ok}"
    )


if __name__ == "__main__":
    main()
