#!/usr/bin/env python3
"""Half-beat diagnosis of the six listen weak measures.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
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
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import class_downbeat_diag as diag
import class_remain_824_diag as rem
import offbeat_agree_probe as agree
import chord_block_survey as block

SONG = Path(__file__).resolve().parent
NAMES = agree.NAMES
WEAK = (2, 11, 17, 27, 37, 43)


def measure_of(beat, pickup, meter):
    if beat < pickup:
        return 0
    return int((beat - pickup) // meter) + 1


def show(midi_n):
    return agree.name(midi_n)


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    pickup = float(report["pickup_beats"])
    meter = 4
    base = rem.metrics(voices, beats, midi, report)
    print(
        f"BASE notes {base['notes']} class {base['class']}/{base['heard']} "
        f"bass {base['bass']} leaps {base['leaps']} clash {base['clash']}",
        flush=True,
    )
    for measure in WEAK:
        print(f"== m.{measure}", flush=True)
        heard = miss = 0
        for beat in range(len(beats) - 1):
            if measure_of(beat, pickup, meter) != measure:
                continue
            sung = diag.beat_median(midi, beats, beat)
            down = diag.downbeat_median(midi, beats, beat)
            off = diag.offbeat_median(midi, beats, beat)
            now = diag.sounding(voices, beat * 2)
            off_now = diag.sounding(voices, beat * 2 + 1)
            written = {m % 12 for m in now if m is not None}
            class_miss = False
            if sung is not None:
                heard += 1
                pc = int(round(float(sung))) % 12
                class_miss = pc not in written
                if class_miss:
                    miss += 1
            t0, t1 = block.half_window(beats, beat, 0)
            bp = agree.bp_mean(cache["note"], cache["times"], t0, t1)
            curve = agree.cqt_mean(cqt_z["cqt"], cqt_z["times"], t0, t1)
            bp_pc, bp_midi, bp_v = agree.loudest_class(bp, 21)
            cq_pc, cq_midi, cq_v = agree.loudest_class(curve, 36)
            print(
                f"  beat {beat} whole {None if sung is None else round(float(sung), 2)} "
                f"down {None if down is None else round(float(down), 2)} "
                f"off {None if off is None else round(float(off), 2)} "
                f"chord {' '.join(show(m) for m in now)} "
                f"offchord {' '.join(show(m) for m in off_now)} "
                f"BP {show(bp_midi)} {bp_v:.3f} CQT {show(cq_midi)} {cq_v:.3f} "
                f"class_miss {class_miss}",
                flush=True,
            )
        rate = 0.0 if heard == 0 else 100.0 * miss / heard
        print(f"  heard {heard} class_miss {miss} sung_missing {rate:.1f}%", flush=True)


if __name__ == "__main__":
    main()
