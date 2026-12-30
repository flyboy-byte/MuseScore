#!/usr/bin/env python3
"""Move Bass on the downbeat onto the downbeat pyin pitch.

Frozen in BASS-downbeat-pyin.md before scoring. Does not edit the engine.
Does not reconvert the MP3.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("MKL_NUM_THREADS", "4")
os.environ.setdefault(
    "TMPDIR",
    "<repo>/tools/audio2shapenote/lab/out/audio-import-run/.tmp",
)

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import dev_leap_check as dev
import weak_leap_probe as weak
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import class_downbeat_diag as diag

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
RANGES = diag.RANGES
PARTS = diag.PARTS
FLOOR = 0.25

GATE_FRAMES = 94.05
GATE_CLASH = 4.5
GATE_LEAPS = 14
GATE_BASS = 87
GATE_CLASS = 120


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


def slot_legal(voices, part, slot, pitch):
    trial = slot_rewrite(voices, part, slot, pitch)
    if not diag.slot_ok(diag.sounding(trial, slot)):
        return False, trial
    if diag.new_leap_on_part(voices, trial, part):
        return False, trial
    return True, trial


def bass_match(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    bass = voices[3]
    heard = hit = 0
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        written = next((m for su, du, m in bass if su <= i * 2 < su + du), None)
        if written is not None and abs(written - sung) <= 1.5:
            hit += 1
    return hit, heard


def class_cover(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    hit = heard = 0
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        pc = int(round(sung)) % 12
        now = diag.sounding(voices, i * 2)
        if pc in diag.pcs(now):
            hit += 1
    return hit, heard


def down_cover(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    hit = heard = 0
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        down = diag.downbeat_median(midi, beats, i)
        if down is None:
            continue
        heard += 1
        pc = int(round(down)) % 12
        now = diag.sounding(voices, i * 2)
        if pc in diag.pcs(now):
            hit += 1
    return hit, heard


def repair(voices, midi, beat_seconds, fifths, note, times):
    beats = np.asarray(beat_seconds, float)
    fires = []
    changed = True
    while changed:
        changed = False
        best = None
        before_leaps = weak.real_leaps(voices)
        before_bass, _ = bass_match(voices, beats, midi)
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
            for cand in range(36, 56):
                if cand % 12 != pc or cand == written or abs(cand - down) > 1.5:
                    continue
                cand_bp = bp_at(note, times, t0, mid, cand)
                if cand_bp + 1e-9 < written_bp:
                    continue
                ok, trial = slot_legal(voices, 3, slot, cand)
                if not ok:
                    continue
                if weak.real_leaps(trial) > before_leaps:
                    continue
                after_bass, _ = bass_match(trial, beats, midi)
                if after_bass < before_bass:
                    continue
                key = (-abs(cand - down), -beat)
                if best is None or key > best[0]:
                    best = (key, trial, (beat, 3, written, cand, written_bp, cand_bp))
        if best is not None:
            voices = best[1]
            fires.append(best[2])
            changed = True
    return voices, fires


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    print(
        "FROZEN: move Bass on the downbeat onto a pitch within 1.5 semitones of "
        "the downbeat pyin median when Basic Pitch does not fall, the chord holds, "
        "leaps do not rise, and Bass match does not fall.",
        flush=True,
    )
    print(
        f"GATES: holdout frames >= {GATE_FRAMES}; song clash <= {GATE_CLASH}; "
        f"real leaps <= {GATE_LEAPS}; Bass >= {GATE_BASS}/148; "
        f"sung class >= {GATE_CLASS}/148",
        flush=True,
    )
    before, after = [], []
    hymn_moved = 0
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = rank3.decode_current(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        midi = rank3.load_pyin(SONG / "dev-cache" / hymn["name"] / "pyin.npz", wav)
        fixed, fires = repair(base, midi, report["beat_seconds"], report["sharps"], note, times)
        hymn_moved += len(fires)
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(
            f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
            f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} clash {b['clash']:.1f}->{a['clash']:.1f} "
            f"leaps {b['leaps']}->{a['leaps']} moved {len(fires)}",
            flush=True,
        )
        for beat, part, written, cand, written_bp, cand_bp in fires:
            print(
                f"  beat {beat} {PARTS[part]} {diag.midi_name(written)}->{diag.midi_name(cand)} "
                f"BP {written_bp:.3f}->{cand_bp:.3f}",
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

    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    fixed, fires = repair(voices, midi, report["beat_seconds"], report["sharps"], cache["note"], cache["times"])
    b_clash = weak.score_voices(voices, report)["clash"]
    a_clash = weak.score_voices(fixed, report)["clash"]
    b_leaps = weak.real_leaps(voices)
    a_leaps = weak.real_leaps(fixed)
    b_bass, heard = bass_match(voices, report["beat_seconds"], midi)
    a_bass, _ = bass_match(fixed, report["beat_seconds"], midi)
    b_class, _ = class_cover(voices, report["beat_seconds"], midi)
    a_class, _ = class_cover(fixed, report["beat_seconds"], midi)
    b_down, down_heard = down_cover(voices, report["beat_seconds"], midi)
    a_down, _ = down_cover(fixed, report["beat_seconds"], midi)
    notes_b = sum(len(v) for v in voices)
    notes_a = sum(len(v) for v in fixed)
    print(
        f"SONG clash {b_clash}->{a_clash} leaps {b_leaps}->{a_leaps} "
        f"Bass {b_bass}/{heard}->{a_bass}/{heard} class {b_class}/{heard}->{a_class}/{heard} "
        f"down {b_down}/{down_heard}->{a_down}/{down_heard} notes {notes_b}->{notes_a} moved {len(fires)}",
        flush=True,
    )
    for beat, part, written, cand, written_bp, cand_bp in fires:
        print(
            f"  beat {beat} {PARTS[part]} {diag.midi_name(written)}->{diag.midi_name(cand)} "
            f"BP {written_bp:.3f}->{cand_bp:.3f}",
            flush=True,
        )
    frames_ok = am["frames"] + 1e-9 >= GATE_FRAMES
    clash_ok = a_clash <= GATE_CLASH + 1e-9
    leaps_ok = a_leaps <= GATE_LEAPS
    bass_ok = a_bass >= GATE_BASS
    class_ok = a_class >= GATE_CLASS
    print(
        f"GATES frames {am['frames']:.2f} clash {a_clash} leaps {a_leaps} "
        f"bass {a_bass} class {a_class} frames_ok {frames_ok} clash_ok {clash_ok} "
        f"leaps_ok {leaps_ok} bass_ok {bass_ok} class_ok {class_ok}",
        flush=True,
    )


if __name__ == "__main__":
    main()
