#!/usr/bin/env python3
"""Find illegal chords whose one-part repair also drops a real leap.

Diagnosis only. Does not edit the engine.
"""
import json
import sys
from pathlib import Path

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import explain_chord_probe as chord
import weak_leap_probe as weak

SONG = Path(__file__).resolve().parent
NAMES = "C C# D D# E F F# G G# A A# B".split()
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def name(midi):
    return "r" if midi is None else f"{NAMES[int(midi) % 12]}{int(midi) // 12 - 1}"


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def note_at(notes, slot):
    for i, note in enumerate(notes):
        if note[0] <= slot < note[0] + note[1]:
            return i, note
    return None, None


def rewrite(voices, part, idx, pitch):
    out = [list(notes) for notes in voices]
    su, du, _old = out[part][idx]
    out[part][idx] = (su, du, int(pitch))
    return out


def legal_note(voices, part, idx, pitch):
    su, du, _old = voices[part][idx]
    trial_voices = rewrite(voices, part, idx, pitch)
    for slot in range(su, su + du):
        now = sounding(trial_voices, slot)
        heard = [m for m in now if m is not None]
        if len(heard) < 2 or not order_ok(now) or not v2.is_chord({int(m) % 12 for m in heard}):
            return False
    return True


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    print("leaps", weak.real_leaps(voices))
    end = max(su + du for part in voices for su, du, _ in part)
    illegal = []
    for slot in range(end):
        now = sounding(voices, slot)
        heard = [m for m in now if m is not None]
        pcs = {int(m) % 12 for m in heard}
        if len(heard) >= 2 and not v2.is_chord(pcs):
            illegal.append(slot)
    print("illegal", len(illegal))
    for slot in illegal:
        now = sounding(voices, slot)
        print(f"slot {slot} beat {slot/2} " + " ".join(name(m) for m in now))
        fixes = []
        for part in range(4):
            idx, note = note_at(voices[part], slot)
            if note is None:
                continue
            lo, hi = RANGES[part]
            for cand in range(lo, hi + 1):
                if cand == int(note[2]):
                    continue
                if abs(cand - int(note[2])) > 7:
                    continue
                if not legal_note(voices, part, idx, cand):
                    continue
                trial = rewrite(voices, part, idx, cand)
                after = weak.real_leaps(trial)
                if after < weak.real_leaps(voices):
                    fixes.append((after, PARTS[part], name(note[2]), name(cand), note[0] / 2, note[1]))
        if fixes:
            fixes.sort()
            for row in fixes[:6]:
                print("  leap-drop", row)
        else:
            print("  no one-part step repair drops a leap")

    print("\nG placement beats 40 and 126")
    for beat in (40, 126):
        for slot in (beat * 2, beat * 2 + 1):
            now = sounding(voices, slot)
            print(f"beat {slot/2} " + " ".join(f"{PARTS[i]}:{name(now[i])}" for i in range(4)))
            for part in range(4):
                idx, note = note_at(voices[part], slot)
                lo, hi = RANGES[part]
                for cand in range(lo, hi + 1):
                    if cand % 12 != 7:
                        continue
                    if note is None:
                        # silent fill: only if this slot is silent for the part
                        trial = list(now)
                        trial[part] = cand
                        heard = [m for m in trial if m is not None]
                        ok = len(heard) >= 2 and order_ok(trial) and v2.is_chord({int(m) % 12 for m in heard})
                        if ok:
                            print(f"  fill {PARTS[part]} {name(cand)} legal on this slot")
                        continue
                    if int(note[2]) == cand:
                        continue
                    if legal_note(voices, part, idx, cand):
                        trial = rewrite(voices, part, idx, cand)
                        print(
                            f"  move {PARTS[part]} {name(note[2])}->{name(cand)} "
                            f"note beat {note[0]/2} dur {note[1]} leaps {weak.real_leaps(voices)}->{weak.real_leaps(trial)}"
                        )


if __name__ == "__main__":
    main()
