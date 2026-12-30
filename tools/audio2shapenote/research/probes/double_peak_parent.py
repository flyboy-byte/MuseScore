#!/usr/bin/env python3
"""Doubled-part moves onto a missing Basic Pitch peak. Diagnosis only.

Frozen before scoring:
When two parts write the same pitch and a Basic Pitch peak at or above 0.45
is more than 1 semitone from every written pitch, one doubled part may move
onto that peak only if the other copy keeps the old pitch.

A survivor must keep the old pitch written, keep a legal chord, stay in the
part range, add no real leap, and hold clash <= 4.5, Bass >= 90/148, and
class >= 122/148. Vocal CQT at the new pitch must be at least the CQT of the
pitch being left, when both pitches are inside the CQT range.

Does not edit the engine. Does not reconvert the MP3.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("MKL_NUM_THREADS", "4")

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import weak_leap_probe as weak
import class_downbeat_diag as diag
import bp_peak_cover_diag as peak

SONG = Path(__file__).resolve().parent
PARTS = diag.PARTS
RANGES = diag.RANGES
NAMES = diag.NAMES


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def replace_slot(voices, slot, part, midi):
    out = []
    for p, notes in enumerate(voices):
        built = []
        for su, du, m in notes:
            if p != part or not (su <= slot < su + du):
                built.append((su, du, m))
                continue
            if slot > su:
                built.append((su, slot - su, m))
            built.append((slot, 1, midi))
            end = su + du
            if slot + 1 < end:
                built.append((slot + 1, end - (slot + 1), m))
        out.append(built)
    return out


def real_leaps(voices):
    return weak.score_voices(voices, {"sharps": 4})["leaps"]


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    cqt = np.load(SONG / "vocals.cqt.npz")
    note, times = cache["note"], cache["times"]
    base = weak.score_voices(voices, report)
    bass0, heard = peak.bass_match(voices, beats, midi)
    cls0, heard_cls, _, _ = peak.class_cover(voices, beats, midi)
    print(f"BASE notes {base['notes']} clash {base['clash']} leaps {base['leaps']} "
          f"Bass {bass0}/{heard} class {cls0}/{heard_cls} pyin {float(np.nanmedian(midi)):.2f}")

    end = max(su + du for part in voices for su, du, _ in part)
    missing_halves = 0
    doubled_cases = 0
    trials = []
    reasons = {}
    for slot in range(end):
        now = sounding(voices, slot)
        written = [m for m in now if m is not None]
        t0, t1 = peak.half_window(beats, slot)
        mean = peak.bp_mean(note, times, t0, t1)
        curve = peak.cqt_mean_curve(cqt["cqt"], cqt["times"], t0, t1)
        missing = [(m, v) for m, v in peak.peaks_of(mean, 0.45) if not peak.covered(m, written)]
        if not missing:
            continue
        missing_halves += 1
        counts = {}
        for m in written:
            counts[m] = counts.get(m, 0) + 1
        doubled = [m for m, n in counts.items() if n >= 2]
        if not doubled:
            reasons["no doubled pitch"] = reasons.get("no doubled pitch", 0) + 1
            continue
        doubled_cases += 1
        for target, strength in missing:
            for old in doubled:
                members = [p for p in range(4) if now[p] == old]
                for part in members:
                    why = []
                    if not (RANGES[part][0] <= target <= RANGES[part][1]):
                        why.append("range")
                    trial_now = list(now)
                    trial_now[part] = target
                    if any(m is None for m in trial_now):
                        why.append("silence")
                    elif not (trial_now[0] >= trial_now[1] >= trial_now[2] >= trial_now[3]):
                        why.append("order")
                    if not v2.is_chord({int(m) % 12 for m in trial_now if m is not None}):
                        why.append("chord")
                    if slot and sounding(voices, slot - 1)[part] is not None:
                        prev = sounding(voices, slot - 1)[part]
                        if abs(target - prev) >= 8 and abs(old - prev) < 8:
                            why.append("leap-prev")
                    if slot + 1 < end and sounding(voices, slot + 1)[part] is not None:
                        nxt = sounding(voices, slot + 1)[part]
                        if abs(target - nxt) >= 8 and abs(old - nxt) < 8:
                            why.append("leap-next")
                    cqt_new = peak.cqt_at(curve, target)
                    cqt_old = peak.cqt_at(curve, old)
                    if cqt_new is not None and cqt_old is not None and cqt_new + 1e-9 < cqt_old:
                        why.append("cqt")
                    trial = replace_slot(voices, slot, part, target)
                    scored = weak.score_voices(trial, report)
                    bass, _ = peak.bass_match(trial, beats, midi)
                    cls, _, _, _ = peak.class_cover(trial, beats, midi)
                    if scored["clash"] > 4.5:
                        why.append("clash")
                    if bass < 90:
                        why.append("bass")
                    if cls < 122:
                        why.append("class")
                    if scored["leaps"] > base["leaps"]:
                        why.append("leaps")
                    row = {
                        "slot": slot / 2,
                        "part": PARTS[part],
                        "old": NAMES[old % 12] + str(old // 12 - 1),
                        "new": NAMES[target % 12] + str(target // 12 - 1),
                        "bp": round(strength, 3),
                        "bp_old": round(peak.bp_at(mean, old), 3),
                        "cqt_new": None if cqt_new is None else round(cqt_new, 3),
                        "cqt_old": None if cqt_old is None else round(cqt_old, 3),
                        "clash": scored["clash"],
                        "leaps": scored["leaps"],
                        "bass": bass,
                        "class": cls,
                        "why": why or ["SURVIVOR"],
                    }
                    trials.append(row)

    survivors = [r for r in trials if r["why"] == ["SURVIVOR"]]
    print(f"missing halves {missing_halves} doubled missing halves {doubled_cases} trials {len(trials)} survivors {len(survivors)}")
    fail = {}
    for row in trials:
        key = ",".join(row["why"])
        fail[key] = fail.get(key, 0) + 1
    print("fail reasons", sorted(fail.items(), key=lambda kv: -kv[1])[:12])
    print("missing-half reasons", reasons)
    for row in survivors[:20]:
        print("SURVIVOR", row)
    # nearest misses: only one failure
    near = [r for r in trials if len(r["why"]) == 1 and r["why"] != ["SURVIVOR"]]
    print(f"single-reason misses {len(near)}")
    for row in near[:25]:
        print("NEAR", row)

    print("--- half 33.5 ---")
    slot = 67
    now = sounding(voices, slot)
    t0, t1 = peak.half_window(beats, slot)
    mean = peak.bp_mean(note, times, t0, t1)
    curve = peak.cqt_mean_curve(cqt["cqt"], cqt["times"], t0, t1)
    print("written", now, "time", t0)
    for midi_n in (61, 59, 64, 56, 45):
        print(f"  midi {midi_n} bp {peak.bp_at(mean, midi_n):.3f} cqt {peak.cqt_at(curve, midi_n)}")

    print("--- nine downbeat misses ---")
    for beat in (7, 43, 68, 85, 93, 107, 150, 154, 178):
        slot = beat * 2
        now = sounding(voices, slot)
        t0, t1 = peak.half_window(beats, slot)
        mean = peak.bp_mean(note, times, t0, t1)
        curve = peak.cqt_mean_curve(cqt["cqt"], cqt["times"], t0, t1)
        down = diag.downbeat_median(midi, beats, beat)
        whole = diag.beat_median(midi, beats, beat)
        print(f"beat {beat} down {None if down is None else round(down, 2)} whole {None if whole is None else round(whole, 2)} written {now}")
        if down is not None:
            pc = int(round(down)) % 12
            # strongest BP bin of that class
            best = max(range(note.shape[1]), key=lambda k: mean[k] if (21 + k) % 12 == pc else -1)
            print(f"  heard class bp midi {21+best} {mean[best]:.3f} cqt {peak.cqt_at(curve, 21+best)}")
        for m in now:
            if m is None:
                continue
            print(f"  written {m} bp {peak.bp_at(mean, m):.3f} cqt {peak.cqt_at(curve, m)}")


if __name__ == "__main__":
    main()
