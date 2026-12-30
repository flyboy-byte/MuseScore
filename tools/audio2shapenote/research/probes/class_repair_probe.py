#!/usr/bin/env python3
"""Move a doubled part onto a pitch class Basic Pitch hears and the chord lacks.

The sung class is missing from the written chord on many beats, and on about
half of those Basic Pitch still has that class at 0.25 or louder. This probe
moves the weaker doubled note onto the strongest missing in-key class when the
chord, the part order, and the leaps survive. Does not edit the engine.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import dev_leap_check as dev
import weak_leap_probe as weak

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
FLOOR = 0.25


def decode_song():
    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    note, onset, times = cache["note"], cache["onset"], cache["times"]
    edges = list(np.arange(0, times[-1], v2.SLOT))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), report["sharps"])
    net, threshold, smooth = v2.load_net(v2.find_model())
    got = v2.decode_slots(v2.predict(net, x), cands, edges, report["sharps"], smooth, threshold)
    voices = v2.notes_to_grid(got, onset, times, report["beat_seconds"], 2, 2)
    voices = v2.share_rhythm(voices, onset, times, report["beat_seconds"], 2)
    voices = v2.hold_wide_baritone(voices)
    voices = v2.give_missing_unison(voices, note, times, report["beat_seconds"], report["sharps"])
    voices = v2.follow_louder_bass(voices, SONG / "vocals.wav", note, times,
                                   report["beat_seconds"], report["sharps"])
    return voices, note, times, report


def repair(voices, note, times, beat_seconds, fifths):
    scale = [(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)]
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)

    def sounding(slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]

    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(slot) for slot in range(end)]
    moved = 0
    for slot, now in enumerate(grid):
        if any(m is None for m in now):
            continue
        counts = {}
        for midi in now:
            counts[midi] = counts.get(midi, 0) + 1
        if not any(n >= 2 for n in counts.values()):
            continue
        t0, t1 = at[slot], at[min(slot + 1, len(at) - 1)]
        i, j = np.searchsorted(times, [t0, t1])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        present = {m % 12 for m in now}
        best = None
        for midi in range(40, 80):
            if (midi % 12) not in scale or (midi % 12) in present:
                continue
            strength = float(bp[midi - 21])
            if strength < FLOOR:
                continue
            if best is None or strength > best[0]:
                best = (strength, midi)
        if best is None:
            continue
        target = best[1]
        doubled = [m for m, n in counts.items() if n >= 2]
        members = [p for p in range(4) if now[p] in doubled]
        weaker = min(members, key=lambda p: float(bp[now[p] - 21]))
        # Keep the new pitch near the part that moves.
        near = min((abs(target + 12 * k - now[weaker]), target + 12 * k) for k in range(-2, 3))[1]
        if not 36 <= near <= 84:
            continue
        trial = list(now)
        trial[weaker] = near
        if not (trial[0] >= trial[1] >= trial[2] >= trial[3]):
            continue
        if not v2.is_chord({m % 12 for m in trial}):
            continue
        if slot and grid[slot - 1][weaker] is not None:
            prev = grid[slot - 1][weaker]
            if abs(near - prev) >= 8 and abs(now[weaker] - prev) < 8:
                continue
        if slot + 1 < len(grid) and grid[slot + 1][weaker] is not None:
            nxt = grid[slot + 1][weaker]
            if abs(near - nxt) >= 8 and abs(now[weaker] - nxt) < 8:
                continue
        grid[slot] = trial
        moved += 1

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
    return out, moved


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


def main():
    before, after = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = v2.decode_voices(wav, report["sharps"], report["beat_seconds"], 2, 2)[0]
        fixed, moved = repair(base, note, times, report["beat_seconds"], report["sharps"])
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
              f"part {b['part_f1']:.1f}->{a['part_f1']:.1f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"leaps {b['leaps']}->{a['leaps']} moved {moved}", flush=True)
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(f"HOLDOUT frames {bm['frames']:.1f}->{am['frames']:.1f} part {bm['part_f1']:.1f}->{am['part_f1']:.1f} "
          f"clash {bm['clash']:.1f}->{am['clash']:.1f} leaps {bm['leaps']:.1f}->{am['leaps']:.1f}")

    base, note, times, report = decode_song()
    fixed, moved = repair(base, note, times, report["beat_seconds"], report["sharps"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    print(f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"class {class_cover(base, report)}->{class_cover(fixed, report)} moved {moved}")


if __name__ == "__main__":
    main()
