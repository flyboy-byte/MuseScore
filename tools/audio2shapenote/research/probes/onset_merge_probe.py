#!/usr/bin/env python3
"""Merge same-pitch neighbours whose second start has onset below 0.5.

Runs after the current decode. Pitches stay put. Does not edit the engine.
Asks whether the eighth-note flood is unsupported re-articulation.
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
import music
import v2
import dev_leap_check as dev
import weak_leap_probe as weak

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
FLOOR = 0.5
GRID = 2


def decode_current(note, onset, times, fifths, beat_seconds):
    edges = list(np.arange(0, times[-1], v2.SLOT))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), fifths)
    net, threshold, smooth = v2.load_net(v2.find_model())
    got = v2.decode_slots(v2.predict(net, x), cands, edges, fifths, smooth, threshold)
    voices = v2.notes_to_grid(got, onset, times, beat_seconds, GRID, 2)
    voices = v2.share_rhythm(voices, onset, times, beat_seconds, GRID)
    return v2.hold_wide_baritone(voices)


def slot_times(beat_seconds):
    beats = np.asarray(beat_seconds, float)
    return np.interp(np.arange((len(beats) - 1) * GRID + 1) / GRID, np.arange(len(beats)), beats)


def onset_at(onset, times, when, midi):
    if not (21 <= midi <= 108):
        return 0.0
    i, j = np.searchsorted(times, [when - 0.08, when + 0.08])
    return float(onset[i:j + 1, midi - 21].max(initial=0))


def merge_weak_onsets(voices, onset, times, beat_seconds, floor=FLOOR):
    """Join adjacent same-MIDI notes when the second start is below the onset floor."""
    at = slot_times(beat_seconds)
    out = []
    merged = 0
    for notes in voices:
        written = []
        for su, du, midi in notes:
            midi = int(midi)
            if written:
                prev = written[-1]
                adjacent = prev[0] + prev[1] == su
                if adjacent and prev[2] == midi:
                    when = float(at[su]) if su < len(at) else float(at[-1])
                    if onset_at(onset, times, when, midi) < floor:
                        prev[1] += du
                        merged += 1
                        continue
            written.append([su, du, midi])
        out.append([tuple(n) for n in written])
    return out, merged


def eighth_share(voices):
    notes = [n for part in voices for n in part]
    if not notes:
        return 0.0, 0, 0
    eighths = sum(1 for _, du, _ in notes if du == 1)
    return round(100 * eighths / len(notes), 1), eighths, len(notes)


def together_share(voices, fifths):
    parts = [[[su / 2, du / 2, m] for su, du, m in v] for v in voices]
    return music.plausibility(parts, fifths)["together"]


def pitches_unchanged(before, after):
    def occupied(voices):
        slots = {}
        for part, notes in enumerate(voices):
            for su, du, midi in notes:
                for s in range(su, su + du):
                    slots[part, s] = int(midi)
        return slots
    return occupied(before) == occupied(after)


def main():
    before_rows, after_rows = [], []
    hymn_eighth_b, hymn_eighth_a = [], []
    hymn_together_b, hymn_together_a = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = decode_current(note, onset, times, report["sharps"], report["beat_seconds"])
        moved, merged = merge_weak_onsets(base, onset, times, report["beat_seconds"])
        if not pitches_unchanged(base, moved):
            raise SystemExit(f"{hymn['name']}: merge changed a sounding pitch")
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(moved, report, truth)
        eb, _, _ = eighth_share(base)
        ea, _, _ = eighth_share(moved)
        tb = together_share(base, report["sharps"])
        ta = together_share(moved, report["sharps"])
        before_rows.append(b)
        after_rows.append(a)
        hymn_eighth_b.append(eb)
        hymn_eighth_a.append(ea)
        hymn_together_b.append(tb)
        hymn_together_a.append(ta)
        print(f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
              f"part {b['part_f1']:.1f}->{a['part_f1']:.1f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"eighths {eb:.1f}->{ea:.1f} together {tb:.1f}->{ta:.1f} merged {merged}",
              flush=True)
    print("MEAN holdout")
    for label, rows, eighths, together in (
            ("before", before_rows, hymn_eighth_b, hymn_together_b),
            ("after", after_rows, hymn_eighth_a, hymn_together_a)):
        print(f"  {label}: frames {np.mean([r['frames'] for r in rows]):.1f} "
              f"part {np.mean([r['part_f1'] for r in rows]):.1f} "
              f"clash {np.mean([r['clash'] for r in rows]):.1f} "
              f"eighths {np.mean(eighths):.1f} together {np.mean(together):.1f}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    base = decode_current(cache["note"], cache["onset"], cache["times"],
                          report["sharps"], report["beat_seconds"])
    moved, merged = merge_weak_onsets(base, cache["onset"], cache["times"], report["beat_seconds"])
    if not pitches_unchanged(base, moved):
        raise SystemExit("song: merge changed a sounding pitch")
    b = weak.score_voices(base, report)
    a = weak.score_voices(moved, report)
    bhit, heard = weak.bass_match(base, report["beat_seconds"])
    ahit, _ = weak.bass_match(moved, report["beat_seconds"])
    eb, ebn, bn = eighth_share(base)
    ea, ean, an = eighth_share(moved)
    tb = together_share(base, report["sharps"])
    ta = together_share(moved, report["sharps"])
    print(f"SONG before: leaps {b['leaps']} clash {b['clash']:.1f} bass {bhit}/{heard} "
          f"eighths {eb:.1f} ({ebn}/{bn}) together {tb:.1f} notes {bn}")
    print(f"SONG after:  leaps {a['leaps']} clash {a['clash']:.1f} bass {ahit}/{heard} "
          f"eighths {ea:.1f} ({ean}/{an}) together {ta:.1f} notes {an} merged {merged}")


if __name__ == "__main__":
    main()
