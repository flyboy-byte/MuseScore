#!/usr/bin/env python3
"""Half-beat diagnosis of the six listen weak measures, with class-miss split.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Does not overwrite weak_measure_diag.py. Song pyin is already MIDI.
Listen chroma lag is not applied.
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
WEAK = (11, 43, 37, 27, 17, 2)
KNOWN = (7, 31, 35, 40, 43, 44, 55, 59, 64, 67, 68, 85, 93, 106, 107, 117, 126, 145, 146, 150, 154, 167, 169, 170, 174, 178)


def measure_of(beat, pickup, meter):
    if beat < pickup:
        return 0
    return int((beat - pickup) // meter) + 1


def show(midi_n):
    return agree.name(midi_n)


def class_name(midi_n):
    if midi_n is None:
        return None
    return NAMES[int(round(float(midi_n))) % 12]


def fmt_med(midi_n):
    if midi_n is None:
        return "none"
    return f"{float(midi_n):.2f} {class_name(midi_n)}"


def chord_text(now):
    return " ".join(show(m) for m in now)


def classify(class_miss, down, down_pc, written):
    if not class_miss:
        return None
    if down is None:
        return "silent downbeat"
    if down_pc not in written:
        return "downbeat miss"
    return "smear"


def main():
    studio = SONG / "passed-studio.json"
    octave = SONG / "passed-octave.json"
    same = studio.read_bytes() == octave.read_bytes()
    print(f"JSON identical {same}", flush=True)
    report = json.loads(studio.read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    finite = midi[np.isfinite(midi)]
    pyin_med = float(np.median(finite)) if len(finite) else float("nan")
    print(f"pyin median {pyin_med:.2f} frames {len(midi)} converted {pyin_med > 80}", flush=True)
    cache = np.load(SONG / "v2-cache.npz")
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    pickup = float(report["pickup_beats"])
    meter = 4
    print(
        f"pickup {pickup} meter {report.get('time_signature')} bpm {report.get('bpm')} key {report.get('key')}",
        flush=True,
    )
    base = rem.metrics(voices, beats, midi, report)
    print(
        f"BASE notes {base['notes']} class {base['class']}/{base['heard']} "
        f"bass {base['bass']} leaps {base['leaps']} clash {base['clash']}",
        flush=True,
    )
    sets = diag.miss_sets(voices, midi, beats)
    print(f"whole_miss {sets['whole_miss']}", flush=True)
    print(f"known_match {list(sets['whole_miss']) == list(KNOWN)}", flush=True)

    split = {"downbeat miss": [], "smear": [], "silent downbeat": []}
    outside = []
    measure_counts = {}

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
            off_written = {m % 12 for m in off_now if m is not None}
            class_miss = False
            whole_pc = None
            if sung is not None:
                heard += 1
                whole_pc = int(round(float(sung))) % 12
                class_miss = whole_pc not in written
                if class_miss:
                    miss += 1
            down_pc = None if down is None else int(round(float(down))) % 12
            off_pc = None if off is None else int(round(float(off))) % 12
            t0, t1 = block.half_window(beats, beat, 0)
            bp = agree.bp_mean(cache["note"], cache["times"], t0, t1)
            curve = agree.cqt_mean(cqt_z["cqt"], cqt_z["times"], t0, t1)
            bp_pc, bp_midi, bp_v = agree.loudest_class(bp, 21)
            cq_pc, cq_midi, cq_v = agree.loudest_class(curve, 36)
            down_voiced, down_frames = block.voiced_count(midi, beats, beat, 0)
            off_voiced, off_frames = block.voiced_count(midi, beats, beat, 1)
            kind = classify(class_miss, down, down_pc, written)
            if kind:
                split[kind].append(beat)
                if beat not in KNOWN:
                    outside.append(beat)
            print(
                f"  beat {beat} t {beats[beat]:.3f} "
                f"whole {fmt_med(sung)} down {fmt_med(down)} off {fmt_med(off)} "
                f"down_voiced {down_voiced}/{down_frames} off_voiced {off_voiced}/{off_frames} "
                f"chord {chord_text(now)} offchord {chord_text(off_now)} "
                f"whole_class_missing {class_miss} "
                f"down_class_missing {None if down_pc is None else down_pc not in written} "
                f"off_class_missing {None if off_pc is None else off_pc not in off_written} "
                f"BP {show(bp_midi)} {bp_v:.3f} CQT {show(cq_midi)} {cq_v:.3f} "
                f"kind {kind or '-'}",
                flush=True,
            )
            if class_miss and whole_pc is not None:
                bp_m, bp_heard = agree.class_strength(bp, 21, whole_pc)
                cq_m, cq_heard = agree.class_strength(curve, 36, whole_pc)
                extra = ""
                if down_pc is not None and down_pc != whole_pc:
                    bp_dm, bp_down = agree.class_strength(bp, 21, down_pc)
                    cq_dm, cq_down = agree.class_strength(curve, 36, down_pc)
                    extra = (
                        f" down_heard BP {show(bp_dm)} {bp_down:.3f} "
                        f"CQT {show(cq_dm)} {cq_down:.3f}"
                    )
                print(
                    f"    miss_audio whole_class {NAMES[whole_pc]} "
                    f"BP {show(bp_m)} {bp_heard:.3f} CQT {show(cq_m)} {cq_heard:.3f}"
                    f"{extra}",
                    flush=True,
                )
        rate = 0.0 if heard == 0 else 100.0 * miss / heard
        measure_counts[measure] = (heard, miss, rate)
        print(f"  heard {heard} class_miss {miss} sung_missing {rate:.1f}%", flush=True)

    print("== class-miss split", flush=True)
    for kind in ("downbeat miss", "smear", "silent downbeat"):
        print(f"  {kind} {split[kind]} n {len(split[kind])}", flush=True)
    all_miss = split["downbeat miss"] + split["smear"] + split["silent downbeat"]
    print(f"  class_miss_beats {sorted(all_miss)} n {len(all_miss)}", flush=True)
    print(f"  outside_known {outside}", flush=True)
    print("== per-measure counts", flush=True)
    for measure in WEAK:
        heard, miss, rate = measure_counts[measure]
        print(f"  m.{measure} heard {heard} class_miss {miss} sung_missing {rate:.1f}%", flush=True)


if __name__ == "__main__":
    main()
