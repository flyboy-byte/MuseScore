#!/usr/bin/env python3
"""Move a lone note start onto a nearby start shared by other parts. Chosen on tuning hymns."""
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import music
import dev_leap_check as dev


def snap(voices, window=1):
    starts = Counter(su for v in voices for su, _, _ in v)
    shared = sorted(s for s, c in starts.items() if c >= 2)
    if not shared:
        return voices
    out = []
    for notes in voices:
        moved = []
        for su, du, midi in notes:
            if starts[su] == 1:
                near = [s for s in shared if abs(s - su) <= window]
                if near:
                    su = min(near, key=lambda s: (abs(s - su), s))
            if moved and moved[-1][0] == su:
                # two notes landed on one start: keep the longer one
                if du > moved[-1][1]:
                    moved[-1] = [su, du, midi]
                continue
            if moved and moved[-1][0] + moved[-1][1] > su:
                moved[-1][1] = su - moved[-1][0]
            if moved and moved[-1][1] <= 0:
                moved.pop()
            moved.append([su, du, midi])
        # close overlaps created by a later snap
        cleaned = []
        for su, du, midi in moved:
            if cleaned and cleaned[-1][0] + cleaned[-1][1] > su:
                cleaned[-1][1] = max(1, su - cleaned[-1][0])
            if cleaned and cleaned[-1][2] == midi and cleaned[-1][0] + cleaned[-1][1] == su:
                cleaned[-1][1] += du
            else:
                cleaned.append([su, du, midi])
        out.append([tuple(n) for n in cleaned if n[1] > 0])
    return out


def eval_split(split, window):
    rows = []
    for hymn in [h for h in dev.HYMNS if h["split"] == split]:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        voices = dev.decode(note, onset, times, report, 3.2, 0.0)
        before = music.accuracy(truth, dev.grid_seconds(voices, report["beat_seconds"]))
        after_v = snap(voices, window)
        after = music.accuracy(truth, dev.grid_seconds(after_v, report["beat_seconds"]))
        parts = [[[su / 2, du / 2, m] for su, du, m in v] for v in after_v]
        look = music.plausibility(parts, report["sharps"])
        rows.append((before["frames"], after["frames"], before["part_f1"], after["part_f1"],
                     look["together"], look["clash"], look["big_leap"]))
        print(f"  {hymn['name']}: frames {before['frames']:.1f}->{after['frames']:.1f} "
              f"part {before['part_f1']:.1f}->{after['part_f1']:.1f} together {look['together']:.1f}",
              flush=True)
    m = np.mean(rows, axis=0)
    print(f"MEAN {split} window={window}: frames {m[0]:.1f}->{m[1]:.1f} part {m[2]:.1f}->{m[3]:.1f} "
          f"together {m[4]:.1f} clash {m[5]:.1f} leap {m[6]:.1f}")
    return m


def main():
    print("tuning hymns")
    eval_split("dev", 1)
    parts, fifths = music.parse_xml(ROOT / "lab/out/audio-import-run/passed-v2b.musicxml")
    voices = [[(int(round(float(t) * 2)), max(1, int(round(float(d) * 2))), int(m)) for t, d, m in p]
              for p in parts]
    snapped = snap(voices, 1)
    sp = [[[su / 2, du / 2, midi] for su, du, midi in v] for v in snapped]
    print("real song", music.plausibility(sp, fifths), "notes", sum(len(v) for v in snapped))


if __name__ == "__main__":
    main()
