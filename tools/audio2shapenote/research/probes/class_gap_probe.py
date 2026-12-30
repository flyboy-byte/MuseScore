#!/usr/bin/env python3
"""Why the decoder drops a class Basic Pitch already hears, then one repair.

Does not edit the engine. The repair aims at the pyin median class, not the
strongest absent Basic Pitch class. Not doubled-part class repair, not
insert-only chroma cover, not give_missing_unison, not keep-weak heads, not
audio lock.

Diagnosis (34 class-miss beats on passed-studio.json):
1. Rank of the tracked class in Basic Pitch (class-max mean activation).
2. Whether that class was in the Viterbi top-12 candidates at the half-beat.
3. Whether a part was silent (threshold drop) so the class vanished.
4. Whether inserting the tracked class is blocked by SATB, chord, or a new
   leap, and which part could take it.
5. Whether the written classes are a subset of BP's strong classes (the page
   is a different chord that BP also supports).

Repair, frozen after those counts: tracked-class cover. On a half-beat whose
pyin median class is missing from the written chord, in key, and among BP's
top-8 MIDI bins on the full beat, give that class to one part. Prefer filling
a silent part; otherwise replace the cheapest legal part. MIDI is the
strongest BP bin of that class inside the part range. SATB order, a remaining
chord, and no new sixth-or-wider leap are required. Fully silent slots stay
rests.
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
BP_RANK = 8  # MIDI rank of the best bin of the tracked class; top-8 is 141/148
THRESHOLD = 0.1
NAMES = "C C# D D# E F F# G G# A A# B".split()


def pc_name(pc):
    return NAMES[int(pc) % 12]


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def slot_times(beat_seconds):
    beats = np.asarray(beat_seconds, float)
    return np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)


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
    """Rank pitch classes by max MIDI activation, and by best MIDI rank."""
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


def no_new_leap(prev, now, trial, part):
    if prev is None or prev[part] is None:
        return True
    if trial[part] is None:
        return True
    old = 99 if now[part] is None else abs(now[part] - prev[part])
    new = abs(trial[part] - prev[part])
    return not (new >= 8 and old < 8)


def decode_heads(note, onset, times, fifths):
    edges = list(np.arange(0, times[-1], v2.SLOT))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), fifths)
    net, threshold, smooth = v2.load_net(v2.find_model())
    prob = v2.predict(net, x).reshape(-1, v2.TOP, 4)
    weights = {**v2.WEIGHTS, "move": smooth, "leap": v2.WEIGHTS["leap"]}
    path = v2.viterbi(prob, cands, fifths, weights)
    sure = np.array([[prob[k, list(cands[k]).index(path[k, i]), i] for i in range(4)]
                     for k in range(len(path))])
    path, sure = v2.break_triples(path, sure, cands, prob, fifths)
    return np.asarray(edges), cands, path, sure, float(threshold)


def vit_index(edges, t):
    k = int(np.searchsorted(edges, t, side="right") - 1)
    return max(0, min(len(edges) - 2, k))


def tracked_midis(bp, pc, lo, hi):
    options = []
    for midi in range(lo, hi + 1):
        if midi % 12 != pc:
            continue
        if not 21 <= midi <= 108:
            continue
        options.append((float(bp[midi - 21]), midi))
    options.sort(reverse=True)
    return options


def try_place(now, prev, nxt, part, midi):
    trial = list(now)
    trial[part] = midi
    reasons = []
    if not satb_sounding(trial):
        reasons.append("satb")
    if not chord_of(trial):
        reasons.append("chord")
    if not no_new_leap(prev, now, trial, part):
        reasons.append("leap")
    if nxt is not None and nxt[part] is not None and trial[part] is not None:
        old = 99 if now[part] is None else abs(now[part] - nxt[part])
        new = abs(trial[part] - nxt[part])
        if new >= 8 and old < 8:
            reasons.append("leap")
    return trial, reasons


def legal_placements(now, prev, nxt, bp, pc):
    legal = []
    blocked = []
    for part in range(4):
        options = tracked_midis(bp, pc, *RANGES[part])
        if not options or options[0][0] <= 0.0:
            blocked.append((part, "range"))
            continue
        midi = options[0][1]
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


def heard_class_rows(voices, report, pyin_midi, note, times):
    beats = np.asarray(report["beat_seconds"], float)
    at = slot_times(beats)
    rows = []
    for i, t0 in enumerate(beats[:-1]):
        t1 = float(beats[i + 1])
        sung = pyin_median(pyin_midi, t0, t1)
        if sung is None:
            continue
        pc = int(round(sung)) % 12
        half = i * 2
        now = sounding(voices, half)
        written = {int(m) % 12 for m in now if m is not None}
        hit = pc in written
        t_half0 = float(at[min(half, len(at) - 1)])
        t_half1 = float(at[min(half + 1, len(at) - 1)])
        bp_half = bp_window(note, times, t_half0, t_half1)
        bp_beat = bp_window(note, times, float(t0), t1)
        strength, class_rank, midi_rank, order = class_strength(bp_beat)
        rows.append({
            "beat": i,
            "slot": half,
            "t0": float(t0),
            "t1": t1,
            "t_half0": t_half0,
            "t_half1": t_half1,
            "sung": sung,
            "pc": pc,
            "now": now,
            "written": written,
            "hit": hit,
            "bp": bp_half,
            "bp_beat": bp_beat,
            "strength": strength,
            "rank": midi_rank.get(pc, 88),
            "class_rank": class_rank.get(pc, 12),
            "order": order,
        })
    return rows


def diagnose_miss(row, voices, edges, cands, path, sure, threshold, at):
    half = row["slot"]
    now = row["now"]
    pc = row["pc"]
    bp = row["bp"]
    prev = sounding(voices, half - 1) if half else None
    nxt = sounding(voices, half + 1)
    mid = 0.5 * (row["t_half0"] + row["t_half1"])
    k = vit_index(edges, mid)
    cand_pcs = {int(m) % 12 for m in cands[k]}
    path_pcs = {int(m) % 12 for m in path[k]}
    kept = [int(path[k, p]) if sure[k, p] >= threshold else None for p in range(4)]
    kept_pcs = {m % 12 for m in kept if m is not None}
    dropped = [p for p in range(4) if sure[k, p] < threshold]
    dropped_tracked = any(
        sure[k, p] < threshold and int(path[k, p]) % 12 == pc for p in range(4)
    )
    silent_written = [p for p, m in enumerate(now) if m is None]
    legal, blocked = legal_placements(now, prev, nxt, bp, pc)
    top8 = np.argsort(row["bp_beat"])[::-1][:8]
    strong_set = {(int(idx) + 21) % 12 for idx in top8}
    written_subset = bool(row["written"]) and row["written"] <= strong_set
    different_chord = written_subset and pc in strong_set and pc not in row["written"]
    block_reasons = Counter(reason for _, reason in blocked)
    return {
        **row,
        "vit_k": k,
        "in_cands": pc in cand_pcs,
        "in_path": pc in path_pcs,
        "in_kept": pc in kept_pcs,
        "dropped_parts": dropped,
        "dropped_tracked": dropped_tracked,
        "silent_written": silent_written,
        "legal": legal,
        "blocked": blocked,
        "block_reasons": block_reasons,
        "strong": strong_set,
        "written_subset": written_subset,
        "different_chord": different_chord,
        "kept": kept,
        "path": [int(x) for x in path[k]],
        "sure": [float(sure[k, p]) for p in range(4)],
    }


def print_diagnosis(misses, heard):
    n = len(misses)
    print(f"CLASS misses {n}/{heard}")
    ranks = Counter()
    class_ranks = Counter()
    for row in misses:
        r = row["rank"]
        if r <= 4:
            ranks["1-4"] += 1
        elif r <= 8:
            ranks["5-8"] += 1
        else:
            ranks["9+"] += 1
        cr = row["class_rank"]
        if cr <= 4:
            class_ranks["1-4"] += 1
        elif cr <= 8:
            class_ranks["5-8"] += 1
        else:
            class_ranks["9+"] += 1
    print(f"  BP MIDI rank of tracked class (full beat): 1-4 {ranks['1-4']}/{n}  "
          f"5-8 {ranks['5-8']}/{n}  9+ {ranks['9+']}/{n}")
    print(f"  BP class-max rank of tracked class: 1-4 {class_ranks['1-4']}/{n}  "
          f"5-8 {class_ranks['5-8']}/{n}  9+ {class_ranks['9+']}/{n}")
    in_cands = sum(r["in_cands"] for r in misses)
    in_path = sum(r["in_path"] for r in misses)
    in_kept = sum(r["in_kept"] for r in misses)
    print(f"  in Viterbi top-12 cands: {in_cands}/{n}")
    print(f"  in Viterbi chosen path: {in_path}/{n}")
    print(f"  in surviving heads (sure>={THRESHOLD}): {in_kept}/{n}")
    silent = sum(1 for r in misses if r["silent_written"])
    thresh = sum(1 for r in misses if r["dropped_parts"])
    dropped_tracked = sum(1 for r in misses if r["dropped_tracked"])
    print(f"  written part silent at half-beat: {silent}/{n}")
    print(f"  any Viterbi head below threshold: {thresh}/{n}")
    print(f"  threshold dropped a head that had the tracked class: {dropped_tracked}/{n}")
    can = sum(1 for r in misses if r["legal"])
    fill = sum(1 for r in misses if any(x["silent"] for x in r["legal"]))
    print(f"  legal 1-part tracked-class place: {can}/{n}  (silent fill {fill}/{n})")
    reasons = Counter()
    for row in misses:
        if row["legal"]:
            continue
        for _, reason in row["blocked"]:
            reasons[reason] += 1
    print("  blocks on illegal parts:", dict(reasons))
    only_chord = sum(
        1 for r in misses
        if not r["legal"] and all(reason == "chord" or reason.endswith("chord")
                                  or "chord" in reason.split("+")
                                  for _, reason in r["blocked"])
        and r["blocked"]
    )
    chord_blocks = sum(1 for r in misses if not r["legal"] and any(
        "chord" in reason for _, reason in r["blocked"]))
    satb_blocks = sum(1 for r in misses if not r["legal"] and any(
        "satb" in reason for _, reason in r["blocked"]))
    leap_blocks = sum(1 for r in misses if not r["legal"] and any(
        "leap" in reason for _, reason in r["blocked"]))
    print(f"  misses with no legal part: {n - can}/{n}  "
          f"chord involved {chord_blocks}  satb {satb_blocks}  leap {leap_blocks}")
    who = Counter()
    for row in misses:
        if not row["legal"]:
            continue
        best = min(row["legal"], key=lambda x: (not x["silent"], x["leap"], x["part"]))
        who[PARTS[best["part"]]] += 1
    print("  cheapest legal part:", dict(who))
    subset = sum(1 for r in misses if r["written_subset"])
    diff = sum(1 for r in misses if r["different_chord"])
    print(f"  written classes subset of BP top-8 MIDI classes: {subset}/{n}")
    print(f"  page is a different BP-supported chord (written <= top-8, tracked in top-8): {diff}/{n}")

    print("\nMiss detail (beat, t, sung, written, BP rank, cands/path/kept, silent, legal part, page-vs-BP):")
    for row in misses:
        written = " ".join("-" if m is None else f"{pc_name(m)}{m // 12 - 1}" for m in row["now"])
        legal = "-"
        if row["legal"]:
            best = min(row["legal"], key=lambda x: (not x["silent"], x["leap"], x["part"]))
            legal = f"{PARTS[best['part']]}->{pc_name(best['midi'])}{best['midi'] // 12 - 1}"
            if best["silent"]:
                legal += "(fill)"
        blocks = ",".join(f"{PARTS[p][:1]}:{why}" for p, why in row["blocked"]) or "-"
        flags = []
        flags.append("cands" if row["in_cands"] else "no-cands")
        flags.append("path" if row["in_path"] else "no-path")
        flags.append("kept" if row["in_kept"] else "dropped" if row["dropped_tracked"] else "unkept")
        if row["silent_written"]:
            flags.append("silent")
        if row["different_chord"]:
            flags.append("other-chord")
        print(
            f"  b{row['beat']:3d} t={row['t0']:.2f}s  hear {pc_name(row['pc'])}  "
            f"page [{written}]  rank {row['rank']}  "
            f"{'/'.join(flags)}  legal {legal}  block {blocks}",
            flush=True,
        )


def repair(voices, note, times, beat_seconds, fifths, pyin_midi):
    """Give the tracked pyin class to one part when BP already ranks it top-4."""
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    at = slot_times(beats)
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(voices, slot) for slot in range(end)]
    moved = 0
    fills = 0
    for slot, now in enumerate(grid):
        if all(m is None for m in now):
            continue
        t0 = float(at[min(slot, len(at) - 1)])
        t1 = float(at[min(slot + 1, len(at) - 1)])
        beat = slot // 2
        if beat + 1 >= len(beats):
            continue
        sung = pyin_median(pyin_midi, float(beats[beat]), float(beats[beat + 1]))
        if sung is None:
            continue
        pc = int(round(sung)) % 12
        if pc not in scale:
            continue
        present = {int(m) % 12 for m in now if m is not None}
        if pc in present:
            continue
        bp_beat = bp_window(note, times, float(beats[beat]), float(beats[beat + 1]))
        _, _, midi_rank, _ = class_strength(bp_beat)
        if midi_rank.get(pc, 99) > BP_RANK:
            continue
        bp = bp_window(note, times, t0, t1)
        prev = grid[slot - 1] if slot else None
        nxt = grid[slot + 1] if slot + 1 < len(grid) else None
        legal, _ = legal_placements(now, prev, nxt, bp, pc)
        if not legal:
            continue
        best = min(legal, key=lambda x: (not x["silent"], x["leap"], x["part"]))
        trial = list(now)
        trial[best["part"]] = best["midi"]
        grid[slot] = trial
        moved += 1
        if best["silent"]:
            fills += 1
    return chord.rebuild(voices, grid), moved, fills


def load_hymn_pyin(name):
    path = SONG / "dev-cache" / name / "pyin.npz"
    return np.load(path)["midi"]


def measure_hymns():
    before, after = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = chord.decode_cached(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        pyin_midi = load_hymn_pyin(hymn["name"])
        fixed, moved, fills = repair(
            base, note, times, report["beat_seconds"], report["sharps"], pyin_midi)
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(
            f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
            f"part {b['part_f1']:.1f}->{a['part_f1']:.1f} clash {b['clash']:.1f}->{a['clash']:.1f} "
            f"leaps {b['leaps']}->{a['leaps']} moved {moved} fills {fills}",
            flush=True,
        )
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(
        f"HOLDOUT frames {bm['frames']:.1f}->{am['frames']:.1f} "
        f"part {bm['part_f1']:.1f}->{am['part_f1']:.1f} "
        f"clash {bm['clash']:.1f}->{am['clash']:.1f} leaps {bm['leaps']:.1f}->{am['leaps']:.1f}"
    )
    return bm, am


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    cache = np.load(SONG / "v2-cache.npz")
    note, onset, times = cache["note"], cache["onset"], cache["times"]
    pyin_midi = np.load(SONG / "passed-studio.pyin.npz")["midi"]
    print("decode Viterbi heads on v2-cache.npz", flush=True)
    edges, cands, path, sure, threshold = decode_heads(note, onset, times, report["sharps"])
    at = slot_times(report["beat_seconds"])
    rows = heard_class_rows(voices, report, pyin_midi, note, times)
    heard = len(rows)
    hits = sum(1 for r in rows if r["hit"])
    misses = [diagnose_miss(r, voices, edges, cands, path, sure, threshold, at)
              for r in rows if not r["hit"]]
    print(f"SONG class {hits}/{heard} misses {len(misses)}")
    print_diagnosis(misses, heard)

    if "--diagnose-only" in sys.argv:
        return

    print("\nREPAIR: tracked-class cover (pyin class, BP MIDI rank<=8, 1 part)", flush=True)
    bm, am = measure_hymns()
    fixed, moved, fills = repair(
        voices, note, times, report["beat_seconds"], report["sharps"], pyin_midi)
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
    frames_ok = am["frames"] + 1e-9 >= 93.7
    clash_ok = a["clash"] <= 4.5
    leaps_ok = a["leaps"] <= 63
    bass_ok = ab >= 85
    class_ok = a_cls > 114
    keep = frames_ok and clash_ok and leaps_ok and bass_ok and class_ok
    print(
        f"GATES holdout_frames {am['frames']:.1f}>=93.7 {frames_ok} "
        f"clash {a['clash']}<=4.5 {clash_ok} "
        f"leaps {a['leaps']}<=63 {leaps_ok} "
        f"bass {ab}/148>=85 {bass_ok} "
        f"class {a_cls}/148>114 {class_ok}"
    )
    print("VERDICT", "KEEP" if keep else "REJECT")


if __name__ == "__main__":
    main()
