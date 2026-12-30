#!/usr/bin/env python3
"""Measure putting the same four pitches on staves by voice leading.

The chord stays. Only which staff gets which pitch can change. Does not edit the engine.
"""
import itertools
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import dev_leap_check as dev
import unison_split_probe as uni
import weak_leap_probe as weak

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
PERMS = list(itertools.permutations(range(4)))


def revoice(path):
    out = path.copy()
    prev = out[0].copy()
    moved = 0
    for k in range(1, len(out)):
        pitches = [int(x) for x in out[k]]
        best = None
        for perm in PERMS:
            cand = [pitches[i] for i in perm]
            cost = sum(abs(cand[i] - int(prev[i])) for i in range(4))
            # Keep the model's staff when the cost ties.
            tie = sum(cand[i] != pitches[i] for i in range(4))
            key = (cost, tie)
            if best is None or key < best[0]:
                best = (key, cand)
        if best[1] != pitches:
            moved += 1
        out[k] = best[1]
        prev = out[k]
    return out, moved


def main():
    before_rows, after_rows = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        path, sure, cands, prob, edges, threshold, onset, times = uni.decode_full(
            note, onset, times, report["sharps"], report["beat_seconds"])
        base = uni.voices_from(path, sure, edges, threshold, onset, times, report["beat_seconds"])
        voiced, moved = revoice(path)
        # sure follows the pitch, so permute sure with the same assignment.
        new_sure = sure.copy()
        for k in range(len(path)):
            for part in range(4):
                src = int(np.where(path[k] == voiced[k, part])[0][0])
                new_sure[k, part] = sure[k, src]
        after_voices = uni.voices_from(voiced, new_sure, edges, threshold, onset, times, report["beat_seconds"])
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(after_voices, report, truth)
        before_rows.append(b)
        after_rows.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
              f"part {b['part_f1']:.1f}->{a['part_f1']:.1f} leaps {b['leaps']}->{a['leaps']} "
              f"slots moved {moved}", flush=True)
    print("MEAN holdout")
    for label, rows in (("before", before_rows), ("after", after_rows)):
        print(f"  {label}: frames {np.mean([r['frames'] for r in rows]):.1f} "
              f"part {np.mean([r['part_f1'] for r in rows]):.1f} "
              f"leaps {np.mean([r['leaps'] for r in rows]):.1f}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    path, sure, cands, prob, edges, threshold, onset, times = uni.decode_full(
        cache["note"], cache["onset"], cache["times"], report["sharps"], report["beat_seconds"])
    base = uni.voices_from(path, sure, edges, threshold, onset, times, report["beat_seconds"])
    voiced, moved = revoice(path)
    new_sure = sure.copy()
    for k in range(len(path)):
        for part in range(4):
            src = int(np.where(path[k] == voiced[k, part])[0][0])
            new_sure[k, part] = sure[k, src]
    after_voices = uni.voices_from(voiced, new_sure, edges, threshold, onset, times, report["beat_seconds"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(after_voices, report)
    bhit, heard = weak.bass_match(base, report["beat_seconds"])
    ahit, _ = weak.bass_match(after_voices, report["beat_seconds"])
    print(f"SONG before: leaps {b['leaps']} clash {b['clash']:.1f} unison {uni.unison_share(base):.1f} bass {bhit}/{heard}")
    print(f"SONG after:  leaps {a['leaps']} clash {a['clash']:.1f} unison {uni.unison_share(after_voices):.1f} "
          f"bass {ahit}/{heard} slots moved {moved}")


if __name__ == "__main__":
    main()
