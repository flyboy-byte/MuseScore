#!/usr/bin/env python3
"""Try the other doubled part when the weaker one cannot take the sung class.

Frozen in CLASS-unison-other.md before scoring. Does not edit the engine.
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
FLOOR = 0.45
GATE_FRAMES = 94.05
GATE_CLASH = 4.5
GATE_LEAPS = 14
GATE_BASS = 87
GATE_CLASS = 119


def bass_match(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    heard = hit = 0
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        written = next((m for su, du, m in voices[3] if su <= i * 2 < su + du), None)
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
        if int(round(sung)) % 12 in diag.pcs(diag.sounding(voices, i * 2)):
            hit += 1
    return hit, heard


def can_take(voices, grid, slot, part, target):
    now = list(grid[slot])
    trial = list(now)
    trial[part] = target
    if any(m is None for m in trial):
        return False
    if not (trial[0] >= trial[1] >= trial[2] >= trial[3]):
        return False
    if not v2.is_chord({int(m) % 12 for m in trial}):
        return False
    if slot and grid[slot - 1][part] is not None:
        prev = grid[slot - 1][part]
        if abs(target - prev) >= 8 and abs(now[part] - prev) < 8:
            return False
    if slot + 1 < len(grid) and grid[slot + 1][part] is not None:
        nxt = grid[slot + 1][part]
        if abs(target - nxt) >= 8 and abs(now[part] - nxt) < 8:
            return False
    return True


def repair(voices, midi, beat_seconds, fifths, note, times):
    beats = np.asarray(beat_seconds, float)
    scale = {(7 * int(fifths) + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)
    fires = []
    changed = True
    while changed:
        changed = False
        end = max(su + du for part in voices for su, du, _ in part)
        grid = [diag.sounding(voices, slot) for slot in range(end)]
        before_leaps = weak.real_leaps(voices)
        before_bass, _ = bass_match(voices, beats, midi)
        best = None
        for beat in range(len(beats) - 1):
            slot = beat * 2
            if slot >= len(grid):
                continue
            now = grid[slot]
            if any(m is None for m in now):
                continue
            down = diag.downbeat_median(midi, beats, beat)
            if down is None:
                continue
            pc = int(round(down)) % 12
            if pc in diag.pcs(now) or pc not in scale:
                continue
            counts = {}
            for midi_n in now:
                counts[midi_n] = counts.get(midi_n, 0) + 1
            doubled = [midi_n for midi_n, n in counts.items() if n == 2]
            if len(doubled) != 1 or len(counts) != 3:
                continue
            t0 = float(at[slot])
            t1 = float(at[min(slot + 1, len(at) - 1)])
            i, j = np.searchsorted(times, [t0, t1])
            bp = note[i:max(j, i + 1)].mean(axis=0)
            target = None
            for k in np.argsort(bp)[::-1][:8]:
                midi_n = 21 + int(k)
                if bp[k] < FLOOR:
                    break
                if midi_n not in now and midi_n % 12 == pc and (midi_n % 12) in scale:
                    target = midi_n
                    break
            if target is None:
                continue
            members = [p for p in range(4) if now[p] == doubled[0]]
            weaker = min(members, key=lambda p: float(bp[now[p] - 21]) if 21 <= now[p] <= 108 else 0.0)
            if can_take(voices, grid, slot, weaker, target):
                continue
            other = [p for p in members if p != weaker]
            if len(other) != 1 or not can_take(voices, grid, slot, other[0], target):
                continue
            trial_voices = diag.fill_silent(voices, slot, other[0], target)
            if weak.real_leaps(trial_voices) > before_leaps:
                continue
            after_bass, _ = bass_match(trial_voices, beats, midi)
            if after_bass < before_bass:
                continue
            key = (-slot,)
            if best is None or key > best[0]:
                best = (key, trial_voices, (slot, other[0], now[other[0]], target, float(bp[target - 21])))
        if best is not None:
            voices = best[1]
            fires.append(best[2])
            changed = True
    return voices, fires


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    print(
        "FROZEN: on a downbeat unison that left the sung class out, try the "
        "other doubled part when the weaker part cannot take that class.",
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
            f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} moved {len(fires)}",
            flush=True,
        )
        for slot, part, written, target, strength in fires:
            print(
                f"  slot {slot} {diag.PARTS[part]} {diag.midi_name(written)}->{diag.midi_name(target)} BP {strength:.3f}",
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
    print(
        f"SONG clash {b_clash}->{a_clash} leaps {b_leaps}->{a_leaps} "
        f"Bass {b_bass}/{heard}->{a_bass}/{heard} class {b_class}/{heard}->{a_class}/{heard} moved {len(fires)}",
        flush=True,
    )
    for slot, part, written, target, strength in fires:
        print(
            f"  slot {slot} {diag.PARTS[part]} {diag.midi_name(written)}->{diag.midi_name(target)} BP {strength:.3f}",
            flush=True,
        )
    print(
        f"GATES frames {am['frames']:.2f} clash {a_clash} leaps {a_leaps} bass {a_bass} class {a_class}",
        flush=True,
    )


if __name__ == "__main__":
    main()
