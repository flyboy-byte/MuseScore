#!/usr/bin/env python3
"""Fold a note by an octave when that keeps the line closer to its neighbours."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import music
import dev_leap_check as dev


def fold(voices):
    out = []
    for notes in voices:
        fixed = [list(n) for n in notes]
        for i in range(1, len(fixed)):
            prev = fixed[i - 1][2]
            midi = fixed[i][2]
            if abs(midi - prev) < 12:
                continue
            options = [midi - 12, midi + 12, midi]
            best = min(options, key=lambda m: (abs(m - prev), abs(m - midi)))
            if 36 <= best <= 84:
                fixed[i][2] = best
        # second pass: a note far from both neighbours
        for i in range(1, len(fixed) - 1):
            midi = fixed[i][2]
            prev, nxt = fixed[i - 1][2], fixed[i + 1][2]
            for cand in (midi - 12, midi + 12):
                if 36 <= cand <= 84 and abs(cand - prev) + abs(cand - nxt) + 2 < abs(midi - prev) + abs(midi - nxt):
                    fixed[i][2] = cand
                    break
        out.append([tuple(n) for n in fixed])
    return out


def main():
    print("tuning hymns")
    before_f, after_f = [], []
    for hymn in [h for h in dev.HYMNS if h["split"] == "dev"][:4]:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        voices = dev.decode(note, onset, times, report, 3.2, 0.0)
        b = music.accuracy(truth, dev.grid_seconds(voices, report["beat_seconds"]))
        folded = fold(voices)
        a = music.accuracy(truth, dev.grid_seconds(folded, report["beat_seconds"]))
        before_f.append(b["frames"])
        after_f.append(a["frames"])
        print(f"  {hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} part {b['part_f1']:.1f}->{a['part_f1']:.1f}")
    print(f"MEAN frames {np.mean(before_f):.1f}->{np.mean(after_f):.1f}")

    parts, fifths = music.parse_xml(ROOT / "lab/out/audio-import-run/passed-v2b.musicxml")
    voices = [[(int(round(float(t) * 2)), max(1, int(round(float(d) * 2))), int(m)) for t, d, m in p]
              for p in parts]
    folded = fold(voices)
    sp = [[[su / 2, du / 2, m] for su, du, m in v] for v in folded]
    print("song before", music.plausibility(parts, fifths))
    print("song folded", music.plausibility(sp, fifths))


if __name__ == "__main__":
    main()
