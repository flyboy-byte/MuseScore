#!/usr/bin/env python3
"""List every remaining real leap on the leap-hold score. Diagnosis only.

Does not edit the engine. Does not reconvert the MP3. Score is
passed-studio.json. Voices come from explain_chord_probe.voices_from_json.
Pyin is passed-studio.pyin.npz MIDI on JSON beat_seconds. Vocal CQT is
vocals-leap.cqt.npz when present, else vocals.cqt.npz; bin 0 = MIDI 36.
Listen chroma lag is not applied.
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
BASE = 36
SR, HOP = 22050, 512


def midi_name(midi):
    if midi is None:
        return "-"
    midi = int(midi)
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def loudest_class(cqt, times, t0, t1):
    mask = (times >= t0) & (times < t1)
    if not np.any(mask):
        return None
    mag = cqt[:, mask].mean(axis=1)
    best = {}
    for i, value in enumerate(mag):
        pc = (BASE + i) % 12
        best[pc] = max(best.get(pc, 0.0), float(value))
    return max(best, key=best.get)


def beat_median(midi, beats, beat):
    if beat < 0 or beat >= len(beats) - 1:
        return None
    a = int(round(float(beats[beat]) * SR / HOP))
    b = int(round(float(beats[beat + 1]) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def slot_legal(voices, part, slot, pitch):
    now = sounding(voices, slot)
    trial = list(now)
    trial[part] = int(pitch)
    heard = [m for m in trial if m is not None]
    pcs = {int(m) % 12 for m in heard}
    chord_ok = len(heard) >= 2 and v2.is_chord(pcs)
    return {
        "now": now,
        "trial": trial,
        "order": order_ok(trial),
        "chord": chord_ok,
        "legal": chord_ok and order_ok(trial),
        "pcs": pcs,
    }


def hold_legal(voices, part, start, dur, pitch):
    return all(slot_legal(voices, part, slot, pitch)["legal"] for slot in range(start, start + dur))


def yn(flag):
    return "yes" if flag else "no"


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cqt_path = SONG / "vocals-leap.cqt.npz"
    if not cqt_path.exists():
        cqt_path = SONG / "vocals.cqt.npz"
    z = np.load(cqt_path)
    cqt, times = np.abs(z["cqt"]), z["times"]
    notes = sum(len(v) for v in voices)
    leaps = weak.real_leaps(voices)
    print(f"score notes {notes} leaps {leaps} cqt {cqt_path.name} bins {cqt.shape[0]}")

    rows = []
    for p, part_notes in enumerate(voices):
        for i, (src_note, dest) in enumerate(zip(part_notes, part_notes[1:])):
            gap = dest[0] - (src_note[0] + src_note[1])
            if gap > 4 or abs(int(dest[2]) - int(src_note[2])) < 8:
                continue
            dest_slot = dest[0]
            dest_beat = dest_slot // 2
            sung = beat_median(midi, beats, dest_beat)
            sung_pc = None if sung is None else int(round(sung)) % 12
            t0 = float(beats[dest_beat]) if dest_beat < len(beats) - 1 else float(beats[-1])
            t1 = float(beats[dest_beat + 1]) if dest_beat + 1 < len(beats) else t0 + 0.5
            loud = loudest_class(cqt, times, t0, t1)
            nxt = part_notes[i + 2] if i + 2 < len(part_notes) else None
            next_leap_if_hold = False
            next_gap = None
            if nxt is not None:
                next_gap = nxt[0] - (dest[0] + dest[1])
                next_leap_if_hold = next_gap <= 4 and abs(int(nxt[2]) - int(src_note[2])) >= 8
            legal = hold_legal(voices, p, dest[0], dest[1], int(src_note[2]))
            pair_legal = False
            pair_slots = []
            if nxt is not None and next_leap_if_hold:
                dest_ok = legal
                next_ok = hold_legal(voices, p, nxt[0], nxt[1], int(src_note[2]))
                pair_legal = dest_ok and next_ok
                for slot in range(dest[0], dest[0] + dest[1]):
                    pair_slots.append(("dest", slot, slot_legal(voices, p, slot, int(src_note[2]))))
                for slot in range(nxt[0], nxt[0] + nxt[1]):
                    pair_slots.append(("next", slot, slot_legal(voices, p, slot, int(src_note[2]))))
            after_pair_next = None
            after_pair_leap = False
            if nxt is not None and i + 3 < len(part_notes):
                after = part_notes[i + 3]
                after_gap = after[0] - (nxt[0] + nxt[1])
                after_pair_next = after
                after_pair_leap = after_gap <= 4 and abs(int(after[2]) - int(src_note[2])) >= 8
            rows.append({
                "part": PARTS[p],
                "part_i": p,
                "slot": dest_slot,
                "beat": dest_slot / 2,
                "src": int(src_note[2]),
                "dst": int(dest[2]),
                "iv": abs(int(dest[2]) - int(src_note[2])),
                "dur": dest[1],
                "gap": gap,
                "sung": sung,
                "sung_pc": sung_pc,
                "dest_sung": sung_pc is not None and (int(dest[2]) % 12) == sung_pc,
                "src_sung": sung_pc is not None and (int(src_note[2]) % 12) == sung_pc,
                "loud": loud,
                "dest_loud": loud is not None and (int(dest[2]) % 12) == loud,
                "src_loud": loud is not None and (int(src_note[2]) % 12) == loud,
                "legal": legal,
                "pyin15": sung is not None and abs(int(dest[2]) - sung) <= 1.5,
                "next": nxt,
                "next_gap": next_gap,
                "hold_creates_next_leap": next_leap_if_hold,
                "pair_legal": pair_legal,
                "pair_slots": pair_slots,
                "after_pair_next": after_pair_next,
                "after_pair_leap": after_pair_leap,
            })

    print(f"real leaps {len(rows)}")
    print(
        "part slot beat from to dur dest=sung dest=loud hold dest_pyin15 "
        "pyin loud next hold_creates_next pair_legal"
    )
    for r in rows:
        nxt = r["next"]
        next_s = "-" if nxt is None else f"{midi_name(nxt[2])}@{nxt[0] / 2}"
        sung = "-" if r["sung"] is None else f"{r['sung']:.2f}"
        loud = "-" if r["loud"] is None else NAMES[r["loud"]]
        print(
            f"{r['part']:8} {r['slot']:3} {r['beat']:6.1f} "
            f"{midi_name(r['src']):4}->{midi_name(r['dst']):4} dur {r['dur']} "
            f"dest_sung={yn(r['dest_sung'])} dest_loud={yn(r['dest_loud'])} "
            f"hold={yn(r['legal'])} pyin15={yn(r['pyin15'])} "
            f"pyin={sung} loud={loud} next={next_s} "
            f"creates={yn(r['hold_creates_next_leap'])} pair={yn(r['pair_legal'])}"
        )

    print("--- sung-class leap candidates (source class is sung, dest class is not) ---")
    for r in rows:
        if r["src_sung"] and not r["dest_sung"]:
            print(
                f"{r['part']} slot {r['slot']} beat {r['beat']} "
                f"{midi_name(r['src'])}->{midi_name(r['dst'])} hold={yn(r['legal'])} "
                f"creates_next={yn(r['hold_creates_next_leap'])} pair={yn(r['pair_legal'])}"
            )

    print("--- beats 146 and 170 ---")
    bari = voices[2]
    print("Baritone written pitches around those beats:")
    for su, du, m in bari:
        beat = su / 2
        if 144.0 <= beat <= 148.0 or 168.0 <= beat <= 172.0:
            print(f"  slot {su} dur {du} beat {beat} {midi_name(m)}")
    for beat in (145, 146, 147, 169, 170, 171):
        sung = beat_median(midi, beats, beat)
        pc = None if sung is None else NAMES[int(round(sung)) % 12]
        print(f"pyin beat {beat}: median {None if sung is None else round(sung, 2)} class {pc}")
    for r in rows:
        if r["beat"] in (146.0, 170.0) and r["part"] == "Baritone":
            print(
                f"leap {r['part']} beat {r['beat']} {midi_name(r['src'])}->{midi_name(r['dst'])} "
                f"sung_class {None if r['sung_pc'] is None else NAMES[r['sung_pc']]} "
                f"hold={yn(r['legal'])} next={midi_name(r['next'][2]) if r['next'] else '-'} "
                f"creates={yn(r['hold_creates_next_leap'])} pair={yn(r['pair_legal'])}"
            )
            for kind, slot, info in r["pair_slots"]:
                now = " ".join(f"{p}={midi_name(m)}" for p, m in zip(PARTS, info["now"]))
                trial = " ".join(f"{p}={midi_name(m)}" for p, m in zip(PARTS, info["trial"]))
                pcs = ",".join(NAMES[pc] for pc in sorted(info["pcs"]))
                print(
                    f"  {kind} slot {slot} beat {slot / 2} now [{now}] "
                    f"hold [{trial}] order={yn(info['order'])} chord={yn(info['chord'])} pcs={pcs}"
                )
            after = r["after_pair_next"]
            if after is not None:
                print(
                    f"  after pair, next Baritone {midi_name(after[2])} slot {after[0]} "
                    f"would_leap_from_G#3={yn(r['after_pair_leap'])} "
                    f"interval {abs(int(after[2]) - int(r['src']))}"
                )

    n = len(rows)
    print(
        "counts",
        f"dest_sung {sum(r['dest_sung'] for r in rows)}/{n}",
        f"dest_loud {sum(r['dest_loud'] for r in rows)}/{n}",
        f"hold {sum(r['legal'] for r in rows)}/{n}",
        f"pyin15 {sum(r['pyin15'] for r in rows)}/{n}",
        f"creates_next {sum(r['hold_creates_next_leap'] for r in rows)}/{n}",
        f"pair_legal {sum(r['pair_legal'] for r in rows)}/{n}",
    )


if __name__ == "__main__":
    main()
