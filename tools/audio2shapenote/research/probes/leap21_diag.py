#!/usr/bin/env python3
"""List every remaining real leap on the leaping-class score. Diagnosis only.

Does not edit the engine. Does not reconvert the MP3. Score is
passed-studio.json after rewrite_leaping_class. Voices come from
explain_chord_probe.voices_from_json. Pyin is loaded with
rank3_cover_probe.load_pyin. Vocal CQT is vocals-leap.cqt.npz when
present, else vocals.cqt.npz; bin 0 = MIDI 36. Listen chroma lag is
not applied.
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


def dest_rewrite_legal(voices, part, idx, pitch):
    su, du, _old = voices[part][idx]
    trial = rewrite_note(voices, part, idx, pitch)
    for slot in range(su, su + du):
        now = sounding(trial, slot)
        heard = [m for m in now if m is not None]
        if len(heard) < 2 or not order_ok(now) or not v2.is_chord({int(m) % 12 for m in heard}):
            return False
    return True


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
    cache = np.load(SONG / "v2-cache.npz")
    bp_note, bp_times = cache["note"], cache["times"]
    notes = sum(len(v) for v in voices)
    leaps = weak.real_leaps(voices)
    b_hit, heard = weak.bass_match(voices, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(voices, report)
    look = weak.score_voices(voices, report)
    print(
        f"score notes {notes} leaps {leaps} clash {look['clash']} "
        f"Bass {b_hit}/{heard} class {b_cls}/{h_cls} "
        f"cqt {cqt_path.name} bins {cqt.shape[0]}"
    )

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
            if nxt is not None and next_leap_if_hold:
                pair_legal = legal and hold_legal(voices, p, nxt[0], nxt[1], int(src_note[2]))
            src_slot = src_note[0]
            src_beat = src_slot // 2
            src_sung = beat_median(midi, beats, src_beat)
            src_sung_pc = None if src_sung is None else int(round(src_sung)) % 12
            src_t0 = float(beats[src_beat]) if src_beat < len(beats) - 1 else float(beats[-1])
            src_t1 = float(beats[src_beat + 1]) if src_beat + 1 < len(beats) else src_t0 + 0.5
            src_loud = loudest_class(cqt, times, src_t0, src_t1)
            now = sounding(voices, dest_slot)
            dest_in_rest = any(
                m is not None and q != p and int(m) % 12 == int(dest[2]) % 12
                for q, m in enumerate(now)
            )
            src_in_chord = any(
                m is not None and int(m) % 12 == int(src_note[2]) % 12 for m in now
            )
            bp = bp_mean(bp_note, bp_times, t0, t1)
            dest_bp = bp_at(bp, dest[2])
            src_bp = bp_at(bp, src_note[2])
            next_bp = None if nxt is None else bp_at(bp, nxt[2])
            src_to_next = None if nxt is None else abs(int(nxt[2]) - int(src_note[2]))
            join_legal = False
            join_leaps = None
            if nxt is not None:
                join_legal = dest_rewrite_legal(voices, p, i + 1, int(nxt[2]))
                join_leaps = weak.real_leaps(rewrite_note(voices, p, i + 1, int(nxt[2])))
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
                "src_slot": src_slot,
                "src_beat": src_slot / 2,
                "sung": sung,
                "sung_pc": sung_pc,
                "dest_sung": sung_pc is not None and (int(dest[2]) % 12) == sung_pc,
                "src_sung": sung_pc is not None and (int(src_note[2]) % 12) == sung_pc,
                "loud": loud,
                "dest_loud": loud is not None and (int(dest[2]) % 12) == loud,
                "src_loud": loud is not None and (int(src_note[2]) % 12) == loud,
                "src_beat_sung": src_sung,
                "src_beat_sung_pc": src_sung_pc,
                "src_eq_srcbeat_sung": src_sung_pc is not None and (int(src_note[2]) % 12) == src_sung_pc,
                "src_eq_srcbeat_loud": src_loud is not None and (int(src_note[2]) % 12) == src_loud,
                "legal": legal,
                "pyin15": sung is not None and abs(int(dest[2]) - sung) <= 1.5,
                "next": nxt,
                "next_gap": next_gap,
                "hold_creates_next_leap": next_leap_if_hold,
                "pair_legal": pair_legal,
                "dest_in_rest": dest_in_rest,
                "src_in_chord": src_in_chord,
                "now": now,
                "dest_bp": dest_bp,
                "src_bp": src_bp,
                "next_bp": next_bp,
                "src_to_next": src_to_next,
                "join_legal": join_legal,
                "join_leaps": join_leaps,
            })

    print(f"real leaps {len(rows)}")
    print(
        "part slot beat from to dur dest=sung dest=loud hold dest_pyin15 "
        "pyin loud next hold_creates_next pair_legal dest_in_rest src_in_chord"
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
            f"creates={yn(r['hold_creates_next_leap'])} pair={yn(r['pair_legal'])} "
            f"dest_in_rest={yn(r['dest_in_rest'])} src_in_chord={yn(r['src_in_chord'])} "
            f"src_sung={yn(r['src_sung'])} src_loud={yn(r['src_loud'])} "
            f"srcbeat_sung={yn(r['src_eq_srcbeat_sung'])} srcbeat_loud={yn(r['src_eq_srcbeat_loud'])} "
            f"destBP={r['dest_bp']:.3f} nextBP={'-' if r['next_bp'] is None else f'{r['next_bp']:.3f}'} "
            f"src_to_next={r['src_to_next']} join_legal={yn(r['join_legal'])} join_leaps={r['join_leaps']}"
        )

    print("--- join dest onto following pitch: dest dur 1, source-to-next < 8, dest BP < next BP, join legal, leaps fall ---")
    for r in rows:
        if (
            r["dur"] == 1
            and r["next"] is not None
            and r["src_to_next"] is not None
            and r["src_to_next"] < 8
            and r["next_bp"] is not None
            and r["dest_bp"] < r["next_bp"]
            and r["join_legal"]
            and r["join_leaps"] is not None
            and r["join_leaps"] < leaps
        ):
            print(
                f"{r['part']} slot {r['slot']} beat {r['beat']} "
                f"{midi_name(r['src'])}->{midi_name(r['dst'])} next {midi_name(r['next'][2])} "
                f"destBP {r['dest_bp']:.3f} nextBP {r['next_bp']:.3f} "
                f"join_leaps {r['join_leaps']} pyin15={yn(r['pyin15'])}"
            )

    print("--- hold-legal and does not create next leap ---")
    for r in rows:
        if r["legal"] and not r["hold_creates_next_leap"]:
            print(
                f"{r['part']} slot {r['slot']} beat {r['beat']} "
                f"{midi_name(r['src'])}->{midi_name(r['dst'])} "
                f"dest_sung={yn(r['dest_sung'])} dest_loud={yn(r['dest_loud'])} "
                f"src_sung={yn(r['src_sung'])} src_loud={yn(r['src_loud'])} "
                f"pyin15={yn(r['pyin15'])} dest_in_rest={yn(r['dest_in_rest'])}"
            )

    print("--- dest class neither sung nor loudest ---")
    for r in rows:
        if not r["dest_sung"] and not r["dest_loud"]:
            print(
                f"{r['part']} slot {r['slot']} beat {r['beat']} "
                f"{midi_name(r['src'])}->{midi_name(r['dst'])} "
                f"hold={yn(r['legal'])} creates={yn(r['hold_creates_next_leap'])} "
                f"pyin15={yn(r['pyin15'])}"
            )

    print("--- dest class not sung ---")
    for r in rows:
        if not r["dest_sung"]:
            print(
                f"{r['part']} slot {r['slot']} beat {r['beat']} "
                f"{midi_name(r['src'])}->{midi_name(r['dst'])} "
                f"dest_loud={yn(r['dest_loud'])} hold={yn(r['legal'])} "
                f"creates={yn(r['hold_creates_next_leap'])} pyin15={yn(r['pyin15'])} "
                f"src_sung={yn(r['src_sung'])}"
            )

    print("--- dest class not loudest ---")
    for r in rows:
        if not r["dest_loud"]:
            print(
                f"{r['part']} slot {r['slot']} beat {r['beat']} "
                f"{midi_name(r['src'])}->{midi_name(r['dst'])} "
                f"dest_sung={yn(r['dest_sung'])} hold={yn(r['legal'])} "
                f"creates={yn(r['hold_creates_next_leap'])} pyin15={yn(r['pyin15'])} "
                f"src_loud={yn(r['src_loud'])}"
            )

    n = len(rows)
    parts = {name: sum(r["part"] == name for r in rows) for name in PARTS}
    print(
        "counts",
        f"tenor {parts['Tenor']}",
        f"lead {parts['Lead']}",
        f"baritone {parts['Baritone']}",
        f"bass {parts['Bass']}",
        f"dest_sung {sum(r['dest_sung'] for r in rows)}/{n}",
        f"dest_loud {sum(r['dest_loud'] for r in rows)}/{n}",
        f"hold {sum(r['legal'] for r in rows)}/{n}",
        f"pyin15 {sum(r['pyin15'] for r in rows)}/{n}",
        f"creates_next {sum(r['hold_creates_next_leap'] for r in rows)}/{n}",
        f"pair_legal {sum(r['pair_legal'] for r in rows)}/{n}",
        f"legal_no_create {sum(r['legal'] and not r['hold_creates_next_leap'] for r in rows)}/{n}",
        f"neither {sum((not r['dest_sung']) and (not r['dest_loud']) for r in rows)}/{n}",
        f"dest_not_sung {sum(not r['dest_sung'] for r in rows)}/{n}",
        f"dest_not_loud {sum(not r['dest_loud'] for r in rows)}/{n}",
    )


if __name__ == "__main__":
    main()
