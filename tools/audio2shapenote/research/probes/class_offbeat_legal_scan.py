#!/usr/bin/env python3
"""Legal one-part rewrites for strong offbeat class misses.

Diagnosis only. Does not edit the engine.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault(
    "TMPDIR",
    "<repo>/tools/audio2shapenote/lab/out/audio-import-run/.tmp",
)

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import weak_leap_probe as weak
import class_downbeat_diag as diag

SONG = Path(__file__).resolve().parent
FLOOR = 0.25


def bp_at(note, times, t0, t1, midi_n):
    i, j = np.searchsorted(times, [t0, t1])
    bp = note[i:max(j, i + 1)].mean(axis=0)
    k = int(midi_n) - 21
    if 0 <= k < len(bp):
        return float(bp[k])
    return 0.0


def slot_rewrite(voices, part, slot, pitch):
    idx, note = diag.note_at(voices[part], slot)
    if note is None:
        return diag.fill_silent(voices, slot, part, pitch)
    if note[1] == 1 and note[0] == slot:
        return diag.rewrite_note(voices, part, idx, pitch)
    return diag.fill_silent(voices, slot, part, pitch)


def bass_match(voices, beats, midi):
    hit = 0
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        written = next((m for su, du, m in voices[3] if su <= i * 2 < su + du), None)
        if written is not None and abs(written - sung) <= 1.5:
            hit += 1
    return hit


def class_cover(voices, beats, midi):
    hit = 0
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        pc = int(round(sung)) % 12
        if pc in diag.pcs(diag.sounding(voices, i * 2)):
            hit += 1
    return hit


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    note, times = cache["note"], cache["times"]
    beats = np.asarray(report["beat_seconds"], float)
    fifths = int(report["sharps"])
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    before_leaps = weak.real_leaps(voices)
    before_bass = bass_match(voices, beats, midi)
    before_class = class_cover(voices, beats, midi)
    before_clash = weak.score_voices(voices, report)["clash"]
    print(
        f"BASE class {before_class} Bass {before_bass} leaps {before_leaps} clash {before_clash}",
        flush=True,
    )
    for beat in range(len(beats) - 1):
        off = diag.offbeat_median(midi, beats, beat)
        if off is None:
            continue
        pc = int(round(off)) % 12
        slot = beat * 2 + 1
        now = diag.sounding(voices, slot)
        if pc in diag.pcs(now):
            continue
        t0 = float(beats[beat])
        t1 = float(beats[beat + 1])
        mid = t0 + 0.5 * (t1 - t0)
        strength, midi_n = diag.bp_class(note, times, mid, t1, pc)
        if strength + 1e-9 < FLOOR:
            continue
        print(
            f"BEAT {beat} off {diag.midi_name(int(round(off)))} SATB {diag.fmt_satb(now)} "
            f"BP {strength:.3f}@{diag.midi_name(midi_n)} inkey {pc in scale}",
            flush=True,
        )
        for part in range(4):
            written = now[part]
            written_bp = 0.0 if written is None else bp_at(note, times, mid, t1, written)
            for cand in diag.class_pitches(part):
                if cand % 12 != pc:
                    continue
                cand_bp = bp_at(note, times, mid, t1, cand)
                if cand_bp + 1e-9 < FLOOR or cand_bp + 1e-9 < written_bp:
                    continue
                trial = slot_rewrite(voices, part, slot, cand)
                after = diag.sounding(trial, slot)
                if not diag.slot_ok(after):
                    continue
                if diag.new_leap_on_part(voices, trial, part):
                    continue
                leaps = weak.real_leaps(trial)
                bass = bass_match(trial, beats, midi)
                klass = class_cover(trial, beats, midi)
                clash = weak.score_voices(trial, report)["clash"]
                print(
                    f"  {diag.PARTS[part]} {diag.midi_name(written)}->{diag.midi_name(cand)} "
                    f"BP {written_bp:.3f}->{cand_bp:.3f} leaps {leaps} Bass {bass} "
                    f"class {klass} clash {clash}",
                    flush=True,
                )


if __name__ == "__main__":
    main()
