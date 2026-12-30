#!/usr/bin/env python3
"""Re-diagnose class misses on the 19:40 half-beat score, then one new repair.

Does not edit the engine. Does not reconvert the MP3. Does not rerun the
model search. Thread cap AUDIO2SHAPENOTE_THREADS=4.

Heard beat = median voiced pyin MIDI in [beat_seconds[i], beat_seconds[i+1]).
Class cover = that pitch class appears in the written chord at the first
half-beat. pyin cache stores MIDI already.

Repair, frozen after the diagnosis counts below and before scoring:
one-slot class-hole fill. When the tracked in-key class is missing at a
half-beat, but the previous AND next half-beats already write that class,
copy the previous MIDI of that class onto one legal part. SATB order,
is_chord, and no new 8-semitone leap are required. Prefer the same part
that held the class on the previous slot; a silent part may take it.
MIDI comes from the neighboring written note, not from a Basic Pitch rank
and not from chroma. This is not tracked-class cover, Viterbi coverage
bonus, strongest-absent class, insert-only chroma, or audio lock.
"""
import json
import os
import sys
from collections import Counter
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("MKL_NUM_THREADS", "4")

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import dev_leap_check as dev
import weak_leap_probe as weak
import explain_chord_probe as chord

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
SR, HOP = 22050, 512
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))
NAMES = "C C# D D# E F F# G G# A A# B".split()
# Gates frozen before measuring.
GATE_FRAMES_FLOOR = 93.0
GATE_FRAMES_HOLD = 94.03
GATE_CLASH = 4.5
GATE_LEAPS = 24
GATE_BASS = 87
GATE_CLASS = 116


def pc_name(pc):
    return NAMES[int(pc) % 12]


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def measure_of(beat, pickup=1.0, meter=4):
    if pickup and beat < pickup:
        return 0
    return int((beat - pickup) // meter) + 1


def pyin_median(midi, t0, t1):
    a = int(round(t0 * SR / HOP))
    b = int(round(t1 * SR / HOP))
    window = midi[max(0, a):max(0, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def bp_window(note, times, t0, t1):
    i, j = np.searchsorted(times, [t0, t1])
    return note[i:max(j, i + 1)].mean(axis=0)


def class_strength(bp):
    strength = np.zeros(12)
    for midi in range(21, 109):
        pc = midi % 12
        val = float(bp[midi - 21])
        if val > strength[pc]:
            strength[pc] = val
    order = np.argsort(strength)[::-1]
    class_rank = {int(pc): i + 1 for i, pc in enumerate(order)}
    midi_rank = {}
    for r, idx in enumerate(np.argsort(bp)[::-1], 1):
        pc = (int(idx) + 21) % 12
        midi_rank.setdefault(pc, r)
    return strength, class_rank, midi_rank, order


def satb_sounding(trial):
    got = [m for m in trial if m is not None]
    return all(a >= b for a, b in zip(got, got[1:]))


def chord_of(trial):
    pcs = {int(m) % 12 for m in trial if m is not None}
    return v2.is_chord(pcs)


def no_new_leap(prev, now, trial, part, nxt=None):
    if prev is not None and prev[part] is not None and trial[part] is not None:
        old = 99 if now[part] is None else abs(now[part] - prev[part])
        new = abs(trial[part] - prev[part])
        if new >= 8 and old < 8:
            return False
    if nxt is not None and nxt[part] is not None and trial[part] is not None:
        old = 99 if now[part] is None else abs(now[part] - nxt[part])
        new = abs(trial[part] - nxt[part])
        if new >= 8 and old < 8:
            return False
    return True


def try_place(now, prev, nxt, part, midi):
    trial = list(now)
    trial[part] = midi
    reasons = []
    if not satb_sounding(trial):
        reasons.append("satb")
    heard = [m for m in trial if m is not None]
    if len(heard) < 2 or not chord_of(trial):
        reasons.append("chord")
    if not no_new_leap(prev, now, trial, part, nxt):
        reasons.append("leap")
    return trial, reasons


def legal_placements(now, prev, nxt, pc, midi_hint=None):
    legal = []
    blocked = []
    for part in range(4):
        lo, hi = RANGES[part]
        options = [m for m in range(lo, hi + 1) if m % 12 == pc]
        if not options:
            blocked.append((part, "range"))
            continue
        if midi_hint is not None and lo <= midi_hint <= hi and midi_hint % 12 == pc:
            midi = midi_hint
        else:
            anchor = now[part] if now[part] is not None else midi_hint
            if anchor is None:
                anchor = (lo + hi) // 2
            midi = min(options, key=lambda m: abs(m - anchor))
        if now[part] is not None and now[part] % 12 == pc:
            continue
        trial, reasons = try_place(now, prev, nxt, part, midi)
        leap = 0 if prev is None or prev[part] is None else abs(midi - prev[part])
        silent = now[part] is None
        row = {"part": part, "midi": midi, "leap": leap, "silent": silent, "reasons": reasons}
        if reasons:
            blocked.append((part, "+".join(sorted(set(reasons)))))
        else:
            legal.append(row)
    return legal, blocked


def written_name(now):
    return " ".join("-" if m is None else f"{pc_name(m)}{m // 12 - 1}" for m in now)


def diagnose(voices, report, pyin_midi, note, times):
    beats = np.asarray(report["beat_seconds"], float)
    pickup = float(report.get("pickup_beats") or 0)
    meter = int(str(report["time_signature"]).split("/")[0])
    scale = {(7 * int(report["sharps"]) + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    rows = []
    for i, t0 in enumerate(beats[:-1]):
        t1 = float(beats[i + 1])
        sung = pyin_median(pyin_midi, float(t0), t1)
        if sung is None:
            continue
        pc = int(round(sung)) % 12
        half = i * 2
        now = sounding(voices, half)
        written = {int(m) % 12 for m in now if m is not None}
        hit = pc in written
        prev = sounding(voices, half - 1) if half else None
        nxt = sounding(voices, half + 1)
        bp_beat = bp_window(note, times, float(t0), t1)
        strength, class_rank, midi_rank, order = class_strength(bp_beat)
        legal, blocked = legal_placements(now, prev, nxt, pc)
        prev_pcs = {int(m) % 12 for m in prev if m is not None} if prev else set()
        nxt_pcs = {int(m) % 12 for m in nxt if m is not None} if nxt else set()
        silent = [p for p, m in enumerate(now) if m is None]
        measure = measure_of(i, pickup, meter)
        hint = None
        if prev:
            for m in prev:
                if m is not None and int(m) % 12 == pc:
                    hint = int(m)
                    break
        legal_hint, _ = legal_placements(now, prev, nxt, pc, midi_hint=hint) if hint else (legal, blocked)
        rows.append({
            "beat": i,
            "slot": half,
            "t0": float(t0),
            "t1": t1,
            "measure": measure,
            "sung": sung,
            "pc": pc,
            "in_key": pc in scale,
            "now": now,
            "written": written,
            "hit": hit,
            "rank": midi_rank.get(pc, 88),
            "class_rank": class_rank.get(pc, 12),
            "strength": float(strength[pc]),
            "legal": legal,
            "legal_hint": legal_hint,
            "blocked": blocked,
            "silent": silent,
            "prev_has": pc in prev_pcs,
            "next_has": pc in nxt_pcs,
            "hole": pc in prev_pcs and pc in nxt_pcs,
            "m23_26": measure in (23, 26),
            "hint": hint,
        })
    return rows


def print_diagnosis(rows):
    heard = len(rows)
    hits = sum(1 for r in rows if r["hit"])
    misses = [r for r in rows if not r["hit"]]
    n = len(misses)
    print(f"SONG class {hits}/{heard} = {100.0 * hits / heard:.1f}%  misses {n}/{heard}")
    ranks = Counter()
    class_ranks = Counter()
    for row in misses:
        r = row["rank"]
        ranks["1-4" if r <= 4 else "5-8" if r <= 8 else "9+"] += 1
        cr = row["class_rank"]
        class_ranks["1-4" if cr <= 4 else "5-8" if cr <= 8 else "9+"] += 1
    print(f"  BP MIDI rank of tracked class (full beat): 1-4 {ranks['1-4']}/{n}  "
          f"5-8 {ranks['5-8']}/{n}  9+ {ranks['9+']}/{n}")
    print(f"  BP class-max rank of tracked class: 1-4 {class_ranks['1-4']}/{n}  "
          f"5-8 {class_ranks['5-8']}/{n}  9+ {class_ranks['9+']}/{n}")
    print(f"  class-max rank 1 (already cover_tracked_class gate): "
          f"{sum(1 for r in misses if r['class_rank'] == 1)}/{n}")
    print(f"  in key: {sum(1 for r in misses if r['in_key'])}/{n}")
    silent = sum(1 for r in misses if r["silent"])
    legal = sum(1 for r in misses if r["legal"])
    fill = sum(1 for r in misses if any(x["silent"] for x in r["legal"]))
    hole = sum(1 for r in misses if r["hole"])
    hole_legal = sum(1 for r in misses if r["hole"] and r["legal_hint"])
    prev_has = sum(1 for r in misses if r["prev_has"])
    next_has = sum(1 for r in misses if r["next_has"])
    m2326 = [r for r in misses if r["m23_26"]]
    print(f"  written part silent at first half-beat: {silent}/{n}")
    print(f"  legal 1-part place (SATB/chord/no new 8st leap): {legal}/{n}  silent fill {fill}/{n}")
    print(f"  previous half-beat already writes tracked class: {prev_has}/{n}")
    print(f"  next half-beat already writes tracked class: {next_has}/{n}")
    print(f"  one-slot hole (prev AND next write tracked class): {hole}/{n}  legal with neighbor MIDI {hole_legal}/{n}")
    print(f"  measures 23 or 26: {len(m2326)}/{n}")
    who = Counter()
    for row in misses:
        if not row["legal"]:
            continue
        best = min(row["legal"], key=lambda x: (not x["silent"], x["leap"], x["part"]))
        who[PARTS[best["part"]]] += 1
    print("  cheapest legal part:", dict(who))
    no_legal = n - legal
    satb = sum(1 for r in misses if not r["legal"] and any("satb" in why for _, why in r["blocked"]))
    leap = sum(1 for r in misses if not r["legal"] and any("leap" in why for _, why in r["blocked"]))
    ch = sum(1 for r in misses if not r["legal"] and any("chord" in why for _, why in r["blocked"]))
    print(f"  no legal part: {no_legal}/{n}  satb involved {satb}  leap {leap}  chord {ch}")

    print("\nMiss detail (beat, measure, t, heard, written, BP MIDI rank, class rank, silent, legal, hole, m23/26):")
    for row in misses:
        legal_s = "-"
        if row["legal"]:
            best = min(row["legal"], key=lambda x: (not x["silent"], x["leap"], x["part"]))
            legal_s = f"{PARTS[best['part']]}->{pc_name(best['midi'])}{best['midi'] // 12 - 1}"
            if best["silent"]:
                legal_s += "(fill)"
        flags = []
        if row["silent"]:
            flags.append("silent")
        if row["hole"]:
            flags.append("hole")
        elif row["prev_has"]:
            flags.append("prev")
        elif row["next_has"]:
            flags.append("next")
        if row["m23_26"]:
            flags.append("m23/26")
        if not row["in_key"]:
            flags.append("offkey")
        print(
            f"  b{row['beat']:3d} m.{row['measure']:<2d} t={row['t0']:.2f}s  "
            f"hear {pc_name(row['pc']):<2s}  page [{written_name(row['now'])}]  "
            f"midi-rank {row['rank']:<2d} class-rank {row['class_rank']}  "
            f"legal {legal_s}  {' '.join(flags) or '-'}",
            flush=True,
        )
    return hits, heard, misses


def repair(voices, beat_seconds, fifths, pyin_midi):
    """Fill a one-slot hole of a tracked class the page already writes on both sides."""
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(voices, slot) for slot in range(end)]
    moved = 0
    fills = 0
    for slot, now in enumerate(grid):
        if all(m is None for m in now):
            continue
        beat = slot // 2
        if beat + 1 >= len(beats):
            continue
        sung = pyin_median(pyin_midi, float(beats[beat]), float(beats[beat + 1]))
        if sung is None:
            continue
        pc = int(round(sung)) % 12
        if pc not in scale:
            continue
        if any(m is not None and int(m) % 12 == pc for m in now):
            continue
        prev = grid[slot - 1] if slot else None
        nxt = grid[slot + 1] if slot + 1 < len(grid) else None
        if prev is None or nxt is None:
            continue
        prev_midis = [int(m) for m in prev if m is not None and int(m) % 12 == pc]
        nxt_has = any(m is not None and int(m) % 12 == pc for m in nxt)
        if not prev_midis or not nxt_has:
            continue
        hint = prev_midis[0]
        same_part = next((p for p, m in enumerate(prev) if m is not None and int(m) % 12 == pc), None)
        legal, _ = legal_placements(now, prev, nxt, pc, midi_hint=hint)
        if not legal:
            continue
        def key(row):
            same = 0 if row["part"] == same_part else 1
            return (not row["silent"], same, row["leap"], row["part"])
        best = min(legal, key=key)
        trial = list(now)
        trial[best["part"]] = best["midi"]
        grid[slot] = trial
        moved += 1
        if best["silent"]:
            fills += 1
    return rebuild_with_fills(voices, grid), moved, fills


def rebuild_with_fills(voices, grid):
    """Rewrite pitches and insert a note when a rest slot gained a pitch."""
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


def decode_current(note, onset, times, fifths, beat_seconds, wav):
    """Current engine from cached activations, without re-running pyin.

    cover_tracked_class and reassign_explained_bass did not move holdout
    hymns (LOOP.md). They stay off this cached hymn path.
    """
    beats = np.asarray(beat_seconds, float)
    edges = list(np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), fifths)
    net, threshold, smooth = v2.load_net(v2.find_model())
    got = v2.decode_slots(v2.predict(net, x), cands, edges, fifths, smooth, threshold)
    voices = v2.notes_to_grid(got, onset, times, beat_seconds, 2, 2)
    voices = v2.share_rhythm(voices, onset, times, beat_seconds, 2)
    voices = v2.hold_wide_baritone(voices)
    voices = v2.give_missing_unison(voices, note, times, beat_seconds, fifths)
    return v2.follow_louder_bass(voices, wav, note, times, beat_seconds, fifths)


def measure_hymns():
    before, after = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = decode_current(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        pyin_midi = np.load(SONG / "dev-cache" / hymn["name"] / "pyin.npz")["midi"]
        fixed, moved, fills = repair(base, report["beat_seconds"], report["sharps"], pyin_midi)
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(
            f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
            f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} clash {b['clash']:.1f}->{a['clash']:.1f} "
            f"leaps {b['leaps']}->{a['leaps']} moved {moved} fills {fills}",
            flush=True,
        )
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(
        f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} "
        f"part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
        f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f}"
    )
    return bm, am


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    cache = np.load(SONG / "v2-cache.npz")
    note, times = cache["note"], cache["times"]
    pyin_midi = np.load(SONG / "passed-studio.pyin.npz")["midi"]
    print(
        f"score notes={len(report['notes'])} engine={report.get('engine')} "
        f"key={report.get('key')} bpm={report.get('bpm')} pickup={report.get('pickup_beats')}",
        flush=True,
    )
    rows = diagnose(voices, report, pyin_midi, note, times)
    hits, heard, misses = print_diagnosis(rows)
    hole_legal = sum(1 for r in misses if r["hole"] and r["legal_hint"])
    print(f"\nREPAIR pre-registered: one-slot class-hole fill. "
          f"Diagnosis says {hole_legal} legal holes on the song.", flush=True)
    print(
        f"GATES frozen: holdout frames >= {GATE_FRAMES_FLOOR} and not below {GATE_FRAMES_HOLD}; "
        f"song clash <= {GATE_CLASH}; real leaps <= {GATE_LEAPS}; "
        f"Bass >= {GATE_BASS}/{heard}; class > {GATE_CLASS}/{heard}"
    )

    if "--diagnose-only" in sys.argv:
        return

    print("\nREPAIR measure: one-slot class-hole fill", flush=True)
    bm, am = measure_hymns()
    fixed, moved, fills = repair(voices, report["beat_seconds"], report["sharps"], pyin_midi)
    b = weak.score_voices(voices, report)
    a = weak.score_voices(fixed, report)
    bb, bh = weak.bass_match(voices, report["beat_seconds"])
    ab, ah = weak.bass_match(fixed, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(voices, report)
    a_cls, _ = chord.class_cover(fixed, report)
    print(
        f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
        f"class {b_cls}/{h_cls}->{a_cls}/{h_cls} bass {bb}/{bh}->{ab}/{ah} "
        f"moved {moved} fills {fills} notes {b['notes']}->{a['notes']}"
    )
    frames_ok = am["frames"] + 1e-9 >= GATE_FRAMES_FLOOR and am["frames"] + 1e-9 >= GATE_FRAMES_HOLD
    clash_ok = a["clash"] <= GATE_CLASH
    leaps_ok = a["leaps"] <= GATE_LEAPS
    bass_ok = ab >= GATE_BASS
    class_ok = a_cls > GATE_CLASS
    keep = frames_ok and clash_ok and leaps_ok and bass_ok and class_ok
    failed = []
    if not frames_ok:
        failed.append(f"frames {am['frames']:.2f}")
    if not clash_ok:
        failed.append(f"clash {a['clash']}")
    if not leaps_ok:
        failed.append(f"leaps {a['leaps']}")
    if not bass_ok:
        failed.append(f"bass {ab}/{ah}")
    if not class_ok:
        failed.append(f"class {a_cls}/{h_cls}")
    print(
        f"GATES holdout_frames {am['frames']:.2f}>={GATE_FRAMES_HOLD} {frames_ok} "
        f"clash {a['clash']}<={GATE_CLASH} {clash_ok} "
        f"leaps {a['leaps']}<={GATE_LEAPS} {leaps_ok} "
        f"bass {ab}/{ah}>={GATE_BASS} {bass_ok} "
        f"class {a_cls}/{h_cls}>{GATE_CLASS} {class_ok}"
    )
    print("VERDICT", "KEEP" if keep else "REJECT", ("gate " + ", ".join(failed)) if failed else "")


if __name__ == "__main__":
    main()
