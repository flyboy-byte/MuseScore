#!/usr/bin/env python3
"""Search leap-dropping rewrites on the 15-leap score. Diagnosis only.

Does not edit the engine. Does not reconvert the MP3.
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
    if midi is None:
        return "-"
    midi = int(midi)
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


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
    return True


def beat_window(beats, slot):
    beat_i = int(slot) // 2
    if beat_i >= len(beats) - 1:
        t0 = float(beats[min(beat_i, len(beats) - 1)])
        return t0, t0 + 0.5
    return float(beats[beat_i]), float(beats[beat_i + 1])


def pyin_median(midi, t0, t1):
    a = int(round(t0 * SR / HOP))
    b = int(round(t1 * SR / HOP))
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


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    bp_note, bp_times = cache["note"], cache["times"]
    leaps = weak.real_leaps(voices)
    print(f"leaps {leaps} notes {sum(len(v) for v in voices)}")

    print("--- source-beat BP of leap-dropping source rewrites ---")
    for p, notes in enumerate(voices):
        for i, (src, dest) in enumerate(zip(notes, notes[1:])):
            gap = dest[0] - (src[0] + src[1])
            if gap > 4 or abs(int(dest[2]) - int(src[2])) < 8:
                continue
            t0, t1 = beat_window(beats, src[0])
            bp = bp_mean(bp_note, bp_times, t0, t1)
            src_bp = bp_at(bp, src[2])
            sung = pyin_median(midi, t0, t1)
            lo, hi = RANGES[p]
            hits = []
            for pitch in range(lo, hi + 1):
                if pitch == int(src[2]):
                    continue
                if not note_legal(voices, p, i, pitch):
                    continue
                trial = rewrite_note(voices, p, i, pitch)
                after = weak.real_leaps(trial)
                if after >= leaps:
                    continue
                hits.append((after, bp_at(bp, pitch), pitch))
            hits.sort(key=lambda row: (-row[1], row[0], abs(row[2] - int(dest[2]))))
            shown = ", ".join(
                f"{midi_name(pitch)} leaps {after} BP {bpv:.3f}"
                for after, bpv, pitch in hits[:6]
            ) or "none"
            print(
                f"{PARTS[p]} src {src[0] / 2:g} {midi_name(src[2])}->{midi_name(dest[2])} "
                f"srcBP {src_bp:.3f} pyin {('-' if sung is None else f'{sung:.2f}')} "
                f"src_alts {shown}"
            )

    print("--- dest-beat BP of leap-dropping dest rewrites, destBP vs altBP ---")
    better = 0
    for p, notes in enumerate(voices):
        for i, (src, dest) in enumerate(zip(notes, notes[1:])):
            gap = dest[0] - (src[0] + src[1])
            if gap > 4 or abs(int(dest[2]) - int(src[2])) < 8:
                continue
            t0, t1 = beat_window(beats, dest[0])
            bp = bp_mean(bp_note, bp_times, t0, t1)
            dest_bp = bp_at(bp, dest[2])
            lo, hi = RANGES[p]
            hits = []
            for pitch in range(lo, hi + 1):
                if pitch == int(dest[2]):
                    continue
                if not note_legal(voices, p, i + 1, pitch):
                    continue
                trial = rewrite_note(voices, p, i + 1, pitch)
                after = weak.real_leaps(trial)
                if after >= leaps:
                    continue
                alt_bp = bp_at(bp, pitch)
                if alt_bp >= dest_bp:
                    better += 1
                hits.append((alt_bp, after, pitch))
            hits.sort(reverse=True)
            top = hits[0] if hits else None
            print(
                f"{PARTS[p]} dest {dest[0] / 2:g} {midi_name(src[2])}->{midi_name(dest[2])} "
                f"destBP {dest_bp:.3f} best_alt "
                + (
                    "none"
                    if top is None
                    else f"{midi_name(top[2])} BP {top[0]:.3f} leaps {top[1]} ge_dest={top[0] >= dest_bp}"
                )
            )
    print(f"dest alts with BP >= dest BP {better}")

    print("--- chain dest+next rewrites that drop leaps ---")
    chains = 0
    for p, notes in enumerate(voices):
        for i, (src, dest) in enumerate(zip(notes, notes[1:])):
            gap = dest[0] - (src[0] + src[1])
            if gap > 4 or abs(int(dest[2]) - int(src[2])) < 8:
                continue
            if i + 2 >= len(notes):
                continue
            nxt = notes[i + 2]
            lo, hi = RANGES[p]
            found = []
            # Keep the search small: dest within a fifth of source or next,
            # next within a fifth of dest candidate or current next.
            dest_cands = [
                pitch
                for pitch in range(lo, hi + 1)
                if pitch != int(dest[2])
                and (
                    abs(pitch - int(src[2])) < 8
                    or abs(pitch - int(nxt[2])) < 8
                    or abs(pitch - int(dest[2])) <= 7
                )
            ]
            next_cands = [
                pitch
                for pitch in range(lo, hi + 1)
                if pitch != int(nxt[2])
                and (
                    abs(pitch - int(dest[2])) < 8
                    or abs(pitch - int(nxt[2])) <= 7
                    or abs(pitch - int(src[2])) < 8
                )
            ]
            for dp in dest_cands:
                if not note_legal(voices, p, i + 1, dp):
                    continue
                mid = rewrite_note(voices, p, i + 1, dp)
                for npitch in [int(nxt[2])] + next_cands:
                    trial = mid if npitch == int(nxt[2]) else rewrite_note(mid, p, i + 2, npitch)
                    if npitch != int(nxt[2]) and not note_legal(mid, p, i + 2, npitch):
                        continue
                    after = weak.real_leaps(trial)
                    if after >= leaps:
                        continue
                    found.append((after, dp, npitch))
            found.sort()
            if found:
                chains += 1
                shown = ", ".join(
                    f"dest {midi_name(dp)} next {midi_name(npitch)} leaps {after}"
                    for after, dp, npitch in found[:5]
                )
                print(
                    f"{PARTS[p]} dest {dest[0] / 2:g} {midi_name(src[2])}->{midi_name(dest[2])} "
                    f"next {midi_name(nxt[2])} chains {len(found)} {shown}"
                )
            else:
                print(
                    f"{PARTS[p]} dest {dest[0] / 2:g} {midi_name(src[2])}->{midi_name(dest[2])} "
                    f"next {midi_name(nxt[2])} chains none"
                )
    print(f"leaps with a dest+next chain {chains}")

    print("--- Bass 371 dest E3 toward pyin E2, plus next rewrite ---")
    # Find Bass note at slot 371
    bass = voices[3]
    for i, note in enumerate(bass):
        if note[0] == 371:
            print("bass note", i, note, "next", bass[i + 1] if i + 1 < len(bass) else None)
            dest_i = i
            break
    else:
        dest_i = None
    if dest_i is not None:
        # hold dest to E2
        if note_legal(voices, 3, dest_i, 40):
            held = rewrite_note(voices, 3, dest_i, 40)
            print("hold dest E2 leaps", weak.real_leaps(held))
            nxt = bass[dest_i + 1]
            print("next", nxt, "chord at next", [midi_name(m) for m in sounding(held, nxt[0])])
            lo, hi = RANGES[3]
            for pitch in range(lo, hi + 1):
                if pitch == int(nxt[2]):
                    continue
                if not note_legal(held, 3, dest_i + 1, pitch):
                    continue
                trial = rewrite_note(held, 3, dest_i + 1, pitch)
                after = weak.real_leaps(trial)
                if after < leaps:
                    print(f"  next {midi_name(nxt[2])}->{midi_name(pitch)} leaps {after}")

    print("--- Baritone 292/340 dest toward sung G#, plus next ---")
    bari = voices[2]
    for slot in (292, 340):
        for i, note in enumerate(bari):
            if note[0] != slot:
                continue
            print("bari", slot, note, "next", bari[i + 1])
            for pitch in (44, 56):  # G#2 G#3
                legal = note_legal(voices, 2, i, pitch)
                after = weak.real_leaps(rewrite_note(voices, 2, i, pitch)) if legal else None
                print(f"  dest {midi_name(pitch)} legal={legal} leaps {after}")
                if not legal:
                    continue
                mid = rewrite_note(voices, 2, i, pitch)
                nxt = bari[i + 1]
                lo, hi = RANGES[2]
                for npitch in range(lo, hi + 1):
                    if npitch == int(nxt[2]):
                        continue
                    if not note_legal(mid, 2, i + 1, npitch):
                        continue
                    trial = rewrite_note(mid, 2, i + 1, npitch)
                    after2 = weak.real_leaps(trial)
                    if after2 < leaps:
                        print(f"    next {midi_name(nxt[2])}->{midi_name(npitch)} leaps {after2}")


if __name__ == "__main__":
    main()
