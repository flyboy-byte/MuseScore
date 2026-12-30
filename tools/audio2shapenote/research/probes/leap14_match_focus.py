#!/usr/bin/env python3
"""Focus the Bass 41.5 and Baritone 142 leap half-beats.

Diagnosis only. Does not edit the engine. Does not reconvert. Does not score hymns.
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
import music
import v2
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import weak_leap_probe as weak
import class_downbeat_diag as diag
import leap14_bass_diag as leap

SONG = Path(__file__).resolve().parent
PARTS = diag.PARTS
RANGES = diag.RANGES


def bp_mean(note, times, t0, t1, midi_n):
    i, j = np.searchsorted(times, [t0, t1])
    window = note[i:max(j, i + 1)]
    k = int(midi_n) - 21
    if window.size == 0 or not (0 <= k < window.shape[1]):
        return 0.0
    return float(window[:, k].mean())


def cqt_mean(cqt, times, t0, t1, midi_n):
    mask = (times >= t0) & (times < t1)
    k = int(midi_n) - 36
    if not np.any(mask) or k < 0 or k >= cqt.shape[0]:
        return 0.0
    return float(np.abs(cqt)[k, mask].mean())


def class_cover(voices, beats, midi):
    hit = heard = 0
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        if int(round(sung)) % 12 in diag.pcs(diag.sounding(voices, i * 2)):
            hit += 1
    return hit, heard


def bass_match(voices, beats, midi):
    hit = heard = 0
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        written = next((m for su, du, m in voices[3] if su <= i * 2 < su + du), None)
        if written is not None and abs(written - sung) <= 1.5:
            hit += 1
    return hit, heard


def clash_of(voices, report):
    parts = [[[su / 2, du / 2, m] for su, du, m in v] for v in voices]
    return float(music.plausibility(parts, report["sharps"])["clash"])


def note_legal(voices, part, idx):
    su, du, _old = voices[part][idx]
    fails = []
    for slot in range(su, su + du):
        now = diag.sounding(voices, slot)
        if not diag.slot_ok(now):
            fails.append((slot, now))
    return fails


def dump_slot(label, voices, slot, beats, midi, note, times, cqt, cqt_times, pitches):
    t0, t1 = leap.half_window(beats, slot)
    now = diag.sounding(voices, slot)
    half = leap.half_median(midi, beats, slot)
    print(f"{label} slot {slot} beat {slot / 2:g} SATB {diag.fmt_satb(now)} pyin {half} legal {diag.slot_ok(now)}")
    for midi_n in pitches:
        print(
            f"  {diag.midi_name(midi_n)} BP {bp_mean(note, times, t0, t1, midi_n):.3f} "
            f"CQT {cqt_mean(cqt, cqt_times, t0, t1, midi_n):.3f}"
        )
    bass_top = sorted(
        ((bp_mean(note, times, t0, t1, m), m) for m in range(36, 56)),
        reverse=True,
    )[:6]
    bari_top = sorted(
        ((bp_mean(note, times, t0, t1, m), m) for m in range(43, 68)),
        reverse=True,
    )[:6]
    all_top = sorted(
        ((bp_mean(note, times, t0, t1, m), m) for m in range(36, 82)),
        reverse=True,
    )[:6]
    print("  BP bass", " ".join(f"{diag.midi_name(m)}:{v:.3f}" for v, m in bass_top))
    print("  BP bari", " ".join(f"{diag.midi_name(m)}:{v:.3f}" for v, m in bari_top))
    print("  BP all ", " ".join(f"{diag.midi_name(m)}:{v:.3f}" for v, m in all_top))


def try_moves(voices, report, beats, midi, moves, label):
    trial = voices
    for part, idx, pitch in moves:
        trial = leap.rewrite_note(trial, part, idx, pitch)
    legal = True
    for part, idx, _pitch in moves:
        fails = note_legal(trial, part, idx)
        if fails:
            legal = False
            for slot, now in fails:
                print(f"  illegal {label} {PARTS[part]} slot {slot} {diag.fmt_satb(now)}")
    leaps = weak.real_leaps(trial)
    clash = clash_of(trial, report)
    bass, heard = bass_match(trial, beats, midi)
    cls, _ = class_cover(trial, beats, midi)
    print(
        f"TRY {label} legal {legal} leaps {leaps} clash {clash} "
        f"Bass {bass}/{heard} class {cls}/{heard}"
    )
    return trial


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    note, times = cache["note"], cache["times"]
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    cqt, cqt_times = cqt_z["cqt"], cqt_z["times"]

    print("Bass notes around 41-43")
    for i, item in enumerate(voices[3]):
        if 78 <= item[0] <= 90:
            print(f"  idx {i} slot {item[0]} dur {item[1]} {diag.midi_name(item[2])}")
    print("Baritone notes around 141-143")
    for i, item in enumerate(voices[2]):
        if 278 <= item[0] <= 290:
            print(f"  idx {i} slot {item[0]} dur {item[1]} {diag.midi_name(item[2])}")
    print("Tenor notes around 114-120")
    for i, item in enumerate(voices[0]):
        if 226 <= item[0] <= 242:
            print(f"  idx {i} slot {item[0]} dur {item[1]} {diag.midi_name(item[2])}")

    pitches_b = [40, 41, 42, 43, 44, 45, 47, 49, 52, 54, 55]
    for slot in (82, 83, 84, 85, 86):
        dump_slot("bass-area", voices, slot, beats, midi, note, times, cqt, cqt_times, pitches_b)

    pitches_r = [44, 45, 47, 52, 54, 55, 56, 59]
    for slot in (282, 283, 284, 285, 286):
        dump_slot("bari-142", voices, slot, beats, midi, note, times, cqt, cqt_times, pitches_r)

    pitches_t = [56, 64, 67, 68, 71]
    for slot in (229, 230, 234, 235, 236, 237, 239):
        dump_slot("tenor-118", voices, slot, beats, midi, note, times, cqt, cqt_times, pitches_t)

    # locate indices
    def find(part, slot):
        for i, item in enumerate(voices[part]):
            if item[0] <= slot < item[0] + item[1]:
                return i
        return None

    b_prev = find(3, 82)
    b_src = find(3, 83)
    b_dst = find(3, 85)
    b_nxt = find(3, 86)
    print("bass idx", b_prev, b_src, b_dst, b_nxt)
    print("bass notes", voices[3][b_prev], voices[3][b_src], voices[3][b_dst], voices[3][b_nxt])

    for cand in range(36, 56):
        if cand == 45:
            continue
        try_moves(voices, report, beats, midi, [(3, b_src, cand)], f"Bass src A2->{diag.midi_name(cand)}")

    print("--- prev+source G3 ---")
    for pc in range(36, 56):
        try_moves(
            voices,
            report,
            beats,
            midi,
            [(3, b_prev, pc), (3, b_src, 55)],
            f"Bass prev {diag.midi_name(voices[3][b_prev][2])}->{diag.midi_name(pc)} src A2->G3",
        )

    print("--- source G3 + dest stay, helper ---")
    for hp in range(3):
        hidx = find(hp, 83)
        if hidx is None:
            continue
        written = voices[hp][hidx][2]
        lo, hi = RANGES[hp]
        for hc in range(lo, hi + 1):
            if hc == written:
                continue
            try_moves(
                voices,
                report,
                beats,
                midi,
                [(3, b_src, 55), (hp, hidx, hc)],
                f"Bass src A2->G3 {PARTS[hp]} {diag.midi_name(written)}->{diag.midi_name(hc)}",
            )

    r_prev = find(2, 282)
    r_src = find(2, 284)
    r_dst = find(2, 285)
    print("bari idx", r_prev, r_src, r_dst)
    print("bari notes", voices[2][r_prev], voices[2][r_src], voices[2][r_dst])
    for cand in range(43, 68):
        if cand == 56:
            continue
        try_moves(voices, report, beats, midi, [(2, r_src, cand)], f"Bari src G#3->{diag.midi_name(cand)}")
    print("--- bari prev+source toward G#2 or B2 ---")
    for pc in range(43, 68):
        for sc in (44, 45, 47, 52, 54, 55):
            try_moves(
                voices,
                report,
                beats,
                midi,
                [(2, r_prev, pc), (2, r_src, sc)],
                f"Bari prev {diag.midi_name(voices[2][r_prev][2])}->{diag.midi_name(pc)} src G#3->{diag.midi_name(sc)}",
            )


if __name__ == "__main__":
    main()
