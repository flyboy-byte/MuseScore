#!/usr/bin/env python3
"""Rewrite the previous note and a leap source, leaving a heard destination.

Frozen from LEAP-14.md before scoring. Does not edit the engine. Does not
reconvert the MP3.

When a real-leap destination already matches the destination half-beat
tracked pitch within 1.5 semitones, leave that destination. Rewrite the
previous same-part note and the leap source when previous-note beat Basic
Pitch and source-beat Basic Pitch do not fall, both notes keep SATB order
and a legal chord, and the real-leap count falls. Do not move Bass off a
pitch that already matches pyin within 1.5 semitones. Do not rewrite a
Bass E2/E3 octave leap. Apply one fire at a time.

This is not a destination hold, not join-next, not join-helper, not
source-onto-destination alone, not an unheard-destination hold, not a
sung-class leap hold, not a pair-hold, not an octave fold, not a Bass
pyin leap hold, and not a class-leap rewrite.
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
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
NAMES = "C C# D D# E F F# G G# A A# B".split()
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))
SR, HOP = 22050, 512
BASS = 3

GATE_FRAMES = 94.05
GATE_CLASH = 4.5
GATE_LEAPS = 14
GATE_BASS = 87
GATE_CLASS = 117


def midi_name(midi):
    midi = int(midi)
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def beat_window(beats, slot):
    beat_i = int(slot) // 2
    if beat_i >= len(beats) - 1:
        t0 = float(beats[min(beat_i, len(beats) - 1)])
        return t0, t0 + 0.5
    return float(beats[beat_i]), float(beats[beat_i + 1])


def half_window(beats, slot):
    beat_i = int(slot) // 2
    if beat_i >= len(beats) - 1:
        t0 = float(beats[min(beat_i, len(beats) - 1)])
        return t0, t0 + 0.25
    t0 = float(beats[beat_i])
    t1 = float(beats[beat_i + 1])
    mid = 0.5 * (t0 + t1)
    if int(slot) % 2 == 0:
        return t0, mid
    return mid, t1


def pyin_median(midi, t0, t1):
    a = int(round(float(t0) * SR / HOP))
    b = int(round(float(t1) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def bp_mean(note, times, t0, t1):
    i, j = np.searchsorted(times, [t0, t1])
    return note[i:max(j, i + 1)].mean(axis=0)


def bp_at(bp, midi_n):
    k = int(midi_n) - 21
    if 0 <= k < len(bp):
        return float(bp[k])
    return 0.0


def rewrite_note(voices, part, idx, pitch):
    out = [list(notes) for notes in voices]
    su, du, _old = out[part][idx]
    out[part][idx] = (su, du, int(pitch))
    return out


def notes_legal(voices, pairs):
    for part, idx in pairs:
        su, du, _old = voices[part][idx]
        for slot in range(su, su + du):
            now = sounding(voices, slot)
            heard = [m for m in now if m is not None]
            if len(heard) < 2 or not order_ok(now) or not v2.is_chord({int(m) % 12 for m in heard}):
                return False
    return True


def is_bass_octave(part, src, dst):
    return part == BASS and {int(src), int(dst)} == {40, 52}


def bass_off_pyin(part, written, sung):
    return part == BASS and sung is not None and abs(int(written) - sung) <= 1.5


def bass_match(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    bass = voices[3]
    heard = hit = 0
    for i in range(len(beats) - 1):
        t0, t1 = float(beats[i]), float(beats[i + 1])
        sung = pyin_median(midi, t0, t1)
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
        t0, t1 = float(beats[i]), float(beats[i + 1])
        sung = pyin_median(midi, t0, t1)
        if sung is None:
            continue
        heard += 1
        pc = int(round(sung)) % 12
        now = sounding(voices, i * 2)
        if any(m is not None and int(m) % 12 == pc for m in now):
            hit += 1
    return hit, heard


def repair(voices, note, times, beat_seconds, pyin_midi):
    beats = np.asarray(beat_seconds, float)
    fires = []
    changed = True
    while changed:
        changed = False
        before = weak.real_leaps(voices)
        best = None
        for part, notes in enumerate(voices):
            lo, hi = RANGES[part]
            for i, (src, dest) in enumerate(zip(notes, notes[1:])):
                if i == 0:
                    continue
                gap = dest[0] - (src[0] + src[1])
                src_m, dst_m = int(src[2]), int(dest[2])
                if gap > 4 or abs(dst_m - src_m) < 8:
                    continue
                if is_bass_octave(part, src_m, dst_m):
                    continue
                dest_half = pyin_median(pyin_midi, *half_window(beats, dest[0]))
                if dest_half is None or abs(dst_m - dest_half) > 1.5:
                    continue
                prev = notes[i - 1]
                prev_m = int(prev[2])
                t_prev = beat_window(beats, prev[0])
                t_src = beat_window(beats, src[0])
                t_dest = beat_window(beats, dest[0])
                sung_prev = pyin_median(pyin_midi, *t_prev)
                sung_src = pyin_median(pyin_midi, *t_src)
                sung_dest = pyin_median(pyin_midi, *t_dest)
                if bass_off_pyin(part, prev_m, sung_prev):
                    continue
                if bass_off_pyin(part, src_m, sung_src):
                    continue
                if bass_off_pyin(part, dst_m, sung_dest):
                    continue
                bp_prev = bp_mean(note, times, *t_prev)
                bp_src = bp_mean(note, times, *t_src)
                prev_bp0 = bp_at(bp_prev, prev_m)
                src_bp0 = bp_at(bp_src, src_m)
                for prev_p in range(lo, hi + 1):
                    prev_bp1 = bp_at(bp_prev, prev_p)
                    if prev_p != prev_m and prev_bp1 + 1e-9 < prev_bp0:
                        continue
                    if bass_off_pyin(part, prev_m, sung_prev) and prev_p != prev_m:
                        continue
                    for src_p in range(lo, hi + 1):
                        if prev_p == prev_m and src_p == src_m:
                            continue
                        src_bp1 = bp_at(bp_src, src_p)
                        if src_p != src_m and src_bp1 + 1e-9 < src_bp0:
                            continue
                        if bass_off_pyin(part, src_m, sung_src) and src_p != src_m:
                            continue
                        trial = rewrite_note(voices, part, i - 1, prev_p)
                        trial = rewrite_note(trial, part, i, src_p)
                        if not notes_legal(trial, ((part, i - 1), (part, i))):
                            continue
                        after = weak.real_leaps(trial)
                        if after >= before:
                            continue
                        gain = 0.0
                        if prev_p != prev_m:
                            gain += prev_bp1 - prev_bp0
                        if src_p != src_m:
                            gain += src_bp1 - src_bp0
                        key = (before - after, gain, -part, -dest[0])
                        if best is None or key > best[0]:
                            best = (
                                key,
                                trial,
                                (
                                    part,
                                    dest[0] / 2,
                                    prev_m,
                                    prev_p,
                                    src_m,
                                    src_p,
                                    dst_m,
                                    prev_bp0,
                                    prev_bp1,
                                    src_bp0,
                                    src_bp1,
                                    dest_half,
                                    before,
                                    after,
                                ),
                            )
        if best is not None:
            voices = best[1]
            fires.append(best[2])
            changed = True
    return voices, fires


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    print(
        "FROZEN: when a real-leap destination already matches the destination "
        "half-beat tracked pitch within 1.5 semitones, leave that destination "
        "and rewrite the previous same-part note and the leap source if Basic "
        "Pitch on each rewritten note does not fall, SATB and chord survive, "
        "and real leaps fall. Do not move Bass off a pyin match within 1.5 "
        "semitones. Do not rewrite a Bass E2/E3 octave.",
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
        fixed, fires = repair(base, note, times, report["beat_seconds"], midi)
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
        for part, beat, prev_m, prev_p, src_m, src_p, dst_m, prev_bp0, prev_bp1, src_bp0, src_bp1, dest_half, lb, la in fires:
            print(
                f"  prev {PARTS[part]} {midi_name(prev_m)}->{midi_name(prev_p)} "
                f"src {midi_name(src_m)}->{midi_name(src_p)} dest {midi_name(dst_m)} "
                f"beat {beat} prevBP {prev_bp0:.3f}->{prev_bp1:.3f} "
                f"srcBP {src_bp0:.3f}->{src_bp1:.3f} dest_half {dest_half:.2f} "
                f"leaps {lb}->{la}",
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
    cache = np.load(SONG / "v2-cache.npz")
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    base = chord.voices_from_json(report)
    fixed, fires = repair(base, cache["note"], cache["times"], report["beat_seconds"], midi)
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
    for part, beat, prev_m, prev_p, src_m, src_p, dst_m, prev_bp0, prev_bp1, src_bp0, src_bp1, dest_half, lb, la in fires:
        print(
            f"  prev {PARTS[part]} {midi_name(prev_m)}->{midi_name(prev_p)} "
            f"src {midi_name(src_m)}->{midi_name(src_p)} dest {midi_name(dst_m)} "
            f"beat {beat} prevBP {prev_bp0:.3f}->{prev_bp1:.3f} "
            f"srcBP {src_bp0:.3f}->{src_bp1:.3f} dest_half {dest_half:.2f} "
            f"leaps {lb}->{la}",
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
