#!/usr/bin/env python3
"""Write the chord the recording is singing, then voice-lead it.

This does not use the part model. Each beat keeps the strongest in-key pitches
that still make a chord, and the four parts move to those pitches by the
smallest total leap. A hybrid keeps the current decoder except on beats where
the written chord misses the strong sung pitches.
"""
import itertools
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import dev_leap_check as dev
import bari_wide_probe as current
import weak_leap_probe as weak

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
PERMS = list(itertools.permutations(range(4)))


def peaks(note, times, t0, t1, floor=0.22):
    i, j = np.searchsorted(times, [t0, t1])
    if j <= i:
        return []
    mean = note[i:j].mean(axis=0)
    found = []
    for k in range(1, 87):
        if mean[k] >= floor and mean[k] >= mean[k - 1] and mean[k] >= mean[k + 1]:
            found.append((float(mean[k]), k + 21))
    found.sort(reverse=True)
    return found


def choose_chord(found, fifths):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    chosen = []
    for strength, midi in found:
        if midi % 12 not in scale:
            continue
        trial = chosen + [midi]
        if len({p % 12 for p in trial}) != len(trial):
            continue
        if len(trial) >= 3 and not v2.is_chord({p % 12 for p in trial}):
            continue
        chosen.append(midi)
        if len(chosen) == 4:
            break
    return chosen


def assign(prev, chord):
    if prev is None:
        ordered = sorted(chord, reverse=True)
        while len(ordered) < 4:
            ordered.append(ordered[-1] if ordered else 60)
        return ordered[:4]
    pool = list(chord)
    while len(pool) < 4:
        pool.append(prev[len(pool)])
    best = None
    for perm in PERMS:
        cand = [pool[i] for i in perm]
        cost = sum(abs(cand[i] - prev[i]) for i in range(4))
        if best is None or cost < best[0]:
            best = (cost, cand)
    return best[1]


def audio_voices(note, times, fifths, beat_seconds):
    beats = np.asarray(beat_seconds, float)
    slots = []
    prev = None
    for i in range(len(beats) - 1):
        chord = choose_chord(peaks(note, times, beats[i], beats[i + 1]), fifths)
        prev = assign(prev, chord)
        slots.append(prev)
    voices = [[] for _ in range(4)]
    for part in range(4):
        written = []
        for i, chord in enumerate(slots):
            midi = int(chord[part])
            su = i * 2
            if written and written[-1][2] == midi and written[-1][0] + written[-1][1] == su:
                written[-1] = (written[-1][0], written[-1][1] + 2, midi)
            else:
                written.append((su, 2, midi))
        voices[part] = written
    return voices


def coverage(voices, note, times, beat_seconds):
    beats = np.asarray(beat_seconds, float)
    shares = []
    for i in range(len(beats) - 1):
        half = i * 2
        written = []
        for part in voices:
            midi = next((m for su, du, m in part if su <= half < su + du), None)
            if midi is not None:
                written.append(int(midi))
        if len(written) < 3:
            continue
        found = [midi for strength, midi in peaks(note, times, beats[i], beats[i + 1], 0.30)[:4]]
        if len(found) < 2:
            continue
        pcs = {m % 12 for m in written}
        shares.append(sum((p % 12) in pcs for p in found) / len(found))
    return 100 * float(np.mean(shares)) if shares else 0.0


def hybrid(base, note, times, fifths, beat_seconds):
    locked = audio_voices(note, times, fifths, beat_seconds)
    beats = np.asarray(beat_seconds, float)
    # Rebuild a part's pitch on a beat when the current chord covers under half
    # of the strong sung pitches. Rhythm stays with the current decoder.
    out = [[list(n) for n in part] for part in base]
    changed = 0
    for i in range(len(beats) - 1):
        half = i * 2
        written = [next((m for su, du, m in part if su <= half < su + du), None) for part in base]
        if any(m is None for m in written):
            continue
        found = [midi for strength, midi in peaks(note, times, beats[i], beats[i + 1], 0.30)[:4]]
        if len(found) < 2:
            continue
        pcs = {int(m) % 12 for m in written}
        share = sum((p % 12) in pcs for p in found) / len(found)
        if share >= 0.5:
            continue
        target = [next((m for su, du, m in part if su <= half < su + du), written[p]) for p, part in enumerate(locked)]
        for part in range(4):
            for note_i, (su, du, midi) in enumerate(out[part]):
                if su <= half < su + du and int(midi) != int(target[part]):
                    out[part][note_i][2] = int(target[part])
                    changed += 1
    return [[tuple(n) for n in part] for part in out], changed


def report_row(label, voices, report, note, times, truth=None):
    row = weak.score_voices(voices, report, truth)
    cov = coverage(voices, note, times, report["beat_seconds"])
    extra = ""
    if truth is None:
        hit, heard = weak.bass_match(voices, report["beat_seconds"])
        extra = f" bass {hit}/{heard}"
    frames = f" frames {row['frames']:.1f}" if truth is not None else ""
    print(f"  {label}:{frames} clash {row['clash']:.1f} leaps {row['leaps']} cover {cov:.1f}%{extra}")
    return row, cov


def main():
    print("HOLDOUT")
    sums = {k: [] for k in ("current", "locked", "hybrid")}
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = current.decode_current(note, onset, times, report["sharps"], report["beat_seconds"])
        # bari hold is part of the engine; decode_current in the probe stops at share_rhythm.
        base = v2.hold_wide_baritone(base)
        locked = audio_voices(note, times, report["sharps"], report["beat_seconds"])
        mixed, changed = hybrid(base, note, times, report["sharps"], report["beat_seconds"])
        print(hymn["name"], "hybrid edits", changed)
        for label, voices in (("current", base), ("locked", locked), ("hybrid", mixed)):
            row, cov = report_row(label, voices, report, note, times, truth)
            sums[label].append((row["frames"], row["clash"], cov))
    print("MEAN holdout")
    for label, rows in sums.items():
        arr = np.mean(rows, axis=0)
        print(f"  {label}: frames {arr[0]:.1f} clash {arr[1]:.1f} cover {arr[2]:.1f}%")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    note, onset, times = cache["note"], cache["onset"], cache["times"]
    base = current.decode_current(note, onset, times, report["sharps"], report["beat_seconds"])
    base = v2.hold_wide_baritone(base)
    locked = audio_voices(note, times, report["sharps"], report["beat_seconds"])
    mixed, changed = hybrid(base, note, times, report["sharps"], report["beat_seconds"])
    print("SONG hybrid edits", changed)
    for label, voices in (("current", base), ("locked", locked), ("hybrid", mixed)):
        report_row(label, voices, report, note, times)


if __name__ == "__main__":
    main()
