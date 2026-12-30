#!/usr/bin/env python3
"""Scan beats where Bass missed downbeat pyin and Basic Pitch fell.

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


def bp_at(note, times, t0, t1, midi_n):
    i, j = np.searchsorted(times, [t0, t1])
    bp = note[i:max(j, i + 1)].mean(axis=0)
    k = int(midi_n) - 21
    if 0 <= k < len(bp):
        return float(bp[k])
    return 0.0


def class_bp(note, times, t0, t1, pc):
    return diag.bp_class(note, times, t0, t1, pc)


def bass_match(voices, beats, midi):
    hit = heard = 0
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        written = next((m for su, du, m in voices[3] if su <= i * 2 < su + du), None)
        if written is not None and abs(written - sung) <= 1.5:
            hit += 1
    return hit, heard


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


def slot_rewrite(voices, part, slot, pitch):
    idx, note = diag.note_at(voices[part], slot)
    if note is None:
        return diag.fill_silent(voices, slot, part, pitch)
    if note[1] == 1 and note[0] == slot:
        return diag.rewrite_note(voices, part, idx, pitch)
    return diag.fill_silent(voices, slot, part, pitch)


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    note, times = cache["note"], cache["times"]
    beats = np.asarray(report["beat_seconds"], float)
    before_leaps = weak.real_leaps(voices)
    before_bass, heard = bass_match(voices, beats, midi)
    before_class = class_cover(voices, beats, midi)
    print(
        f"BASE class {before_class}/{heard} Bass {before_bass}/{heard} leaps {before_leaps}",
        flush=True,
    )
    for beat in range(len(beats) - 1):
        down = diag.downbeat_median(midi, beats, beat)
        if down is None:
            continue
        slot = beat * 2
        now = diag.sounding(voices, slot)
        written = now[3]
        if written is None or abs(written - down) <= 1.5:
            continue
        t0 = float(beats[beat])
        mid = t0 + 0.5 * (float(beats[beat + 1]) - t0)
        written_bp = bp_at(note, times, t0, mid, written)
        pc = int(round(down)) % 12
        class_strength, class_midi = class_bp(note, times, t0, mid, pc)
        whole = diag.beat_median(midi, beats, beat)
        whole_pc = None if whole is None else int(round(whole)) % 12
        for cand in range(36, 56):
            if cand % 12 != pc or cand == written or abs(cand - down) > 1.5:
                continue
            cand_bp = bp_at(note, times, t0, mid, cand)
            trial = slot_rewrite(voices, 3, slot, cand)
            after = diag.sounding(trial, slot)
            legal = diag.slot_ok(after) and not diag.new_leap_on_part(voices, trial, 3)
            leaps = weak.real_leaps(trial)
            bass, _ = bass_match(trial, beats, midi)
            klass = class_cover(trial, beats, midi)
            clash = weak.score_voices(trial, report)["clash"]
            print(
                f"beat {beat} Bass {diag.midi_name(written)}->{diag.midi_name(cand)} "
                f"down {down:.2f} whole {None if whole is None else round(whole, 2)} "
                f"whole_pc {whole_pc} down_pc {pc} "
                f"BP {written_bp:.3f}->{cand_bp:.3f} classBP {class_strength:.3f}@"
                f"{diag.midi_name(class_midi)} legal {legal} leaps {leaps} "
                f"Bass {bass} class {klass} clash {clash} "
                f"bp_falls {cand_bp + 1e-9 < written_bp}",
                flush=True,
            )


if __name__ == "__main__":
    main()
