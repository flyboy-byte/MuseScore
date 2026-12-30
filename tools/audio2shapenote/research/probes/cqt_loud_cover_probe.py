#!/usr/bin/env python3
"""Cover a missing sung class only when it is the loudest vocal CQT class.

On the 19:40 score, 13 of 32 class misses already write the loudest CQT
class. This probe fires only when the tracked class is missing, in key,
and the loudest class in the beat-window vocal CQT. Frozen before scoring.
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
import dev_leap_check as dev
import weak_leap_probe as weak
import explain_chord_probe as chord
import rank3_cover_probe as rank3

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))
BASE_MIDI = 36
SR, HOP = 22050, 512


def load_cqt(path, wav):
    if path.exists():
        z = np.load(path)
        return np.abs(z["cqt"]), z["times"]
    import librosa
    y, sr = librosa.load(str(wav), sr=SR, mono=True)
    cqt = np.abs(librosa.cqt(y, sr=sr, hop_length=512, fmin=librosa.midi_to_hz(BASE_MIDI), n_bins=48))
    times = librosa.frames_to_time(np.arange(cqt.shape[1]), sr=sr, hop_length=512)
    np.savez(path, cqt=cqt, times=times)
    return cqt, times


def loudest_class(cqt, times, t0, t1):
    mask = (times >= t0) & (times < t1)
    if not np.any(mask):
        return None
    mag = cqt[:, mask].mean(axis=1)
    best = {}
    for i, value in enumerate(mag):
        pc = (BASE_MIDI + i) % 12
        best[pc] = max(best.get(pc, 0.0), float(value))
    return max(best, key=best.get)


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def cover_loud(voices, midi, cqt, times, beat_seconds, fifths):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(voices, slot) for slot in range(end)]
    moved = 0
    fires = []
    for beat in range(len(beats) - 1):
        t0, t1 = float(beats[beat]), float(beats[beat + 1])
        a = int(round(t0 * SR / HOP))
        b = int(round(t1 * SR / HOP))
        window = midi[max(0, a):max(a + 1, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        pc = int(round(float(np.median(window)))) % 12
        if pc not in scale:
            continue
        if loudest_class(cqt, times, t0, t1) != pc:
            continue
        slot = beat * 2
        if slot >= len(grid):
            break
        now = grid[slot]
        if any(m is not None and int(m) % 12 == pc for m in now):
            continue
        prev = grid[slot - 1] if slot else None
        nxt = grid[slot + 1] if slot + 1 < len(grid) else None
        placed = False
        silent = [p for p in range(4) if now[p] is None]
        sounding_parts = [p for p in range(4) if now[p] is not None]
        for part in silent + sounding_parts:
            lo, hi = RANGES[part]
            options = [m for m in range(lo, hi + 1) if m % 12 == pc]
            if not options:
                continue
            anchor = now[part] if now[part] is not None else (lo + hi) // 2
            cand = min(options, key=lambda m: abs(m - anchor))
            trial = list(now)
            trial[part] = cand
            heard = [m for m in trial if m is not None]
            if len(heard) < 2 or not order_ok(trial) or not v2.is_chord({int(m) % 12 for m in heard}):
                continue
            if now[part] is not None:
                if prev and prev[part] is not None and abs(cand - prev[part]) >= 8 and abs(now[part] - prev[part]) < 8:
                    continue
                if nxt and nxt[part] is not None and abs(cand - nxt[part]) >= 8 and abs(now[part] - nxt[part]) < 8:
                    continue
            else:
                if prev and prev[part] is not None and abs(cand - prev[part]) >= 8:
                    continue
                if nxt and nxt[part] is not None and abs(cand - nxt[part]) >= 8:
                    continue
            grid[slot] = trial
            placed = True
            fires.append((beat, part, cand))
            break
        if placed:
            moved += 1
    return rebuild(voices, grid), moved, fires


def rebuild(voices, grid):
    out = []
    for part in range(4):
        notes = []
        for su, du, midi_n in voices[part]:
            start, cur = su, int(midi_n)
            for slot in range(su, su + du):
                want = int(grid[slot][part]) if slot < len(grid) and grid[slot][part] is not None else cur
                if want != cur:
                    if slot > start:
                        notes.append((start, slot - start, cur))
                    start, cur = slot, want
            notes.append((start, su + du - start, cur))
        covered = set()
        for su, du, _m in notes:
            covered.update(range(su, su + du))
        slot = 0
        while slot < len(grid):
            midi_n = grid[slot][part]
            if midi_n is None or slot in covered:
                slot += 1
                continue
            start = slot
            while slot < len(grid) and grid[slot][part] == midi_n and slot not in covered:
                slot += 1
            notes.append((start, slot - start, int(midi_n)))
        out.append(sorted(notes, key=lambda n: n[0]))
    return out


def main():
    before, after = [], []
    hymn_moved = 0
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = rank3.decode_current(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        midi = rank3.load_pyin(SONG / "dev-cache" / hymn["name"] / "pyin.npz", wav)
        cqt, ctimes = load_cqt(SONG / "dev-cache" / hymn["name"] / "cqt.npz", wav)
        fixed, moved, _fires = cover_loud(base, midi, cqt, ctimes, report["beat_seconds"], report["sharps"])
        hymn_moved += moved
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(
            f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
            f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} clash {b['clash']:.1f}->{a['clash']:.1f} "
            f"leaps {b['leaps']}->{a['leaps']} moved {moved}",
            flush=True,
        )
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(
        f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
        f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f} moved {hymn_moved}",
        flush=True,
    )

    report = json.loads((SONG / "passed-studio.json").read_text())
    base = chord.voices_from_json(report)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cqt, ctimes = load_cqt(SONG / "vocals.cqt.npz", SONG / "vocals.wav")
    fixed, moved, fires = cover_loud(base, midi, cqt, ctimes, report["beat_seconds"], report["sharps"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = weak.bass_match(base, report["beat_seconds"])
    a_hit, _ = weak.bass_match(fixed, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(base, report)
    a_cls, _ = chord.class_cover(fixed, report)
    print(
        f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
        f"Bass {b_hit}/{heard}->{a_hit}/{heard} class {b_cls}/{h_cls}->{a_cls}/{h_cls} moved {moved}",
        flush=True,
    )
    for beat, part, cand in fires:
        print(f"  fire beat {beat} part {part} midi {cand}", flush=True)
    frames_hold = am["frames"] + 1e-9 >= 94.03
    clash_ok = a["clash"] <= 4.5
    leaps_fall = a["leaps"] < b["leaps"]
    bass_ok = a_hit >= b_hit
    class_ok = a_cls > b_cls
    keep = frames_hold and clash_ok and leaps_fall and bass_ok and class_ok
    print(
        f"GATES frames {am['frames']:.2f} clash {a['clash']} leaps {a['leaps']} "
        f"bass {a_hit} class {a_cls} leaps_fall {leaps_fall} KEEP={keep}"
    )


if __name__ == "__main__":
    main()
