#!/usr/bin/env python3
"""Read each half-beat across its whole span, not the trimmed middle.

slot_obs currently averages Basic Pitch from 15% to 90% of the slot. A class
that sounds at the start of the beat can miss that window. This probe uses
the full half-beat. Frozen before scoring. Does not edit the engine.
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
import v2
import dev_leap_check as dev
import weak_leap_probe as weak
import explain_chord_probe as chord

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
TRIMMED = v2.slot_obs


def full_slot_obs(note, times, edges):
    obs = np.zeros((len(edges) - 1, 88))
    for k, (a, b) in enumerate(zip(edges, edges[1:])):
        i, j = np.searchsorted(times, [a, b])
        obs[k] = note[i:max(j, i + 1)].mean(axis=0) if i < len(note) else 0
    return obs


def decode_current(note, onset, times, fifths, beat_seconds, wav):
    beats = np.asarray(beat_seconds, float)
    edges = list(np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), fifths)
    net, threshold, smooth = v2.load_net(v2.find_model())
    got = v2.decode_slots(v2.predict(net, x), cands, edges, fifths, smooth, threshold)
    voices = v2.notes_to_grid(got, onset, times, beat_seconds, 2, 2)
    voices = v2.share_rhythm(voices, onset, times, beat_seconds, 2)
    voices = v2.hold_wide_baritone(voices)
    voices = v2.give_missing_unison(voices, note, times, beat_seconds, fifths)
    voices = v2.follow_louder_bass(voices, wav, note, times, beat_seconds, fifths)
    voices = v2.cover_tracked_class(voices, wav, note, times, beat_seconds, fifths)
    voices = v2.reassign_explained_bass(voices, wav, note, times, beat_seconds, fifths)
    return voices


def main():
    before, after = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        v2.slot_obs = TRIMMED
        base = decode_current(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        v2.slot_obs = full_slot_obs
        fixed = decode_current(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        v2.slot_obs = TRIMMED
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
              f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"leaps {b['leaps']}->{a['leaps']}", flush=True)
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
          f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    wav = SONG / "vocals.wav"
    v2.slot_obs = TRIMMED
    base = decode_current(cache["note"], cache["onset"], cache["times"], report["sharps"],
                          report["beat_seconds"], wav)
    v2.slot_obs = full_slot_obs
    fixed = decode_current(cache["note"], cache["onset"], cache["times"], report["sharps"],
                           report["beat_seconds"], wav)
    v2.slot_obs = TRIMMED
    # Compare against the written score as well as the re-decode, so a cache
    # mismatch cannot hide a regression.
    page = chord.voices_from_json(report)
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    p = weak.score_voices(page, report)
    b_hit, heard = weak.bass_match(base, report["beat_seconds"])
    a_hit, _ = weak.bass_match(fixed, report["beat_seconds"])
    p_hit, _ = weak.bass_match(page, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(base, report)
    a_cls, _ = chord.class_cover(fixed, report)
    p_cls, _ = chord.class_cover(page, report)
    print(f"PAGE clash {p['clash']} leaps {p['leaps']} Bass {p_hit}/{heard} class {p_cls}/{h_cls}")
    print(f"REDECODE clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"Bass {b_hit}/{heard}->{a_hit}/{heard} class {b_cls}/{h_cls}->{a_cls}/{h_cls}")
    frames_hold = am["frames"] + 1e-9 >= bm["frames"] - 0.02 and am["frames"] >= 93.0
    song_ok = a["clash"] <= 4.5 and a["leaps"] <= b["leaps"] and a_hit >= b_hit and a_cls >= b_cls
    improved = am["frames"] > bm["frames"] + 0.02 or a_cls > b_cls or a["leaps"] < b["leaps"]
    keep = frames_hold and song_ok and improved and am["frames"] + 1e-9 >= 94.03 - 0.02
    print(f"GATES frames {am['frames']:.2f} clash {a['clash']} leaps {a['leaps']} "
          f"bass {a_hit} class {a_cls} KEEP={keep}")


if __name__ == "__main__":
    main()
