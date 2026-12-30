#!/usr/bin/env python3
"""Remeasure loudest-CQT class cover after the leap loud-hold.

The earlier cover raised song class and left hymns unmoved, and was not
adopted because real leaps stayed 24. The leap hold is now in the decoder.
This probe scores that cover on the new path. It does not edit the engine
and does not reconvert the MP3.

Gates, frozen before scoring: held-out frames stay at or above 94.05;
song clash stays at or below 4.5; real leaps do not rise above the new
baseline; Bass match does not fall; sung class must rise. A class rise
that leaves leaps unchanged is recorded and not adopted.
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
import dev_leap_check as dev
import weak_leap_probe as weak
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import cqt_loud_cover_probe as cover

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent


def main():
    before, after = [], []
    hymn_moved = 0
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = rank3.decode_current(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        midi = rank3.load_pyin(SONG / "dev-cache" / hymn["name"] / "pyin.npz", wav)
        cqt, ctimes = cover.load_cqt(SONG / "dev-cache" / hymn["name"] / "cqt.npz", wav)
        fixed, moved, _fires = cover.cover_loud(base, midi, cqt, ctimes, report["beat_seconds"], report["sharps"])
        hymn_moved += moved
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(
            f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
            f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} clash {b['clash']:.1f}->{a['clash']:.1f} "
            f"leaps {b['leaps']}->{a['leaps']} moved {moved}",
            flush=True,
        )
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(
        f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
        f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f} moved {hymn_moved}",
        flush=True,
    )

    report_path = SONG / "passed-leap.json"
    if not report_path.exists():
        report_path = SONG / "passed-studio.json"
    report = json.loads(report_path.read_text())
    wav = SONG / "vocals-leap.wav"
    if not wav.exists():
        wav = SONG / "vocals.wav"
    pyin_path = report_path.with_suffix(".pyin.npz")
    base = chord.voices_from_json(report)
    midi = rank3.load_pyin(pyin_path if pyin_path.exists() else SONG / "passed-studio.pyin.npz", wav)
    cqt_path = SONG / ("vocals-leap.cqt.npz" if wav.name == "vocals-leap.wav" else "vocals.cqt.npz")
    cqt, ctimes = cover.load_cqt(cqt_path, wav)
    fixed, moved, fires = cover.cover_loud(base, midi, cqt, ctimes, report["beat_seconds"], report["sharps"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    # bass_match reads passed-studio.pyin.npz. Score against the same vocal window
    # by temporarily pointing at the pyin used above.
    b_hit, heard = bass_match(base, report["beat_seconds"], midi)
    a_hit, _ = bass_match(fixed, report["beat_seconds"], midi)
    b_cls, h_cls = class_cover(base, report, midi)
    a_cls, _ = class_cover(fixed, report, midi)
    print(
        f"SONG {report_path.name} clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
        f"Bass {b_hit}/{heard}->{a_hit}/{heard} class {b_cls}/{h_cls}->{a_cls}/{h_cls} moved {moved}",
        flush=True,
    )
    for beat, part, cand in fires:
        print(f"  fire beat {beat} part {part} midi {cand}", flush=True)
    frames_ok = am["frames"] + 1e-9 >= 94.05
    clash_ok = a["clash"] <= 4.5
    leaps_ok = a["leaps"] <= b["leaps"]
    leaps_fall = a["leaps"] < b["leaps"]
    bass_ok = a_hit >= b_hit
    class_ok = a_cls > b_cls
    adopt = frames_ok and clash_ok and leaps_fall and bass_ok and class_ok
    print(
        f"GATES frames {am['frames']:.2f} clash {a['clash']} leaps {a['leaps']} "
        f"bass {a_hit} class {a_cls} leaps_fall {leaps_fall} ADOPT={adopt}"
    )


def bass_match(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    bass = voices[3]
    heard = hit = 0
    for i, t in enumerate(beats[:-1]):
        a = int(round(t * 22050 / 512))
        b = int(round(beats[i + 1] * 22050 / 512))
        window = midi[max(0, a):max(a + 1, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        heard += 1
        sung = float(np.median(window))
        slot = i * 2
        written = next((m for su, du, m in bass if su <= slot < su + du), None)
        if written is not None and abs(written - sung) <= 1.5:
            hit += 1
    return hit, heard


def class_cover(voices, report, midi):
    beats = np.asarray(report["beat_seconds"], float)
    hit = heard = 0
    for i in range(len(beats) - 1):
        a = int(round(beats[i] * 22050 / 512))
        b = int(round(beats[i + 1] * 22050 / 512))
        window = midi[max(0, a):max(a + 1, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        heard += 1
        sung = int(round(float(np.median(window)))) % 12
        half = i * 2
        now = [next((m for su, du, m in part if su <= half < su + du), None) for part in voices]
        if any(m is not None and m % 12 == sung for m in now):
            hit += 1
    return hit, heard


if __name__ == "__main__":
    main()
