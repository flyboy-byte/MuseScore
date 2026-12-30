#!/usr/bin/env python3
"""Write every part on the shared syllable attacks heard in the vocal onset curve."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import music
import dev_leap_check as dev


def eighths(beat_seconds):
    beats = np.asarray(beat_seconds, float)
    return np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)


def attacks(onset, times, beat_seconds, thresh, gap=0.14):
    curve = onset.max(axis=1)
    peaks = []
    last = -1e9
    for i in range(1, len(curve) - 1):
        if curve[i] >= thresh and curve[i] >= curve[i - 1] and curve[i] >= curve[i + 1] and times[i] - last >= gap:
            peaks.append(float(times[i]))
            last = float(times[i])
    grid = eighths(beat_seconds)
    slots = []
    for t in peaks:
        k = int(np.argmin(np.abs(grid - t)))
        if abs(grid[k] - t) <= 0.16:
            slots.append(k)
    return sorted(set(slots)), grid


def pitch_at(notes, slot):
    for su, du, midi in notes:
        if su <= slot < su + du:
            return midi
    return None


def rewrite(voices, slots, end, reattack=True):
    if not slots:
        return voices
    bounds = slots + [end]
    out = []
    for notes in voices:
        written = []
        for a, b in zip(bounds, bounds[1:]):
            midi = pitch_at(notes, a)
            if midi is None:
                midi = next((pitch_at(notes, s) for s in range(a, b) if pitch_at(notes, s) is not None), None)
            if midi is None:
                continue
            if (not reattack and written and written[-1][2] == midi
                    and written[-1][0] + written[-1][1] == a):
                written[-1][1] += b - a
            else:
                written.append([a, b - a, midi])
        out.append([tuple(n) for n in written])
    return out


def score_hymn(hymn, thresh, reattack):
    wav, report = dev.classic_report(hymn["name"])
    note, onset, times = dev.activations(hymn["name"], wav)
    truth, _ = dev.truth_notes(hymn)
    voices = dev.decode(note, onset, times, report, 3.2, 0.0)
    before = music.accuracy(truth, dev.grid_seconds(voices, report["beat_seconds"]))
    slots, grid = attacks(onset, times, report["beat_seconds"], thresh)
    end = max((su + du for v in voices for su, du, _ in v), default=0)
    shared = rewrite(voices, slots, end, reattack=reattack)
    after = music.accuracy(truth, dev.grid_seconds(shared, report["beat_seconds"]))
    parts = [[[su / 2, du / 2, m] for su, du, m in v] for v in shared]
    look = music.plausibility(parts, report["sharps"])
    return before, after, look, sum(len(v) for v in shared), len(slots)


def main():
    hymns = [h for h in dev.HYMNS if h["split"] == "dev"][:4]
    for reattack in (True, False):
        for thresh in (0.3, 0.4, 0.5, 0.6):
            rows = []
            for hymn in hymns:
                before, after, look, n, nslot = score_hymn(hymn, thresh, reattack)
                rows.append((before["frames"], after["frames"], before["part_f1"], after["part_f1"],
                             look["together"], look["clash"], look["big_leap"], n))
            m = np.mean(rows, axis=0)
            print(f"reattack={reattack} thr={thresh:.1f} frames {m[0]:.1f}->{m[1]:.1f} "
                  f"part {m[2]:.1f}->{m[3]:.1f} together {m[4]:.1f} clash {m[5]:.1f} "
                  f"leap {m[6]:.1f} notes {m[7]:.0f}", flush=True)


if __name__ == "__main__":
    main()
