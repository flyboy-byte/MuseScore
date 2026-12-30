#!/usr/bin/env python3
"""Independent remeasure of the 14-leap match search.

Does not import leap14_match_*. Does not edit the engine. Does not reconvert.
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
import music
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import weak_leap_probe as weak
import class_downbeat_diag as diag

SONG = Path(__file__).resolve().parent
PARTS = diag.PARTS
RANGES = diag.RANGES
NAMES = diag.NAMES
SR, HOP = 22050, 512


def name(midi_n):
    return f"{NAMES[int(midi_n) % 12]}{int(midi_n) // 12 - 1}"


def half_window(beats, slot):
    beat_i = int(slot) // 2
    t0 = float(beats[beat_i])
    t1 = float(beats[beat_i + 1])
    mid = 0.5 * (t0 + t1)
    if int(slot) % 2 == 0:
        return t0, mid
    return mid, t1


def bp_mean(note, times, t0, t1, midi_n):
    i, j = np.searchsorted(times, [t0, t1])
    window = note[i:max(j, i + 1)]
    k = int(midi_n) - 21
    if window.size == 0 or not (0 <= k < window.shape[1]):
        return 0.0
    return float(window[:, k].mean())


def cqt_mean(cqt, times, t0, t1, midi_n):
    mask = (times >= t0) & (times < t1)
    k = int(midi_n) - 36
    if not np.any(mask) or k < 0 or k >= cqt.shape[0]:
        return 0.0
    return float(np.abs(cqt)[k, mask].mean())


def pyin_median(midi, t0, t1):
    a = int(round(float(t0) * SR / HOP))
    b = int(round(float(t1) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def class_cover(voices, beats, midi):
    hit = heard = 0
    for i in range(len(beats) - 1):
        sung = pyin_median(midi, float(beats[i]), float(beats[i + 1]))
        if sung is None:
            continue
        heard += 1
        if int(round(sung)) % 12 in diag.pcs(diag.sounding(voices, i * 2)):
            hit += 1
    return hit, heard


def bass_match(voices, beats, midi):
    hit = heard = 0
    for i in range(len(beats) - 1):
        sung = pyin_median(midi, float(beats[i]), float(beats[i + 1]))
        if sung is None:
            continue
        heard += 1
        written = next((m for su, du, m in voices[3] if su <= i * 2 < su + du), None)
        if written is not None and abs(written - sung) <= 1.5:
            hit += 1
    return hit, heard


def clash_of(voices, report):
    parts = [[[su / 2, du / 2, m] for su, du, m in v] for v in voices]
    return float(music.plausibility(parts, report["sharps"])["clash"])


def rewrite(voices, part, idx, pitch):
    out = [list(notes) for notes in voices]
    su, du, _old = out[part][idx]
    out[part][idx] = (su, du, int(pitch))
    return out


def note_legal(voices, part, idx):
    su, du, _old = voices[part][idx]
    return all(diag.slot_ok(diag.sounding(voices, slot)) for slot in range(su, su + du))


def leaps(voices):
    rows = []
    for p, part in enumerate(voices):
        for i, (src, dest) in enumerate(zip(part, part[1:])):
            gap = dest[0] - (src[0] + src[1])
            if gap > 4 or abs(int(dest[2]) - int(src[2])) < 8:
                continue
            rows.append((p, i, src, dest))
    return rows


def half_bp(note, times, beats, slot, midi_n):
    t0, t1 = half_window(beats, slot)
    return bp_mean(note, times, t0, t1, midi_n)


def bp_prefers_new(note, times, beats, slot0, dur, old, new):
    """True only when every half-beat has Basic Pitch strictly higher on the new pitch."""
    for slot in range(slot0, slot0 + dur):
        if half_bp(note, times, beats, slot, new) <= half_bp(note, times, beats, slot, old) + 1e-9:
            return False
    return True


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    octave = json.loads((SONG / "passed-octave.json").read_text())
    print("same json", report == octave)
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    note, times = cache["note"], cache["times"]
    cqt_file = np.load(SONG / "vocals.cqt.npz")
    cqt, cqt_times = cqt_file["cqt"], cqt_file["times"]
    notes = sum(len(v) for v in voices)
    cls, heard = class_cover(voices, beats, midi)
    bass, bass_heard = bass_match(voices, beats, midi)
    leap_n = weak.real_leaps(voices)
    clash = clash_of(voices, report)
    print(f"notes {notes} leaps {leap_n} clash {clash:.1f} Bass {bass}/{bass_heard} class {cls}/{heard}")
    print(f"pyin median {float(np.median(midi[np.isfinite(midi)])):.2f}")

    rows = leaps(voices)
    print("leap count", len(rows))
    for p, i, src, dest in rows:
        print(
            f"  {PARTS[p]} {src[0]/2:g}->{dest[0]/2:g} "
            f"{name(src[2])}->{name(dest[2])} dur {src[1]}+{dest[1]}"
        )

    # Bass source at beat 41.5, the only candidate the search called a gate pass.
    bass_idx = next(i for i, (su, du, m) in enumerate(voices[3]) if su == 83)
    su, du, old = voices[3][bass_idx]
    print(f"Bass 41.5 note slot {su} dur {du} {name(old)}")
    for slot in range(su, su + du):
        t0, t1 = half_window(beats, slot)
        bits = []
        for midi_n in (45, 52, 55):
            bits.append(
                f"{name(midi_n)} BP {bp_mean(note, times, t0, t1, midi_n):.3f} "
                f"CQT {cqt_mean(cqt, cqt_times, t0, t1, midi_n):.3f}"
            )
        print(f"  half {slot/2:g} " + " | ".join(bits))
    trial = rewrite(voices, 3, bass_idx, 52)
    legal = note_legal(trial, 3, bass_idx)
    after = {
        "leaps": weak.real_leaps(trial),
        "clash": clash_of(trial, report),
        "bass": bass_match(trial, beats, midi)[0],
        "cls": class_cover(trial, beats, midi)[0],
    }
    print(
        f"Bass 41.5 A2->E3 legal {legal} leaps {leap_n}->{after['leaps']} "
        f"clash {after['clash']:.1f} Bass {after['bass']} class {after['cls']}"
    )
    print("BP prefers E3 on every source half", bp_prefers_new(note, times, beats, su, du, 45, 52))
    print("BP prefers G3 on every source half", bp_prefers_new(note, times, beats, su, du, 45, 55))

    # One-note rewrites of each leap source and destination onto every in-range pitch.
    matches = []
    gate_drops = []
    for p, i, src, dest in rows:
        for role, idx, written in (("src", i, int(src[2])), ("dest", i + 1, int(dest[2]))):
            su, du, _m = voices[p][idx]
            lo, hi = RANGES[p]
            for cand in range(lo, hi + 1):
                if cand == written:
                    continue
                trial = rewrite(voices, p, idx, cand)
                if not note_legal(trial, p, idx):
                    continue
                after_leaps = weak.real_leaps(trial)
                if after_leaps >= leap_n:
                    continue
                after_clash = clash_of(trial, report)
                after_bass = bass_match(trial, beats, midi)[0]
                after_cls = class_cover(trial, beats, midi)[0]
                if after_clash > 4.5 + 1e-9 or after_bass < 90 or after_cls < 122:
                    continue
                prefers = bp_prefers_new(note, times, beats, su, du, written, cand)
                row = (
                    f"{PARTS[p]} {role} beat {su/2:g} {name(written)}->{name(cand)} "
                    f"leaps {leap_n}->{after_leaps} clash {after_clash:.1f} "
                    f"Bass {after_bass} class {after_cls} bp_prefers_new {prefers}"
                )
                gate_drops.append(row)
                if prefers:
                    matches.append(row)
    print("one-note gate-keeping leap drops", len(gate_drops))
    for row in gate_drops:
        print(" ", row)
    print("one-note matches where Basic Pitch prefers the new pitch", len(matches))
    for row in matches:
        print(" ", row)


if __name__ == "__main__":
    main()
