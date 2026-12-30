#!/usr/bin/env python3
"""Spectrum-explained chord rewrite. Does not edit the engine.

The vocal stem is a fused harmonic mix, so peak picking and cancellation
failed. This probe treats the CQT as a mix of four harmonic series.

Operator A, Bass harmonic ownership: among the written Bass, its octaves,
and the previous Bass, pick the pitch whose harmonic template (fundamentals
plus overtones, lowest source first) best explains the beat's CQT, with a
penalty for a sixth-or-wider leap and a small bonus for holding. Not an
octave fold, not louder-bin Bass, not pyin.

Operator B, chroma-class cover: if a top-3 CQT chroma class is in key,
missing from the written chord, and Basic Pitch still hears it, give it to
the part with the cheapest leap that keeps SATB order, a chord, and no new
sixth-or-wider leap. Does not require a doubled part.

Parameters are frozen before the song is scored. Write-up: NOTE-match.md.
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

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
MOVE_BASS = "--insert-only" not in sys.argv

# Frozen before measuring. Explain-score is a fraction in [0, 1].
BASE_MIDI = 36  # CQT bin 0 = C2, matching vocals.cqt.npz / hymn cqt.npz
BASS_LO, BASS_HI = 36, 55
HARM_H = (1, 2, 3, 4, 5)
HARM_W = (1.0, 0.5, 1 / 3, 0.25, 0.2)
LEAP_PENALTY = 0.15
HOLD_BONUS = 0.02
BASS_MARGIN = 0.01
CHROMA_TOP = 3
CHROMA_FLOOR = 0.30
BP_FLOOR = 0.25
INSERT_SLACK = 0.01
PART_LO = (55, 50, 43, 36)
PART_HI = (81, 72, 67, 55)

STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

TEMPLATES = np.zeros((88, 48), np.float32)
for midi in range(36, 84):
    for h, w in zip(HARM_H, HARM_W):
        bin_ = int(round((midi - BASE_MIDI) + 12 * np.log2(h)))
        if 0 <= bin_ < 48:
            TEMPLATES[midi, bin_] += w


def midi_of(name):
    letter, rest, alter = name[0], name[1:], 0
    while rest[:1] in "-#":
        alter += -1 if rest[0] == "-" else 1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + STEP[letter] + alter


def voices_from_json(report):
    names = report["voices"]
    parts = [[] for _ in names]
    for n in report["notes"]:
        p = names.index(n["voice"])
        su = int(round(float(n["beat"]) * 2))
        du = max(1, int(round(float(n["beats"]) * 2)))
        parts[p].append((su, du, midi_of(n["pitch"])))
    return [sorted(p, key=lambda x: x[0]) for p in parts]


def decode_cached(note, onset, times, fifths, beat_seconds, wav):
    edges = list(np.arange(0, times[-1], v2.SLOT))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), fifths)
    net, threshold, smooth = v2.load_net(v2.find_model())
    got = v2.decode_slots(v2.predict(net, x), cands, edges, fifths, smooth, threshold)
    voices = v2.notes_to_grid(got, onset, times, beat_seconds, 2, 2)
    voices = v2.share_rhythm(voices, onset, times, beat_seconds, 2)
    voices = v2.hold_wide_baritone(voices)
    voices = v2.give_missing_unison(voices, note, times, beat_seconds, fifths)
    return v2.follow_louder_bass(voices, wav, note, times, beat_seconds, fifths)


def explain(spec, midis):
    residual = np.array(spec, float, copy=True)
    energy = float(residual @ residual) + 1e-12
    gained = 0.0
    for midi in sorted(int(m) for m in midis if m is not None):
        if not 36 <= midi < 84:
            continue
        t = TEMPLATES[midi]
        denom = float(t @ t) + 1e-12
        amp = max(0.0, float(residual @ t) / denom)
        recon = amp * t
        gained += float(recon @ residual)
        residual = np.clip(residual - recon, 0.0, None)
    return gained / energy


def chroma_of(spec):
    chroma = np.zeros(12)
    for i, energy in enumerate(spec):
        chroma[(BASE_MIDI + i) % 12] += float(energy)
    return chroma


def satb(trial):
    return trial[0] >= trial[1] >= trial[2] >= trial[3]


def no_new_leap(prev, now, trial, part):
    if prev is None or prev[part] is None:
        return True
    old = abs(now[part] - prev[part])
    new = abs(trial[part] - prev[part])
    return not (new >= 8 and old < 8)


def rebuild(voices, grid):
    out = []
    for part in range(4):
        notes = []
        for su, du, midi in voices[part]:
            start, cur = su, int(midi)
            for slot in range(su, su + du):
                want = int(grid[slot][part]) if slot < len(grid) and grid[slot][part] is not None else cur
                if want != cur:
                    if slot > start:
                        notes.append((start, slot - start, cur))
                    start, cur = slot, want
            notes.append((start, su + du - start, cur))
        out.append(notes)
    return out


def repair(voices, note, times, beat_seconds, fifths, cqt, cqt_times, move_bass=True):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)

    def sounding(slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]

    def window(t0, t1):
        a, b = np.searchsorted(cqt_times, [t0, t1])
        if b <= a:
            return None, None
        spec = cqt[:, a:b].mean(axis=1)
        i, j = np.searchsorted(times, [t0, t1])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        return spec, bp

    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(slot) for slot in range(end)]
    stats = {"bass_moves": 0, "inserts": 0, "slots": 0}

    for slot, now in enumerate(grid):
        if any(m is None for m in now):
            continue
        t0, t1 = at[min(slot, len(at) - 1)], at[min(slot + 1, len(at) - 1)]
        spec, bp = window(t0, t1)
        if spec is None:
            continue
        stats["slots"] += 1
        prev = grid[slot - 1] if slot else None
        trial = list(now)

        if move_bass:
            bass_cands = {int(trial[3]), int(trial[3]) - 12, int(trial[3]) + 12}
            if prev is not None and prev[3] is not None:
                bass_cands.update((int(prev[3]), int(prev[3]) - 12, int(prev[3]) + 12))
            best_b, best_bs = int(trial[3]), -1e9
            for cand in bass_cands:
                if not BASS_LO <= cand <= BASS_HI:
                    continue
                if (cand % 12) not in scale:
                    continue
                row = list(trial)
                row[3] = cand
                if not satb(row) or not v2.is_chord({m % 12 for m in row}):
                    continue
                if not no_new_leap(prev, trial, row, 3):
                    continue
                score = explain(spec, row)
                if prev is not None and prev[3] is not None:
                    if abs(cand - prev[3]) >= 8:
                        score -= LEAP_PENALTY
                    if cand == prev[3]:
                        score += HOLD_BONUS
                if cand == trial[3]:
                    score += BASS_MARGIN
                if score > best_bs:
                    best_b, best_bs = cand, score
            if best_b != trial[3]:
                trial[3] = best_b
                stats["bass_moves"] += 1

        present = {int(m) % 12 for m in trial}
        chroma = chroma_of(spec)
        peak = float(chroma.max()) + 1e-12
        missing = []
        for pc in np.argsort(chroma)[::-1][:CHROMA_TOP]:
            pc = int(pc)
            if chroma[pc] < CHROMA_FLOOR * peak:
                continue
            if pc not in scale or pc in present:
                continue
            missing.append(pc)
        if missing:
            base_explain = explain(spec, trial)
            chosen = None
            for pc in missing:
                supported = []
                for midi in range(36, 84):
                    if midi % 12 != pc:
                        continue
                    if float(bp[midi - 21]) >= BP_FLOOR:
                        supported.append((float(bp[midi - 21]), midi))
                if not supported:
                    continue
                supported.sort(reverse=True)
                for part in range(4):
                    options = [
                        (abs(midi - trial[part]), midi)
                        for _, midi in supported
                        if PART_LO[part] <= midi <= PART_HI[part]
                    ]
                    if not options:
                        continue
                    _, cand = min(options)
                    row = list(trial)
                    row[part] = cand
                    if not satb(row) or not v2.is_chord({m % 12 for m in row}):
                        continue
                    if not no_new_leap(prev, trial, row, part):
                        continue
                    if prev is not None and prev[part] is not None and abs(cand - prev[part]) >= 8:
                        continue
                    score = explain(spec, row)
                    if score + INSERT_SLACK < base_explain:
                        continue
                    leap = 0 if prev is None or prev[part] is None else abs(cand - prev[part])
                    key = (leap, -score, part)
                    if chosen is None or key < chosen[0]:
                        chosen = (key, row)
            if chosen is not None:
                trial = chosen[1]
                stats["inserts"] += 1

        grid[slot] = trial

    return rebuild(voices, grid), stats


def class_cover(voices, report):
    pyin = np.load(SONG / "passed-studio.pyin.npz")["midi"]
    beats = np.asarray(report["beat_seconds"], float)
    hit = heard = 0
    for i in range(len(beats) - 1):
        a = int(round(beats[i] * 22050 / 512))
        b = int(round(beats[i + 1] * 22050 / 512))
        window = pyin[max(0, a):max(0, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        heard += 1
        sung = int(round(float(np.median(window)))) % 12
        half = i * 2
        now = [next((m for su, du, m in part if su <= half < su + du), None) for part in voices]
        if any(m is not None and m % 12 == sung for m in now):
            hit += 1
    return hit, heard


def lead_bari_unison(voices):
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    full = uni = 0
    for slot in range(end):
        now = [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]
        if any(m is None for m in now):
            continue
        full += 1
        if now[1] == now[2]:
            uni += 1
    return (100.0 * uni / full) if full else 0.0, uni, full


def mean_rows(rows):
    keys = ("frames", "part_f1", "clash", "leaps")
    return {k: float(np.mean([r[k] for r in rows])) for k in keys}


def main():
    before_h, after_h = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = decode_cached(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        cqt_z = np.load(SONG / "dev-cache" / hymn["name"] / "cqt.npz")
        fixed, stats = repair(
            base, note, times, report["beat_seconds"], report["sharps"],
            cqt_z["cqt"], cqt_z["times"],
            move_bass=MOVE_BASS,
        )
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before_h.append(b)
        after_h.append(a)
        print(
            f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
            f"part {b['part_f1']:.1f}->{a['part_f1']:.1f} clash {b['clash']:.1f}->{a['clash']:.1f} "
            f"leaps {b['leaps']}->{a['leaps']} bass_moves {stats['bass_moves']} "
            f"inserts {stats['inserts']}",
            flush=True,
        )
    bm, am = mean_rows(before_h), mean_rows(after_h)
    print(
        f"HOLDOUT frames {bm['frames']:.1f}->{am['frames']:.1f} "
        f"part {bm['part_f1']:.1f}->{am['part_f1']:.1f} "
        f"clash {bm['clash']:.1f}->{am['clash']:.1f} leaps {bm['leaps']:.1f}->{am['leaps']:.1f}",
        flush=True,
    )

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    base = voices_from_json(report)
    fixed, stats = repair(
        base, cache["note"], cache["times"], report["beat_seconds"], report["sharps"],
        cqt_z["cqt"], cqt_z["times"],
        move_bass=MOVE_BASS,
    )
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = weak.bass_match(base, report["beat_seconds"])
    a_hit, _ = weak.bass_match(fixed, report["beat_seconds"])
    b_cls, h_cls = class_cover(base, report)
    a_cls, _ = class_cover(fixed, report)
    b_uni, b_u, b_f = lead_bari_unison(base)
    a_uni, a_u, a_f = lead_bari_unison(fixed)
    print(
        f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
        f"class {b_cls}/{h_cls}->{a_cls}/{h_cls} bass {b_hit}/{heard}->{a_hit}/{heard} "
        f"lead=bari {b_uni:.1f}->{a_uni:.1f} ({b_u}/{b_f}->{a_u}/{a_f}) "
        f"bass_moves {stats['bass_moves']} inserts {stats['inserts']} slots {stats['slots']}",
        flush=True,
    )

    frames_ok = am["frames"] >= 93.0
    clash_ok = a["clash"] <= 4.5
    leaps_ok = a["leaps"] < b["leaps"]
    bass_ok = a_hit >= b_hit
    keep = frames_ok and clash_ok and leaps_ok and bass_ok
    print(
        f"GATES holdout_frames {am['frames']:.1f}>=93.0 {frames_ok} "
        f"clash {a['clash']}<=4.5 {clash_ok} "
        f"leaps {b['leaps']}>{a['leaps']} {leaps_ok} "
        f"bass {a_hit}>={b_hit} {bass_ok}"
    )
    print("VERDICT", "KEEP" if keep else "REJECT")


if __name__ == "__main__":
    main()
