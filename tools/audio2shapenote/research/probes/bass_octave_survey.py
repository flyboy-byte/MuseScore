#!/usr/bin/env python3
"""Bass misses where the sung class is already written.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Bass match is the written Bass at beat start within 1.5 semitones of the
whole-beat pyin median. Song pyin is already MIDI. Listen chroma lag is
not applied.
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
BASS_LO, BASS_HI = 36, 55


def bass_at(voices, beat):
    return next((m for su, du, m in voices[3] if su <= beat * 2 < su + du), None)


def target_octave(sung, pc):
    choices = [m for m in range(BASS_LO, BASS_HI + 1) if m % 12 == pc]
    if not choices:
        return None
    return min(choices, key=lambda m: (abs(m - sung), m))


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

    heard = class_hit = bass_hit = 0
    class_ok_bass_miss = 0
    octave = other = silent_bass = 0
    rows = []
    for beat in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, beat)
        if sung is None:
            continue
        heard += 1
        pc = int(round(float(sung))) % 12
        now = diag.sounding(voices, beat * 2)
        written = {m % 12 for m in now if m is not None}
        bass = bass_at(voices, beat)
        class_ok = pc in written
        bass_ok = bass is not None and abs(bass - sung) <= 1.5
        if class_ok:
            class_hit += 1
        if bass_ok:
            bass_hit += 1
        if not class_ok or bass_ok:
            continue
        class_ok_bass_miss += 1
        if bass is None:
            silent_bass += 1
            kind = "silent"
        elif bass % 12 == pc:
            octave += 1
            kind = "octave"
        else:
            other += 1
            kind = "other"
        dest = target_octave(sung, pc)
        t0, t1 = block.half_window(beats, beat, 0)
        bp = agree.bp_mean(cache["note"], cache["times"], t0, t1)
        curve = agree.cqt_mean(cqt_z["cqt"], cqt_z["times"], t0, t1)
        bp_old = float(bp[bass - 21]) if bass is not None and 21 <= bass <= 108 else 0.0
        bp_new = float(bp[dest - 21]) if dest is not None and 21 <= dest <= 108 else 0.0
        cq_old = float(curve[bass - 36]) if bass is not None and 36 <= bass < 84 else 0.0
        cq_new = float(curve[dest - 36]) if dest is not None and 36 <= dest < 84 else 0.0
        legal = False
        met = None
        after = None
        if dest is not None and bass is not None and dest != bass:
            trial = agree.rewrite_slot(voices, 3, beat * 2, dest)
            if trial is not None:
                chord_now = diag.sounding(trial, beat * 2)
                pcs = {m % 12 for m in chord_now if m is not None}
                legal = v2.is_chord(pcs) and agree.order_ok(chord_now)
                if legal:
                    met = rem.metrics(trial, beats, midi, report)
                    after = chord_now
        row = (
            beat, kind, float(sung), agree.name(bass), agree.name(dest),
            " ".join(agree.name(m) for m in now),
            bp_old, bp_new, cq_old, cq_new, legal, met, after,
        )
        rows.append(row)
        print(
            f"{beat:3d} {kind:6} sung {sung:.2f} {NAMES[pc]} bass {agree.name(bass)} "
            f"dest {agree.name(dest)} chord {' '.join(agree.name(m) for m in now)} "
            f"BP {bp_old:.3f}->{bp_new:.3f} CQT {cq_old:.3f}->{cq_new:.3f} legal {legal}"
            + ("" if met is None else
               f" after class {met['class']} bass {met['bass']} leaps {met['leaps']} clash {met['clash']}"),
            flush=True,
        )

    print(
        f"heard {heard} class {class_hit} bass {bass_hit} "
        f"class-ok bass-miss {class_ok_bass_miss} octave {octave} other {other} silent {silent_bass}",
        flush=True,
    )
    survivors = []
    for row in rows:
        met = row[11]
        if not row[10] or met is None:
            continue
        if met["class"] < 122 or met["bass"] < 90 or met["leaps"] > 14 or met["clash"] > 4.5:
            continue
        if row[7] < row[6] or row[9] < row[8]:
            continue
        if met["bass"] <= base["bass"] and met["class"] <= base["class"] and met["leaps"] >= base["leaps"]:
            # Keep only moves that raise Bass match or otherwise improve a gate.
            if met["bass"] <= base["bass"]:
                continue
        survivors.append(row)
    print(f"gate survivors {len(survivors)}", flush=True)
    for row in survivors:
        print(
            f"  survivor beat {row[0]} {row[3]}->{row[4]} bass {row[11]['bass']} "
            f"class {row[11]['class']} leaps {row[11]['leaps']}",
            flush=True,
        )


if __name__ == "__main__":
    main()
