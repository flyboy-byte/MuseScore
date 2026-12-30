#!/usr/bin/env python3
"""Cover a missing sung class only when Basic Pitch and beat-window chroma agree.

Rank-2/3 cover without chroma dropped held-out frames. This probe keeps the
same rank 2-3 and floor 0.30, and also requires the sung class to be in the
top 4 of the beat-window vocal chroma. Frozen before scoring. Does not edit
the engine. Does not reconvert the MP3.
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
import dev_leap_check as dev
import weak_leap_probe as weak
import explain_chord_probe as chord
import rank3_cover_probe as rank3

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
TOP = 4


def chroma_ok(wav, beats, beat, pc, cache):
    key = str(wav)
    if key not in cache:
        y, sr = listen.load(wav)
        cache[key] = (listen.chroma(y, sr), sr)
    chroma, sr = cache[key]
    t0, t1 = float(beats[beat]), float(beats[beat + 1])
    a = int(round(t0 * sr / 512))
    b = int(round(t1 * sr / 512))
    vec = chroma[:, max(0, a):max(a + 1, b)].mean(axis=1)
    top = set(int(i) for i in np.argsort(vec)[::-1][:TOP])
    return pc in top


def cover_rank_chroma(voices, midi, note, times, beat_seconds, fifths, wav, cache):
    fixed, moved = rank3.cover_rank(voices, midi, note, times, beat_seconds, fifths)
    # Re-run the same placement, then undo any move whose class is outside chroma top 4.
    # cover_rank already applied the rank and floor gates. Filter by chroma on the
    # beats it changed.
    beats = np.asarray(beat_seconds, float)
    end = max((su + du for part in voices for su, du, _ in part), default=0)

    def sounding(src, slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in src]

    kept = [list(part) for part in fixed]
    # Rebuild from the original voices, applying cover only on chroma-supported beats.
    # Easier to call the rank cover on a copy and restore unsupported slots.
    grid_before = [sounding(voices, slot) for slot in range(end)]
    grid_after = [sounding(fixed, slot) for slot in range(end)]
    changed = 0
    for slot, (before, after) in enumerate(zip(grid_before, grid_after)):
        if before == after:
            continue
        beat = slot // 2
        if beat + 1 >= len(beats):
            grid_after[slot] = before
            continue
        pc = rank3_pc(midi, beats, beat)
        if pc is None or not chroma_ok(wav, beats, beat, pc, cache):
            grid_after[slot] = before
            continue
        changed += 1
    return rebuild(voices, grid_after), changed


def rank3_pc(midi, beats, beat):
    a = int(round(float(beats[beat]) * 22050 / 512))
    b = int(round(float(beats[beat + 1]) * 22050 / 512))
    window = midi[max(0, a):max(0, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return int(round(float(np.median(window)))) % 12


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
    cache = {}
    before, after = [], []
    hymn_moved = 0
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = rank3.decode_current(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        midi = rank3.load_pyin(SONG / "dev-cache" / hymn["name"] / "pyin.npz", wav)
        fixed, moved = cover_rank_chroma(base, midi, note, times, report["beat_seconds"], report["sharps"], wav, cache)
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
    cache_song = np.load(SONG / "v2-cache.npz")
    base = chord.voices_from_json(report)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    fixed, moved = cover_rank_chroma(
        base, midi, cache_song["note"], cache_song["times"], report["beat_seconds"], report["sharps"],
        SONG / "vocals.wav", cache,
    )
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
    leaps_fall = a["leaps"] < b["leaps"]
    bass_ok = a_hit >= b_hit
    class_ok = a_cls > b_cls
    keep = frames_hold and clash_ok and leaps_fall and bass_ok and class_ok
    print(
        f"GATES frames {am['frames']:.2f} clash {a['clash']} leaps {a['leaps']} "
        f"bass {a_hit} class {a_cls} leaps_fall {leaps_fall} KEEP={keep}",
        flush=True,
    )


if __name__ == "__main__":
    main()
