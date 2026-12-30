#!/usr/bin/env python3
"""Hold Bass across a leap when the previous fundamental is louder.

Does not edit the engine. A Bass leap of a sixth or more is undone only when
the previous Bass pitch still chords with the other parts, stays in order,
and its CQT fundamental is louder than the leap destination. This is not an
octave fold and not the rejected slow contour hold.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import dev_leap_check as dev
import weak_leap_probe as weak
import explain_chord_probe as chord

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
BASE = 36


def fund(spec, midi):
    index = int(midi) - BASE
    if 0 <= index < len(spec):
        return float(spec[index])
    return 0.0


def repair(voices, cqt, cqt_times, beat_seconds, fifths):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)

    def sounding(slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]

    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(slot) for slot in range(end)]
    held = 0
    for slot in range(1, end):
        now, prev = grid[slot], grid[slot - 1]
        if any(m is None for m in now) or prev[3] is None:
            continue
        if abs(now[3] - prev[3]) < 8:
            continue
        if (prev[3] % 12) not in scale:
            continue
        trial = list(now)
        trial[3] = prev[3]
        if not chord.satb(trial) or not v2.is_chord({m % 12 for m in trial}):
            continue
        t0 = at[min(slot, len(at) - 1)]
        t1 = at[min(slot + 1, len(at) - 1)]
        a, b = np.searchsorted(cqt_times, [t0, t1])
        if b <= a:
            continue
        spec = cqt[:, a:b].mean(axis=1)
        if fund(spec, prev[3]) <= fund(spec, now[3]):
            continue
        grid[slot] = trial
        held += 1
    return chord.rebuild(voices, grid), held


def main():
    before, after = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = chord.decode_cached(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        cqt_z = np.load(SONG / "dev-cache" / hymn["name"] / "cqt.npz")
        fixed, held = repair(base, cqt_z["cqt"], cqt_z["times"], report["beat_seconds"], report["sharps"])
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
              f"part {b['part_f1']:.1f}->{a['part_f1']:.1f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"leaps {b['leaps']}->{a['leaps']} held {held}", flush=True)
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(f"HOLDOUT frames {bm['frames']:.1f}->{am['frames']:.1f} part {bm['part_f1']:.1f}->{am['part_f1']:.1f} "
          f"clash {bm['clash']:.1f}->{am['clash']:.1f} leaps {bm['leaps']:.1f}->{am['leaps']:.1f}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    base = chord.voices_from_json(report)
    fixed, held = repair(base, cqt_z["cqt"], cqt_z["times"], report["beat_seconds"], report["sharps"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = weak.bass_match(base, report["beat_seconds"])
    a_hit, _ = weak.bass_match(fixed, report["beat_seconds"])
    print(f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"bass {b_hit}/{heard}->{a_hit}/{heard} held {held}")
    frames_ok = am["frames"] >= 93.0
    clash_ok = a["clash"] <= 4.5
    leaps_ok = a["leaps"] < b["leaps"]
    bass_ok = a_hit >= b_hit
    print(f"GATES frames {frames_ok} clash {clash_ok} leaps {leaps_ok} bass {bass_ok}")
    print("VERDICT", "KEEP" if frames_ok and clash_ok and leaps_ok and bass_ok else "REJECT")


if __name__ == "__main__":
    main()
