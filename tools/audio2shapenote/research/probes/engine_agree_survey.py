#!/usr/bin/env python3
"""Half-beats where Basic Pitch and vocal CQT agree on a class the chord omits.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Pyin is printed beside the engines. It is not required to agree.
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
import chord_block_survey as block

SONG = Path(__file__).resolve().parent
NAMES = agree.NAMES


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

    halves = engine_agree = missing = pyin_same = pyin_other = pyin_silent = 0
    rows = []
    for beat in range(len(beats) - 1):
        for half in (0, 1):
            slot = beat * 2 + half
            t0, t1 = block.half_window(beats, beat, half)
            bp = agree.bp_mean(cache["note"], cache["times"], t0, t1)
            curve = agree.cqt_mean(cqt_z["cqt"], cqt_z["times"], t0, t1)
            bp_pc, bp_midi, bp_v = agree.loudest_class(bp, 21)
            cq_pc, cq_midi, cq_v = agree.loudest_class(curve, 36)
            halves += 1
            if bp_pc != cq_pc:
                continue
            engine_agree += 1
            now = diag.sounding(voices, slot)
            written = {m % 12 for m in now if m is not None}
            if bp_pc in written:
                continue
            missing += 1
            med = block.half_median(midi, beats, beat, half)
            if med is None:
                pyin_silent += 1
                pyin_name = "silent"
            else:
                pyin_pc = int(round(float(med))) % 12
                pyin_name = f"{NAMES[pyin_pc]} {med:.2f}"
                if pyin_pc == bp_pc:
                    pyin_same += 1
                else:
                    pyin_other += 1
            moves = block.legal_one_part(voices, slot, bp_pc, bp_midi)
            n_voiced, n_frames = block.voiced_count(midi, beats, beat, half)
            row = (
                beat + 0.5 * half,
                "down" if half == 0 else "off",
                NAMES[bp_pc],
                agree.name(bp_midi),
                bp_v,
                agree.name(cq_midi),
                cq_v,
                pyin_name,
                n_voiced,
                n_frames,
                " ".join(agree.name(m) for m in now),
                moves,
            )
            rows.append(row)
            print(
                f"{row[0]:6.1f} {row[1]} engine {row[2]} BP {row[3]} {bp_v:.3f} "
                f"CQT {row[5]} {cq_v:.3f} pyin {pyin_name} voiced {n_voiced}/{n_frames} "
                f"chord {row[10]} legal_moves {len(moves)} {moves}",
                flush=True,
            )

    print(
        f"halves {halves} engine-agree {engine_agree} missing {missing} "
        f"pyin-same {pyin_same} pyin-other {pyin_other} pyin-silent {pyin_silent}",
        flush=True,
    )
    legal = [row for row in rows if row[11]]
    print(f"legal one-part {len(legal)} blocked {len(rows) - len(legal)}", flush=True)


if __name__ == "__main__":
    main()
