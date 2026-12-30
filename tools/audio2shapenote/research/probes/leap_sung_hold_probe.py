#!/usr/bin/env python3
"""Hold a leap that leaves the sung class when the source class is the sung class.

The loud-hold already kept two Bass leaps. This rule uses the tracked class,
not the loudest CQT class. Frozen before scoring. Does not edit the engine.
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
SR, HOP = 22050, 512


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def sung_pc(midi, beats, beat):
    if beat < 0 or beat >= len(beats) - 1:
        return None, None
    a = int(round(float(beats[beat]) * SR / HOP))
    b = int(round(float(beats[beat + 1]) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None, None
    sung = float(np.median(window))
    return int(round(sung)) % 12, sung


def hold_sung(voices, midi, beat_seconds):
    beats = np.asarray(beat_seconds, float)
    holds = []
    for part, notes in enumerate(voices):
        for prev, dest in zip(notes, notes[1:]):
            gap = dest[0] - (prev[0] + prev[1])
            src, dst = int(prev[2]), int(dest[2])
            if gap > 4 or abs(dst - src) < 8:
                continue
            pc, sung = sung_pc(midi, beats, dest[0] // 2)
            if pc is None or (src % 12) != pc or (dst % 12) == pc:
                continue
            if part == 3 and sung is not None and abs(dst - sung) <= 1.5:
                continue
            legal = True
            for slot in range(dest[0], dest[0] + dest[1]):
                now = sounding(voices, slot)
                trial = list(now)
                trial[part] = src
                heard = [m for m in trial if m is not None]
                if len(heard) < 2 or not order_ok(trial) or not v2.is_chord({int(m) % 12 for m in heard}):
                    legal = False
                    break
            if legal:
                holds.append((part, dest, src))
    if not holds:
        return voices, []
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(voices, slot) for slot in range(end)]
    fires = []
    for part, dest, src in holds:
        for slot in range(dest[0], dest[0] + dest[1]):
            if slot < len(grid):
                grid[slot] = list(grid[slot])
                grid[slot][part] = src
        fires.append((part, dest[0] / 2, src, int(dest[2])))
    return chord.rebuild(voices, grid), fires


def bass_match(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    bass = voices[3]
    heard = hit = 0
    for i in range(len(beats) - 1):
        _pc, sung = sung_pc(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        slot = i * 2
        written = next((m for su, du, m in bass if su <= slot < su + du), None)
        if written is not None and abs(written - sung) <= 1.5:
            hit += 1
    return hit, heard


def class_cover(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    hit = heard = 0
    for i in range(len(beats) - 1):
        pc, _sung = sung_pc(midi, beats, i)
        if pc is None:
            continue
        heard += 1
        now = sounding(voices, i * 2)
        if any(m is not None and int(m) % 12 == pc for m in now):
            hit += 1
    return hit, heard


def main():
    print(
        "FROZEN: hold a real leap when the source class is the tracked sung class "
        "and the destination class is not. Order and chord must survive. Do not "
        "move Bass off a pyin match within 1.5 semitones.",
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
        fixed, fires = hold_sung(base, midi, report["beat_seconds"])
        hymn_moved += len(fires)
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(
            f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
            f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} clash {b['clash']:.1f}->{a['clash']:.1f} "
            f"leaps {b['leaps']}->{a['leaps']} held {len(fires)}",
            flush=True,
        )
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(
        f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
        f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f} held {hymn_moved}",
        flush=True,
    )

    report = json.loads((SONG / "passed-studio.json").read_text())
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    base = chord.voices_from_json(report)
    fixed, fires = hold_sung(base, midi, report["beat_seconds"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = bass_match(base, report["beat_seconds"], midi)
    a_hit, _ = bass_match(fixed, report["beat_seconds"], midi)
    b_cls, h_cls = class_cover(base, report["beat_seconds"], midi)
    a_cls, _ = class_cover(fixed, report["beat_seconds"], midi)
    print(
        f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
        f"Bass {b_hit}/{heard}->{a_hit}/{heard} class {b_cls}/{h_cls}->{a_cls}/{h_cls} held {len(fires)}",
        flush=True,
    )
    names = "C C# D D# E F F# G G# A A# B".split()
    parts = ("Tenor", "Lead", "Baritone", "Bass")
    for part, beat, src, dst in fires:
        print(
            f"  hold {parts[part]} beat {beat} {names[src%12]}{src//12-1}->{names[dst%12]}{dst//12-1}",
            flush=True,
        )
    frames_ok = am["frames"] + 1e-9 >= 94.05
    clash_ok = a["clash"] <= 4.5
    leaps_fall = a["leaps"] < b["leaps"]
    bass_ok = a_hit >= b_hit
    class_ok = a_cls >= b_cls
    print(
        f"GATES frames {am['frames']:.2f} clash {a['clash']} leaps {a['leaps']} "
        f"bass {a_hit} class {a_cls} leaps_fall {leaps_fall} "
        f"ADOPT={frames_ok and clash_ok and leaps_fall and bass_ok and class_ok}"
    )


if __name__ == "__main__":
    main()
