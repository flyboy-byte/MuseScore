#!/usr/bin/env python3
"""Basic Pitch check of remaining leap-dropping rewrites on the 14-leap score.

Diagnosis only. Does not edit the engine. Does not reconvert. Does not score hymns.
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


def pyin_median(midi, t0, t1):
    a = int(round(float(t0) * SR / HOP))
    b = int(round(float(t1) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def half_window(beats, slot):
    beat_i = int(slot) // 2
    t0 = float(beats[beat_i])
    t1 = float(beats[min(beat_i + 1, len(beats) - 1)])
    mid = 0.5 * (t0 + t1)
    if int(slot) % 2 == 0:
        return t0, mid
    return mid, t1


def downbeat_half(midi, beats, slot):
    beat_i = int(slot) // 2
    t0 = float(beats[beat_i])
    t1 = float(beats[beat_i + 1])
    return pyin_median(midi, t0, 0.5 * (t0 + t1))


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def beat_window(beats, slot):
    beat_i = int(slot) // 2
    return float(beats[beat_i]), float(beats[beat_i + 1])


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


def rewrite_two_parts(voices, p1, i1, m1, p2, i2, m2):
    return rewrite_note(rewrite_note(voices, p1, i1, m1), p2, i2, m2)


def notes_legal(voices, pairs):
    for part, idx in pairs:
        su, du, _old = voices[part][idx]
        for slot in range(su, su + du):
            now = sounding(voices, slot)
            heard = [m for m in now if m is not None]
            if len(heard) < 2 or not order_ok(now) or not v2.is_chord({int(m) % 12 for m in heard}):
                return False
    return True


def find_note(voices, part, slot):
    for i, note in enumerate(voices[part]):
        if note[0] <= slot < note[0] + note[1]:
            return i, note
    return None, None


def dest_down_match(dest_slot, dest_pitch, down):
    return dest_slot % 2 == 0 and down is not None and abs(int(dest_pitch) - down) <= 1.5


def yn(flag):
    return "yes" if flag else "no"


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    bp_note, bp_times = cache["note"], cache["times"]
    leaps = weak.real_leaps(voices)
    print(f"leaps {leaps}")

    leaps_rows = []
    for p, notes in enumerate(voices):
        for i, (src, dest) in enumerate(zip(notes, notes[1:])):
            gap = dest[0] - (src[0] + src[1])
            if gap > 4 or abs(int(dest[2]) - int(src[2])) < 8:
                continue
            leaps_rows.append((p, i, src, dest))

    print("--- previous+source rewrite, Basic Pitch ---")
    kept = 0
    for p, src_i, src, dest in leaps_rows:
        if src_i == 0:
            continue
        prev = voices[p][src_i - 1]
        t_prev = beat_window(beats, prev[0])
        t_src = beat_window(beats, src[0])
        bp_prev = bp_mean(bp_note, bp_times, *t_prev)
        bp_src = bp_mean(bp_note, bp_times, *t_src)
        lo, hi = RANGES[p]
        hits = []
        for prev_p in range(lo, hi + 1):
            for src_p in range(lo, hi + 1):
                if prev_p == int(prev[2]) and src_p == int(src[2]):
                    continue
                trial = rewrite_note(voices, p, src_i - 1, prev_p)
                trial = rewrite_note(trial, p, src_i, src_p)
                if not notes_legal(trial, ((p, src_i - 1), (p, src_i))):
                    continue
                after = weak.real_leaps(trial)
                if after >= leaps:
                    continue
                prev_bp0 = bp_at(bp_prev, prev[2])
                prev_bp1 = bp_at(bp_prev, prev_p)
                src_bp0 = bp_at(bp_src, src[2])
                src_bp1 = bp_at(bp_src, src_p)
                keep = True
                if prev_p != int(prev[2]) and prev_bp1 + 1e-9 < prev_bp0:
                    keep = False
                if src_p != int(src[2]) and src_bp1 + 1e-9 < src_bp0:
                    keep = False
                hits.append((keep, after, prev_p, src_p, prev_bp0, prev_bp1, src_bp0, src_bp1))
        kept_hits = [h for h in hits if h[0]]
        kept += len(kept_hits)
        print(
            f"{PARTS[p]} {src[0]/2:g}->{dest[0]/2:g} {midi_name(src[2])}->{midi_name(dest[2])} "
            f"hits={len(hits)} bp_kept={len(kept_hits)}"
        )
        show = kept_hits[:6] if kept_hits else hits[:4]
        for keep, after, prev_p, src_p, prev_bp0, prev_bp1, src_bp0, src_bp1 in show:
            print(
                f"  {'KEEP' if keep else 'lose'} prev {midi_name(prev[2])}->{midi_name(prev_p)} "
                f"src {midi_name(src[2])}->{midi_name(src_p)} leaps {after} "
                f"prevBP {prev_bp0:.3f}->{prev_bp1:.3f} srcBP {src_bp0:.3f}->{src_bp1:.3f}"
            )
    print(f"prev_src_bp_kept {kept}")

    print("--- dest rewrite toward dest-half pyin, dest not downbeat-matched ---")
    toward = 0
    toward_bp = 0
    for p, src_i, src, dest in leaps_rows:
        dest_slot = dest[0]
        down = downbeat_half(midi, beats, dest_slot)
        dest_half = pyin_median(midi, *half_window(beats, dest_slot))
        if dest_half is None:
            print(f"{PARTS[p]} slot {dest_slot} dest_half silent")
            continue
        if dest_down_match(dest_slot, dest[2], down):
            print(f"{PARTS[p]} slot {dest_slot} dest matches downbeat, skip dest rewrite")
            continue
        old_err = abs(int(dest[2]) - dest_half)
        t0, t1 = beat_window(beats, dest_slot)
        bp = bp_mean(bp_note, bp_times, t0, t1)
        dest_bp = bp_at(bp, dest[2])
        lo, hi = RANGES[p]
        hits = []
        for pitch in range(lo, hi + 1):
            if pitch == int(dest[2]):
                continue
            new_err = abs(pitch - dest_half)
            if new_err + 1e-9 >= old_err:
                continue
            trial = rewrite_note(voices, p, src_i + 1, pitch)
            if not notes_legal(trial, ((p, src_i + 1),)):
                continue
            after = weak.real_leaps(trial)
            if after >= leaps:
                continue
            new_bp = bp_at(bp, pitch)
            hits.append((after, pitch, new_err, new_bp))
            toward += 1
            if new_bp + 1e-9 >= dest_bp:
                toward_bp += 1
        print(
            f"{PARTS[p]} slot {dest_slot} {midi_name(src[2])}->{midi_name(dest[2])} "
            f"dest_half {dest_half:.2f} err {old_err:.2f} destBP {dest_bp:.3f} "
            f"toward={len(hits)}"
        )
        for after, pitch, new_err, new_bp in hits[:8]:
            print(
                f"  dest {midi_name(dest[2])}->{midi_name(pitch)} leaps {after} "
                f"err {old_err:.2f}->{new_err:.2f} BP {dest_bp:.3f}->{new_bp:.3f} "
                f"keep={yn(new_bp + 1e-9 >= dest_bp)}"
            )
            # helper if dest-only illegal or we want BP
        if not hits:
            now = sounding(voices, dest_slot)
            helper_hits = []
            for pitch in range(lo, hi + 1):
                if pitch == int(dest[2]):
                    continue
                new_err = abs(pitch - dest_half)
                if new_err + 1e-9 >= old_err:
                    continue
                for helper in range(4):
                    if helper == p or now[helper] is None:
                        continue
                    h_idx, h_note = find_note(voices, helper, dest_slot)
                    if h_idx is None:
                        continue
                    written_h = int(h_note[2])
                    hlo, hhi = RANGES[helper]
                    for hp in range(hlo, hhi + 1):
                        if hp == written_h:
                            continue
                        trial = rewrite_two_parts(voices, p, src_i + 1, pitch, helper, h_idx, hp)
                        if not notes_legal(trial, ((p, src_i + 1), (helper, h_idx))):
                            continue
                        after = weak.real_leaps(trial)
                        if after >= leaps:
                            continue
                        helper_hits.append((
                            after, pitch, helper, written_h, hp, new_err,
                            bp_at(bp, pitch), dest_bp, bp_at(bp, written_h), bp_at(bp, hp),
                        ))
            print(f"  dest-only none; helper toward={len(helper_hits)}")
            helper_hits.sort(key=lambda row: (row[6] < row[7], row[0], row[5]))
            for rec in helper_hits[:8]:
                after, pitch, helper, written_h, hp, new_err, new_bp, dest_bp, h0, h1 = rec
                print(
                    f"    dest {midi_name(dest[2])}->{midi_name(pitch)} "
                    f"helper {PARTS[helper]} {midi_name(written_h)}->{midi_name(hp)} "
                    f"leaps {after} err {old_err:.2f}->{new_err:.2f} "
                    f"destBP {dest_bp:.3f}->{new_bp:.3f} helperBP {h0:.3f}->{h1:.3f}"
                )
    print(f"toward_dest_half {toward} toward_bp {toward_bp}")

    print("--- source rewrite toward source-half pyin ---")
    src_toward = 0
    src_toward_bp = 0
    for p, src_i, src, dest in leaps_rows:
        src_half = pyin_median(midi, *half_window(beats, src[0]))
        if src_half is None:
            print(f"{PARTS[p]} src {src[0]/2:g} src_half silent")
            continue
        old_err = abs(int(src[2]) - src_half)
        t0, t1 = beat_window(beats, src[0])
        bp = bp_mean(bp_note, bp_times, t0, t1)
        src_bp = bp_at(bp, src[2])
        lo, hi = RANGES[p]
        hits = []
        for pitch in range(lo, hi + 1):
            if pitch == int(src[2]):
                continue
            new_err = abs(pitch - src_half)
            if new_err + 1e-9 >= old_err:
                continue
            trial = rewrite_note(voices, p, src_i, pitch)
            if not notes_legal(trial, ((p, src_i),)):
                continue
            after = weak.real_leaps(trial)
            if after >= leaps:
                continue
            new_bp = bp_at(bp, pitch)
            hits.append((after, pitch, new_err, new_bp))
            src_toward += 1
            if new_bp + 1e-9 >= src_bp:
                src_toward_bp += 1
        print(
            f"{PARTS[p]} src {src[0]/2:g} {midi_name(src[2])}->{midi_name(dest[2])} "
            f"src_half {src_half:.2f} err {old_err:.2f} srcBP {src_bp:.3f} toward={len(hits)}"
        )
        for after, pitch, new_err, new_bp in hits[:8]:
            print(
                f"  src {midi_name(src[2])}->{midi_name(pitch)} leaps {after} "
                f"err {old_err:.2f}->{new_err:.2f} BP {src_bp:.3f}->{new_bp:.3f} "
                f"keep={yn(new_bp + 1e-9 >= src_bp)}"
            )
    print(f"toward_src_half {src_toward} toward_src_bp {src_toward_bp}")

    print("--- dest rewrite toward whole-beat pyin ---")
    beat_toward = 0
    for p, src_i, src, dest in leaps_rows:
        dest_slot = dest[0]
        sung = pyin_median(midi, *beat_window(beats, dest_slot))
        down = downbeat_half(midi, beats, dest_slot)
        if sung is None:
            continue
        if dest_down_match(dest_slot, dest[2], down):
            continue
        old_err = abs(int(dest[2]) - sung)
        if old_err <= 1.5:
            print(
                f"{PARTS[p]} slot {dest_slot} dest already within 1.5 of beat pyin "
                f"{sung:.2f}, skip dest rewrite"
            )
            continue
        t0, t1 = beat_window(beats, dest_slot)
        bp = bp_mean(bp_note, bp_times, t0, t1)
        dest_bp = bp_at(bp, dest[2])
        lo, hi = RANGES[p]
        hits = []
        for pitch in range(lo, hi + 1):
            if pitch == int(dest[2]):
                continue
            new_err = abs(pitch - sung)
            if new_err + 1e-9 >= old_err:
                continue
            trial = rewrite_note(voices, p, src_i + 1, pitch)
            if not notes_legal(trial, ((p, src_i + 1),)):
                continue
            after = weak.real_leaps(trial)
            if after >= leaps:
                continue
            hits.append((after, pitch, new_err, bp_at(bp, pitch)))
            beat_toward += 1
        print(
            f"{PARTS[p]} slot {dest_slot} dest {midi_name(dest[2])} pyin {sung:.2f} "
            f"err {old_err:.2f} destBP {dest_bp:.3f} toward={len(hits)}"
        )
        for after, pitch, new_err, new_bp in hits[:6]:
            print(
                f"  dest {midi_name(dest[2])}->{midi_name(pitch)} leaps {after} "
                f"err {old_err:.2f}->{new_err:.2f} BP {dest_bp:.3f}->{new_bp:.3f}"
            )
    print(f"toward_beat_pyin {beat_toward}")


if __name__ == "__main__":
    main()
