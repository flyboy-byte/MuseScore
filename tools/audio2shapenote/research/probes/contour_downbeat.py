#!/usr/bin/env python3
"""Measure Basic Pitch contour on the 14 real downbeat class misses.

Lab only. Does not edit the engine. Does not reconvert the MP3.
Contour is the unused Basic Pitch head. Note and onset stay the engine cache.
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

SONG = Path(__file__).resolve().parent
REAL = diag.REAL


def contour_class(contour, times, t0, t1, pc):
    from basic_pitch.note_creation import midi_pitch_to_contour_bin

    i, j = np.searchsorted(times, [t0, t1])
    window = contour[i:max(j, i + 1)]
    if len(window) == 0:
        return 0.0, None
    mean = window.mean(axis=0)
    best = 0.0
    best_midi = None
    for midi_n in range(36, 84):
        if midi_n % 12 != pc:
            continue
        b = int(round(float(midi_pitch_to_contour_bin(midi_n))))
        lo = max(0, b - 1)
        hi = min(len(mean), b + 2)
        strength = float(mean[lo:hi].max()) if hi > lo else 0.0
        if strength > best:
            best = strength
            best_midi = midi_n
    return best, best_midi


def main():
    from basic_pitch import ICASSP_2022_MODEL_PATH
    from basic_pitch.inference import Model, run_inference
    from basic_pitch.note_creation import model_frames_to_time

    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    onnx = Path(ICASSP_2022_MODEL_PATH).parent / "nmp.onnx"
    model = Model(onnx if onnx.exists() else ICASSP_2022_MODEL_PATH)
    out = run_inference(str(SONG / "vocals.wav"), model)
    contour = out["contour"]
    times = model_frames_to_time(len(contour))
    print(f"contour shape {contour.shape} times {times[0]:.3f}-{times[-1]:.3f}", flush=True)
    heard_note = 0
    heard_contour = 0
    for beat in REAL:
        down = diag.downbeat_median(midi, beats, beat)
        pc = int(round(down)) % 12
        t0 = float(beats[beat])
        mid = t0 + 0.5 * (float(beats[beat + 1]) - t0)
        note_bp, note_midi = diag.bp_class(cache["note"], cache["times"], t0, mid, pc)
        cont, cont_midi = contour_class(contour, times, t0, mid, pc)
        now = diag.sounding(voices, beat * 2)
        if note_bp >= 0.25:
            heard_note += 1
        if cont >= 0.25:
            heard_contour += 1
        print(
            f"beat {beat} class {diag.NAMES[pc]} SATB[{diag.fmt_satb(now)}] "
            f"note {note_bp:.3f}@{diag.midi_name(note_midi) if note_midi else '-'} "
            f"contour {cont:.3f}@{diag.midi_name(cont_midi) if cont_midi else '-'}",
            flush=True,
        )
    print(f"downbeat_half note>=0.25 {heard_note}/14 contour>=0.25 {heard_contour}/14")


if __name__ == "__main__":
    main()
