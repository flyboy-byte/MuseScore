#!/usr/bin/env python3
"""Hold a Baritone leap of an octave or more when the previous pitch still chords.

Tenor, Lead, and Bass stay as decoded. Does not edit the engine.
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
BARITONE = 2


def decode_current(note, onset, times, fifths, beat_seconds):
    edges = list(np.arange(0, times[-1], v2.SLOT))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), fifths)
    net, threshold, smooth = v2.load_net(v2.find_model())
    got = v2.decode_slots(v2.predict(net, x), cands, edges, fifths, smooth, threshold)
    voices = v2.notes_to_grid(got, onset, times, beat_seconds, 2, 2)
    return v2.share_rhythm(voices, onset, times, beat_seconds, 2)


def sounding_at(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def previous_chords(voices, slot, midi):
    now = sounding_at(voices, slot)
    now[BARITONE] = midi
    pcs = {int(m) % 12 for m in now if m is not None}
    return v2.is_chord(pcs)


def hold_wide_baritone(voices):
    """Keep the previous Baritone pitch across a wide leap when that pitch still chords."""
    original = voices
    written = []
    held = 0
    for su, du, midi in voices[BARITONE]:
        midi = int(midi)
        if written:
            prev = written[-1]
            leap = abs(midi - prev[2]) >= 12
            gap = su - (prev[0] + prev[1])
            if leap and gap <= 4 and previous_chords(original, su, prev[2]):
                midi = prev[2]
                held += 1
        written.append([su, du, midi])
    out = [list(map(tuple, part)) for part in voices]
    out[BARITONE] = [tuple(n) for n in written]
    return out, held


def main():
    before_rows, after_rows = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = decode_current(note, onset, times, report["sharps"], report["beat_seconds"])
        moved, held = hold_wide_baritone(base)
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(moved, report, truth)
        before_rows.append(b)
        after_rows.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
              f"part {b['part_f1']:.1f}->{a['part_f1']:.1f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"leaps {b['leaps']}->{a['leaps']} held {held}", flush=True)
    print("MEAN holdout")
    for label, rows in (("before", before_rows), ("after", after_rows)):
        print(f"  {label}: frames {np.mean([r['frames'] for r in rows]):.1f} "
              f"part {np.mean([r['part_f1'] for r in rows]):.1f} "
              f"clash {np.mean([r['clash'] for r in rows]):.1f}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    base = decode_current(cache["note"], cache["onset"], cache["times"],
                          report["sharps"], report["beat_seconds"])
    moved, held = hold_wide_baritone(base)
    b = weak.score_voices(base, report)
    a = weak.score_voices(moved, report)
    bhit, heard = weak.bass_match(base, report["beat_seconds"])
    ahit, _ = weak.bass_match(moved, report["beat_seconds"])
    print(f"SONG before: leaps {b['leaps']} clash {b['clash']:.1f} bass {bhit}/{heard}")
    print(f"SONG after:  leaps {a['leaps']} clash {a['clash']:.1f} bass {ahit}/{heard} held {held}")


if __name__ == "__main__":
    main()
