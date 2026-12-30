#!/usr/bin/env python3
"""Re-check the frozen heard-source leap repair on the 82.4% score.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Does not score hymns. Current gates: Bass >= 90/148, class >= 122/148,
clash <= 4.5, real leaps fall. A fire is not a match when Basic Pitch or
vocal CQT still prefers the written pitch on the rewritten half-beat.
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
import leap14_bass_diag as leap

SONG = Path(__file__).resolve().parent
PARTS = diag.PARTS
RANGES = diag.RANGES
GATE_BASS = 90
GATE_CLASS = 122
GATE_CLASH = 4.5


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


def class_cover(voices, beats, midi):
    hit = heard = 0
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        if int(round(sung)) % 12 in diag.pcs(diag.sounding(voices, i * 2)):
            hit += 1
    return hit, heard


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


def clash_of(voices, report):
    parts = [[[su / 2, du / 2, m] for su, du, m in v] for v in voices]
    return float(music.plausibility(parts, report["sharps"])["clash"])


def closest_pitch(half, lo, hi):
    if half is None:
        return None
    target = int(round(half))
    cands = [p for p in range(lo, hi + 1) if abs(p - half) <= 1.5]
    if not cands:
        return None
    return min(cands, key=lambda p: (abs(p - half), abs(p - target), p))


def note_legal(voices, part, idx):
    su, du, _old = voices[part][idx]
    for slot in range(su, su + du):
        if not diag.slot_ok(diag.sounding(voices, slot)):
            return False
    return True


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    note, times = cache["note"], cache["times"]
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    cqt, cqt_times = cqt_z["cqt"], cqt_z["times"]

    notes = sum(len(v) for v in voices)
    leaps = weak.real_leaps(voices)
    bass, heard = bass_match(voices, beats, midi)
    cls, hcls = class_cover(voices, beats, midi)
    clash = clash_of(voices, report)
    misses = diag.miss_sets(voices, midi, beats)
    print(
        f"score notes {notes} leaps {leaps} clash {clash} "
        f"Bass {bass}/{heard} class {cls}/{hcls} "
        f"pyin_median {float(np.nanmedian(midi)):.2f}"
    )
    print("whole_miss", misses["whole_miss"])
    print("real_downbeat", misses["real"])
    print("already_downbeat", misses["already"])
    print("beat39", diag.fmt_satb(diag.sounding(voices, 78)))

    print("--- leaps ---")
    for p, part in enumerate(voices):
        for src, dest in zip(part, part[1:]):
            gap = dest[0] - (src[0] + src[1])
            if gap > 4 or abs(int(dest[2]) - int(src[2])) < 8:
                continue
            print(
                f"{PARTS[p]} slot {src[0]} beat {src[0] / 2:g} "
                f"{diag.midi_name(src[2])}->{diag.midi_name(dest[2])} "
                f"src_half {leap.half_median(midi, beats, src[0])} "
                f"dest_half {leap.half_median(midi, beats, dest[0])}"
            )

    print("--- frozen heard-source ---")
    trial = voices
    fires = []
    changed = True
    while changed:
        changed = False
        before = weak.real_leaps(trial)
        best = None
        for p, part_notes in enumerate(trial):
            lo, hi = RANGES[p]
            for i, (src, dest) in enumerate(zip(part_notes, part_notes[1:])):
                gap = dest[0] - (src[0] + src[1])
                src_m, dst_m = int(src[2]), int(dest[2])
                if gap > 4 or abs(dst_m - src_m) < 8:
                    continue
                src_half = leap.half_median(midi, beats, src[0])
                dest_half = leap.half_median(midi, beats, dest[0])
                if src_half is None or abs(dst_m - src_half) > 1.5:
                    continue
                if dest_half is None or abs(dst_m - dest_half) > 1.5:
                    continue
                rewritten = leap.rewrite_note(trial, p, i, dst_m)
                moves = [(p, i, src_m, dst_m, src[0])]
                if i > 0:
                    prev = part_notes[i - 1]
                    prev_gap = src[0] - (prev[0] + prev[1])
                    if prev_gap <= 4 and abs(dst_m - int(prev[2])) >= 8:
                        prev_half = leap.half_median(midi, beats, prev[0])
                        prev_p = closest_pitch(prev_half, lo, hi)
                        if prev_p is None or prev_p == int(prev[2]):
                            continue
                        if abs(dst_m - prev_p) >= 8:
                            continue
                        rewritten = leap.rewrite_note(rewritten, p, i - 1, prev_p)
                        moves.append((p, i - 1, int(prev[2]), prev_p, prev[0]))
                if not all(note_legal(rewritten, part, idx) for part, idx, *_ in moves):
                    print(
                        f"illegal {PARTS[p]} beat {dest[0] / 2:g} "
                        f"{[(PARTS[part], diag.midi_name(old), diag.midi_name(new)) for part, _i, old, new, _s in moves]}"
                    )
                    continue
                after_leaps = weak.real_leaps(rewritten)
                after_bass, _ = bass_match(rewritten, beats, midi)
                after_cls, _ = class_cover(rewritten, beats, midi)
                after_clash = clash_of(rewritten, report)
                print(
                    f"cand {PARTS[p]} dest {dest[0] / 2:g} "
                    f"src_half {src_half:.2f} dest_half {dest_half:.2f} "
                    f"leaps {before}->{after_leaps} clash {after_clash} "
                    f"Bass {after_bass} class {after_cls} "
                    f"moves {[(PARTS[part], diag.midi_name(old) + '->' + diag.midi_name(new)) for part, _i, old, new, _s in moves]}"
                )
                for part, _idx, old, new, slot in moves:
                    t0, t1 = leap.half_window(beats, slot)
                    now = diag.sounding(trial, slot)
                    print(
                        f"  half {slot / 2:g} SATB {diag.fmt_satb(now)} "
                        f"pyin {leap.half_median(midi, beats, slot)} "
                        f"BP {diag.midi_name(old)} {bp_mean(note, times, t0, t1, old):.3f} "
                        f"vs {diag.midi_name(new)} {bp_mean(note, times, t0, t1, new):.3f} "
                        f"CQT {diag.midi_name(old)} {cqt_mean(cqt, cqt_times, t0, t1, old):.4f} "
                        f"vs {diag.midi_name(new)} {cqt_mean(cqt, cqt_times, t0, t1, new):.4f}"
                    )
                if after_leaps >= before:
                    continue
                if after_clash > GATE_CLASH or after_bass < GATE_BASS or after_cls < GATE_CLASS:
                    print("  skip current gates")
                    continue
                key = (before - after_leaps, -dest[0], -p)
                if best is None or key > best[0]:
                    best = (key, rewritten, moves, dest[0] / 2, PARTS[p])
        if best is not None:
            trial = best[1]
            fires.append(best)
            changed = True
            print(f"FIRE {best[4]} {best[3]:g}")

    after_leaps = weak.real_leaps(trial)
    after_bass, _ = bass_match(trial, beats, midi)
    after_cls, _ = class_cover(trial, beats, midi)
    after_clash = clash_of(trial, report)
    print(
        f"after fires {len(fires)} leaps {after_leaps} clash {after_clash} "
        f"Bass {after_bass}/{heard} class {after_cls}/{hcls}"
    )


if __name__ == "__main__":
    main()
