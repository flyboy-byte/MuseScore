#!/usr/bin/env python3
"""Audio support around remaining 14-leap destinations. Diagnosis only."""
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
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import weak_leap_probe as weak

SONG = Path(__file__).resolve().parent
NAMES = "C C# D D# E F F# G G# A A# B".split()
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))
SR, HOP = 22050, 512


def midi_name(midi):
    midi = int(midi)
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def find_note(voices, part, slot):
    for i, item in enumerate(voices[part]):
        if item[0] <= slot < item[0] + item[1]:
            return i, item
    return None, None


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def note_legal(voices, part, idx):
    su, du, _old = voices[part][idx]
    for slot in range(su, su + du):
        now = sounding(voices, slot)
        heard = [m for m in now if m is not None]
        if len(heard) < 2 or not order_ok(now) or not v2.is_chord({int(m) % 12 for m in heard}):
            return False
    return True


def rewrite_note(voices, part, idx, pitch):
    out = [list(notes) for notes in voices]
    su, du, _old = out[part][idx]
    out[part][idx] = (su, du, int(pitch))
    return out


def beat_window(beats, slot):
    beat_i = int(slot) // 2
    if beat_i >= len(beats) - 1:
        t0 = float(beats[min(beat_i, len(beats) - 1)])
        return t0, t0 + 0.5
    return float(beats[beat_i]), float(beats[beat_i + 1])


def bp_mean(note, times, t0, t1):
    i, j = np.searchsorted(times, [t0, t1])
    return note[i:max(j, i + 1)].mean(axis=0)


def bp_at(bp, midi_n):
    k = int(midi_n) - 21
    if 0 <= k < len(bp):
        return float(bp[k])
    return 0.0


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    cache = np.load(SONG / "v2-cache.npz")
    bp_note, bp_times = cache["note"], cache["times"]
    leaps = weak.real_leaps(voices)
    print(f"leaps {leaps}")

    cqt = None
    cqt_path = SONG / "vocals-leap.cqt.npz"
    if cqt_path.exists():
        packed = np.load(cqt_path)
        print("cqt keys", packed.files)
        cqt = packed

    print("--- dest-beat top Basic Pitch pitches ---")
    remaining = []
    for p, notes in enumerate(voices):
        for i, (src, dest) in enumerate(zip(notes, notes[1:])):
            gap = dest[0] - (src[0] + src[1])
            if gap > 4 or abs(int(dest[2]) - int(src[2])) < 8:
                continue
            remaining.append((p, i, src, dest))
            t0, t1 = beat_window(beats, dest[0])
            bp = bp_mean(bp_note, bp_times, t0, t1)
            order = np.argsort(bp)[::-1][:8]
            tops = ", ".join(f"{midi_name(21 + int(k))} {bp[int(k)]:.3f}" for k in order)
            written = sounding(voices, dest[0])
            written_s = " ".join("-" if m is None else midi_name(m) for m in written)
            print(
                f"{PARTS[p]} dest {dest[0] / 2:g} {midi_name(src[2])}->{midi_name(dest[2])} "
                f"destBP {bp_at(bp, dest[2]):.3f} chord {written_s} top {tops}"
            )

    print("--- dest rewrite with dest BP >= 0.25, even if below written dest ---")
    floor_hits = 0
    for p, i, src, dest in remaining:
        lo, hi = RANGES[p]
        t0, t1 = beat_window(beats, dest[0])
        bp = bp_mean(bp_note, bp_times, t0, t1)
        dest_bp = bp_at(bp, dest[2])
        hits = []
        for pitch in range(lo, hi + 1):
            if pitch == int(dest[2]):
                continue
            alt = bp_at(bp, pitch)
            if alt < 0.25:
                continue
            trial = rewrite_note(voices, p, i + 1, pitch)
            if not note_legal(trial, p, i + 1):
                continue
            after = weak.real_leaps(trial)
            if after >= leaps:
                continue
            hits.append((after, pitch, alt))
        print(
            f"{PARTS[p]} dest {dest[0] / 2:g} destBP {dest_bp:.3f} "
            f"floor025_hits={len(hits)}"
        )
        for after, pitch, alt in hits[:6]:
            print(f"  dest {midi_name(dest[2])}->{midi_name(pitch)} leaps {after} BP {alt:.3f}")
            floor_hits += 1
    print(f"dest floor 0.25 hits {floor_hits}")

    print("--- helper on any slot of dest note, dest BP kept ---")
    any_slot = 0
    for p, i, src, dest in remaining:
        lo, hi = RANGES[p]
        t0, t1 = beat_window(beats, dest[0])
        dest_vec = bp_mean(bp_note, bp_times, t0, t1)
        dest_bp = bp_at(dest_vec, dest[2])
        kept = 0
        for dest_p in range(lo, hi + 1):
            if dest_p == int(dest[2]):
                continue
            if bp_at(dest_vec, dest_p) + 1e-9 < dest_bp:
                continue
            dest_only = rewrite_note(voices, p, i + 1, dest_p)
            dest_only_ok = note_legal(dest_only, p, i + 1)
            dest_only_after = weak.real_leaps(dest_only) if dest_only_ok else None
            if dest_only_ok and dest_only_after is not None and dest_only_after < leaps:
                continue
            for slot in range(dest[0], dest[0] + dest[1]):
                now = sounding(voices, slot)
                ht0, ht1 = beat_window(beats, slot)
                hvec = bp_mean(bp_note, bp_times, ht0, ht1)
                for helper in range(4):
                    if helper == p or now[helper] is None:
                        continue
                    h_idx, h_note = find_note(voices, helper, slot)
                    if h_idx is None:
                        continue
                    written_h = int(h_note[2])
                    written_h_bp = bp_at(hvec, written_h)
                    hlo, hhi = RANGES[helper]
                    for hp in range(hlo, hhi + 1):
                        if hp == written_h:
                            continue
                        if bp_at(hvec, hp) + 1e-9 < written_h_bp:
                            continue
                        trial = rewrite_note(voices, p, i + 1, dest_p)
                        trial = rewrite_note(trial, helper, h_idx, hp)
                        if not note_legal(trial, p, i + 1):
                            continue
                        if not note_legal(trial, helper, h_idx):
                            continue
                        after = weak.real_leaps(trial)
                        if after >= leaps:
                            continue
                        kept += 1
                        any_slot += 1
                        print(
                            f"  KEEP {PARTS[p]} dest {dest[0] / 2:g} "
                            f"{midi_name(dest[2])}->{midi_name(dest_p)} "
                            f"helper {PARTS[helper]} slot {slot} "
                            f"{midi_name(written_h)}->{midi_name(hp)} leaps {after}"
                        )
        print(f"{PARTS[p]} dest {dest[0] / 2:g} any_slot_bp_kept={kept}")
    print(f"any-slot helper BP-kept {any_slot}")

    print("--- dest-only hold of legal no-create leaps ---")
    for p, i, src, dest in remaining:
        hold = rewrite_note(voices, p, i + 1, int(src[2]))
        legal = note_legal(hold, p, i + 1)
        after = weak.real_leaps(hold) if legal else None
        nxt = voices[p][i + 2] if i + 2 < len(voices[p]) else None
        creates = False
        if nxt is not None:
            gap = nxt[0] - (dest[0] + dest[1])
            creates = gap <= 4 and abs(int(nxt[2]) - int(src[2])) >= 8
        if legal and not creates:
            t0, t1 = beat_window(beats, dest[0])
            bp = bp_mean(bp_note, bp_times, t0, t1)
            print(
                f"{PARTS[p]} dest {dest[0] / 2:g} hold {midi_name(dest[2])}->{midi_name(src[2])} "
                f"leaps {leaps}->{after} destBP {bp_at(bp, dest[2]):.3f} "
                f"srcOnDest {bp_at(bp, src[2]):.3f}"
            )


if __name__ == "__main__":
    main()
