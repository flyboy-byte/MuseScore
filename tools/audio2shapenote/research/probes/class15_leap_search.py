#!/usr/bin/env python3
"""Find class-miss rewrites that also drop a real leap. Diagnosis only.

Does not edit the engine. Does not reconvert the MP3.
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
import v2
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import weak_leap_probe as weak

SONG = Path(__file__).resolve().parent
NAMES = "C C# D D# E F F# G G# A A# B".split()
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))
SR, HOP = 22050, 512
# E major
SCALE = {4, 6, 8, 9, 11, 1, 3}


def midi_name(midi):
    if midi is None:
        return "-"
    midi = int(midi)
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def sounding_idx(voices, slot):
    out = []
    for part in voices:
        found = None
        for i, (su, du, m) in enumerate(part):
            if su <= slot < su + du:
                found = (i, m)
                break
        out.append(found)
    return out


def sounding(voices, slot):
    return [None if item is None else item[1] for item in sounding_idx(voices, slot)]


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def rewrite_note(voices, part, idx, pitch):
    out = [list(notes) for notes in voices]
    su, du, _old = out[part][idx]
    out[part][idx] = (su, du, int(pitch))
    return out


def note_legal_slots(voices, part, idx):
    su, du, _old = voices[part][idx]
    for slot in range(su, su + du):
        now = sounding(voices, slot)
        heard = [m for m in now if m is not None]
        if len(heard) < 2 or not order_ok(now) or not v2.is_chord({int(m) % 12 for m in heard}):
            return False
    return True


def pyin_median(midi, t0, t1):
    a = int(round(t0 * SR / HOP))
    b = int(round(t1 * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def class_pitches(part, pc):
    lo, hi = RANGES[part]
    return [m for m in range(lo, hi + 1) if m % 12 == pc]


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    leaps = weak.real_leaps(voices)
    print(f"leaps {leaps}")

    misses = []
    for i in range(len(beats) - 1):
        sung = pyin_median(midi, float(beats[i]), float(beats[i + 1]))
        if sung is None:
            continue
        pc = int(round(sung)) % 12
        now = sounding(voices, i * 2)
        if not any(m is not None and int(m) % 12 == pc for m in now):
            misses.append((i, sung, pc, now))
    print(f"class misses {len(misses)}")

    one_leap = 0
    two_leap = 0
    one_any = 0
    for beat, sung, pc, now in misses:
        slot = beat * 2
        idxs = sounding_idx(voices, slot)
        one_hits = []
        for part, item in enumerate(idxs):
            if item is None:
                continue
            idx, old = item
            for pitch in class_pitches(part, pc):
                if pitch == int(old):
                    continue
                trial = rewrite_note(voices, part, idx, pitch)
                # whole note must stay legal on its own slots
                if not note_legal_slots(trial, part, idx):
                    continue
                # downbeat must contain the class
                down = sounding(trial, slot)
                if not any(m is not None and int(m) % 12 == pc for m in down):
                    continue
                one_any += 1
                after = weak.real_leaps(trial)
                if after < leaps:
                    one_hits.append((after, PARTS[part], midi_name(old), midi_name(pitch)))
        two_hits = []
        # two sounding parts, each moving within a fifth onto or off the sung class
        sounding_parts = [p for p, item in enumerate(idxs) if item is not None]
        for a in range(len(sounding_parts)):
            for b in range(a + 1, len(sounding_parts)):
                pa, pb = sounding_parts[a], sounding_parts[b]
                ia, olda = idxs[pa]
                ib, oldb = idxs[pb]
                lo_a, hi_a = RANGES[pa]
                lo_b, hi_b = RANGES[pb]
                for pita in range(max(lo_a, int(olda) - 7), min(hi_a, int(olda) + 7) + 1):
                    if pita == int(olda):
                        continue
                    mid = rewrite_note(voices, pa, ia, pita)
                    for pitb in range(max(lo_b, int(oldb) - 7), min(hi_b, int(oldb) + 7) + 1):
                        if pitb == int(oldb):
                            continue
                        trial = rewrite_note(mid, pb, ib, pitb)
                        if not note_legal_slots(trial, pa, ia) or not note_legal_slots(trial, pb, ib):
                            continue
                        down = sounding(trial, slot)
                        if not any(m is not None and int(m) % 12 == pc for m in down):
                            continue
                        after = weak.real_leaps(trial)
                        if after < leaps:
                            two_hits.append(
                                (after, PARTS[pa], midi_name(olda), midi_name(pita),
                                 PARTS[pb], midi_name(oldb), midi_name(pitb))
                            )
        if one_hits:
            one_leap += 1
        if two_hits:
            two_leap += 1
        print(
            f"beat {beat} sung {sung:.2f} {NAMES[pc]} "
            f"{' '.join(midi_name(m) for m in now)} "
            f"one_leap {len(one_hits)} two_leap {len(two_hits)}"
        )
        for hit in one_hits[:4]:
            print(f"  one {hit}")
        for hit in two_hits[:4]:
            print(f"  two {hit}")
    print(f"misses with one-part leap drop {one_leap}")
    print(f"misses with two-part leap drop {two_leap}")
    print(f"legal one-part class rewrites counted {one_any}")


if __name__ == "__main__":
    main()
