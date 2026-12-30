#!/usr/bin/env python3
"""Offbeat class missing from the chord, when pyin, Basic Pitch, and CQT agree.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Frozen before scoring.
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
import dev_leap_check as dev
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import class_downbeat_diag as diag
import class_remain_824_diag as rem
import weak_leap_probe as weak

SONG = Path(__file__).resolve().parent
HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
NAMES = "C C# D D# E F F# G G# A A# B".split()
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))


def bp_mean(note, times, t0, t1):
    i, j = np.searchsorted(times, [t0, t1])
    window = note[i:max(j, i + 1)]
    return window.mean(axis=0)


def cqt_mean(cqt, times, t0, t1):
    mask = (times >= t0) & (times < t1)
    if not np.any(mask):
        return np.zeros(cqt.shape[0], float)
    return np.abs(cqt)[:, mask].mean(axis=1)


def loudest_class(curve, midi0):
    best = {}
    for i, value in enumerate(curve):
        midi_n = midi0 + i
        pc = midi_n % 12
        if pc not in best or float(value) > best[pc][0]:
            best[pc] = (float(value), midi_n)
    pc = max(best, key=lambda item: best[item][0])
    return pc, best[pc][1], best[pc][0]


def class_strength(curve, midi0, pc):
    best_v, best_m = -1.0, None
    for i, value in enumerate(curve):
        midi_n = midi0 + i
        if midi_n % 12 == pc and float(value) > best_v:
            best_v, best_m = float(value), midi_n
    return best_m, best_v


def order_ok(now):
    prev = 999
    for midi_n in now:
        if midi_n is None:
            continue
        if midi_n > prev:
            return False
        prev = midi_n
    return True


def name(midi_n):
    if midi_n is None:
        return "-"
    return f"{NAMES[midi_n % 12]}{midi_n // 12 - 1}"


def rewrite_slot(voices, part, slot, pitch):
    idx, note = diag.note_at(voices[part], slot)
    if note is None:
        return None
    if note[1] == 1 and note[0] == slot:
        return diag.rewrite_note(voices, part, idx, pitch)
    return rem.slot_rewrite(voices, part, slot, pitch)


def scan(voices, beats, midi, note, times, cqt, cqt_times):
    rows = []
    heard = missing = 0
    for beat in range(len(beats) - 1):
        off = diag.offbeat_median(midi, beats, beat)
        if off is None:
            continue
        heard += 1
        pc = int(round(float(off))) % 12
        slot = beat * 2 + 1
        now = diag.sounding(voices, slot)
        written = {m % 12 for m in now if m is not None}
        if pc in written:
            continue
        missing += 1
        t0 = float(beats[beat])
        t1 = float(beats[beat + 1])
        mid = t0 + 0.5 * (t1 - t0)
        bp = bp_mean(note, times, mid, t1)
        curve = cqt_mean(cqt, cqt_times, mid, t1)
        bp_pc, bp_midi, bp_v = loudest_class(bp, 21)
        cq_pc, cq_midi, cq_v = loudest_class(curve, 36)
        agree = bp_pc == pc and cq_pc == pc
        rows.append({
            "beat": beat,
            "slot": slot,
            "off": float(off),
            "pc": pc,
            "chord": now,
            "bp_pc": bp_pc,
            "bp_midi": bp_midi,
            "bp": bp_v,
            "cqt_pc": cq_pc,
            "cqt_midi": cq_midi,
            "cqt": cq_v,
            "agree": agree,
            "bp_curve": bp,
            "cqt_curve": curve,
        })
    return heard, missing, rows


def one_part_moves(voices, row, song_gates, beats, midi, report):
    slot = row["slot"]
    target = row["bp_midi"]
    now = row["chord"]
    survivors = []
    for part, old in enumerate(now):
        if old is None or old == target:
            continue
        lo, hi = RANGES[part]
        if not lo <= target <= hi:
            continue
        trial = rewrite_slot(voices, part, slot, target)
        if trial is None:
            continue
        after = diag.sounding(trial, slot)
        pcs = {m % 12 for m in after if m is not None}
        if row["pc"] not in pcs or not v2.is_chord(pcs) or not order_ok(after):
            continue
        left_bp = float(row["bp_curve"][old - 21]) if 21 <= old <= 108 else 0.0
        new_bp = float(row["bp_curve"][target - 21])
        left_cqt = float(row["cqt_curve"][old - 36]) if 36 <= old < 84 else 0.0
        new_cqt = float(row["cqt_curve"][target - 36]) if 36 <= target < 84 else 0.0
        if new_bp < left_bp or new_cqt < left_cqt:
            continue
        leaps = weak.real_leaps(trial)
        if leaps > weak.real_leaps(voices):
            continue
        met = None
        if song_gates:
            met = rem.metrics(trial, beats, midi, report)
            if met["class"] < 122 or met["bass"] < 90 or met["leaps"] > 14 or met["clash"] > 4.5:
                continue
        survivors.append({
            "part": PARTS[part],
            "part_i": part,
            "old": name(old),
            "new": name(target),
            "bp_old": left_bp,
            "bp_new": new_bp,
            "cqt_old": left_cqt,
            "cqt_new": new_cqt,
            "metrics": met,
            "after": trial,
        })
    survivors.sort(key=lambda item: (0 if item["part_i"] == 3 else 1, item["part_i"]))
    return survivors


def apply_rule(voices, beats, midi, note, times, cqt, cqt_times, report, song_gates):
    heard, missing, rows = scan(voices, beats, midi, note, times, cqt, cqt_times)
    fires = []
    current = voices
    for row in rows:
        if not row["agree"]:
            continue
        # Rescan chord on the current voices.
        row = dict(row)
        row["chord"] = diag.sounding(current, row["slot"])
        written = {m % 12 for m in row["chord"] if m is not None}
        if row["pc"] in written:
            continue
        moves = one_part_moves(current, row, song_gates, beats, midi, report)
        if not moves:
            continue
        chosen = moves[0]
        current = chosen["after"]
        fires.append({k: chosen[k] for k in chosen if k != "after"} | {"beat": row["beat"]})
    return current, fires, heard, missing, rows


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
    fixed, fires, heard, missing, rows = apply_rule(
        voices, beats, midi, cache["note"], cache["times"],
        cqt_z["cqt"], cqt_z["times"], report, song_gates=True,
    )
    agree = [row for row in rows if row["agree"]]
    print(f"offbeat heard {heard} missing {missing} agree {len(agree)}", flush=True)
    for row in rows:
        if not row["agree"]:
            continue
        print(
            f"agree beat {row['beat']} off {row['off']:.2f} {NAMES[row['pc']]} "
            f"BP {name(row['bp_midi'])} {row['bp']:.3f} CQT {name(row['cqt_midi'])} {row['cqt']:.3f} "
            f"chord {[name(m) for m in row['chord']]}",
            flush=True,
        )
        moves = one_part_moves(voices, row, True, beats, midi, report)
        print(f"  one-part survivors {len(moves)}", flush=True)
        for move in moves:
            print(
                f"  {move['part']} {move['old']}->{move['new']} "
                f"BP {move['bp_old']:.3f}->{move['bp_new']:.3f} "
                f"CQT {move['cqt_old']:.3f}->{move['cqt_new']:.3f} {move['metrics']}",
                flush=True,
            )
    after = rem.metrics(fixed, beats, midi, report)
    print(f"SONG APPLY fires {len(fires)} after {after}", flush=True)
    for fire in fires:
        print(f"  fire beat {fire['beat']} {fire['part']} {fire['old']}->{fire['new']}", flush=True)

    print("--- hymns ---", flush=True)
    before, after_rows = [], []
    moved = 0
    for hymn in HOLD:
        wav, hreport = dev.classic_report(hymn["name"])
        hnote, honset, htimes = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        decoded = rank3.decode_current(hnote, honset, htimes, hreport["sharps"], hreport["beat_seconds"], wav)
        hmidi = rank3.load_pyin(SONG / "dev-cache" / hymn["name"] / "pyin.npz", wav)
        hcqt = np.load(SONG / "dev-cache" / hymn["name"] / "cqt.npz")
        hbeats = np.asarray(hreport["beat_seconds"], float)
        hfixed, hfires, _, _, _ = apply_rule(
            decoded, hbeats, hmidi, hnote, htimes, hcqt["cqt"], hcqt["times"], hreport, song_gates=False,
        )
        moved += len(hfires)
        b = weak.score_voices(decoded, hreport, truth)
        a = weak.score_voices(hfixed, hreport, truth)
        before.append(b)
        after_rows.append(a)
        print(
            f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
            f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} moved {len(hfires)}",
            flush=True,
        )
        for fire in hfires:
            print(f"  hymn beat {fire['beat']} {fire['part']} {fire['old']}->{fire['new']}", flush=True)
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after_rows])) for k in keys}
    print(
        f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} "
        f"part {bm['part_f1']:.2f}->{am['part_f1']:.2f} moved {moved}",
        flush=True,
    )


if __name__ == "__main__":
    main()
