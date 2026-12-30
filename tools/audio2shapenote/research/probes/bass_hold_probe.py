#!/usr/bin/env python3
"""Hold a slow Bass contour from the lowest strong Basic Pitch tone.

The contour is the lowest pitch with mean activation at least 0.35 in each
beat, and it changes only when a new pitch stays for at least two beats.
Written Bass moves to that contour when it differs by a third or more, the
four parts still make a chord, and the contour pitch is in key. A one-beat
flicker does not move Bass. Does not edit the engine.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import dev_leap_check as dev
import weak_leap_probe as weak

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
FLOOR = 0.35
THIRD = 3
BASS = 3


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


def lowest_strong(note, times, start, end, floor=FLOOR):
    i, j = np.searchsorted(times, [start, end])
    if j <= i:
        return None
    mean = note[i:j].mean(axis=0)
    strong = np.where(mean >= floor)[0]
    if len(strong) == 0:
        return None
    return int(strong[0] + 21)


def stable_contour(raw):
    """Keep the previous pitch through a one-beat flicker."""
    contour = [None] * len(raw)
    current = None
    i = 0
    while i < len(raw):
        pitch = raw[i]
        if pitch is None:
            contour[i] = current
            i += 1
            continue
        j = i + 1
        while j < len(raw) and raw[j] == pitch:
            j += 1
        run = j - i
        if current is None or pitch == current or run >= 2:
            current = pitch
        for k in range(i, j):
            contour[k] = current
        i = j
    return contour


def sounding_map(part, end):
    pitch = [None] * end
    for su, du, midi in part:
        for slot in range(su, min(end, su + du)):
            pitch[slot] = int(midi)
    return pitch


def rebuild_part(original, pitch, end):
    starts = {su for su, du, midi in original}
    written = []
    for slot in range(end):
        midi = pitch[slot]
        if midi is None:
            continue
        if (written and written[-1][0] + written[-1][1] == slot
                and written[-1][2] == midi and slot not in starts):
            written[-1][1] += 1
        else:
            written.append([slot, 1, midi])
    return [tuple(n) for n in written]


def hold_bass(voices, note, times, beat_seconds, fifths):
    beats = np.asarray(beat_seconds, float)
    raw = [lowest_strong(note, times, beats[i], beats[i + 1]) for i in range(len(beats) - 1)]
    contour = stable_contour(raw)
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    maps = [sounding_map(part, end) for part in voices]
    moved = 0
    for i, target in enumerate(contour):
        if target is None:
            continue
        half = i * 2
        if half >= end:
            continue
        written = maps[BASS][half]
        if written is None or abs(written - target) < THIRD:
            continue
        if (int(target) % 12) not in scale:
            continue
        now = [maps[part][half] for part in range(4)]
        now[BASS] = target
        pcs = {int(m) % 12 for m in now if m is not None}
        if not v2.is_chord(pcs):
            continue
        for slot in (half, half + 1):
            if slot < end and maps[BASS][slot] is not None:
                maps[BASS][slot] = int(target)
        moved += 1
    out = [list(part) for part in voices]
    out[BASS] = rebuild_part(voices[BASS], maps[BASS], end)
    return out, moved


def main():
    before_rows, after_rows = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = decode_current(note, onset, times, report["sharps"], report["beat_seconds"])
        moved, nmove = hold_bass(base, note, times, report["beat_seconds"], report["sharps"])
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(moved, report, truth)
        before_rows.append(b)
        after_rows.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
              f"part {b['part_f1']:.1f}->{a['part_f1']:.1f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"leaps {b['leaps']}->{a['leaps']} moved {nmove}", flush=True)
    print("MEAN holdout")
    for label, rows in (("before", before_rows), ("after", after_rows)):
        print(f"  {label}: frames {np.mean([r['frames'] for r in rows]):.1f} "
              f"part {np.mean([r['part_f1'] for r in rows]):.1f} "
              f"clash {np.mean([r['clash'] for r in rows]):.1f} "
              f"leaps {np.mean([r['leaps'] for r in rows]):.1f}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    base = decode_current(cache["note"], cache["onset"], cache["times"],
                          report["sharps"], report["beat_seconds"])
    moved, nmove = hold_bass(base, cache["note"], cache["times"],
                             report["beat_seconds"], report["sharps"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(moved, report)
    bhit, heard = weak.bass_match(base, report["beat_seconds"])
    ahit, _ = weak.bass_match(moved, report["beat_seconds"])
    print(f"SONG before: leaps {b['leaps']} clash {b['clash']:.1f} bass {bhit}/{heard}")
    print(f"SONG after:  leaps {a['leaps']} clash {a['clash']:.1f} bass {ahit}/{heard} moved {nmove}")


if __name__ == "__main__":
    main()
