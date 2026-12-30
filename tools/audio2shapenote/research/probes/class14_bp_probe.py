#!/usr/bin/env python3
"""Two-part class rewrite of a leaping downbeat, gated on Basic Pitch.

Frozen from CLASS-14.md before scoring. Does not edit the engine. Does not
reconvert the MP3.

Same rewrite as CLASS-15, plus: the part rewritten onto the sung class must
have beat-window Basic Pitch at least as high as its written pitch. The
leaping partner may lose Basic Pitch.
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

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
NAMES = "C C# D D# E F F# G G# A A# B".split()
SR, HOP = 22050, 512

GATE_FRAMES = 94.05
GATE_CLASH = 4.5
GATE_LEAPS = 14
GATE_BASS = 87
GATE_CLASS = 117


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def midi_name(midi):
    midi = int(midi)
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def sung_pc(midi, beats, beat):
    if beat < 0 or beat >= len(beats) - 1:
        return None, None
    a = int(round(float(beats[beat]) * SR / HOP))
    b = int(round(float(beats[beat + 1]) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None, None
    sung = float(np.median(window))
    return int(round(sung)) % 12, sung


def note_at(part_notes, slot):
    for i, (su, du, midi_n) in enumerate(part_notes):
        if su <= slot < su + du:
            return i, (su, du, int(midi_n))
    return None, None


def is_leap(prev, dest):
    gap = dest[0] - (prev[0] + prev[1])
    return gap <= 4 and abs(int(dest[2]) - int(prev[2])) >= 8


def rewrite_note(voices, part, idx, pitch):
    out = [list(notes) for notes in voices]
    su, du, _old = out[part][idx]
    out[part][idx] = (su, du, int(pitch))
    return out


def note_legal(voices, part, idx, pitch):
    su, du, _old = voices[part][idx]
    trial = rewrite_note(voices, part, idx, pitch)
    for slot in range(su, su + du):
        now = sounding(trial, slot)
        heard = [m for m in now if m is not None]
        if len(heard) < 2 or not order_ok(now) or not v2.is_chord({int(m) % 12 for m in heard}):
            return False
    notes = trial[part]
    old = voices[part]
    prev = notes[idx - 1] if idx else None
    nxt = notes[idx + 1] if idx + 1 < len(notes) else None
    old_prev = old[idx - 1] if idx else None
    old_nxt = old[idx + 1] if idx + 1 < len(old) else None
    if prev and is_leap(prev, notes[idx]) and not (old_prev and is_leap(old_prev, old[idx])):
        return False
    if nxt and is_leap(notes[idx], nxt) and not (old_nxt and is_leap(old[idx], old_nxt)):
        return False
    return True


def leaping_note(voices, part, idx):
    notes = voices[part]
    if idx and is_leap(notes[idx - 1], notes[idx]):
        return True
    if idx + 1 < len(notes) and is_leap(notes[idx], notes[idx + 1]):
        return True
    return False


def movement(voices, after):
    end = max(su + du for part in voices for su, du, _ in part)
    total = 0
    for slot in range(end):
        now = sounding(voices, slot)
        nxt = sounding(after, slot)
        for part in range(4):
            if now[part] != nxt[part] and now[part] is not None and nxt[part] is not None:
                total += abs(int(nxt[part]) - int(now[part]))
    return total


def bp_mean(note, times, t0, t1):
    i, j = np.searchsorted(times, [t0, t1])
    return note[i:max(j, i + 1)].mean(axis=0)


def bp_at(bp, midi_n):
    k = int(midi_n) - 21
    if 0 <= k < len(bp):
        return float(bp[k])
    return 0.0


def repair(voices, midi, beat_seconds, fifths, bp_note, bp_times):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    fires = []
    changed = True
    while changed:
        changed = False
        before = weak.real_leaps(voices)
        best = None
        for beat in range(len(beats) - 1):
            pc, _sung = sung_pc(midi, beats, beat)
            if pc is None or pc not in scale:
                continue
            slot = beat * 2
            now = sounding(voices, slot)
            if any(m is not None and int(m) % 12 == pc for m in now):
                continue
            bp = bp_mean(bp_note, bp_times, float(beats[beat]), float(beats[beat + 1]))
            for leap_part in range(4):
                leap_idx, leap_note = note_at(voices[leap_part], slot)
                if leap_note is None or not leaping_note(voices, leap_part, leap_idx):
                    continue
                leap_lo, leap_hi = RANGES[leap_part]
                for leap_pitch in range(leap_lo, leap_hi + 1):
                    if leap_pitch == leap_note[2] or leap_pitch % 12 not in scale:
                        continue
                    if not note_legal(voices, leap_part, leap_idx, leap_pitch):
                        continue
                    mid = rewrite_note(voices, leap_part, leap_idx, leap_pitch)
                    for other in range(4):
                        if other == leap_part:
                            continue
                        other_idx, other_note = note_at(mid[other], slot)
                        if other_note is None:
                            continue
                        other_lo, other_hi = RANGES[other]
                        for class_pitch in range(other_lo, other_hi + 1):
                            if class_pitch % 12 != pc or class_pitch == other_note[2]:
                                continue
                            if class_pitch % 12 not in scale:
                                continue
                            if bp_at(bp, class_pitch) + 1e-9 < bp_at(bp, other_note[2]):
                                continue
                            if not note_legal(mid, other, other_idx, class_pitch):
                                continue
                            trial = rewrite_note(mid, other, other_idx, class_pitch)
                            down = sounding(trial, slot)
                            if not any(m is not None and int(m) % 12 == pc for m in down):
                                continue
                            after = weak.real_leaps(trial)
                            if after >= before:
                                continue
                            move = movement(voices, trial)
                            key = (before - after, -move, -beat, -leap_part, -other)
                            if best is None or key > best[0]:
                                best = (
                                    key,
                                    trial,
                                    (
                                        beat,
                                        leap_part,
                                        leap_note[2],
                                        leap_pitch,
                                        other,
                                        other_note[2],
                                        class_pitch,
                                        before,
                                        after,
                                        move,
                                    ),
                                )
        if best is not None:
            voices = best[1]
            fires.append(best[2])
            changed = True
    return voices, fires


def bass_match(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    bass = voices[3]
    heard = hit = 0
    for i in range(len(beats) - 1):
        _pc, sung = sung_pc(midi, beats, i)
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
        pc, _sung = sung_pc(midi, beats, i)
        if pc is None:
            continue
        heard += 1
        now = sounding(voices, i * 2)
        if any(m is not None and int(m) % 12 == pc for m in now):
            hit += 1
    return hit, heard


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    print(
        "FROZEN: on a class-miss beat, rewrite a leaping downbeat note to an "
        "in-key pitch and rewrite one other sounding part onto the sung class, "
        "only when that class part keeps or raises Basic Pitch, SATB, chord, "
        "and no new leap survive, and real leaps fall.",
        flush=True,
    )
    print(
        f"GATES: holdout frames >= {GATE_FRAMES}; song clash <= {GATE_CLASH}; "
        f"real leaps must fall below {GATE_LEAPS}; Bass >= {GATE_BASS}/148; "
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
        for beat, leap_part, leap_from, leap_to, other, other_from, other_to, lb, la, move in fires:
            print(
                f"  beat {beat} {PARTS[leap_part]} {midi_name(leap_from)}->{midi_name(leap_to)}; "
                f"{PARTS[other]} {midi_name(other_from)}->{midi_name(other_to)} "
                f"leaps {lb}->{la} move {move}",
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
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    base = chord.voices_from_json(report)
    fixed, fires = repair(
        base, midi, report["beat_seconds"], report["sharps"], cache["note"], cache["times"]
    )
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = bass_match(base, report["beat_seconds"], midi)
    a_hit, _ = bass_match(fixed, report["beat_seconds"], midi)
    b_cls, h_cls = class_cover(base, report["beat_seconds"], midi)
    a_cls, _ = class_cover(fixed, report["beat_seconds"], midi)
    print(
        f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
        f"Bass {b_hit}/{heard}->{a_hit}/{heard} class {b_cls}/{h_cls}->{a_cls}/{h_cls} "
        f"moved {len(fires)} notes {b['notes']}->{a['notes']}",
        flush=True,
    )
    for beat, leap_part, leap_from, leap_to, other, other_from, other_to, lb, la, move in fires:
        print(
            f"  beat {beat} {PARTS[leap_part]} {midi_name(leap_from)}->{midi_name(leap_to)}; "
            f"{PARTS[other]} {midi_name(other_from)}->{midi_name(other_to)} "
            f"leaps {lb}->{la} move {move}",
            flush=True,
        )
    frames_ok = am["frames"] + 1e-9 >= GATE_FRAMES
    clash_ok = a["clash"] <= GATE_CLASH
    leaps_fall = a["leaps"] < GATE_LEAPS and a["leaps"] < b["leaps"]
    bass_ok = a_hit >= GATE_BASS
    class_ok = a_cls >= GATE_CLASS
    adopt = frames_ok and clash_ok and leaps_fall and bass_ok and class_ok
    print(
        f"GATES frames {am['frames']:.2f} clash {a['clash']} leaps {a['leaps']} "
        f"bass {a_hit} class {a_cls} leaps_fall {leaps_fall} ADOPT={adopt}",
        flush=True,
    )


if __name__ == "__main__":
    main()
