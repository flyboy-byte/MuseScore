#!/usr/bin/env python3
"""Search leap repairs that write the Basic Pitch peak.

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
import music
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import weak_leap_probe as weak
import class_downbeat_diag as diag
import leap14_bass_diag as leap

SONG = Path(__file__).resolve().parent
PARTS = diag.PARTS
RANGES = diag.RANGES
GATE_BASS = 90
GATE_CLASS = 122
GATE_CLASH = 4.5


def bp_mean(note, times, t0, t1, midi_n):
    i, j = np.searchsorted(times, [t0, t1])
    window = note[i:max(j, i + 1)]
    k = int(midi_n) - 21
    if window.size == 0 or not (0 <= k < window.shape[1]):
        return 0.0
    return float(window[:, k].mean())


def cqt_mean(cqt, times, t0, t1, midi_n):
    mask = (times >= t0) & (times < t1)
    k = int(midi_n) - 36
    if not np.any(mask) or k < 0 or k >= cqt.shape[0]:
        return 0.0
    return float(np.abs(cqt)[k, mask].mean())


def class_cover(voices, beats, midi):
    hit = heard = 0
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        if int(round(sung)) % 12 in diag.pcs(diag.sounding(voices, i * 2)):
            hit += 1
    return hit, heard


def bass_match(voices, beats, midi):
    hit = heard = 0
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        written = next((m for su, du, m in voices[3] if su <= i * 2 < su + du), None)
        if written is not None and abs(written - sung) <= 1.5:
            hit += 1
    return hit, heard


def clash_of(voices, report):
    parts = [[[su / 2, du / 2, m] for su, du, m in v] for v in voices]
    return float(music.plausibility(parts, report["sharps"])["clash"])


def note_legal(voices, part, idx):
    su, du, _old = voices[part][idx]
    return all(diag.slot_ok(diag.sounding(voices, slot)) for slot in range(su, su + du))


def note_bp(note, times, beats, slot0, dur, midi_n):
    vals = []
    for slot in range(slot0, slot0 + dur):
        t0, t1 = leap.half_window(beats, slot)
        vals.append(bp_mean(note, times, t0, t1, midi_n))
    return vals


def note_cqt(cqt, cqt_times, beats, slot0, dur, midi_n):
    vals = []
    for slot in range(slot0, slot0 + dur):
        t0, t1 = leap.half_window(beats, slot)
        vals.append(cqt_mean(cqt, cqt_times, t0, t1, midi_n))
    return vals


def peak_on_note(note, times, beats, slot0, dur, lo, hi):
    # Peak of mean BP across the note's half-beats.
    means = []
    for midi_n in range(lo, hi + 1):
        vals = note_bp(note, times, beats, slot0, dur, midi_n)
        means.append((float(np.mean(vals)), midi_n))
    means.sort(reverse=True)
    return means[0][1], means[0][0], means[:5]


def list_leaps(voices):
    rows = []
    for p, part in enumerate(voices):
        for i, (src, dest) in enumerate(zip(part, part[1:])):
            gap = dest[0] - (src[0] + src[1])
            if gap > 4 or abs(int(dest[2]) - int(src[2])) < 8:
                continue
            rows.append((p, i, src, dest))
    return rows


def apply(voices, moves):
    trial = voices
    for part, idx, pitch in moves:
        trial = leap.rewrite_note(trial, part, idx, pitch)
    return trial


def score(trial, report, beats, midi):
    return {
        "leaps": weak.real_leaps(trial),
        "clash": clash_of(trial, report),
        "bass": bass_match(trial, beats, midi)[0],
        "cls": class_cover(trial, beats, midi)[0],
    }


def gates(after, before_leaps):
    return (
        after["leaps"] < before_leaps
        and after["clash"] <= GATE_CLASH + 1e-9
        and after["bass"] >= GATE_BASS
        and after["cls"] >= GATE_CLASS
    )


def heard_gsharp_note(midi, beats, slot0, dur):
    for slot in range(slot0, slot0 + dur):
        half = leap.half_median(midi, beats, slot)
        if half is not None and int(round(half)) % 12 == 8:
            return True
    return False


def audit_move(note, times, cqt, cqt_times, beats, midi, voices, part, idx, new):
    su, du, old = voices[part][idx]
    old = int(old)
    bp_old = note_bp(note, times, beats, su, du, old)
    bp_new = note_bp(note, times, beats, su, du, new)
    cq_old = note_cqt(cqt, cqt_times, beats, su, du, old)
    cq_new = note_cqt(cqt, cqt_times, beats, su, du, new)
    lo, hi = RANGES[part]
    peak, peak_v, top = peak_on_note(note, times, beats, su, du, lo, hi)
    still = any(o >= n - 1e-9 for o, n in zip(bp_old, bp_new))
    toward = abs(new - peak) < abs(old - peak)
    disagree = any((n > o) != (cn > co) for o, n, co, cn in zip(bp_old, bp_new, cq_old, cq_new))
    peak_still = any(
        bp_mean(note, times, *leap.half_window(beats, slot), peak)
        > bp_mean(note, times, *leap.half_window(beats, slot), new) + 1e-9
        for slot in range(su, su + du)
    )
    return {
        "old": old,
        "new": new,
        "slot": su,
        "dur": du,
        "bp_old": bp_old,
        "bp_new": bp_new,
        "cq_old": cq_old,
        "cq_new": cq_new,
        "peak": peak,
        "peak_v": peak_v,
        "top": top,
        "still_written": still,
        "toward": toward,
        "disagree": disagree,
        "peak_still_above_new": peak_still and new != peak,
        "gsharp": heard_gsharp_note(midi, beats, su, du),
    }


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    note, times = cache["note"], cache["times"]
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    cqt, cqt_times = cqt_z["cqt"], cqt_z["times"]
    before_leaps = weak.real_leaps(voices)

    print("--- note peaks on leap neighborhoods ---")
    rows = list_leaps(voices)
    neighborhoods = []
    for p, i, src, dest in rows:
        ids = []
        if i:
            ids.append(("prev", i - 1))
        ids.append(("src", i))
        ids.append(("dest", i + 1))
        if i + 2 < len(voices[p]):
            ids.append(("next", i + 2))
        print(
            f"{PARTS[p]} {diag.midi_name(src[2])}->{diag.midi_name(dest[2])} "
            f"src {src[0] / 2:g} dest {dest[0] / 2:g}"
        )
        for role, idx in ids:
            su, du, written = voices[p][idx]
            lo, hi = RANGES[p]
            peak, peak_v, top = peak_on_note(note, times, beats, su, du, lo, hi)
            wbp = note_bp(note, times, beats, su, du, written)
            print(
                f"  {role} {diag.midi_name(written)} slot {su} dur {du} "
                f"BP {[round(v, 3) for v in wbp]} peak {diag.midi_name(peak)} {peak_v:.3f} "
                f"top {' '.join(f'{diag.midi_name(m)}:{v:.3f}' for v, m in top)}"
            )
            neighborhoods.append((p, i, role, idx, int(written), peak))

    print("--- rewrite each neighborhood note to its BP peak, with neighbor repair ---")
    hits = []
    for p, i, src, dest in rows:
        lo, hi = RANGES[p]
        roles = []
        if i:
            roles.append(i - 1)
        roles.extend([i, i + 1])
        if i + 2 < len(voices[p]):
            roles.append(i + 2)
        # candidate pitches: written, peak, and top-5 on each involved note
        cand_for = {}
        for idx in roles:
            su, du, written = voices[p][idx]
            _peak, _pv, top = peak_on_note(note, times, beats, su, du, lo, hi)
            cand_for[idx] = sorted({int(written), *[m for _v, m in top]})
        # one note to peak or top
        for idx in roles:
            written = int(voices[p][idx][2])
            for cand in cand_for[idx]:
                if cand == written:
                    continue
                moves = [(p, idx, cand)]
                trial = apply(voices, moves)
                if not note_legal(trial, p, idx):
                    continue
                after = score(trial, report, beats, midi)
                if gates(after, before_leaps):
                    hits.append(("one-peak", moves, after))
        # two notes among neighborhood
        for a in range(len(roles)):
            for b in range(a + 1, len(roles)):
                ia, ib = roles[a], roles[b]
                wa, wb = int(voices[p][ia][2]), int(voices[p][ib][2])
                for ca in cand_for[ia]:
                    for cb in cand_for[ib]:
                        if ca == wa and cb == wb:
                            continue
                        moves = []
                        if ca != wa:
                            moves.append((p, ia, ca))
                        if cb != wb:
                            moves.append((p, ib, cb))
                        trial = apply(voices, moves)
                        if not all(note_legal(trial, part, idx) for part, idx, _c in moves):
                            continue
                        after = score(trial, report, beats, midi)
                        if gates(after, before_leaps):
                            hits.append(("two-peak", moves, after))

    print(f"peak_gate_hits {len(hits)}")
    seen = set()
    match_n = 0
    for kind, moves, after in hits:
        key = tuple(moves)
        if key in seen:
            continue
        seen.add(key)
        audits = [audit_move(note, times, cqt, cqt_times, beats, midi, voices, part, idx, new) for part, idx, new in moves]
        forbidden = any(
            part == 2 and a["old"] == 56 and a["new"] == 47 and a["gsharp"]
            for (part, _idx, _new), a in zip(moves, audits)
        )
        match = (
            not forbidden
            and all(not a["still_written"] for a in audits)
            and all(a["toward"] for a in audits)
            and all(not a["disagree"] for a in audits)
        )
        desc = " ".join(
            f"{PARTS[part]}@{voices[part][idx][0] / 2:g} {diag.midi_name(voices[part][idx][2])}->{diag.midi_name(new)}"
            for part, idx, new in moves
        )
        flag = "MATCH" if match else "FAIL"
        if match:
            match_n += 1
        print(
            f"{flag} {kind} {desc} leaps {after['leaps']} clash {after['clash']} "
            f"Bass {after['bass']} class {after['cls']}"
        )
        for a in audits:
            print(
                f"  halfs BP { [round(v, 3) for v in a['bp_old']] } -> {[round(v, 3) for v in a['bp_new']]} "
                f"CQT {[round(v, 3) for v in a['cq_old']]} -> {[round(v, 3) for v in a['cq_new']]} "
                f"peak {diag.midi_name(a['peak'])} still_written {a['still_written']} "
                f"toward {a['toward']} disagree {a['disagree']} peak_above_new {a['peak_still_above_new']}"
            )
    print(f"unique_peak_hits {len(seen)} match {match_n}")

    print("--- Bass 158 and 192 detail ---")
    for slot in (313, 314, 315, 316, 317, 318, 319, 381, 382, 383, 384, 385):
        t0, t1 = leap.half_window(beats, slot)
        now = diag.sounding(voices, slot)
        print(
            f"slot {slot} beat {slot / 2:g} SATB {diag.fmt_satb(now)} "
            f"pyin {leap.half_median(midi, beats, slot)}"
        )
        for midi_n in (40, 52, 55, 47, 45):
            print(
                f"  {diag.midi_name(midi_n)} BP {bp_mean(note, times, t0, t1, midi_n):.3f} "
                f"CQT {cqt_mean(cqt, cqt_times, t0, t1, midi_n):.3f}"
            )

    print("--- Baritone 60.5 dest detail ---")
    for slot in (119, 120, 121, 122):
        t0, t1 = leap.half_window(beats, slot)
        now = diag.sounding(voices, slot)
        print(
            f"slot {slot} beat {slot / 2:g} SATB {diag.fmt_satb(now)} "
            f"pyin {leap.half_median(midi, beats, slot)}"
        )
        lo, hi = RANGES[2]
        top = sorted(((bp_mean(note, times, t0, t1, m), m) for m in range(lo, hi + 1)), reverse=True)[:5]
        print("  BP", " ".join(f"{diag.midi_name(m)}:{v:.3f}" for v, m in top))
        ctop = sorted(((cqt_mean(cqt, cqt_times, t0, t1, m), m) for m in range(lo, hi + 1)), reverse=True)[:5]
        print("  CQT", " ".join(f"{diag.midi_name(m)}:{v:.3f}" for v, m in ctop))

    # A2->E3 full-note audit
    print("--- Bass 41.5 A2->E3 full note ---")
    b_src = next(i for i, item in enumerate(voices[3]) if item[0] == 83)
    a = audit_move(note, times, cqt, cqt_times, beats, midi, voices, 3, b_src, 52)
    print(a)


if __name__ == "__main__":
    main()
