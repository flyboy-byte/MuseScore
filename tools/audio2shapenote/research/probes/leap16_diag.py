#!/usr/bin/env python3
"""List every remaining real leap on the join-next score. Diagnosis only.

Does not edit the engine. Does not reconvert the MP3. Score is
passed-studio.json after join_leap_next. Voices come from
explain_chord_probe.voices_from_json. Pyin is loaded with
rank3_cover_probe.load_pyin. Listen chroma lag is not applied.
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
    return chord_ok and order_ok(trial)


def hold_legal(voices, part, start, dur, pitch):
    return all(slot_legal(voices, part, slot, pitch) for slot in range(start, start + dur))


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


def part_leaps(notes):
    count = 0
    for a, b in zip(notes, notes[1:]):
        gap = b[0] - (a[0] + a[1])
        if gap <= 4 and abs(int(b[2]) - int(a[2])) >= 8:
            count += 1
    return count


def neighbor_line(notes, idx, radius=3):
    bits = []
    for j in range(max(0, idx - radius), min(len(notes), idx + radius + 1)):
        su, du, m = notes[j]
        mark = "*" if j == idx else ""
        bits.append(f"{mark}{midi_name(m)}@{su / 2:g}/{du}")
    return " ".join(bits)


def chord_str(now):
    return " ".join("-" if m is None else midi_name(m) for m in now)


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    bp_note, bp_times = cache["note"], cache["times"]
    notes = sum(len(v) for v in voices)
    leaps = weak.real_leaps(voices)
    b_hit, heard = weak.bass_match(voices, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(voices, report)
    look = weak.score_voices(voices, report)
    print(
        f"score notes {notes} leaps {leaps} clash {look['clash']} "
        f"Bass {b_hit}/{heard} class {b_cls}/{h_cls}"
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
            nxt = part_notes[i + 2] if i + 2 < len(part_notes) else None
            prev = part_notes[i - 1] if i > 0 else None
            next_leap_if_hold = False
            next_gap = None
            if nxt is not None:
                next_gap = nxt[0] - (dest[0] + dest[1])
                next_leap_if_hold = next_gap <= 4 and abs(int(nxt[2]) - int(src_note[2])) >= 8
            legal = hold_legal(voices, p, dest[0], dest[1], int(src_note[2]))
            now = sounding(voices, dest_slot)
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
            hold_leaps = None
            if legal:
                hold_leaps = weak.real_leaps(rewrite_note(voices, p, i + 1, int(src_note[2])))
            pair_legal = False
            pair_leaps = None
            if nxt is not None and next_leap_if_hold and legal:
                trial = rewrite_note(voices, p, i + 1, int(src_note[2]))
                pair_legal = dest_rewrite_legal(trial, p, i + 2, int(src_note[2]))
                if pair_legal:
                    pair_leaps = weak.real_leaps(rewrite_note(trial, p, i + 2, int(src_note[2])))
            lo, hi = RANGES[p]
            alts = []
            for pitch in range(lo, hi + 1):
                if pitch == int(dest[2]):
                    continue
                if not dest_rewrite_legal(voices, p, i + 1, pitch):
                    continue
                trial = rewrite_note(voices, p, i + 1, pitch)
                after = weak.real_leaps(trial)
                if after >= leaps:
                    continue
                src_iv = abs(pitch - int(src_note[2]))
                nxt_iv = None if nxt is None else abs(pitch - int(nxt[2]))
                alts.append((after, src_iv, nxt_iv if nxt_iv is not None else 99, pitch, bp_at(bp, pitch)))
            alts.sort()
            src_alts = []
            for pitch in range(lo, hi + 1):
                if pitch == int(src_note[2]):
                    continue
                if not dest_rewrite_legal(voices, p, i, pitch):
                    continue
                trial = rewrite_note(voices, p, i, pitch)
                after = weak.real_leaps(trial)
                if after >= leaps:
                    continue
                src_alts.append((after, abs(pitch - int(dest[2])), pitch, bp_at(bp, pitch)))
            src_alts.sort()
            next_alts = []
            if nxt is not None:
                for pitch in range(lo, hi + 1):
                    if pitch == int(nxt[2]):
                        continue
                    if not dest_rewrite_legal(voices, p, i + 2, pitch):
                        continue
                    trial = rewrite_note(voices, p, i + 2, pitch)
                    after = weak.real_leaps(trial)
                    if after >= leaps:
                        continue
                    next_alts.append((after, abs(pitch - int(dest[2])), pitch))
                next_alts.sort()
            rows.append({
                "part": PARTS[p],
                "part_i": p,
                "idx": i + 1,
                "slot": dest_slot,
                "beat": dest_slot / 2,
                "src": int(src_note[2]),
                "dst": int(dest[2]),
                "iv": abs(int(dest[2]) - int(src_note[2])),
                "dur": dest[1],
                "gap": gap,
                "src_slot": src_note[0],
                "sung": sung,
                "sung_pc": sung_pc,
                "dest_sung": sung_pc is not None and (int(dest[2]) % 12) == sung_pc,
                "src_sung": sung_pc is not None and (int(src_note[2]) % 12) == sung_pc,
                "legal": legal,
                "pyin15": sung is not None and abs(int(dest[2]) - sung) <= 1.5,
                "src_pyin15": sung is not None and abs(int(src_note[2]) - sung) <= 1.5,
                "next": nxt,
                "prev": prev,
                "next_gap": next_gap,
                "hold_creates_next_leap": next_leap_if_hold,
                "now": now,
                "dest_bp": dest_bp,
                "src_bp": src_bp,
                "next_bp": next_bp,
                "src_to_next": src_to_next,
                "join_legal": join_legal,
                "join_leaps": join_leaps,
                "hold_leaps": hold_leaps,
                "pair_legal": pair_legal,
                "pair_leaps": pair_leaps,
                "alts": alts[:8],
                "src_alts": src_alts[:6],
                "next_alts": next_alts[:6],
                "line": neighbor_line(part_notes, i + 1),
                "src_line": neighbor_line(part_notes, i),
            })

    print(f"real leaps {len(rows)}")
    print(
        "part slot beat from to dest=sung hold creates pyin15 pyin destBP srcBP nextBP"
    )
    for r in rows:
        sung = "-" if r["sung"] is None else f"{r['sung']:.2f}"
        print(
            f"{r['part']:8} {r['slot']:3} {r['beat']:6.1f} "
            f"{midi_name(r['src']):4}->{midi_name(r['dst']):4} "
            f"dest_sung={yn(r['dest_sung'])} hold={yn(r['legal'])} "
            f"creates={yn(r['hold_creates_next_leap'])} pyin15={yn(r['pyin15'])} "
            f"src_pyin15={yn(r['src_pyin15'])} pyin={sung} "
            f"destBP={r['dest_bp']:.3f} srcBP={r['src_bp']:.3f} "
            f"nextBP={'-' if r['next_bp'] is None else f'{r['next_bp']:.3f}'} "
            f"hold_leaps={r['hold_leaps']} join_legal={yn(r['join_legal'])} "
            f"join_leaps={r['join_leaps']} pair={yn(r['pair_legal'])} "
            f"pair_leaps={r['pair_leaps']} chord={chord_str(r['now'])}"
        )

    print("--- context and leap-reducing dest rewrites ---")
    for r in rows:
        nxt = r["next"]
        next_s = "-" if nxt is None else f"{midi_name(nxt[2])}@{nxt[0] / 2:g}"
        prev = r["prev"]
        prev_s = "-" if prev is None else f"{midi_name(prev[2])}@{prev[0] / 2:g}"
        print(
            f"{r['part']} slot {r['slot']} beat {r['beat']} "
            f"{midi_name(r['src'])}->{midi_name(r['dst'])} prev {prev_s} next {next_s} "
            f"src_to_next={r['src_to_next']} line {r['line']}"
        )
        if r["alts"]:
            shown = ", ".join(
                f"{midi_name(p)} leaps {after} src_iv {src_iv} nxt_iv {nxt_iv} BP {bp:.3f}"
                for after, src_iv, nxt_iv, p, bp in r["alts"]
            )
            print(f"  dest alts: {shown}")
        else:
            print("  dest alts: none")
        if r["src_alts"]:
            shown = ", ".join(
                f"{midi_name(p)} leaps {after} dest_iv {div} BP {bp:.3f}"
                for after, div, p, bp in r["src_alts"]
            )
            print(f"  source alts: {shown}")
        else:
            print("  source alts: none")
        if r["next_alts"]:
            shown = ", ".join(
                f"{midi_name(p)} leaps {after} dest_iv {div}"
                for after, div, p in r["next_alts"]
            )
            print(f"  next alts: {shown}")
        else:
            print("  next alts: none")

    print("--- dest rewrite onto rounded pyin MIDI, or nearest in-range octave ---")
    for r in rows:
        if r["sung"] is None:
            print(f"{r['part']} slot {r['slot']} no pyin")
            continue
        target = int(round(r["sung"]))
        lo, hi = RANGES[r["part_i"]]
        cands = [target + 12 * k for k in range(-3, 4) if lo <= target + 12 * k <= hi]
        if not cands:
            print(f"{r['part']} slot {r['slot']} pyin {r['sung']:.2f} out of range")
            continue
        pitch = min(cands, key=lambda m: (abs(m - r["sung"]), abs(m - r["dst"])))
        legal = dest_rewrite_legal(voices, r["part_i"], r["idx"], pitch)
        after = weak.real_leaps(rewrite_note(voices, r["part_i"], r["idx"], pitch)) if legal else None
        print(
            f"{r['part']} slot {r['slot']} dest {midi_name(r['dst'])} "
            f"pyin {r['sung']:.2f} target {midi_name(pitch)} "
            f"legal={yn(legal)} leaps {after} same={yn(pitch == r['dst'])}"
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
        f"hold {sum(r['legal'] for r in rows)}/{n}",
        f"pyin15 {sum(r['pyin15'] for r in rows)}/{n}",
        f"creates_next {sum(r['hold_creates_next_leap'] for r in rows)}/{n}",
        f"legal_no_create {sum(r['legal'] and not r['hold_creates_next_leap'] for r in rows)}/{n}",
        f"dest_alts {sum(bool(r['alts']) for r in rows)}/{n}",
        f"src_alts {sum(bool(r['src_alts']) for r in rows)}/{n}",
    )


if __name__ == "__main__":
    main()
