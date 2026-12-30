#!/usr/bin/env python3
"""Replace a written pitch only when Basic Pitch support is weak.

After the current decode, a note whose mean activation is below 0.25 may move
to the strongest other MIDI in that window. The replacement needs activation
at least 0.35, a pitch in the report key, and a chord with the other sounding
parts. Does not edit the engine.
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
WEAK = 0.25
STRONG = 0.35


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


def slot_times(beat_seconds):
    beats = np.asarray(beat_seconds, float)
    return np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)


def window_mean(note, times, t0, t1):
    i, j = np.searchsorted(times, [t0, t1])
    if j <= i:
        return None
    return note[i:j].mean(axis=0)


def note_support(note, times, at, su, du, midi):
    end = min(su + du, len(at) - 1)
    if su >= len(at) - 1 or end <= su or not (21 <= midi <= 108):
        return 0.0
    mean = window_mean(note, times, float(at[su]), float(at[end]))
    if mean is None:
        return 0.0
    return float(mean[midi - 21])


def support_share(voices, note, times, beat_seconds):
    at = slot_times(beat_seconds)
    hits = total = 0
    for notes in voices:
        for su, du, midi in notes:
            total += 1
            if note_support(note, times, at, su, du, int(midi)) >= WEAK:
                hits += 1
    return (100.0 * hits / total) if total else 0.0, hits, total


def sounding_at(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def chord_holds(voices, part, su, du, midi):
    for slot in range(su, su + du):
        now = sounding_at(voices, slot)
        now[part] = midi
        pcs = {int(m) % 12 for m in now if m is not None}
        if pcs and not v2.is_chord(pcs):
            return False
    return True


def swap_weak(voices, note, times, beat_seconds, fifths):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    at = slot_times(beat_seconds)
    out = [[list(n) for n in part] for part in voices]
    swapped = 0
    order = [(su, part, idx) for part, notes in enumerate(out) for idx, (su, du, midi) in enumerate(notes)]
    order.sort()
    for su, part, idx in order:
        su, du, midi = out[part][idx]
        midi = int(midi)
        if note_support(note, times, at, su, du, midi) >= WEAK:
            continue
        end = min(su + du, len(at) - 1)
        if su >= len(at) - 1 or end <= su:
            continue
        mean = window_mean(note, times, float(at[su]), float(at[end]))
        if mean is None:
            continue
        chosen = None
        for bin_i in np.argsort(mean)[::-1]:
            cand = int(bin_i) + 21
            if cand == midi:
                continue
            if float(mean[bin_i]) < STRONG:
                break
            if (cand % 12) not in scale:
                continue
            if not chord_holds(out, part, su, du, cand):
                continue
            chosen = cand
            break
        if chosen is None:
            continue
        out[part][idx][2] = chosen
        swapped += 1
    return [[tuple(n) for n in part] for part in out], swapped


def cached_hymn(name):
    folder = SONG / "dev-cache" / name
    cache = folder / "act.npz"
    report = folder / "report.json"
    if not cache.exists() or not report.exists():
        raise FileNotFoundError(f"missing hymn cache for {name}")
    z = np.load(cache)
    return z["note"], z["onset"], z["times"], json.loads(report.read_text())


def main():
    before_rows, after_rows = [], []
    before_share, after_share = [], []
    for hymn in HOLD:
        note, onset, times, report = cached_hymn(hymn["name"])
        truth, _ = dev.truth_notes(hymn)
        base = decode_current(note, onset, times, report["sharps"], report["beat_seconds"])
        moved, swapped = swap_weak(base, note, times, report["beat_seconds"], report["sharps"])
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(moved, report, truth)
        bs, _, _ = support_share(base, note, times, report["beat_seconds"])
        as_, _, _ = support_share(moved, note, times, report["beat_seconds"])
        before_rows.append(b)
        after_rows.append(a)
        before_share.append(bs)
        after_share.append(as_)
        print(f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
              f"part {b['part_f1']:.1f}->{a['part_f1']:.1f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"support {bs:.1f}->{as_:.1f} swapped {swapped}", flush=True)
    print("MEAN holdout")
    for label, rows, shares in (("before", before_rows, before_share), ("after", after_rows, after_share)):
        print(f"  {label}: frames {np.mean([r['frames'] for r in rows]):.1f} "
              f"part {np.mean([r['part_f1'] for r in rows]):.1f} "
              f"clash {np.mean([r['clash'] for r in rows]):.1f} "
              f"support {np.mean(shares):.1f}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    base = decode_current(cache["note"], cache["onset"], cache["times"],
                          report["sharps"], report["beat_seconds"])
    moved, swapped = swap_weak(base, cache["note"], cache["times"],
                               report["beat_seconds"], report["sharps"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(moved, report)
    bhit, heard = weak.bass_match(base, report["beat_seconds"])
    ahit, _ = weak.bass_match(moved, report["beat_seconds"])
    bs, bhits, btot = support_share(base, cache["note"], cache["times"], report["beat_seconds"])
    as_, ahits, atot = support_share(moved, cache["note"], cache["times"], report["beat_seconds"])
    print(f"SONG before: leaps {b['leaps']} clash {b['clash']:.1f} bass {bhit}/{heard} "
          f"support {bs:.1f} ({bhits}/{btot})")
    print(f"SONG after:  leaps {a['leaps']} clash {a['clash']:.1f} bass {ahit}/{heard} "
          f"support {as_:.1f} ({ahits}/{atot}) swapped {swapped}")
    frames = float(np.mean([r["frames"] for r in after_rows]))
    kept = (frames >= 93.0 and a["clash"] <= 4.5 and a["leaps"] <= b["leaps"] and ahit >= 84)
    print(f"GATES frames {frames:.1f} clash {a['clash']:.1f} leaps {b['leaps']}->{a['leaps']} "
          f"bass {ahit}/{heard} {'KEPT' if kept else 'REJECTED'}")


if __name__ == "__main__":
    main()
