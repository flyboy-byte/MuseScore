#!/usr/bin/env python3
"""Score the legal one-part moves from the engine-agree survey.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
A move is printed with song gates, leap count, and whether Basic Pitch and
vocal CQT prefer the new pitch over the pitch being left.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("MKL_NUM_THREADS", "4")
os.environ.setdefault(
    "TMPDIR",
    "<repo>/tools/audio2shapenote/lab/out/audio-import-run/.tmp",
)

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import class_downbeat_diag as diag
import class_remain_824_diag as rem
import offbeat_agree_probe as agree
import chord_block_survey as block
import weak_leap_probe as weak

SONG = Path(__file__).resolve().parent
PARTS = agree.PARTS

# Frozen from engine-agree.log before this score.
CANDIDATES = (
    (31.5, 3, 42),
    (68.5, 3, 43),
    (85.5, 2, 47),
    (85.5, 3, 47),
    (154.5, 3, 43),
    (157.0, 2, 56),
    (162.0, 2, 56),
    (178.5, 3, 43),
)


def strength(curve, midi0, midi_n):
    idx = midi_n - midi0
    if idx < 0 or idx >= len(curve):
        return 0.0
    return float(curve[idx])


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    base = rem.metrics(voices, beats, midi, report)
    print(
        f"BASE notes {base['notes']} class {base['class']}/{base['heard']} "
        f"bass {base['bass']} leaps {base['leaps']} clash {base['clash']}",
        flush=True,
    )
    for beat_half, part, target in CANDIDATES:
        beat = int(beat_half)
        half = 0 if beat_half == beat else 1
        slot = beat * 2 + half
        now = diag.sounding(voices, slot)
        old = now[part]
        trial = agree.rewrite_slot(voices, part, slot, target)
        after = diag.sounding(trial, slot)
        met = rem.metrics(trial, beats, midi, report)
        t0, t1 = block.half_window(beats, beat, half)
        bp = agree.bp_mean(cache["note"], cache["times"], t0, t1)
        curve = agree.cqt_mean(cqt_z["cqt"], cqt_z["times"], t0, t1)
        med = block.half_median(midi, beats, beat, half)
        whole = diag.beat_median(midi, beats, beat)
        print(
            f"{beat_half:.1f} {PARTS[part]} {agree.name(old)}->{agree.name(target)} "
            f"chord {' '.join(agree.name(m) for m in after)} "
            f"notes {met['notes']} class {met['class']} bass {met['bass']} "
            f"leaps {met['leaps']} clash {met['clash']} "
            f"BP {strength(bp, 21, old):.3f}->{strength(bp, 21, target):.3f} "
            f"CQT {strength(curve, 36, old):.3f}->{strength(curve, 36, target):.3f} "
            f"pyin half {None if med is None else round(med, 2)} "
            f"whole {None if whole is None else round(whole, 2)} "
            f"leaps_now {weak.real_leaps(trial)}",
            flush=True,
        )


if __name__ == "__main__":
    main()
