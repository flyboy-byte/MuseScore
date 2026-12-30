#!/usr/bin/env python3
"""Diagnose remaining sung-G class misses on beats 40 and 126.

Does not edit the engine. Does not reconvert the MP3. Does not ship multif0.
Song pyin is MIDI. Hymn caches go through rank3_cover_probe.load_pyin.
Listen chroma lag is not applied to vocal pitch.

Class is scored at beat-start slot i*2 against the rounded pyin median
class on that beat. A legal rewrite moves one sounding part, or fills the
silent Lead, onto an in-range G, on the downbeat or the offbeat. Every
changed slot must keep high-to-low SATB order and a legal chord. The
rewrite must not create a new real leap. If no one-slot rewrite is legal,
a two-slot rewrite of the same part on both halves of the beat is checked.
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
import dev_leap_check as dev
import weak_leap_probe as weak
import explain_chord_probe as chord
import rank3_cover_probe as rank3

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
NAMES = "C C# D D# E F F# G G# A A# B".split()
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))
LEAD = 1
G_PC = 7
BASE = 36
SR, HOP = 22050, 512
TARGET_BEATS = (40, 126)
GATE_FRAMES = 94.05
GATE_CLASH = 4.5
GATE_LEAPS = 21
GATE_BASS = 87
GATE_CLASS = 117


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


def chord_ok(trial):
    heard = [m for m in trial if m is not None]
    return len(heard) >= 2 and v2.is_chord({int(m) % 12 for m in heard})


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


def beat_window_midi(midi, beats, beat):
    a = int(round(float(beats[beat]) * SR / HOP))
    b = int(round(float(beats[beat + 1]) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    voiced = window[np.isfinite(window)]
    return window, voiced


def beat_median(midi, beats, beat):
    _window, voiced = beat_window_midi(midi, beats, beat)
    if len(voiced) == 0:
        return None
    return float(np.median(voiced))


def note_at(part_notes, slot):
    for i, (su, du, midi_n) in enumerate(part_notes):
        if su <= slot < su + du:
            return i, (su, du, int(midi_n))
    return None, None


def is_leap(prev, dest):
    gap = dest[0] - (prev[0] + prev[1])
    return gap <= 4 and abs(int(dest[2]) - int(prev[2])) >= 8


def part_leaps(notes):
    hits = []
    for prev, dest in zip(notes, notes[1:]):
        if is_leap(prev, dest):
            hits.append((prev[0], dest[0], int(prev[2]), int(dest[2])))
    return hits


def grid_of(voices):
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    return [sounding(voices, slot) for slot in range(end)]


def rebuild_grid(voices, grid):
    """Rewrite existing notes and insert fills on previously silent slots."""
    out = []
    for part in range(4):
        notes = []
        for su, du, midi_n in voices[part]:
            start, cur = su, int(midi_n)
            for slot in range(su, su + du):
                want = int(grid[slot][part]) if slot < len(grid) and grid[slot][part] is not None else cur
                if want != cur:
                    if slot > start:
                        notes.append((start, slot - start, cur))
                    start, cur = slot, want
            notes.append((start, su + du - start, cur))
        covered = set()
        for su, du, _m in notes:
            covered.update(range(su, su + du))
        slot = 0
        while slot < len(grid):
            midi_n = grid[slot][part]
            if midi_n is None or slot in covered:
                slot += 1
                continue
            start = slot
            while slot < len(grid) and grid[slot][part] == midi_n and slot not in covered:
                slot += 1
            notes.append((start, slot - start, int(midi_n)))
        out.append(sorted(notes, key=lambda n: n[0]))
    return out


def apply_changes(voices, changes):
    grid = grid_of(voices)
    for slot, part, pitch in changes:
        while slot >= len(grid):
            grid.append([None, None, None, None])
        grid[slot] = list(grid[slot])
        grid[slot][part] = int(pitch)
    return rebuild_grid(voices, grid), grid


def new_real_leap(before_voices, after_voices, parts):
    for part in parts:
        old = set(part_leaps(before_voices[part]))
        new = set(part_leaps(after_voices[part]))
        created = new - old
        if created:
            return True, created
    return False, set()


def slot_legal(grid, slot):
    now = grid[slot]
    return order_ok(now) and chord_ok(now)


def g_options(part):
    lo, hi = RANGES[part]
    return [m for m in range(lo, hi + 1) if m % 12 == G_PC]


def candidate_parts(now):
    parts = [p for p in range(4) if now[p] is not None]
    if now[LEAD] is None:
        parts.append(LEAD)
    return parts


def describe_fail(now, trial, satb, chord, leap, created):
    reasons = []
    if not satb:
        reasons.append("SATB")
    if not chord:
        reasons.append("chord")
    if leap:
        reasons.append("new leap")
    if not reasons:
        reasons.append("ok")
    extra = ""
    if created:
        extra = " created=" + ",".join(
            f"{midi_name(a)}@{s0}->{midi_name(b)}@{s1}" for s0, s1, a, b in sorted(created)
        )
    return f"{fmt_satb(trial)} [{'+'.join(reasons)}]{extra}"


def try_changes(voices, changes, changed_slots, parts):
    after, grid = apply_changes(voices, changes)
    fails = []
    for slot in changed_slots:
        now = grid[slot]
        satb = order_ok(now)
        ok_chord = chord_ok(now)
        if not satb or not ok_chord:
            fails.append((slot, now, satb, ok_chord))
    leap, created = new_real_leap(voices, after, parts)
    after_leaps = weak.real_leaps(after)
    before_leaps = weak.real_leaps(voices)
    legal = not fails and not leap and after_leaps <= before_leaps
    return {
        "legal": legal,
        "after": after,
        "grid": grid,
        "fails": fails,
        "leap": leap,
        "created": created,
        "leaps_before": before_leaps,
        "leaps_after": after_leaps,
        "g_on_down": None,
    }


def one_slot_rewrites(voices, beat):
    rows = []
    for half, slot in (("downbeat", beat * 2), ("offbeat", beat * 2 + 1)):
        now = sounding(voices, slot)
        for part in candidate_parts(now):
            silent = now[part] is None
            if silent and part != LEAD:
                continue
            if silent and part == LEAD and now[LEAD] is not None:
                continue
            for cand in g_options(part):
                if now[part] is not None and int(now[part]) == cand:
                    continue
                result = try_changes(voices, [(slot, part, cand)], [slot], [part])
                trial = list(now)
                trial[part] = cand
                rows.append({
                    "kind": "one-slot",
                    "half": half,
                    "slot": slot,
                    "part": PARTS[part],
                    "part_i": part,
                    "silent": silent,
                    "from": midi_name(now[part]),
                    "to": midi_name(cand),
                    "cand": cand,
                    "trial": trial,
                    **result,
                })
    return rows


def two_slot_rewrites(voices, beat):
    rows = []
    down = sounding(voices, beat * 2)
    off = sounding(voices, beat * 2 + 1)
    parts = []
    for part in range(4):
        down_sound = down[part] is not None
        off_sound = off[part] is not None
        if down_sound or off_sound or part == LEAD:
            parts.append(part)
    for part in parts:
        if down[part] is None and off[part] is None and part != LEAD:
            continue
        for cand in g_options(part):
            changes = []
            changed_slots = []
            if down[part] != cand:
                changes.append((beat * 2, part, cand))
                changed_slots.append(beat * 2)
            if off[part] != cand:
                changes.append((beat * 2 + 1, part, cand))
                changed_slots.append(beat * 2 + 1)
            if not changes:
                continue
            result = try_changes(voices, changes, changed_slots, [part])
            rows.append({
                "kind": "two-slot",
                "half": "both",
                "slot": beat * 2,
                "part": PARTS[part],
                "part_i": part,
                "silent": down[part] is None and off[part] is None,
                "from": f"{midi_name(down[part])}/{midi_name(off[part])}",
                "to": midi_name(cand),
                "cand": cand,
                "trial_down": [cand if p == part else down[p] for p in range(4)],
                "trial_off": [cand if p == part else off[p] for p in range(4)],
                **result,
            })
    return rows


def whole_note_rewrites(voices, beat):
    """CLASS-32 style: move the whole sounding note that covers a slot."""
    rows = []
    seen = set()
    for half, slot in (("downbeat", beat * 2), ("offbeat", beat * 2 + 1)):
        now = sounding(voices, slot)
        for part in range(4):
            if now[part] is None:
                continue
            idx, note = note_at(voices[part], slot)
            key = (part, idx)
            if key in seen:
                continue
            seen.add(key)
            su, du, old = note
            for cand in g_options(part):
                if cand == old:
                    continue
                changes = [(s, part, cand) for s in range(su, su + du)]
                result = try_changes(voices, changes, list(range(su, su + du)), [part])
                rows.append({
                    "kind": "whole-note",
                    "half": half,
                    "slot": slot,
                    "part": PARTS[part],
                    "part_i": part,
                    "silent": False,
                    "from": midi_name(old),
                    "to": midi_name(cand),
                    "cand": cand,
                    "note": (su, du, old),
                    **result,
                })
    return rows


def load_multif0():
    payload = json.loads((SONG / "multif0-song.json").read_text())
    times = np.asarray(payload["times"], float)
    midis = payload["midis"]
    return times, midis


def multif0_has_g(times, midis, t0, t1):
    hits = []
    frames = 0
    g_frames = 0
    classes = set()
    for t, frame in zip(times, midis):
        if t < t0 or t >= t1:
            continue
        frames += 1
        pcs_here = {int(round(m)) % 12 for m in frame}
        classes.update(pcs_here)
        g_here = [m for m in frame if int(round(m)) % 12 == G_PC]
        if g_here:
            g_frames += 1
            hits.append((float(t), g_here))
    return {
        "frames": frames,
        "g_frames": g_frames,
        "has_g": g_frames > 0,
        "hits": hits,
        "classes": sorted(classes),
    }


def print_ranks(label, ranked, best):
    bits = [f"{NAMES[pc]}:{best[pc]:.3f}#{i}" for i, pc in enumerate(ranked, 1)]
    print(f"  {label} " + " ".join(bits), flush=True)


def diagnose_beat(voices, beats, midi, cqt, ctimes, note, ntimes, mf_times, mf_midis, beat, pickup):
    t0, t1 = float(beats[beat]), float(beats[beat + 1])
    sung = beat_median(midi, beats, beat)
    window, voiced = beat_window_midi(midi, beats, beat)
    pc = None if sung is None else int(round(sung)) % 12
    print(f"\n=== beat {beat} measure {measure_of(beat, pickup)} t {t0:.3f}-{t1:.3f} ===", flush=True)
    if sung is None:
        print("  pyin unvoiced", flush=True)
    else:
        print(
            f"  pyin median {sung:.2f} class {NAMES[pc]} voiced {len(voiced)}/{len(window)} "
            f"min {float(np.min(voiced)):.2f} max {float(np.max(voiced)):.2f}",
            flush=True,
        )
    for slot in (beat * 2, beat * 2 + 1):
        now = sounding(voices, slot)
        half = "downbeat" if slot % 2 == 0 else "offbeat"
        has = pc in pcs(now) if pc is not None else False
        print(
            f"  {half} slot {slot} SATB [{fmt_satb(now)}] classes "
            f"{' '.join(NAMES[c] for c in sorted(pcs(now))) or '-'} sung_in_chord={int(has)} "
            f"chord={int(chord_ok(now))} satb={int(order_ok(now))}",
            flush=True,
        )
        for part in range(4):
            idx, found = note_at(voices[part], slot)
            if found is None:
                print(f"    {PARTS[part]} rest", flush=True)
            else:
                su, du, midi_n = found
                print(
                    f"    {PARTS[part]} {midi_name(midi_n)} note slot {su} dur {du} "
                    f"covers {su}-{su + du - 1}",
                    flush=True,
                )

    mask = (ctimes >= t0) & (ctimes < t1)
    mag = cqt[:, mask].mean(axis=1) if np.any(mask) else np.zeros(cqt.shape[0])
    cqt_ranked, cqt_best = class_loudness(mag, lambda i: BASE + i)
    print_ranks("CQT", cqt_ranked, cqt_best)
    if pc is not None:
        print(
            f"  CQT sung rank {cqt_ranked.index(pc) + 1} loudest {NAMES[cqt_ranked[0]]} "
            f"G rank {cqt_ranked.index(G_PC) + 1} G {cqt_best.get(G_PC, 0.0):.3f}",
            flush=True,
        )

    i, j = np.searchsorted(ntimes, [t0, t1])
    bp = note[i:max(j, i + 1)].mean(axis=0)
    bp_ranked, bp_best = class_loudness(bp, lambda k: 21 + k)
    print_ranks("BP", bp_ranked, bp_best)
    g_midis = [(21 + k, float(bp[k])) for k in range(len(bp)) if (21 + k) % 12 == G_PC]
    g_midis.sort(key=lambda kv: -kv[1])
    print(
        "  BP G MIDI " + " ".join(f"{midi_name(m)}:{v:.3f}" for m, v in g_midis[:6]),
        flush=True,
    )
    if pc is not None:
        print(
            f"  BP sung {bp_best.get(pc, 0.0):.3f} rank {bp_ranked.index(pc) + 1} "
            f"G {bp_best.get(G_PC, 0.0):.3f}",
            flush=True,
        )

    mf = multif0_has_g(mf_times, mf_midis, t0, t1)
    print(
        f"  multif0 frames {mf['frames']} G frames {mf['g_frames']} has_G={int(mf['has_g'])} "
        f"classes {' '.join(NAMES[c] for c in mf['classes']) or '-'}",
        flush=True,
    )
    if mf["hits"]:
        shown = mf["hits"][:8]
        print(
            "  multif0 G hits "
            + "; ".join(f"{t:.3f}:{','.join(str(int(round(m))) for m in gs)}" for t, gs in shown)
            + (" ..." if len(mf["hits"]) > 8 else ""),
            flush=True,
        )

    down = sounding(voices, beat * 2)
    miss = pc is not None and pc not in pcs(down)
    print(f"  class_miss_at_downbeat={int(miss)}", flush=True)

    one = one_slot_rewrites(voices, beat)
    whole = whole_note_rewrites(voices, beat)
    two = two_slot_rewrites(voices, beat)
    legal_one = [r for r in one if r["legal"]]
    legal_whole = [r for r in whole if r["legal"]]
    legal_two = [r for r in two if r["legal"]]

    print("  --- one-slot candidates ---", flush=True)
    for r in one:
        trial = r["trial"]
        print(
            f"  {r['half']} {r['part']} {r['from']}->{r['to']} "
            f"{describe_fail(trial, trial, order_ok(trial), chord_ok(trial), r['leap'], r['created'])} "
            f"leaps {r['leaps_before']}->{r['leaps_after']} legal={int(r['legal'])}",
            flush=True,
        )
    print("  --- whole-note candidates ---", flush=True)
    for r in whole:
        su, du, old = r["note"]
        print(
            f"  {r['part']} {r['from']}->{r['to']} note {su}+{du} "
            f"fails={len(r['fails'])} leap={int(r['leap'])} "
            f"leaps {r['leaps_before']}->{r['leaps_after']} legal={int(r['legal'])}",
            flush=True,
        )
        for slot, now, satb, ok_chord in r["fails"]:
            print(
                f"    slot {slot} [{fmt_satb(now)}] satb={int(satb)} chord={int(ok_chord)}",
                flush=True,
            )
    print("  --- two-slot candidates ---", flush=True)
    for r in two:
        print(
            f"  {r['part']} {r['from']}->{r['to']} "
            f"down[{fmt_satb(r['trial_down'])}] off[{fmt_satb(r['trial_off'])}] "
            f"fails={len(r['fails'])} leap={int(r['leap'])} "
            f"leaps {r['leaps_before']}->{r['leaps_after']} legal={int(r['legal'])}",
            flush=True,
        )
        for slot, now, satb, ok_chord in r["fails"]:
            print(
                f"    slot {slot} [{fmt_satb(now)}] satb={int(satb)} chord={int(ok_chord)}",
                flush=True,
            )

    print(
        f"  legal one-slot {len(legal_one)} whole-note {len(legal_whole)} two-slot {len(legal_two)}",
        flush=True,
    )
    return {
        "beat": beat,
        "miss": miss,
        "sung": sung,
        "pc": pc,
        "legal_one": legal_one,
        "legal_whole": legal_whole,
        "legal_two": legal_two,
        "one": one,
        "whole": whole,
        "two": two,
        "mf": mf,
        "bp_g": bp_best.get(G_PC, 0.0),
        "cqt_g_rank": cqt_ranked.index(G_PC) + 1,
        "cqt_loud": cqt_ranked[0],
    }


def measure_complete_miss(voices, beats, midi, measure, pickup):
    start = int(round(float(pickup))) + (measure - 1) * 4
    rows = []
    complete = True
    for beat in range(start, start + 4):
        sung = beat_median(midi, beats, beat)
        if sung is None:
            rows.append((beat, None, None, False))
            continue
        pc = int(round(sung)) % 12
        down = sounding(voices, beat * 2)
        hit = pc in pcs(down)
        if hit:
            complete = False
        rows.append((beat, sung, pc, hit))
    return complete, rows


def sung_pc_at(midi, beats, beat):
    sung = beat_median(midi, beats, beat)
    if sung is None:
        return None, None
    return int(round(sung)) % 12, sung


def class_cover_midi(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    hit = heard = 0
    for i in range(len(beats) - 1):
        pc, _sung = sung_pc_at(midi, beats, i)
        if pc is None:
            continue
        heard += 1
        now = sounding(voices, i * 2)
        if pc in pcs(now):
            hit += 1
    return hit, heard


def bass_match_midi(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    bass = voices[3]
    heard = hit = 0
    for i in range(len(beats) - 1):
        _pc, sung = sung_pc_at(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        written = next((m for su, du, m in bass if su <= i * 2 < su + du), None)
        if written is not None and abs(written - sung) <= 1.5:
            hit += 1
    return hit, heard


def repair(voices, midi, beat_seconds):
    """Frozen only if diagnosis finds a legal G rewrite. Placeholder until then."""
    return voices, []


def score_if_legal(legal_found):
    if not legal_found:
        print("NO_LEGAL_REWRITE: skip hymn and song scoring", flush=True)
        return
    print("FROZEN repair would be scored here", flush=True)
    before, after = [], []
    hymn_moved = 0
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = rank3.decode_current(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        midi = rank3.load_pyin(SONG / "dev-cache" / hymn["name"] / "pyin.npz", wav)
        fixed, fires = repair(base, midi, report["beat_seconds"])
        hymn_moved += len(fires)
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(
            f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
            f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} clash {b['clash']:.1f}->{a['clash']:.1f} "
            f"leaps {b['leaps']}->{a['leaps']} moved {len(fires)}",
            flush=True,
        )
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(
        f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
        f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f} moved {hymn_moved}",
        flush=True,
    )

    report = json.loads((SONG / "passed-studio.json").read_text())
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    base = chord.voices_from_json(report)
    fixed, fires = repair(base, midi, report["beat_seconds"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = bass_match_midi(base, report["beat_seconds"], midi)
    a_hit, _ = bass_match_midi(fixed, report["beat_seconds"], midi)
    b_cls, h_cls = class_cover_midi(base, report["beat_seconds"], midi)
    a_cls, _ = class_cover_midi(fixed, report["beat_seconds"], midi)
    print(
        f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
        f"Bass {b_hit}/{heard}->{a_hit}/{heard} class {b_cls}/{h_cls}->{a_cls}/{h_cls} "
        f"moved {len(fires)} notes {b['notes']}->{a['notes']}",
        flush=True,
    )
    frames_ok = am["frames"] + 1e-9 >= GATE_FRAMES
    clash_ok = a["clash"] <= GATE_CLASH
    leaps_fall = a["leaps"] < GATE_LEAPS
    bass_ok = a_hit >= GATE_BASS
    class_ok = a_cls >= GATE_CLASS
    class_only = a_cls > b_cls and a["leaps"] == b["leaps"]
    adopt = frames_ok and clash_ok and leaps_fall and bass_ok and class_ok and not class_only
    print(
        f"GATES frames {am['frames']:.2f} clash {a['clash']} leaps {a['leaps']} "
        f"bass {a_hit} class {a_cls} leaps_fall {leaps_fall} class_only {class_only} ADOPT={adopt}",
        flush=True,
    )


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    finite = midi[np.isfinite(midi)]
    print(
        f"song pyin median {float(np.median(finite)):.2f} "
        f"(MIDI if <=80; load_pyin leaves MIDI caches unchanged)",
        flush=True,
    )
    cqt_path = SONG / "vocals-leap.cqt.npz"
    if not cqt_path.exists():
        cqt_path = SONG / "vocals.cqt.npz"
    z = np.load(cqt_path)
    cqt, ctimes = np.abs(z["cqt"]), z["times"]
    cache = np.load(SONG / "v2-cache.npz")
    note, ntimes = cache["note"], cache["times"]
    mf_times, mf_midis = load_multif0()
    pickup = report.get("pickup_beats", 0)
    notes = sum(len(v) for v in voices)
    leaps = weak.real_leaps(voices)
    class_hit, heard = class_cover_midi(voices, report["beat_seconds"], midi)
    bass_hit, _ = bass_match_midi(voices, report["beat_seconds"], midi)
    clash = weak.score_voices(voices, report)["clash"]
    print(
        f"score notes {notes} class {class_hit}/{heard} Bass {bass_hit}/{heard} "
        f"leaps {leaps} clash {clash} cqt {cqt_path.name} pickup {pickup}",
        flush=True,
    )

    rows = []
    for beat in TARGET_BEATS:
        rows.append(
            diagnose_beat(
                voices, beats, midi, cqt, ctimes, note, ntimes, mf_times, mf_midis, beat, pickup
            )
        )

    print("\n=== measures 23 and 26 ===", flush=True)
    for measure in (23, 26):
        complete, mrows = measure_complete_miss(voices, beats, midi, measure, pickup)
        print(f"measure {measure} complete_miss={int(complete)}", flush=True)
        for beat, sung, pc, hit in mrows:
            sung_txt = "unvoiced" if sung is None else f"{sung:.2f}/{NAMES[pc]}"
            down = fmt_satb(sounding(voices, beat * 2))
            off = fmt_satb(sounding(voices, beat * 2 + 1))
            print(
                f"  beat {beat} sung {sung_txt} down[{down}] off[{off}] class_on_downbeat={int(hit)}",
                flush=True,
            )

    still = [r["beat"] for r in rows if r["miss"]]
    legal = any(r["legal_one"] or r["legal_whole"] or r["legal_two"] for r in rows)
    print(
        f"\nSUMMARY still_miss={still} legal_rewrite={int(legal)} "
        f"one={sum(len(r['legal_one']) for r in rows)} "
        f"whole={sum(len(r['legal_whole']) for r in rows)} "
        f"two={sum(len(r['legal_two']) for r in rows)}",
        flush=True,
    )
    score_if_legal(legal)


if __name__ == "__main__":
    main()
