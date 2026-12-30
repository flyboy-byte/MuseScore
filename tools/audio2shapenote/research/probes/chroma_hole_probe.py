#!/usr/bin/env python3
"""Fill a one-slot class hole only when beat-window chroma ranks that class top 4.

The rejected hole fill followed pyin. This rule does not read pyin. The class
must already be written on the previous and next half-beats, and the vocal
chroma of the beat must rank it in the top 4. Chord, order, and leaps survive.
Frozen before scoring. Does not edit the engine.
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
import listen
import v2
import dev_leap_check as dev
import weak_leap_probe as weak
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import class_gap_half_probe as gap

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
TOP = 4


def chroma_top(wav, beats, beat, cache):
    if wav not in cache:
        y, sr = listen.load(wav)
        cache[wav] = (listen.chroma(y, sr), sr)
    chroma, sr = cache[wav]
    t0, t1 = float(beats[beat]), float(beats[beat + 1])
    a = int(round(t0 * sr / 512))
    b = int(round(t1 * sr / 512))
    vec = chroma[:, max(0, a):max(a + 1, b)].mean(axis=1)
    return set(int(i) for i in np.argsort(vec)[::-1][:TOP])


def repair(voices, wav, beat_seconds, fifths, cache):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [gap.sounding(voices, slot) for slot in range(end)]
    moved = 0
    for slot, now in enumerate(grid):
        if all(m is None for m in now):
            continue
        beat = slot // 2
        if beat + 1 >= len(beats):
            continue
        prev = grid[slot - 1] if slot else None
        nxt = grid[slot + 1] if slot + 1 < len(grid) else None
        if prev is None or nxt is None:
            continue
        top = chroma_top(wav, beats, beat, cache)
        have = {int(m) % 12 for m in now if m is not None}
        prev_pcs = {int(m) % 12 for m in prev if m is not None}
        nxt_pcs = {int(m) % 12 for m in nxt if m is not None}
        holes = [pc for pc in sorted(prev_pcs & nxt_pcs) if pc not in have and pc in scale and pc in top]
        if not holes:
            continue
        pc = holes[0]
        prev_midis = [int(m) for m in prev if m is not None and int(m) % 12 == pc]
        if not prev_midis:
            continue
        legal, _ = gap.legal_placements(now, prev, nxt, pc, midi_hint=prev_midis[0])
        if not legal:
            continue
        same_part = next((p for p, m in enumerate(prev) if m is not None and int(m) % 12 == pc), None)
        best = min(legal, key=lambda row: (not row["silent"], 0 if row["part"] == same_part else 1, row["leap"], row["part"]))
        trial = list(now)
        trial[best["part"]] = best["midi"]
        grid[slot] = trial
        moved += 1
    return gap.rebuild_with_fills(voices, grid), moved


def main():
    cache = {}
    before, after = [], []
    hymn_moved = 0
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = rank3.decode_current(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        fixed, moved = repair(base, wav, report["beat_seconds"], report["sharps"], cache)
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
    fixed, moved = repair(base, SONG / "vocals.wav", report["beat_seconds"], report["sharps"], cache)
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
    frames_hold = am["frames"] + 1e-9 >= 94.03 - 0.02
    clash_ok = a["clash"] <= 4.5
    leaps_ok = a["leaps"] <= b["leaps"]
    leaps_fall = a["leaps"] < b["leaps"]
    bass_ok = a_hit >= b_hit
    class_ok = a_cls > b_cls
    keep = frames_hold and clash_ok and leaps_ok and bass_ok and class_ok and leaps_fall
    print(
        f"GATES frames {am['frames']:.2f} clash {a['clash']} leaps {a['leaps']} "
        f"bass {a_hit} class {a_cls} leaps_fall {leaps_fall} KEEP={keep}",
        flush=True,
    )


if __name__ == "__main__":
    main()
