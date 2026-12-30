#!/usr/bin/env python3
"""List the 24 real leaps on the 19:40 score. Diagnosis only."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("MKL_NUM_THREADS", "4")
os.environ.setdefault("NUMBA_NUM_THREADS", "4")
os.environ.setdefault(
    "TMPDIR",
    "<repo>/tools/audio2shapenote/lab/out/audio-import-run/.tmp",
)

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import explain_chord_probe as chord
import weak_leap_probe as weak

SONG = Path(__file__).resolve().parent
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
NAMES = "C C# D D# E F F# G G# A A# B".split()
BASE_MIDI = 36
SR, HOP = 22050, 512


def midi_name(midi):
    midi = int(midi)
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def loudest_class(cqt, times, t0, t1):
    mask = (times >= t0) & (times < t1)
    if not np.any(mask):
        return None
    mag = np.abs(cqt)[:, mask].mean(axis=1)
    best = {}
    for i, value in enumerate(mag):
        pc = (BASE_MIDI + i) % 12
        best[pc] = max(best.get(pc, 0.0), float(value))
    return max(best, key=best.get)


def beat_window(beats, slot):
    beat_i = int(slot) // 2
    if beat_i >= len(beats) - 1:
        t0 = float(beats[min(beat_i, len(beats) - 1)])
        return t0, t0 + 0.5, beat_i
    return float(beats[beat_i]), float(beats[beat_i + 1]), beat_i


def pyin_median(midi, t0, t1):
    a = int(round(t0 * SR / HOP))
    b = int(round(t1 * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def hold_legal(voices, dest, src_midi, part):
    for slot in range(dest[0], dest[0] + dest[1]):
        now = sounding(voices, slot)
        trial = list(now)
        trial[part] = int(src_midi)
        heard = [m for m in trial if m is not None]
        if len(heard) < 2 or not order_ok(trial):
            return False
        if not v2.is_chord({int(m) % 12 for m in heard}):
            return False
    return True


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    pyin_midi = np.load(SONG / "passed-studio.pyin.npz")["midi"]
    z = np.load(SONG / "vocals.cqt.npz")
    cqt, times = np.abs(z["cqt"]), z["times"]
    print("cqt", cqt.shape, "pyin", pyin_midi.shape, "beats", len(beats), flush=True)
    print("score", weak.score_voices(voices, report), flush=True)
    print("bass", weak.bass_match(voices, report["beat_seconds"]), flush=True)
    print("class", chord.class_cover(voices, report), flush=True)
    print("real_leaps", weak.real_leaps(voices), flush=True)

    rows = []
    for part, notes in enumerate(voices):
        for prev, dest in zip(notes, notes[1:]):
            gap = dest[0] - (prev[0] + prev[1])
            if gap > 4 or abs(int(dest[2]) - int(prev[2])) < 8:
                continue
            src, dst = int(prev[2]), int(dest[2])
            t0, t1, dest_beat = beat_window(beats, dest[0])
            src_slot = prev[0] + prev[1] - 1
            s0, s1, src_beat = beat_window(beats, src_slot)
            sung = pyin_median(pyin_midi, t0, t1)
            sung_pc = None if sung is None else int(round(sung)) % 12
            dest_loud = loudest_class(cqt, times, t0, t1)
            src_loud_srcbeat = loudest_class(cqt, times, s0, s1)
            hold_ok = hold_legal(voices, dest, src, part)
            now = sounding(voices, dest[0])
            trial = list(now)
            trial[part] = src
            hold_start = (
                order_ok(trial)
                and v2.is_chord({int(m) % 12 for m in trial if m is not None})
            )
            dest_sung_class = sung_pc is not None and (dst % 12) == sung_pc
            src_sung_class = sung_pc is not None and (src % 12) == sung_pc
            dest_loudest = dest_loud is not None and (dst % 12) == dest_loud
            src_loudest_destbeat = dest_loud is not None and (src % 12) == dest_loud
            src_loudest_srcbeat = (
                src_loud_srcbeat is not None and (src % 12) == src_loud_srcbeat
            )
            pyin_hit = sung is not None and abs(dst - sung) <= 1.5
            src_pyin_hit = sung is not None and abs(src - sung) <= 1.5
            bass_pyin = part == 3 and pyin_hit
            candidate = (
                (not dest_loudest)
                and src_loudest_destbeat
                and hold_ok
                and not bass_pyin
            )
            candidate_srcbeat = (
                (not dest_loudest)
                and src_loudest_srcbeat
                and hold_ok
                and not bass_pyin
            )
            rows.append({
                "part": PARTS[part],
                "slot": dest[0],
                "src_slot": src_slot,
                "src": src,
                "dst": dst,
                "iv": abs(dst - src),
                "dur": dest[1],
                "gap": gap,
                "dest_beat": dest_beat,
                "src_beat": src_beat,
                "sung": sung,
                "sung_pc": sung_pc,
                "dest_sung_class": dest_sung_class,
                "src_sung_class": src_sung_class,
                "dest_loud": dest_loud,
                "src_loud_srcbeat": src_loud_srcbeat,
                "dest_loudest": dest_loudest,
                "src_loudest_destbeat": src_loudest_destbeat,
                "src_loudest_srcbeat": src_loudest_srcbeat,
                "hold_ok": hold_ok,
                "hold_start": hold_start,
                "pyin_hit": pyin_hit,
                "src_pyin_hit": src_pyin_hit,
                "bass_pyin": bass_pyin,
                "candidate": candidate,
                "candidate_srcbeat": candidate_srcbeat,
            })

    rows.sort(key=lambda r: (r["slot"], r["part"]))
    print(
        "part slot src dst iv dur dest_sung dest_loud hold pyin_hit "
        "src_loud_dest src_loud_src sung src_pyin cand cand_srcbeat",
        flush=True,
    )
    for r in rows:
        sung = "-" if r["sung"] is None else f"{r['sung']:.2f}"
        loud = "-" if r["dest_loud"] is None else NAMES[r["dest_loud"]]
        src_loud = "-" if r["src_loud_srcbeat"] is None else NAMES[r["src_loud_srcbeat"]]
        print(
            f"{r['part']:8} slot {r['slot']:3d} {midi_name(r['src']):4}->{midi_name(r['dst']):4} "
            f"MIDI {r['src']:2d}->{r['dst']:2d} iv {r['iv']:2d} dur {r['dur']} "
            f"dest_sung={int(r['dest_sung_class'])} dest_loud={int(r['dest_loudest'])} "
            f"hold={int(r['hold_ok'])} pyin_hit={int(r['pyin_hit'])} "
            f"src_loud_dest={int(r['src_loudest_destbeat'])} "
            f"src_loud_src={int(r['src_loudest_srcbeat'])} "
            f"sung={sung} loud_dest={loud} loud_src={src_loud} "
            f"src_sung={int(r['src_sung_class'])} src_pyin={int(r['src_pyin_hit'])} "
            f"bass_pyin={int(r['bass_pyin'])} cand={int(r['candidate'])} "
            f"cand_src={int(r['candidate_srcbeat'])}",
            flush=True,
        )

    n = len(rows)
    print("N", n, flush=True)
    keys = [
        "dest_sung_class",
        "src_sung_class",
        "dest_loudest",
        "src_loudest_destbeat",
        "src_loudest_srcbeat",
        "hold_ok",
        "hold_start",
        "pyin_hit",
        "src_pyin_hit",
        "bass_pyin",
        "candidate",
        "candidate_srcbeat",
    ]
    for key in keys:
        print(f"COUNT {key} {sum(int(r[key]) for r in rows)}/{n}", flush=True)
    print(
        "COUNT dest_not_loud",
        sum(int(not r["dest_loudest"]) for r in rows),
        "/",
        n,
        flush=True,
    )
    print(
        "COUNT dest_not_loud AND src_loud_dest",
        sum(int((not r["dest_loudest"]) and r["src_loudest_destbeat"]) for r in rows),
        "/",
        n,
        flush=True,
    )
    print(
        "COUNT dest_not_loud AND src_loud_src",
        sum(int((not r["dest_loudest"]) and r["src_loudest_srcbeat"]) for r in rows),
        "/",
        n,
        flush=True,
    )
    print(
        "COUNT dest_not_sung",
        sum(int(not r["dest_sung_class"]) for r in rows),
        "/",
        n,
        flush=True,
    )
    print(
        "COUNT dest_not_sung AND src_sung AND hold",
        sum(int((not r["dest_sung_class"]) and r["src_sung_class"] and r["hold_ok"]) for r in rows),
        "/",
        n,
        flush=True,
    )
    print(
        "COUNT dest_not_pyin AND src_pyin AND hold",
        sum(int((not r["pyin_hit"]) and r["src_pyin_hit"] and r["hold_ok"]) for r in rows),
        "/",
        n,
        flush=True,
    )
    print(
        "COUNT Bass dest_not_pyin AND src_pyin AND hold",
        sum(
            int(
                r["part"] == "Bass"
                and (not r["pyin_hit"])
                and r["src_pyin_hit"]
                and r["hold_ok"]
            )
            for r in rows
        ),
        flush=True,
    )
    print(
        "COUNT Bass dest_pyin",
        sum(int(r["part"] == "Bass" and r["pyin_hit"]) for r in rows),
        "/",
        sum(int(r["part"] == "Bass") for r in rows),
        flush=True,
    )
    by_part = {}
    for r in rows:
        by_part[r["part"]] = by_part.get(r["part"], 0) + 1
    print("BY_PART", by_part, flush=True)
    print(
        "CANDIDATES",
        [
            (r["part"], r["slot"], midi_name(r["src"]), midi_name(r["dst"]))
            for r in rows
            if r["candidate"]
        ],
        flush=True,
    )
    print(
        "CANDIDATES_SRCBEAT",
        [
            (r["part"], r["slot"], midi_name(r["src"]), midi_name(r["dst"]))
            for r in rows
            if r["candidate_srcbeat"]
        ],
        flush=True,
    )
    print(
        "HOLD_OK_NOT_SUNG",
        [
            (r["part"], r["slot"], midi_name(r["src"]), midi_name(r["dst"]),
             int(r["dest_sung_class"]), int(r["src_sung_class"]), int(r["pyin_hit"]))
            for r in rows
            if r["hold_ok"]
        ],
        flush=True,
    )


if __name__ == "__main__":
    main()
