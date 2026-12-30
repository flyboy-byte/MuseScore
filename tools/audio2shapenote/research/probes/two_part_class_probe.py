#!/usr/bin/env python3
"""Diagnose remaining class-miss beats, then one frozen two-part rewrite.

Does not edit the engine. Does not reconvert the MP3. Does not rerun the
model search. Thread cap AUDIO2SHAPENOTE_THREADS=4.

Decoder path copied from rank3_cover_probe.decode_current. Do not use
explain_chord_probe.decode_cached.

Repair, frozen after the diagnosis counts and before scoring:
two-part rewrite on a class-miss beat. When the sung class is in key,
missing from the written chord, and no legal 1-part place exists OR the
only 1-part places would create a new leap of a sixth or wider, try moving
two sounding parts so the sung class enters, the chord stays legal in the
key, SATB order holds, and neither part takes a new leap of a sixth or
wider. Do not move Bass off a pitch that already matches the tracked bass
within 1.5 semitones. Apply only on the first half-beat of the heard beat,
and only if the same rewrite is legal on the second half-beat or the
second half-beat already contains the class.

This is not a tracked-class cover, not a hole fill, and not a threshold
retune of a rejected probe.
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

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
SR, HOP = 22050, 512
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))
NAMES = "C C# D D# E F F# G G# A A# B".split()
# Gates frozen before measuring.
GATE_FRAMES_HOLD = 94.03
GATE_CLASH = 4.5
GATE_LEAPS = 24
GATE_BASS = 87
GATE_CLASS = 116


def decode_current(note, onset, times, fifths, beat_seconds, wav):
    """Current engine from cached activations. Copied from rank3_cover_probe."""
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
    voices = v2.follow_louder_bass(voices, wav, note, times, beat_seconds, fifths)
    voices = v2.cover_tracked_class(voices, wav, note, times, beat_seconds, fifths)
    voices = v2.reassign_explained_bass(voices, wav, note, times, beat_seconds, fifths)
    return voices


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
    return strength, class_rank, midi_rank


def satb_sounding(trial):
    got = [m for m in trial if m is not None]
    return all(a >= b for a, b in zip(got, got[1:]))


def chord_of(trial):
    pcs = {int(m) % 12 for m in trial if m is not None}
    return v2.is_chord(pcs)


def in_key_chord(trial, scale):
    heard = [int(m) for m in trial if m is not None]
    if len(heard) < 2:
        return False
    if any((m % 12) not in scale for m in heard):
        return False
    return v2.is_chord({m % 12 for m in heard})


def new_leap(prev, now, trial, part, nxt=None):
    if prev is not None and prev[part] is not None and trial[part] is not None:
        old = 99 if now[part] is None else abs(now[part] - prev[part])
        new = abs(trial[part] - prev[part])
        if new >= 8 and old < 8:
            return True
    if nxt is not None and nxt[part] is not None and trial[part] is not None:
        old = 99 if now[part] is None else abs(now[part] - nxt[part])
        new = abs(trial[part] - nxt[part])
        if new >= 8 and old < 8:
            return True
    return False


def written_name(now):
    return " ".join("-" if m is None else f"{pc_name(m)}{m // 12 - 1}" for m in now)


def one_part_options(now, prev, nxt, pc):
    """Every 1-part placement of pc, with SATB/chord/leap flags."""
    rows = []
    for part in range(4):
        lo, hi = RANGES[part]
        options = [m for m in range(lo, hi + 1) if m % 12 == pc]
        if not options:
            continue
        if now[part] is not None and now[part] % 12 == pc:
            continue
        for midi in options:
            trial = list(now)
            trial[part] = midi
            heard = [m for m in trial if m is not None]
            satb = satb_sounding(trial)
            chord_ok = len(heard) >= 2 and chord_of(trial)
            leap = new_leap(prev, now, trial, part, nxt)
            rows.append({
                "part": part,
                "midi": midi,
                "satb": satb,
                "chord": chord_ok,
                "leap": leap,
                "legal": satb and chord_ok and not leap,
                "silent": now[part] is None,
            })
    return rows


def bass_locked(now, sung_midi):
    if now[3] is None or sung_midi is None:
        return False
    return abs(now[3] - sung_midi) <= 1.5


def two_part_rewrites(now, prev, nxt, pc, scale, sung_midi):
    """Legal two-sounding-part rewrites that put pc into the chord."""
    sounding_parts = [p for p in range(4) if now[p] is not None]
    found = []
    locked = bass_locked(now, sung_midi)
    for i, p in enumerate(sounding_parts):
        for q in sounding_parts[i + 1:]:
            for class_part, other in ((p, q), (q, p)):
                lo_c, hi_c = RANGES[class_part]
                class_opts = [m for m in range(lo_c, hi_c + 1) if m % 12 == pc]
                lo_o, hi_o = RANGES[other]
                other_opts = [m for m in range(lo_o, hi_o + 1) if (m % 12) in scale]
                for class_midi in class_opts:
                    for other_midi in other_opts:
                        trial = list(now)
                        trial[class_part] = class_midi
                        trial[other] = other_midi
                        if trial[class_part] == now[class_part] or trial[other] == now[other]:
                            continue
                        if locked and (class_part == 3 or other == 3):
                            continue
                        if not satb_sounding(trial):
                            continue
                        if not in_key_chord(trial, scale):
                            continue
                        if not any(m is not None and int(m) % 12 == pc for m in trial):
                            continue
                        if new_leap(prev, now, trial, class_part, nxt):
                            continue
                        if new_leap(prev, now, trial, other, nxt):
                            continue
                        move = abs(class_midi - now[class_part]) + abs(other_midi - now[other])
                        found.append({
                            "parts": (class_part, other),
                            "midis": (class_midi, other_midi),
                            "move": move,
                            "trial": trial,
                        })
    found.sort(key=lambda r: (r["move"], r["parts"], r["midis"]))
    return found


def apply_same_rewrite(now, rewrite):
    trial = list(now)
    p, q = rewrite["parts"]
    mp, mq = rewrite["midis"]
    trial[p] = mp
    trial[q] = mq
    return trial


def rewrite_legal_on(now, prev, nxt, rewrite, pc, scale, sung_midi):
    if now is None or any(now[p] is None for p in rewrite["parts"]):
        return False
    trial = apply_same_rewrite(now, rewrite)
    if trial == list(now):
        return any(m is not None and int(m) % 12 == pc for m in now)
    if bass_locked(now, sung_midi) and 3 in rewrite["parts"] and trial[3] != now[3]:
        return False
    if not satb_sounding(trial):
        return False
    if not in_key_chord(trial, scale):
        return False
    if not any(m is not None and int(m) % 12 == pc for m in trial):
        return False
    for part in rewrite["parts"]:
        if new_leap(prev, now, trial, part, nxt):
            return False
    return True


def trigger_two_part(now, prev, nxt, pc, scale):
    if pc not in scale:
        return False
    if any(m is not None and int(m) % 12 == pc for m in now):
        return False
    opts = one_part_options(now, prev, nxt, pc)
    legal = [r for r in opts if r["legal"]]
    chord_satb = [r for r in opts if r["satb"] and r["chord"]]
    no_legal = not legal
    only_leap = bool(chord_satb) and all(r["leap"] for r in chord_satb) and not legal
    return no_legal or only_leap


def choose_rewrite(now, prev, nxt, second, third, pc, scale, sung):
    if not trigger_two_part(now, prev, nxt, pc, scale):
        return None, None
    second_has = any(m is not None and int(m) % 12 == pc for m in second if m is not None)
    for cand in two_part_rewrites(now, prev, nxt, pc, scale, sung):
        if second_has:
            return cand, "second-has-class"
        first_after = apply_same_rewrite(now, cand)
        if rewrite_legal_on(second, first_after, third, cand, pc, scale, sung):
            return cand, "same-rewrite"
    return None, "second-blocked" if two_part_rewrites(now, prev, nxt, pc, scale, sung) else "no-two-part"


def diagnose(voices, report, pyin_midi, note, times):
    beats = np.asarray(report["beat_seconds"], float)
    pickup = float(report.get("pickup_beats") or 0)
    meter = int(str(report["time_signature"]).split("/")[0])
    fifths = int(report["sharps"])
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    end = max((su + du for part in voices for su, du, _ in part), default=0)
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
        second = sounding(voices, half + 1)
        third = sounding(voices, half + 2) if half + 2 < end + 1 else [None, None, None, None]
        bp_beat = bp_window(note, times, float(t0), t1)
        strength, class_rank, midi_rank = class_strength(bp_beat)
        opts = one_part_options(now, prev, nxt, pc)
        legal = [r for r in opts if r["legal"]]
        chord_satb = [r for r in opts if r["satb"] and r["chord"]]
        leap_only = [r for r in chord_satb if r["leap"]]
        silent = [p for p, m in enumerate(now) if m is None]
        prev_pcs = {int(m) % 12 for m in prev if m is not None} if prev else set()
        nxt_pcs = {int(m) % 12 for m in nxt if m is not None} if nxt else set()
        second_has = pc in {int(m) % 12 for m in second if m is not None}
        chosen, reason = (None, None)
        rewrites = []
        fire_ok = False
        if (not hit) and pc in scale:
            chosen, reason = choose_rewrite(now, prev, nxt, second, third, pc, scale, sung)
            rewrites = two_part_rewrites(now, prev, nxt, pc, scale, sung) if trigger_two_part(now, prev, nxt, pc, scale) else []
            fire_ok = chosen is not None
        rows.append({
            "beat": i,
            "slot": half,
            "t0": float(t0),
            "measure": measure_of(i, pickup, meter),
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
            "chord_satb": chord_satb,
            "leap_only": leap_only,
            "silent": silent,
            "prev_has": pc in prev_pcs,
            "next_has": pc in nxt_pcs,
            "hole": pc in prev_pcs and pc in nxt_pcs,
            "second_has": second_has,
            "rewrites": rewrites,
            "fire_ok": fire_ok,
            "chosen": chosen,
            "second_reason": reason,
            "bass_lock": bass_locked(now, sung),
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
    print(f"  class-max rank 1: {sum(1 for r in misses if r['class_rank'] == 1)}/{n}")
    print(f"  in key: {sum(1 for r in misses if r['in_key'])}/{n}")
    print(f"  off key: {sum(1 for r in misses if not r['in_key'])}/{n}")
    silent = sum(1 for r in misses if r["silent"])
    legal = sum(1 for r in misses if r["legal"])
    fill = sum(1 for r in misses if any(x["silent"] for x in r["legal"]))
    print(f"  written part silent at first half-beat: {silent}/{n}")
    print(f"  legal 1-part place (SATB/chord/no new 8st leap): {legal}/{n}  silent fill {fill}/{n}")
    print(f"  1-part SATB+chord exists: {sum(1 for r in misses if r['chord_satb'])}/{n}")
    print(f"  1-part SATB+chord only with a new leap: "
          f"{sum(1 for r in misses if r['leap_only'] and not r['legal'])}/{n}")
    print(f"  no 1-part SATB+chord: {sum(1 for r in misses if not r['chord_satb'])}/{n}")
    print(f"  previous half-beat already writes tracked class: {sum(1 for r in misses if r['prev_has'])}/{n}")
    print(f"  next half-beat already writes tracked class: {sum(1 for r in misses if r['next_has'])}/{n}")
    print(f"  one-slot hole (prev AND next write tracked class): {sum(1 for r in misses if r['hole'])}/{n}")
    print(f"  second half-beat already writes tracked class: {sum(1 for r in misses if r['second_has'])}/{n}")
    in_key_miss = [r for r in misses if r["in_key"]]
    trigger = [r for r in in_key_miss if (not r["legal"])]
    print(f"  in-key miss with no legal 1-part: {len(trigger)}/{n}")
    print(f"  two-part rewrite exists on those: {sum(1 for r in trigger if r['rewrites'])}/{len(trigger) if trigger else 0}")
    print(f"  two-part rewrite fires (second-half gate): {sum(1 for r in misses if r['fire_ok'])}/{n}")
    print(f"  Bass locked to tracked pitch on miss: {sum(1 for r in misses if r['bass_lock'])}/{n}")

    print("\nMiss detail:")
    for row in misses:
        flags = []
        if row["silent"]:
            flags.append("silent")
        if row["hole"]:
            flags.append("hole")
        elif row["prev_has"]:
            flags.append("prev")
        elif row["next_has"]:
            flags.append("next")
        if row["second_has"]:
            flags.append("2nd-has")
        if not row["in_key"]:
            flags.append("offkey")
        if row["legal"]:
            best = min(row["legal"], key=lambda x: (not x["silent"], abs(x["midi"] - (row["now"][x["part"]] or x["midi"])), x["part"]))
            legal_s = f"{PARTS[best['part']]}->{pc_name(best['midi'])}{best['midi'] // 12 - 1}"
        else:
            legal_s = "-"
        two = "-"
        if row["fire_ok"] and row["chosen"]:
            p, q = row["chosen"]["parts"]
            mp, mq = row["chosen"]["midis"]
            two = (f"{PARTS[p]}->{pc_name(mp)}{mp // 12 - 1} "
                   f"{PARTS[q]}->{pc_name(mq)}{mq // 12 - 1} {row['second_reason']}")
        elif row["rewrites"]:
            two = f"blocked:{row['second_reason']} n={len(row['rewrites'])}"
        elif row["in_key"] and not row["legal"]:
            two = "no-two-part"
        print(
            f"  b{row['beat']:3d} m.{row['measure']:<2d} t={row['t0']:.2f}s  "
            f"hear {pc_name(row['pc']):<2s}  page [{written_name(row['now'])}]  "
            f"midi-rank {row['rank']:<2d} class-rank {row['class_rank']}  "
            f"legal {legal_s}  two {two}  {' '.join(flags) or '-'}",
            flush=True,
        )
    return hits, heard, misses


def rebuild(voices, grid):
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


def repair(voices, beat_seconds, fifths, pyin_midi):
    """Frozen two-part rewrite. First half-beat only."""
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(voices, slot) for slot in range(end)]
    moved = 0
    fires = []
    for i, t0 in enumerate(beats[:-1]):
        sung = pyin_median(pyin_midi, float(t0), float(beats[i + 1]))
        if sung is None:
            continue
        pc = int(round(sung)) % 12
        half = i * 2
        if half >= len(grid):
            break
        now = list(grid[half])
        prev = grid[half - 1] if half else None
        nxt = grid[half + 1] if half + 1 < len(grid) else [None, None, None, None]
        second = nxt
        third = grid[half + 2] if half + 2 < len(grid) else [None, None, None, None]
        chosen, reason = choose_rewrite(now, prev, nxt, second, third, pc, scale, sung)
        if chosen is None:
            continue
        grid[half] = apply_same_rewrite(now, chosen)
        moved += 1
        fires.append((i, chosen, reason))
    return rebuild(voices, grid), moved, fires


def voices_equal(a, b):
    if len(a) != len(b):
        return False
    for pa, pb in zip(a, b):
        if [(int(s), int(d), int(m)) for s, d, m in pa] != [(int(s), int(d), int(m)) for s, d, m in pb]:
            return False
    return True


def reproduce_song():
    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    json_voices = chord.voices_from_json(report)
    decoded = decode_current(
        cache["note"], cache["onset"], cache["times"],
        report["sharps"], report["beat_seconds"], SONG / "vocals.wav",
    )
    b = weak.score_voices(json_voices, report)
    d = weak.score_voices(decoded, report)
    b_hit, heard = weak.bass_match(json_voices, report["beat_seconds"])
    d_hit, _ = weak.bass_match(decoded, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(json_voices, report)
    d_cls, _ = chord.class_cover(decoded, report)
    same = voices_equal(json_voices, decoded)
    print(
        f"REPRODUCE json clash {b['clash']} leaps {b['leaps']} Bass {b_hit}/{heard} "
        f"class {b_cls}/{h_cls} notes {b['notes']}",
        flush=True,
    )
    print(
        f"REPRODUCE decode clash {d['clash']} leaps {d['leaps']} Bass {d_hit}/{heard} "
        f"class {d_cls}/{h_cls} notes {d['notes']} same_as_json={same}",
        flush=True,
    )
    if not same:
        raise SystemExit("decode_current did not reproduce the 19:40 score")
    return report, decoded, cache


def main():
    print("FROZEN repair: two-part rewrite on a class-miss beat", flush=True)
    print(
        f"GATES frozen: holdout frames >= {GATE_FRAMES_HOLD}; "
        f"song clash <= {GATE_CLASH}; real leaps must fall below {GATE_LEAPS}; "
        f"Bass >= {GATE_BASS}/148; class > {GATE_CLASS}/148",
        flush=True,
    )
    report, decoded, cache = reproduce_song()
    pyin_midi = np.load(SONG / "passed-studio.pyin.npz")["midi"]
    print("\nDIAGNOSIS on decoded current path", flush=True)
    rows = diagnose(decoded, report, pyin_midi, cache["note"], cache["times"])
    hits, heard, misses = print_diagnosis(rows)
    fire = sum(1 for r in misses if r["fire_ok"])
    print(f"\nPREFERRED two-part rewrite can fire on {fire} class-miss beats", flush=True)
    if fire == 0:
        raise SystemExit("preferred idea cannot fire; freeze a different repair")
    if "--diagnose-only" in sys.argv:
        return

    print("\nREPAIR measure: two-part class rewrite", flush=True)
    before, after = [], []
    hymn_moved = 0
    for hymn in HOLD:
        wav, hreport = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = decode_current(note, onset, times, hreport["sharps"], hreport["beat_seconds"], wav)
        midi = np.load(SONG / "dev-cache" / hymn["name"] / "pyin.npz")["midi"]
        fixed, moved, _fires = repair(base, hreport["beat_seconds"], hreport["sharps"], midi)
        hymn_moved += moved
        b = weak.score_voices(base, hreport, truth)
        a = weak.score_voices(fixed, hreport, truth)
        before.append(b)
        after.append(a)
        print(
            f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
            f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} clash {b['clash']:.1f}->{a['clash']:.1f} "
            f"leaps {b['leaps']}->{a['leaps']} moved {moved}",
            flush=True,
        )
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(
        f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} "
        f"part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
        f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f} "
        f"moved {hymn_moved}",
        flush=True,
    )

    fixed, moved, fires = repair(decoded, report["beat_seconds"], report["sharps"], pyin_midi)
    b = weak.score_voices(decoded, report)
    a = weak.score_voices(fixed, report)
    bb, bh = weak.bass_match(decoded, report["beat_seconds"])
    ab, ah = weak.bass_match(fixed, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(decoded, report)
    a_cls, _ = chord.class_cover(fixed, report)
    print(
        f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
        f"class {b_cls}/{h_cls}->{a_cls}/{h_cls} bass {bb}/{bh}->{ab}/{ah} "
        f"moved {moved} notes {b['notes']}->{a['notes']}",
        flush=True,
    )
    for beat, chosen, reason in fires:
        p, q = chosen["parts"]
        mp, mq = chosen["midis"]
        print(
            f"  fire beat {beat} {PARTS[p]}->{mp} {PARTS[q]}->{mq} {reason}",
            flush=True,
        )

    frames_ok = am["frames"] + 1e-9 >= GATE_FRAMES_HOLD
    clash_ok = a["clash"] <= GATE_CLASH
    leaps_fall = a["leaps"] < GATE_LEAPS
    leaps_not_rise = a["leaps"] <= b["leaps"]
    bass_ok = ab >= GATE_BASS
    class_ok = a_cls > GATE_CLASS
    keep = frames_ok and clash_ok and leaps_fall and leaps_not_rise and bass_ok and class_ok
    failed = []
    if not frames_ok:
        failed.append(f"frames {am['frames']:.2f}")
    if not clash_ok:
        failed.append(f"clash {a['clash']}")
    if not leaps_fall:
        failed.append(f"leaps {a['leaps']} did not fall below {GATE_LEAPS}")
    if not leaps_not_rise:
        failed.append(f"leaps rose {b['leaps']}->{a['leaps']}")
    if not bass_ok:
        failed.append(f"bass {ab}/{ah}")
    if not class_ok:
        failed.append(f"class {a_cls}/{h_cls}")
    print(
        f"GATES holdout_frames {am['frames']:.2f}>={GATE_FRAMES_HOLD} {frames_ok} "
        f"clash {a['clash']}<={GATE_CLASH} {clash_ok} "
        f"leaps {a['leaps']}<{GATE_LEAPS} {leaps_fall} "
        f"bass {ab}/{ah}>={GATE_BASS} {bass_ok} "
        f"class {a_cls}/{h_cls}>{GATE_CLASS} {class_ok}",
        flush=True,
    )
    print("VERDICT", "KEEP" if keep else "REJECT", ("gate " + ", ".join(failed)) if failed else "")


if __name__ == "__main__":
    main()
