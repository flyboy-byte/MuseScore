#!/usr/bin/env python3
"""Score whether remaining class misses are a timing error.

Frozen before scoring:
Is the remaining class miss mostly a timing error? Score whole-beat class
match and offbeat class match after shifting the written chord grid by
-2, -1, 0, +1, and +2 half-beat slots, and after shifting the pyin windows
by -1, 0, and +1 half beat. Also score Bass match within 1.5 semitones of
the whole-beat pyin median under the same shifts.

A timing repair is interesting only if a nonzero shift raises whole-beat
class above 122/148 AND does not drop Bass match below 90/148. A class rise
that comes from comparing a beat to the neighboring beat's chord is not a
match unless the downbeat-half class also moves onto the chord heard at
that attack.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Does not rewrite notes. Does not adopt a shift. Listen chroma lag is not
applied to pyin samples. Song pyin is already MIDI.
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
import weak_leap_probe as weak

SONG = Path(__file__).resolve().parent
NAMES = diag.NAMES
GATE_CLASS = 122
GATE_BASS = 90
GATE_LEAPS = 14
GATE_CLASH = 4.5
GATE_NOTES = 1199
GRID_SHIFTS = (-2, -1, 0, 1, 2)
PYIN_SHIFTS = (-1, 0, 1)


def half_edges(beats):
    edges = []
    for i in range(len(beats) - 1):
        t0 = float(beats[i])
        t1 = float(beats[i + 1])
        edges.append(t0)
        edges.append(t0 + 0.5 * (t1 - t0))
    edges.append(float(beats[-1]))
    return np.asarray(edges, float)


def shifted_window(edges, start_half, width_half, pyin_shift):
    a = start_half + pyin_shift
    b = a + width_half
    if a < 0 or b >= len(edges):
        return None
    return float(edges[a]), float(edges[b])


def median_on(midi, window):
    if window is None:
        return None
    return diag.window_median(midi, window[0], window[1])


def chord_pcs(voices, slot):
    if slot < 0:
        return set()
    return diag.pcs(diag.sounding(voices, slot))


def bass_at(voices, slot):
    if slot < 0:
        return None
    return next((m for su, du, m in voices[3] if su <= slot < su + du), None)


def score_shift(voices, edges, midi, grid_shift, pyin_shift):
    n_beats = (len(edges) - 1) // 2
    whole_hit = whole_heard = 0
    off_hit = off_heard = 0
    down_hit = down_heard = 0
    bass_hit = bass_heard = 0
    whole_miss = []
    down_on_attack = []
    for i in range(n_beats):
        whole_win = shifted_window(edges, 2 * i, 2, pyin_shift)
        down_win = shifted_window(edges, 2 * i, 1, pyin_shift)
        off_win = shifted_window(edges, 2 * i + 1, 1, pyin_shift)
        sung = median_on(midi, whole_win)
        if sung is None:
            continue
        whole_heard += 1
        bass_heard += 1
        whole_pc = int(round(sung)) % 12
        down_slot = i * 2 + grid_shift
        off_slot = i * 2 + 1 + grid_shift
        if whole_pc in chord_pcs(voices, down_slot):
            whole_hit += 1
        else:
            whole_miss.append(i)
        written_bass = bass_at(voices, down_slot)
        if written_bass is not None and abs(written_bass - sung) <= 1.5:
            bass_hit += 1
        down = median_on(midi, down_win)
        if down is not None:
            down_heard += 1
            down_pc = int(round(down)) % 12
            if down_pc in chord_pcs(voices, down_slot):
                down_hit += 1
                down_on_attack.append(i)
        off = median_on(midi, off_win)
        if off is not None:
            off_heard += 1
            off_pc = int(round(off)) % 12
            if off_pc in chord_pcs(voices, off_slot):
                off_hit += 1
    return {
        "grid_shift": grid_shift,
        "pyin_shift": pyin_shift,
        "whole_hit": whole_hit,
        "whole_heard": whole_heard,
        "off_hit": off_hit,
        "off_heard": off_heard,
        "down_hit": down_hit,
        "down_heard": down_heard,
        "bass_hit": bass_hit,
        "bass_heard": bass_heard,
        "whole_miss": whole_miss,
    }


def fmt_row(row):
    return (
        f"grid {row['grid_shift']:+d} pyin {row['pyin_shift']:+d}  "
        f"class {row['whole_hit']}/{row['whole_heard']}  "
        f"offbeat {row['off_hit']}/{row['off_heard']}  "
        f"downbeat-half {row['down_hit']}/{row['down_heard']}  "
        f"Bass {row['bass_hit']}/{row['bass_heard']}"
    )


def interesting(row, baseline_down_hit):
    if row["grid_shift"] == 0 and row["pyin_shift"] == 0:
        return False
    if row["whole_hit"] <= GATE_CLASS:
        return False
    if row["bass_hit"] < GATE_BASS:
        return False
    return row["down_hit"] > baseline_down_hit


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    studio = json.loads((SONG / "passed-studio.json").read_text())
    octave = json.loads((SONG / "passed-octave.json").read_text())
    print("same json", studio == octave)
    if studio != octave:
        print("STOP: passed-studio.json differs from passed-octave.json")
        return 2

    voices = chord.voices_from_json(studio)
    beats = np.asarray(studio["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    finite = midi[np.isfinite(midi)]
    pyin_median = float(np.median(finite))
    print(f"pyin median {pyin_median:.2f} frames {len(midi)} voiced {len(finite)}")
    print("listen chroma lag applied to pyin: no")

    notes = sum(len(v) for v in voices)
    sets = diag.miss_sets(voices, midi, beats)
    bass_hit, bass_heard = weak.bass_match(voices, studio["beat_seconds"])
    leaps = weak.real_leaps(voices)
    clash = float(weak.score_voices(voices, studio)["clash"])
    print(f"notes {notes}")
    print(f"class {sets['whole_hit']}/{sets['heard']}")
    print(f"Bass {bass_hit}/{bass_heard}")
    print(f"leaps {leaps}")
    print(f"clash {clash:.1f}")
    print("grid_misfit", studio.get("grid_misfit"))
    print(f"first beat_seconds {float(beats[0]):.3f}")
    print(f"last beat_seconds {float(beats[-1]):.3f}")
    print(f"n beat_seconds {len(beats)} intervals {len(beats) - 1}")
    print("beat 39", diag.fmt_satb(diag.sounding(voices, 78)))

    mismatch = []
    if notes != GATE_NOTES:
        mismatch.append(f"notes {notes} != {GATE_NOTES}")
    if sets["whole_hit"] != GATE_CLASS or sets["heard"] != 148:
        mismatch.append(f"class {sets['whole_hit']}/{sets['heard']} != {GATE_CLASS}/148")
    if bass_hit != GATE_BASS or bass_heard != 148:
        mismatch.append(f"Bass {bass_hit}/{bass_heard} != {GATE_BASS}/148")
    if leaps != GATE_LEAPS:
        mismatch.append(f"leaps {leaps} != {GATE_LEAPS}")
    if abs(clash - GATE_CLASH) > 1e-9:
        mismatch.append(f"clash {clash} != {GATE_CLASH}")
    if mismatch:
        print("STOP: baseline differs")
        for line in mismatch:
            print(" ", line)
        return 2

    print("baseline remasure matches expected 1199 / 122/148 / 90/148 / 14 / 4.5")
    print()
    print("FROZEN RULE")
    print(
        "Is the remaining class miss mostly a timing error? Score whole-beat "
        "class match and offbeat class match after shifting the written chord "
        "grid by -2, -1, 0, +1, and +2 half-beat slots, and after shifting the "
        "pyin windows by -1, 0, and +1 half beat. Also score Bass match within "
        "1.5 semitones of the whole-beat pyin median under the same shifts."
    )
    print(
        "A timing repair is interesting only if a nonzero shift raises "
        "whole-beat class above 122/148 AND does not drop Bass match below "
        "90/148. A class rise that comes from comparing a beat to the "
        "neighboring beat's chord is not a match unless the downbeat-half "
        "class also moves onto the chord heard at that attack."
    )
    print("Do not adopt a shift. Do not rewrite notes.")
    print()

    edges = half_edges(beats)
    baseline = score_shift(voices, edges, midi, 0, 0)
    print("ZERO-SHIFT BASELINE")
    print(fmt_row(baseline))
    print(
        f"report current class {GATE_CLASS}/148 as the zero-shift baseline; "
        f"probe class {baseline['whole_hit']}/{baseline['whole_heard']}"
    )
    if baseline["whole_hit"] != GATE_CLASS or baseline["bass_hit"] != GATE_BASS:
        print("STOP: zero-shift probe does not match the remasured baseline")
        return 2

    print()
    print("GRID SHIFTS (pyin windows unshifted)")
    grid_rows = []
    for k in GRID_SHIFTS:
        row = score_shift(voices, edges, midi, k, 0)
        grid_rows.append(row)
        print(fmt_row(row))

    print()
    print("PYIN WINDOW SHIFTS (written grid unshifted)")
    pyin_rows = []
    for s in PYIN_SHIFTS:
        row = score_shift(voices, edges, midi, 0, s)
        pyin_rows.append(row)
        print(fmt_row(row))

    print()
    print("DOWNBEAT-HALF CHECK")
    print(
        "Zero-shift downbeat-half class "
        f"{baseline['down_hit']}/{baseline['down_heard']}. "
        "A nonzero shift is supported only when whole-beat class rises above "
        "122, Bass stays at least 90, and downbeat-half class also rises."
    )
    candidates = []
    class_up_bass_ok = []
    for row in grid_rows + [r for r in pyin_rows if r["pyin_shift"] != 0]:
        rise = row["whole_hit"] > GATE_CLASS
        bass_ok = row["bass_hit"] >= GATE_BASS
        down_ok = row["down_hit"] > baseline["down_hit"]
        print(
            f"  {fmt_row(row)}  class_up {rise}  bass_ok {bass_ok}  "
            f"downbeat_half_up {down_ok}"
        )
        if rise and bass_ok:
            class_up_bass_ok.append(row)
            if down_ok:
                candidates.append(row)

    best = max(
        grid_rows + pyin_rows,
        key=lambda r: (r["whole_hit"], r["bass_hit"], r["down_hit"]),
    )
    print()
    print(
        f"best shifted class {best['whole_hit']}/{best['whole_heard']} "
        f"Bass {best['bass_hit']}/{best['bass_heard']} "
        f"at grid {best['grid_shift']:+d} pyin {best['pyin_shift']:+d}"
    )
    print("class-up and Bass-ok shifts", len(class_up_bass_ok))
    print("downbeat-half supports a shift", bool(candidates))
    verdict = "CANDIDATE" if candidates else "NO RULE"
    print("VERDICT", verdict)
    print("adopted shift: none")
    return 0


if __name__ == "__main__":
    sys.exit(main())
