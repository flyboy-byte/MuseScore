#!/usr/bin/env python3
"""Give a doubled part the strong pitch the page left out.

Fires only when two parts share a pitch and Basic Pitch hears a note at or
above 0.45 that none of the four parts wrote. The weaker doubled part takes
that pitch, and only if the four notes still make a chord in the key.
Does not edit the engine.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import dev_leap_check as dev
import weak_leap_probe as weak

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
FLOOR = 0.45


def decode_current(note, onset, times, fifths, beat_seconds):
    edges = list(np.arange(0, times[-1], v2.SLOT))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), fifths)
    net, threshold, smooth = v2.load_net(v2.find_model())
    got = v2.decode_slots(v2.predict(net, x), cands, edges, fifths, smooth, threshold)
    voices = v2.notes_to_grid(got, onset, times, beat_seconds, 2, 2)
    voices = v2.share_rhythm(voices, onset, times, beat_seconds, 2)
    return v2.hold_wide_baritone(voices)


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def repair(voices, note, times, beat_seconds, fifths):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)
    # pitch per half-beat, then rewrite notes
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = []
    for slot in range(end):
        grid.append(sounding(voices, slot))
    moved = 0
    for slot, now in enumerate(grid):
        present = [m for m in now if m is not None]
        if len(present) < 4:
            continue
        counts = {}
        for m in present:
            counts[m] = counts.get(m, 0) + 1
        doubled = [m for m, n in counts.items() if n == 2]
        if len(doubled) != 1 or len(counts) != 3:
            continue
        t0 = at[slot]
        t1 = at[min(slot + 1, len(at) - 1)]
        i, j = np.searchsorted(times, [t0, t1])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        absent = []
        for k in np.argsort(bp)[::-1][:8]:
            midi = 21 + int(k)
            if bp[k] < FLOOR:
                break
            if midi not in present and (midi % 12) in scale:
                absent.append(midi)
        if not absent:
            continue
        target = absent[0]
        members = [p for p in range(4) if now[p] == doubled[0]]
        # move the part whose current pitch is less supported
        weaker = min(members, key=lambda p: float(bp[now[p] - 21]) if 21 <= now[p] <= 108 else 0)
        trial = list(now)
        trial[weaker] = target
        # The page is already high-to-low almost everywhere. A repair must not
        # send Lead under Baritone or Tenor under Lead.
        if not (trial[0] >= trial[1] >= trial[2] >= trial[3]):
            continue
        pcs = {int(m) % 12 for m in trial}
        if not v2.is_chord(pcs):
            continue
        # refuse a new leap of a sixth or more from this part's previous pitch
        if slot and grid[slot - 1][weaker] is not None:
            if abs(target - grid[slot - 1][weaker]) >= 8 and abs(now[weaker] - grid[slot - 1][weaker]) < 8:
                continue
        if slot + 1 < len(grid) and grid[slot + 1][weaker] is not None:
            nxt = grid[slot + 1][weaker]
            if abs(target - nxt) >= 8 and abs(now[weaker] - nxt) < 8:
                continue
        grid[slot] = trial
        moved += 1

    # Keep the original rhythm. Change a pitch only on the slots the repair moved,
    # splitting a note when only part of it changes.
    out = []
    for part in range(4):
        notes = []
        for su, du, midi in voices[part]:
            start = su
            cur = int(midi)
            for slot in range(su, su + du):
                want = grid[slot][part] if slot < len(grid) and grid[slot][part] is not None else cur
                want = int(want)
                if want != cur:
                    if slot > start:
                        notes.append((start, slot - start, cur))
                    start, cur = slot, want
            notes.append((start, su + du - start, cur))
        # Do not merge across the original note starts. Shared syllables stay.
        out.append(notes)
    return out, moved


def unison_rate(voices):
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    same = total = 0
    for slot in range(end):
        now = sounding(voices, slot)
        if now[1] is None or now[2] is None:
            continue
        total += 1
        same += now[1] == now[2]
    return 100 * same / total if total else 0.0


def main():
    before, after = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = decode_current(note, onset, times, report["sharps"], report["beat_seconds"])
        fixed, moved = repair(base, note, times, report["beat_seconds"], report["sharps"])
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
              f"part {b['part_f1']:.1f}->{a['part_f1']:.1f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"leaps {b['leaps']}->{a['leaps']} notes {b['notes']}->{a['notes']} moved {moved}", flush=True)
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(f"HOLDOUT frames {bm['frames']:.1f}->{am['frames']:.1f} part {bm['part_f1']:.1f}->{am['part_f1']:.1f} "
          f"clash {bm['clash']:.1f}->{am['clash']:.1f} leaps {bm['leaps']:.1f}->{am['leaps']:.1f}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    note, onset, times = cache["note"], cache["onset"], cache["times"]
    base = decode_current(note, onset, times, report["sharps"], report["beat_seconds"])
    fixed, moved = repair(base, note, times, report["beat_seconds"], report["sharps"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    bb, bh = weak.bass_match(base, report["beat_seconds"])
    ab, ah = weak.bass_match(fixed, report["beat_seconds"])
    print(f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"bass {bb}/{bh}->{ab}/{ah} unison Lead=Baritone {unison_rate(base):.1f}->{unison_rate(fixed):.1f} "
          f"moved {moved}")


if __name__ == "__main__":
    main()
