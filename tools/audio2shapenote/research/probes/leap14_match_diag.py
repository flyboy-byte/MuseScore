#!/usr/bin/env python3
"""List the 14 real leaps and search a Basic Pitch-following leap repair.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Does not score hymns. Song pyin is rank3_cover_probe.load_pyin on
passed-studio.pyin.npz, already MIDI, sampled on JSON beat_seconds.
Listen chroma lag is not applied. Basic Pitch is v2-cache.npz, MIDI of
bin k is 21+k. Vocal CQT is vocals.cqt.npz, bin 0 = MIDI 36.

Does not remeasure pyin leap hold, unheard-destination hold, sung-class
leap hold, pair-hold, louder Bass leap hold, leap-destination pick,
CLASS-15, CLASS-14, or the pyin-only heard-source rewrite. Does not
rewrite Baritone source G#3 onto B2 at a half-beat that heard G#.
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
import v2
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
SCALE = {4, 6, 8, 9, 11, 1, 3}  # E major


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
    for slot in range(su, su + du):
        if not diag.slot_ok(diag.sounding(voices, slot)):
            return False
    return True


def top_bp(note, times, t0, t1, lo, hi, n=5):
    scored = []
    for midi_n in range(lo, hi + 1):
        scored.append((bp_mean(note, times, t0, t1, midi_n), midi_n))
    scored.sort(reverse=True)
    return scored[:n]


def top_cqt(cqt, times, t0, t1, lo, hi, n=5):
    scored = []
    for midi_n in range(lo, hi + 1):
        scored.append((cqt_mean(cqt, times, t0, t1, midi_n), midi_n))
    scored.sort(reverse=True)
    return scored[:n]


def fmt_top(rows):
    return " ".join(f"{diag.midi_name(m)}:{v:.3f}" for v, m in rows)


def fmt_top_cqt(rows):
    return " ".join(f"{diag.midi_name(m)}:{v:.3f}" for v, m in rows)


def heard_gsharp(half):
    return half is not None and int(round(half)) % 12 == 8


def forbidden_bari_source(part, old, new, half):
    return (
        part == 2
        and int(old) == 56
        and int(new) == 47
        and heard_gsharp(half)
    )


def list_leaps(voices):
    rows = []
    for p, part in enumerate(voices):
        for i, (src, dest) in enumerate(zip(part, part[1:])):
            gap = dest[0] - (src[0] + src[1])
            if gap > 4 or abs(int(dest[2]) - int(src[2])) < 8:
                continue
            rows.append((p, i, src, dest, gap))
    return rows


def score_trial(voices, trial, report, beats, midi):
    return {
        "leaps": weak.real_leaps(trial),
        "clash": clash_of(trial, report),
        "bass": bass_match(trial, beats, midi)[0],
        "cls": class_cover(trial, beats, midi)[0],
        "notes": sum(len(v) for v in trial),
    }


def gates_ok(before, after):
    return (
        after["leaps"] < before["leaps"]
        and after["clash"] <= GATE_CLASH + 1e-9
        and after["bass"] >= GATE_BASS
        and after["cls"] >= GATE_CLASS
    )


def half_prefers(note, times, beats, slot, written, cand):
    t0, t1 = leap.half_window(beats, slot)
    w = bp_mean(note, times, t0, t1, written)
    c = bp_mean(note, times, t0, t1, cand)
    return w, c, c > w + 1e-9


def cqt_prefers(cqt, cqt_times, beats, slot, written, cand):
    t0, t1 = leap.half_window(beats, slot)
    w = cqt_mean(cqt, cqt_times, t0, t1, written)
    c = cqt_mean(cqt, cqt_times, t0, t1, cand)
    return w, c


def bp_peak(note, times, beats, slot, lo, hi):
    t0, t1 = leap.half_window(beats, slot)
    best = max(range(lo, hi + 1), key=lambda m: bp_mean(note, times, t0, t1, m))
    return best, bp_mean(note, times, t0, t1, best)


def toward_bp(old, new, peak):
    return abs(int(new) - int(peak)) < abs(int(old) - int(peak))


def apply_moves(voices, moves):
    trial = voices
    for part, idx, _old, new in moves:
        trial = leap.rewrite_note(trial, part, idx, new)
    return trial


def moves_legal(trial, moves):
    return all(note_legal(trial, part, idx) for part, idx, _old, _new in moves)


def describe_move(note, times, cqt, cqt_times, beats, midi, part, slot, old, new):
    t0, t1 = leap.half_window(beats, slot)
    half = leap.half_median(midi, beats, slot)
    bp_w = bp_mean(note, times, t0, t1, old)
    bp_n = bp_mean(note, times, t0, t1, new)
    cq_w = cqt_mean(cqt, cqt_times, t0, t1, old)
    cq_n = cqt_mean(cqt, cqt_times, t0, t1, new)
    peak, peak_v = bp_peak(note, times, beats, slot, *RANGES[part])
    disagree = (bp_n > bp_w) != (cq_n > cq_w)
    return {
        "half": half,
        "bp_w": bp_w,
        "bp_n": bp_n,
        "cq_w": cq_w,
        "cq_n": cq_n,
        "peak": peak,
        "peak_v": peak_v,
        "bp_up": bp_n > bp_w + 1e-9,
        "cqt_up": cq_n > cq_w + 1e-9,
        "disagree": disagree,
        "toward": toward_bp(old, new, peak),
        "still_written": bp_w >= bp_n - 1e-9,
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

    notes = sum(len(v) for v in voices)
    leaps = weak.real_leaps(voices)
    bass, heard = bass_match(voices, beats, midi)
    cls, hcls = class_cover(voices, beats, midi)
    clash = clash_of(voices, report)
    print(
        f"score notes {notes} leaps {leaps} clash {clash} "
        f"Bass {bass}/{heard} class {cls}/{hcls} "
        f"pyin_median {float(np.nanmedian(midi)):.2f}"
    )
    print("beat39", diag.fmt_satb(diag.sounding(voices, 78)))
    print("beat79", diag.fmt_satb(diag.sounding(voices, 158)))
    print("beat125", diag.fmt_satb(diag.sounding(voices, 250)))
    print("beat149", diag.fmt_satb(diag.sounding(voices, 298)))

    rows = list_leaps(voices)
    print(f"leap_rows {len(rows)}")
    print("--- leaps ---")
    for p, i, src, dest, gap in rows:
        src_slot, dest_slot = src[0], dest[0]
        src_t0, src_t1 = leap.half_window(beats, src_slot)
        dst_t0, dst_t1 = leap.half_window(beats, dest_slot)
        src_half = leap.half_median(midi, beats, src_slot)
        dest_half = leap.half_median(midi, beats, dest_slot)
        prev = voices[p][i - 1] if i else None
        nxt = voices[p][i + 2] if i + 2 < len(voices[p]) else None
        print(
            f"{PARTS[p]} src_slot {src_slot} dest_slot {dest_slot} "
            f"src_beat {src_slot / 2:g} dest_beat {dest_slot / 2:g} "
            f"{diag.midi_name(src[2])}->{diag.midi_name(dest[2])} "
            f"gap {gap} src_dur {src[1]} dest_dur {dest[1]} "
            f"prev {diag.midi_name(prev[2]) if prev else '-'}@{prev[0] / 2 if prev else '-'} "
            f"next {diag.midi_name(nxt[2]) if nxt else '-'}@{nxt[0] / 2 if nxt else '-'}"
        )
        print(
            f"  src_half pyin {src_half} "
            f"BP {diag.midi_name(src[2])} {bp_mean(note, times, src_t0, src_t1, src[2]):.3f} "
            f"CQT {diag.midi_name(src[2])} {cqt_mean(cqt, cqt_times, src_t0, src_t1, src[2]):.3f} "
            f"SATB {diag.fmt_satb(diag.sounding(voices, src_slot))}"
        )
        print(
            f"  dest_half pyin {dest_half} "
            f"BP {diag.midi_name(dest[2])} {bp_mean(note, times, dst_t0, dst_t1, dest[2]):.3f} "
            f"CQT {diag.midi_name(dest[2])} {cqt_mean(cqt, cqt_times, dst_t0, dst_t1, dest[2]):.3f} "
            f"SATB {diag.fmt_satb(diag.sounding(voices, dest_slot))}"
        )
        print(
            f"  src_on_dest BP {bp_mean(note, times, dst_t0, dst_t1, src[2]):.3f} "
            f"CQT {cqt_mean(cqt, cqt_times, dst_t0, dst_t1, src[2]):.3f} "
            f"dest_on_src BP {bp_mean(note, times, src_t0, src_t1, dest[2]):.3f} "
            f"CQT {cqt_mean(cqt, cqt_times, src_t0, src_t1, dest[2]):.3f}"
        )
        lo, hi = RANGES[p]
        print(f"  src BP top {fmt_top(top_bp(note, times, src_t0, src_t1, lo, hi))}")
        print(f"  dest BP top {fmt_top(top_bp(note, times, dst_t0, dst_t1, lo, hi))}")
        print(f"  src CQT top {fmt_top_cqt(top_cqt(cqt, cqt_times, src_t0, src_t1, lo, hi))}")
        print(f"  dest CQT top {fmt_top_cqt(top_cqt(cqt, cqt_times, dst_t0, dst_t1, lo, hi))}")
        # also whole-range BP peaks, not just part range
        print(f"  src BP all {fmt_top(top_bp(note, times, src_t0, src_t1, 36, 81))}")
        print(f"  dest BP all {fmt_top(top_bp(note, times, dst_t0, dst_t1, 36, 81))}")

    before = {
        "leaps": leaps,
        "clash": clash,
        "bass": bass,
        "cls": cls,
        "notes": notes,
    }

    hits = []

    def consider(kind, moves, extra=""):
        trial = apply_moves(voices, moves)
        if not moves_legal(trial, moves):
            return
        after = score_trial(voices, trial, report, beats, midi)
        if not gates_ok(before, after):
            return
        details = []
        match = True
        reasons = []
        for part, idx, old, new in moves:
            slot = trial[part][idx][0]
            half = leap.half_median(midi, beats, slot)
            if forbidden_bari_source(part, old, new, half):
                match = False
                reasons.append("forbidden G#3->B2")
            info = describe_move(note, times, cqt, cqt_times, beats, midi, part, slot, old, new)
            details.append((part, slot, old, new, info))
            if info["still_written"]:
                match = False
                reasons.append(
                    f"{PARTS[part]} half {slot / 2:g} BP still prefers written "
                    f"{diag.midi_name(old)} {info['bp_w']:.3f} vs {diag.midi_name(new)} {info['bp_n']:.3f}"
                )
            if not info["toward"]:
                match = False
                reasons.append(
                    f"{PARTS[part]} half {slot / 2:g} {diag.midi_name(old)}->{diag.midi_name(new)} "
                    f"not toward BP peak {diag.midi_name(info['peak'])}"
                )
            if info["disagree"]:
                reasons.append(
                    f"{PARTS[part]} half {slot / 2:g} CQT/BP disagree "
                    f"BP {info['bp_w']:.3f}->{info['bp_n']:.3f} "
                    f"CQT {info['cq_w']:.3f}->{info['cq_n']:.3f}"
                )
        hits.append((kind, moves, after, details, match, reasons, extra))

    print("--- one-note source or dest toward any in-range pitch ---")
    one_gate = 0
    one_match = 0
    for p, i, src, dest, gap in rows:
        lo, hi = RANGES[p]
        for which, idx, written, slot in (
            ("src", i, int(src[2]), src[0]),
            ("dest", i + 1, int(dest[2]), dest[0]),
        ):
            for cand in range(lo, hi + 1):
                if cand == written:
                    continue
                consider(f"one-{which}", [(p, idx, written, cand)])
    one_hits = [h for h in hits if h[0].startswith("one-")]
    print(f"one_note_gate_hits {len(one_hits)}")
    for kind, moves, after, details, match, reasons, extra in one_hits:
        part, idx, old, new = moves[0]
        slot = voices[part][idx][0]
        info = details[0][4]
        print(
            f"  {kind} {PARTS[part]} beat {slot / 2:g} "
            f"{diag.midi_name(old)}->{diag.midi_name(new)} "
            f"leaps {before['leaps']}->{after['leaps']} clash {after['clash']} "
            f"Bass {after['bass']} class {after['cls']} "
            f"BP {info['bp_w']:.3f}->{info['bp_n']:.3f} "
            f"CQT {info['cq_w']:.3f}->{info['cq_n']:.3f} "
            f"peak {diag.midi_name(info['peak'])} match {match}"
        )
        if reasons:
            print("   ", "; ".join(reasons))
        one_gate += 1
        one_match += int(match)

    print("--- source+dest ---")
    for p, i, src, dest, gap in rows:
        lo, hi = RANGES[p]
        src_m, dst_m = int(src[2]), int(dest[2])
        src_cands = [src_m] + [c for c in range(lo, hi + 1) if c != src_m]
        dst_cands = [dst_m] + [c for c in range(lo, hi + 1) if c != dst_m]
        # keep the search to pitches BP ranks in the top 8 on that half, plus neighbors of source/dest
        src_top = {m for _v, m in top_bp(note, times, *leap.half_window(beats, src[0]), lo, hi, 8)}
        dst_top = {m for _v, m in top_bp(note, times, *leap.half_window(beats, dest[0]), lo, hi, 8)}
        src_set = sorted(src_top | {src_m, dst_m} | {c for c in range(lo, hi + 1) if abs(c - src_m) <= 2 or abs(c - dst_m) <= 2})
        dst_set = sorted(dst_top | {src_m, dst_m} | {c for c in range(lo, hi + 1) if abs(c - src_m) <= 2 or abs(c - dst_m) <= 2})
        for sc in src_set:
            for dc in dst_set:
                if sc == src_m and dc == dst_m:
                    continue
                if sc == src_m or dc == dst_m:
                    continue  # one-note already covered
                consider("src+dest", [(p, i, src_m, sc), (p, i + 1, dst_m, dc)])
    sd_hits = [h for h in hits if h[0] == "src+dest"]
    print(f"src_dest_gate_hits {len(sd_hits)}")
    for kind, moves, after, details, match, reasons, extra in sd_hits[:40]:
        desc = " ".join(
            f"{PARTS[part]} {diag.midi_name(old)}->{diag.midi_name(new)}"
            for part, _i, old, new in moves
        )
        print(
            f"  {desc} leaps {before['leaps']}->{after['leaps']} clash {after['clash']} "
            f"Bass {after['bass']} class {after['cls']} match {match}"
        )
        if reasons:
            print("   ", "; ".join(reasons[:6]))

    print("--- dest+next ---")
    for p, i, src, dest, gap in rows:
        if i + 2 >= len(voices[p]):
            continue
        nxt = voices[p][i + 2]
        lo, hi = RANGES[p]
        dst_m, nxt_m = int(dest[2]), int(nxt[2])
        dst_top = {m for _v, m in top_bp(note, times, *leap.half_window(beats, dest[0]), lo, hi, 8)}
        nxt_top = {m for _v, m in top_bp(note, times, *leap.half_window(beats, nxt[0]), lo, hi, 8)}
        dst_set = sorted(dst_top | {int(src[2]), dst_m, nxt_m})
        nxt_set = sorted(nxt_top | {dst_m, nxt_m})
        for dc in dst_set:
            for nc in nxt_set:
                if dc == dst_m and nc == nxt_m:
                    continue
                moves = []
                if dc != dst_m:
                    moves.append((p, i + 1, dst_m, dc))
                if nc != nxt_m:
                    moves.append((p, i + 2, nxt_m, nc))
                if not moves:
                    continue
                consider("dest+next", moves)
    dn_hits = [h for h in hits if h[0] == "dest+next"]
    print(f"dest_next_gate_hits {len(dn_hits)}")
    for kind, moves, after, details, match, reasons, extra in dn_hits[:40]:
        desc = " ".join(
            f"{PARTS[part]}@{voices[part][idx][0] / 2:g} {diag.midi_name(old)}->{diag.midi_name(new)}"
            for part, idx, old, new in moves
        )
        print(
            f"  {desc} leaps {before['leaps']}->{after['leaps']} clash {after['clash']} "
            f"Bass {after['bass']} class {after['cls']} match {match}"
        )
        if reasons:
            print("   ", "; ".join(reasons[:6]))

    print("--- prev+source ---")
    for p, i, src, dest, gap in rows:
        if i == 0:
            continue
        prev = voices[p][i - 1]
        lo, hi = RANGES[p]
        prev_m, src_m = int(prev[2]), int(src[2])
        prev_top = {m for _v, m in top_bp(note, times, *leap.half_window(beats, prev[0]), lo, hi, 8)}
        src_top = {m for _v, m in top_bp(note, times, *leap.half_window(beats, src[0]), lo, hi, 8)}
        prev_set = sorted(prev_top | {prev_m, src_m, int(dest[2])})
        src_set = sorted(src_top | {prev_m, src_m, int(dest[2])})
        for pc in prev_set:
            for sc in src_set:
                if pc == prev_m and sc == src_m:
                    continue
                moves = []
                if pc != prev_m:
                    moves.append((p, i - 1, prev_m, pc))
                if sc != src_m:
                    moves.append((p, i, src_m, sc))
                if not moves:
                    continue
                consider("prev+source", moves)
    ps_hits = [h for h in hits if h[0] == "prev+source"]
    print(f"prev_source_gate_hits {len(ps_hits)}")
    for kind, moves, after, details, match, reasons, extra in ps_hits[:50]:
        desc = " ".join(
            f"{PARTS[part]}@{voices[part][idx][0] / 2:g} {diag.midi_name(old)}->{diag.midi_name(new)}"
            for part, idx, old, new in moves
        )
        print(
            f"  {desc} leaps {before['leaps']}->{after['leaps']} clash {after['clash']} "
            f"Bass {after['bass']} class {after['cls']} match {match}"
        )
        if reasons:
            print("   ", "; ".join(reasons[:8]))

    print("--- helper: other part + leap note ---")
    helper_hits_before = len(hits)
    for p, i, src, dest, gap in rows:
        for which, idx, written, slot in (
            ("src", i, int(src[2]), src[0]),
            ("dest", i + 1, int(dest[2]), dest[0]),
        ):
            lo, hi = RANGES[p]
            peak, _pv = bp_peak(note, times, beats, slot, lo, hi)
            leap_cands = sorted({peak, int(src[2]), int(dest[2])} | {
                m for _v, m in top_bp(note, times, *leap.half_window(beats, slot), lo, hi, 6)
            })
            for cand in leap_cands:
                if cand == written:
                    continue
                for hp in range(4):
                    if hp == p:
                        continue
                    hidx, hnote = None, None
                    for j, item in enumerate(voices[hp]):
                        if item[0] <= slot < item[0] + item[1]:
                            hidx, hnote = j, item
                            break
                    if hnote is None:
                        continue
                    hlo, hhi = RANGES[hp]
                    hwritten = int(hnote[2])
                    hslot = hnote[0]
                    htop = [m for _v, m in top_bp(note, times, *leap.half_window(beats, hslot), hlo, hhi, 6)]
                    for hc in htop:
                        if hc == hwritten:
                            continue
                        consider(
                            f"helper-{which}",
                            [(p, idx, written, cand), (hp, hidx, hwritten, hc)],
                        )
    hp_hits = [h for h in hits if h[0].startswith("helper-")]
    print(f"helper_gate_hits {len(hp_hits)}")
    for kind, moves, after, details, match, reasons, extra in hp_hits[:50]:
        desc = " ".join(
            f"{PARTS[part]}@{voices[part][idx][0] / 2:g} {diag.midi_name(old)}->{diag.midi_name(new)}"
            for part, idx, old, new in moves
        )
        print(
            f"  {kind} {desc} leaps {before['leaps']}->{after['leaps']} clash {after['clash']} "
            f"Bass {after['bass']} class {after['cls']} match {match}"
        )
        if reasons:
            print("   ", "; ".join(reasons[:8]))

    print("--- summary ---")
    print(f"all_gate_hits {len(hits)}")
    matches = [h for h in hits if h[4]]
    print(f"match_hits {len(matches)}")
    # unique by move tuple
    seen = set()
    for kind, moves, after, details, match, reasons, extra in matches:
        key = tuple((part, idx, old, new) for part, idx, old, new in moves)
        if key in seen:
            continue
        seen.add(key)
        desc = " ".join(
            f"{PARTS[part]}@{voices[part][idx][0] / 2:g} {diag.midi_name(old)}->{diag.midi_name(new)}"
            for part, idx, old, new in moves
        )
        print(
            f"MATCH {kind} {desc} leaps {after['leaps']} clash {after['clash']} "
            f"Bass {after['bass']} class {after['cls']}"
        )
        for part, slot, old, new, info in details:
            print(
                f"  half {slot / 2:g} pyin {info['half']} "
                f"BP {info['bp_w']:.3f}->{info['bp_n']:.3f} "
                f"CQT {info['cq_w']:.3f}->{info['cq_n']:.3f} "
                f"peak {diag.midi_name(info['peak'])} {info['peak_v']:.3f} "
                f"disagree {info['disagree']}"
            )

    # Also report gate hits that fail only the BP-still-prefers-written test,
    # so the report can say what dropped leaps without matching audio.
    print("--- gate hits that fail match, unique, first 80 ---")
    shown = 0
    seen = set()
    for kind, moves, after, details, match, reasons, extra in hits:
        if match:
            continue
        key = tuple((part, idx, old, new) for part, idx, old, new in moves)
        if key in seen:
            continue
        seen.add(key)
        desc = " ".join(
            f"{PARTS[part]}@{voices[part][idx][0] / 2:g} {diag.midi_name(old)}->{diag.midi_name(new)}"
            for part, idx, old, new in moves
        )
        print(
            f"FAIL {kind} {desc} leaps {after['leaps']} clash {after['clash']} "
            f"Bass {after['bass']} class {after['cls']}"
        )
        print("   ", "; ".join(reasons[:8]))
        shown += 1
        if shown >= 80:
            break
    print(f"fail_unique_shown {shown} fail_unique_total {len(seen)}")


if __name__ == "__main__":
    main()
