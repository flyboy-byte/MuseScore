#!/usr/bin/env python3
"""List every heard beat whose sung class is missing from the written chord.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Class is scored at beat-start slot i*2 against the pyin median class on
that beat. Pyin cache is already MIDI. Listen chroma lag is not applied.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("MKL_NUM_THREADS", "4")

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
BASE = 36
SR, HOP = 22050, 512


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def pcs(now):
    return {int(m) % 12 for m in now if m is not None}


def midi_name(midi):
    if midi is None:
        return "r"
    midi = int(midi)
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def fmt_satb(now):
    return " ".join(midi_name(m) for m in now)


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def measure_of(beat, pickup):
    pickup = int(round(float(pickup)))
    if beat < pickup:
        return "pickup"
    return str(1 + (beat - pickup) // 4)


def class_loudness(values, midi_of_bin):
    best = {}
    for i, value in enumerate(values):
        pc = midi_of_bin(i) % 12
        best[pc] = max(best.get(pc, 0.0), float(value))
    ranked = sorted(best, key=best.get, reverse=True)
    return ranked, best


def beat_median(midi, beats, beat):
    a = int(round(float(beats[beat]) * SR / HOP))
    b = int(round(float(beats[beat + 1]) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def leaps_touching_beat(voices, beat):
    slot0, slot1 = beat * 2, beat * 2 + 1
    hits = []
    for p, notes in enumerate(voices):
        for prev, dest in zip(notes, notes[1:]):
            gap = dest[0] - (prev[0] + prev[1])
            if gap > 4 or abs(int(dest[2]) - int(prev[2])) < 8:
                continue
            dest_on = dest[0] in (slot0, slot1) or slot0 <= dest[0] <= slot1
            src_on = prev[0] <= slot1 and (prev[0] + prev[1] - 1) >= slot0
            if dest_on or src_on:
                kind = []
                if dest_on:
                    kind.append("into")
                if src_on:
                    kind.append("out")
                hits.append(
                    f"{PARTS[p]} {midi_name(prev[2])}@{prev[0]}->{midi_name(dest[2])}@{dest[0]} ({'+'.join(kind)})"
                )
    return hits


def note_at(part_notes, slot):
    for i, (su, du, midi_n) in enumerate(part_notes):
        if su <= slot < su + du:
            return i, (su, du, int(midi_n))
    return None, None


def is_leap(prev, dest):
    gap = dest[0] - (prev[0] + prev[1])
    return gap <= 4 and abs(int(dest[2]) - int(prev[2])) >= 8


def rewrite_note(voices, part, idx, pitch):
    out = [list(notes) for notes in voices]
    su, du, _old = out[part][idx]
    out[part][idx] = (su, du, int(pitch))
    return out


def fill_silent(voices, slot, part, pitch):
    end = max((su + du for part_notes in voices for su, du, _ in part_notes), default=0)
    grid = [sounding(voices, s) for s in range(max(end, slot + 1))]
    grid[slot] = list(grid[slot])
    grid[slot][part] = pitch
    return chord.rebuild(voices, grid)


def note_legal(voices, part, idx, pitch):
    su, du, _old = voices[part][idx]
    trial_voices = rewrite_note(voices, part, idx, pitch)
    for slot in range(su, su + du):
        now = sounding(trial_voices, slot)
        heard = [m for m in now if m is not None]
        if len(heard) < 2 or not order_ok(now) or not v2.is_chord({int(m) % 12 for m in heard}):
            return False
    notes = trial_voices[part]
    old = voices[part]
    prev = notes[idx - 1] if idx else None
    nxt = notes[idx + 1] if idx + 1 < len(notes) else None
    old_prev = old[idx - 1] if idx else None
    old_nxt = old[idx + 1] if idx + 1 < len(old) else None
    if prev and is_leap(prev, notes[idx]) and not (old_prev and is_leap(old_prev, old[idx])):
        return False
    if nxt and is_leap(notes[idx], nxt) and not (old_nxt and is_leap(old[idx], old_nxt)):
        return False
    return True


def legal_moves(voices, beat, pc):
    """Single-part move of the downbeat note, or a silent fill, onto the sung class."""
    slot = beat * 2
    now = sounding(voices, slot)
    before = weak.real_leaps(voices)
    rows = []
    for part in range(4):
        lo, hi = RANGES[part]
        options = [m for m in range(lo, hi + 1) if m % 12 == pc]
        idx, note = note_at(voices[part], slot)
        for cand in options:
            if note is None:
                trial = list(now)
                trial[part] = cand
                heard = [m for m in trial if m is not None]
                if len(heard) < 2 or not order_ok(trial) or not v2.is_chord({int(m) % 12 for m in heard}):
                    continue
                prev = sounding(voices, slot - 1) if slot else [None] * 4
                nxt = sounding(voices, slot + 1)
                if prev[part] is not None and abs(cand - prev[part]) >= 8:
                    continue
                if nxt[part] is not None and abs(cand - nxt[part]) >= 8:
                    continue
                after_voices = fill_silent(voices, slot, part, cand)
            else:
                if not note_legal(voices, part, idx, cand):
                    continue
                after_voices = rewrite_note(voices, part, idx, cand)
            after = weak.real_leaps(after_voices)
            rows.append({
                "part": PARTS[part],
                "from": midi_name(now[part]),
                "to": midi_name(cand),
                "leaps_before": before,
                "leaps_after": after,
                "removes": after < before,
            })
    return rows


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cqt_path = SONG / "vocals-leap.cqt.npz"
    if not cqt_path.exists():
        cqt_path = SONG / "vocals.cqt.npz"
    z = np.load(cqt_path)
    cqt, ctimes = np.abs(z["cqt"]), z["times"]
    cache = np.load(SONG / "v2-cache.npz")
    note, ntimes = cache["note"], cache["times"]
    fifths = int(report["sharps"])
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    pickup = report.get("pickup_beats", 0)
    notes = sum(len(v) for v in voices)
    leaps = weak.real_leaps(voices)
    class_hit, heard = chord.class_cover(voices, report)
    bass_hit, _ = weak.bass_match(voices, report["beat_seconds"])
    clash = weak.score_voices(voices, report)["clash"]
    print(
        f"score notes {notes} class {class_hit}/{heard} Bass {bass_hit}/{heard} "
        f"leaps {leaps} clash {clash} cqt {cqt_path.name} pickup {pickup}",
        flush=True,
    )

    rows = []
    for beat in range(len(beats) - 1):
        sung = beat_median(midi, beats, beat)
        if sung is None:
            continue
        pc = int(round(sung)) % 12
        slot = beat * 2
        now = sounding(voices, slot)
        if pc in pcs(now):
            continue
        off = sounding(voices, slot + 1)
        t0, t1 = float(beats[beat]), float(beats[beat + 1])
        mask = (ctimes >= t0) & (ctimes < t1)
        mag = cqt[:, mask].mean(axis=1) if np.any(mask) else np.zeros(cqt.shape[0])
        cqt_ranked, cqt_best = class_loudness(mag, lambda i: BASE + i)
        i, j = np.searchsorted(ntimes, [t0, t1])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        bp_ranked, bp_best = class_loudness(bp, lambda k: 21 + k)
        in_key_ranked = [p for p in bp_ranked if p in scale]
        bp_rank_key = in_key_ranked.index(pc) + 1 if pc in in_key_ranked else None
        cqt_rank = cqt_ranked.index(pc) + 1 if pc in cqt_ranked else None
        moves = legal_moves(voices, beat, pc)
        leap_hits = leaps_touching_beat(voices, beat)
        rows.append({
            "beat": beat,
            "time": t0,
            "measure": measure_of(beat, pickup),
            "sung": sung,
            "pc": pc,
            "in_key": pc in scale,
            "satb": fmt_satb(now),
            "offbeat": fmt_satb(off),
            "off_has": pc in pcs(off),
            "bp": bp_best.get(pc, 0.0),
            "bp_rank_key": bp_rank_key,
            "cqt_rank": cqt_rank,
            "cqt_loud": cqt_ranked[0] if cqt_ranked else None,
            "leaps": leap_hits,
            "moves": moves,
            "legal": bool(moves),
            "leap_removing": any(m["removes"] for m in moves),
        })

    print(f"misses {len(rows)}")
    print(
        "beat time measure sung class in_key SATB offbeat off_has "
        "bp bp_rank_in_key cqt_rank loudest_cqt leaps legal leap_removing"
    )
    for r in rows:
        leap_txt = "; ".join(r["leaps"]) if r["leaps"] else "-"
        move_txt = ", ".join(
            f"{m['part']} {m['from']}->{m['to']} leaps {m['leaps_before']}->{m['leaps_after']}"
            for m in r["moves"]
        ) or "-"
        print(
            f"{r['beat']:3d} {r['time']:7.3f} m{r['measure']:>6} "
            f"{r['sung']:6.2f} {NAMES[r['pc']]:2} key={int(r['in_key'])} "
            f"[{r['satb']}] off[{r['offbeat']}] off_has={int(r['off_has'])} "
            f"bp={r['bp']:.3f} bp_rank_key={r['bp_rank_key']} "
            f"cqt_rank={r['cqt_rank']} loud={NAMES[r['cqt_loud']] if r['cqt_loud'] is not None else '-'} "
            f"leaps={leap_txt} legal={int(r['legal'])} leap_rm={int(r['leap_removing'])} "
            f"moves={move_txt}",
            flush=True,
        )

    n = len(rows)
    print("--- counts ---")
    print(f"offbeat_already_has_class {sum(r['off_has'] for r in rows)}/{n}")
    print(f"cqt_rank_1 {sum(r['cqt_rank'] == 1 for r in rows)}/{n}")
    print(f"bp_ge_0.25 {sum(r['bp'] >= 0.25 for r in rows)}/{n}")
    print(f"legal_leap_removing {sum(r['leap_removing'] for r in rows)}/{n}")
    print(f"legal_no_new_leap {sum(r['legal'] for r in rows)}/{n}")
    print(f"in_key {sum(r['in_key'] for r in rows)}/{n}")
    print(f"has_leap_into_or_out {sum(bool(r['leaps']) for r in rows)}/{n}")
    print("--- leap-removing misses ---")
    for r in rows:
        if r["leap_removing"]:
            print(
                f"beat {r['beat']} m{r['measure']} {NAMES[r['pc']]} "
                + "; ".join(
                    f"{m['part']} {m['from']}->{m['to']} {m['leaps_before']}->{m['leaps_after']}"
                    for m in r["moves"] if m["removes"]
                )
            )


if __name__ == "__main__":
    main()
