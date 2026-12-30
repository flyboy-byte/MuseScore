#!/usr/bin/env python3
"""List remaining real leaps against class misses. Diagnosis only."""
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
import weak_leap_probe as weak
import class_far_diag as diag

SONG = Path(__file__).resolve().parent
NAMES = diag.NAMES
PARTS = diag.PARTS
FAR_BEATS = set(diag.FAR_BEATS)


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    pickup = report.get("pickup_beats", 0)
    print(f"real_leaps {weak.real_leaps(voices)}")
    print("part slot beat measure from to dest_sung dest_class dest_class_in_chord far_miss")
    for p, notes in enumerate(voices):
        for prev, dest in zip(notes, notes[1:]):
            gap = dest[0] - (prev[0] + prev[1])
            if gap > 4 or abs(int(dest[2]) - int(prev[2])) < 8:
                continue
            beat = dest[0] // 2
            sung = diag.beat_median(midi, beats, beat) if beat < len(beats) - 1 else None
            pc = int(round(sung)) % 12 if sung is not None else None
            now = diag.sounding(voices, dest[0])
            in_chord = pc in diag.pcs(now) if pc is not None else None
            miss = sung is not None and pc not in diag.pcs(diag.sounding(voices, beat * 2))
            print(
                f"{PARTS[p]:8} {dest[0]:3d} {dest[0]/2:6.1f} m{diag.measure_of(beat, pickup):>3} "
                f"{diag.midi_name(prev[2])}->{diag.midi_name(dest[2])} "
                f"sung={sung if sung is None else f'{sung:.2f}'} "
                f"class={NAMES[pc] if pc is not None else '-'} "
                f"in_chord={in_chord} miss={int(bool(miss))} far={int(beat in FAR_BEATS)} "
                f"SATB[{diag.fmt_satb(now)}]",
                flush=True,
            )

    print("--- all miss leap-removing whole-note rewrites ---")
    cache = np.load(SONG / "v2-cache.npz")
    note, ntimes = cache["note"], cache["times"]
    fifths = int(report["sharps"])
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    cqt_path = SONG / "vocals-leap.cqt.npz"
    z = np.load(cqt_path)
    cqt, ctimes = np.abs(z["cqt"]), z["times"]
    any_rm = False
    for beat in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, beat)
        if sung is None:
            continue
        pc = int(round(sung)) % 12
        slot = beat * 2
        now = diag.sounding(voices, slot)
        if pc in diag.pcs(now):
            continue
        moves = diag.downbeat_rewrites(voices, beat, pc)
        rem = [m for m in moves if m["removes"]]
        t0, t1 = float(beats[beat]), float(beats[beat + 1])
        mask = (ctimes >= t0) & (ctimes < t1)
        mag = cqt[:, mask].mean(axis=1) if np.any(mask) else np.zeros(cqt.shape[0])
        cqt_ranked, cqt_best = diag.class_loudness(mag, lambda i: 36 + i)
        cqt_rank = cqt_ranked.index(pc) + 1 if pc in cqt_ranked else None
        dist, nearest = diag.nearest_written(sung, now)
        far = dist is None or dist > 1.5
        print(
            f"miss {beat:3d} far={int(far)} {NAMES[pc]:2} key={int(pc in scale)} "
            f"cqt_rank={cqt_rank} loud={NAMES[cqt_ranked[0]]} "
            f"cqt={cqt_best.get(pc, 0):.3f} leap_rm={len(rem)}",
            flush=True,
        )
        if rem:
            any_rm = True
            for m in rem:
                print(f"  REMOVE {m['part']} {m['from']}->{m['to']} {m['leaps_before']}->{m['leaps_after']}")
    if not any_rm:
        print("no leap-removing downbeat rewrite on any class miss")

    print("--- beat 79 bass note ---")
    for i, (su, du, m) in enumerate(voices[3]):
        if su <= 79 * 2 < su + du or su <= 79 * 2 + 1 < su + du:
            print(f"Bass note idx {i} slot {su} dur {du} midi {m} {diag.midi_name(m)}")
    print("downbeat", diag.fmt_satb(diag.sounding(voices, 158)))
    print("offbeat", diag.fmt_satb(diag.sounding(voices, 159)))
    print("prev", diag.fmt_satb(diag.sounding(voices, 157)))
    print("next", diag.fmt_satb(diag.sounding(voices, 160)))


if __name__ == "__main__":
    main()
