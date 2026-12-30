#!/usr/bin/env python3
"""Survey half-beats whose heard class the written chord does not contain.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
A half is blocked when pyin, Basic Pitch, and vocal CQT agree on the missing
class, and no one-part rewrite writes that class as a legal ordered chord.
Song pyin is already MIDI. Listen chroma lag is not applied.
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
import v2
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import class_downbeat_diag as diag
import class_remain_824_diag as rem
import offbeat_agree_probe as agree

SONG = Path(__file__).resolve().parent
NAMES = agree.NAMES
PARTS = agree.PARTS
RANGES = agree.RANGES


def half_window(beats, beat, half):
    t0 = float(beats[beat])
    t1 = float(beats[beat + 1])
    mid = t0 + 0.5 * (t1 - t0)
    if half == 0:
        return t0, mid
    return mid, t1


def half_median(midi, beats, beat, half):
    if half == 0:
        return diag.downbeat_median(midi, beats, beat)
    return diag.offbeat_median(midi, beats, beat)


def voiced_count(midi, beats, beat, half):
    t0, t1 = half_window(beats, beat, half)
    a = int(round(t0 * diag.SR / diag.HOP))
    b = int(round(t1 * diag.SR / diag.HOP))
    window = midi[max(0, a):max(a + 1, b)]
    return int(np.isfinite(window).sum()), int(len(window))


def legal_one_part(voices, slot, pc, target):
    now = diag.sounding(voices, slot)
    found = []
    for part, old in enumerate(now):
        if old is None:
            continue
        lo, hi = RANGES[part]
        if not lo <= target <= hi:
            continue
        if old == target:
            continue
        trial = agree.rewrite_slot(voices, part, slot, target)
        if trial is None:
            continue
        after = diag.sounding(trial, slot)
        pcs = {m % 12 for m in after if m is not None}
        if pc not in pcs:
            continue
        if not v2.is_chord(pcs) or not agree.order_ok(after):
            continue
        found.append((PARTS[part], agree.name(old), agree.name(target)))
    return found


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
        f"bass {base['bass']} leaps {base['leaps']} clash {base['clash']} "
        f"pyin {float(np.nanmedian(midi)):.2f}",
        flush=True,
    )

    voiced = missing = agree_n = legal_n = blocked_n = 0
    blocked = []
    agreeing = []
    for beat in range(len(beats) - 1):
        for half in (0, 1):
            med = half_median(midi, beats, beat, half)
            if med is None:
                continue
            voiced += 1
            pc = int(round(float(med))) % 12
            slot = beat * 2 + half
            now = diag.sounding(voices, slot)
            written = {m % 12 for m in now if m is not None}
            if pc in written:
                continue
            missing += 1
            t0, t1 = half_window(beats, beat, half)
            bp = agree.bp_mean(cache["note"], cache["times"], t0, t1)
            curve = agree.cqt_mean(cqt_z["cqt"], cqt_z["times"], t0, t1)
            bp_pc, bp_midi, bp_v = agree.loudest_class(bp, 21)
            cq_pc, cq_midi, cq_v = agree.loudest_class(curve, 36)
            engines = bp_pc == pc and cq_pc == pc
            moves = legal_one_part(voices, slot, pc, bp_midi) if engines else []
            n_voiced, n_frames = voiced_count(midi, beats, beat, half)
            row = {
                "beat": beat + 0.5 * half,
                "half": "down" if half == 0 else "off",
                "pc": NAMES[pc],
                "med": float(med),
                "voiced": n_voiced,
                "frames": n_frames,
                "bp": (NAMES[bp_pc], agree.name(bp_midi), bp_v),
                "cqt": (NAMES[cq_pc], agree.name(cq_midi), cq_v),
                "chord": [agree.name(m) for m in now],
                "agree": engines,
                "moves": moves,
                "legal_chord": v2.is_chord(written) if written else False,
            }
            if engines:
                agree_n += 1
                agreeing.append(row)
                if moves:
                    legal_n += 1
                else:
                    blocked_n += 1
                    blocked.append(row)
            print(
                f"{'AGREE' if engines else 'miss '} {row['beat']:6.1f} {row['half']} "
                f"{row['pc']} {row['med']:.2f} voiced {n_voiced}/{n_frames} "
                f"BP {row['bp'][1]} {bp_v:.3f} CQT {row['cqt'][1]} {cq_v:.3f} "
                f"chord {' '.join(row['chord'])} legal_moves {len(moves)}",
                flush=True,
            )

    print(
        f"voiced halves {voiced} missing {missing} agree {agree_n} "
        f"legal one-part {legal_n} blocked {blocked_n}",
        flush=True,
    )
    print("agreeing:", flush=True)
    for row in agreeing:
        print(
            f"  {row['beat']:.1f} {row['half']} {row['pc']} {row['med']:.2f} "
            f"voiced {row['voiced']} BP {row['bp'][1]} {row['bp'][2]:.3f} "
            f"CQT {row['cqt'][1]} {row['cqt'][2]:.3f} "
            f"chord {' '.join(row['chord'])} moves {row['moves']}",
            flush=True,
        )
    print("blocked:", " ".join(f"{row['beat']:.1f}" for row in blocked) or "none", flush=True)


if __name__ == "__main__":
    main()
