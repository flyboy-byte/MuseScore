#!/usr/bin/env python3
"""Audio evidence on the remaining real downbeat class misses.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Song pyin is rank3_cover_probe.load_pyin. Listen chroma lag is not applied.
CQT bin 0 is MIDI 36. Beat 79 is listed only as already under a frozen candidate.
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
import class_downbeat_diag as diag
import weak_leap_probe as weak

SONG = Path(__file__).resolve().parent
NAMES = diag.NAMES
PARTS = diag.PARTS
RANGES = diag.RANGES
BASE_MIDI = 36
SKIP = {79}


def bp_at(arr, times, t0, t1, midi_n):
    i, j = np.searchsorted(times, [t0, t1])
    window = arr[i:max(j, i + 1)]
    if len(window) == 0:
        return 0.0
    mean = window.mean(axis=0)
    k = int(midi_n) - 21
    if 0 <= k < len(mean):
        return float(mean[k])
    return 0.0


def bp_mean(arr, times, t0, t1):
    i, j = np.searchsorted(times, [t0, t1])
    window = arr[i:max(j, i + 1)]
    if len(window) == 0:
        return np.zeros(arr.shape[1], float)
    return window.mean(axis=0)


def class_rank(bp, pc):
    best = {}
    for k, strength in enumerate(bp):
        midi_n = 21 + k
        cls = midi_n % 12
        best[cls] = max(best.get(cls, 0.0), float(strength))
    ordered = sorted(best, key=lambda c: -best[c])
    rank = ordered.index(pc) + 1 if pc in ordered else 99
    top = [(NAMES[c], best[c]) for c in ordered[:6]]
    return rank, best.get(pc, 0.0), top


def cqt_class(cqt, times, t0, t1):
    mask = (times >= t0) & (times < t1)
    if not np.any(mask):
        return {}, None, []
    mag = cqt[:, mask].mean(axis=1)
    best = {}
    best_midi = {}
    for i, value in enumerate(mag):
        midi_n = BASE_MIDI + i
        pc = midi_n % 12
        if float(value) > best.get(pc, -1.0):
            best[pc] = float(value)
            best_midi[pc] = midi_n
    ordered = sorted(best, key=lambda c: -best[c])
    loudest = ordered[0] if ordered else None
    top = [(NAMES[c], best[c], diag.midi_name(best_midi[c])) for c in ordered[:6]]
    return best, loudest, top


def voiced_share(midi, t0, t1):
    a = int(round(float(t0) * diag.SR / diag.HOP))
    b = int(round(float(t1) * diag.SR / diag.HOP))
    window = midi[max(0, a):max(a + 1, b)]
    if len(window) == 0:
        return 0, 0, None
    finite = window[np.isfinite(window)]
    return int(np.isfinite(window).sum()), len(window), (
        None if len(finite) == 0 else float(np.median(finite))
    )


def cover_blockers(voices, beat, pc, whole, down, scale, note, times, beats):
    slot = beat * 2
    now = diag.sounding(voices, slot)
    t0 = float(beats[beat])
    mid = t0 + 0.5 * (float(beats[beat + 1]) - t0)
    reasons = []
    if pc != int(round(whole)) % 12:
        reasons.append("downbeat class differs from whole-beat class")
    if pc not in scale:
        reasons.append("off-key")
    silent = [PARTS[p] for p, m in enumerate(now) if m is None]
    if silent:
        reasons.append("silent " + ",".join(silent) + " skipped by cover")
    legal_keep = []
    for part in range(4):
        written = now[part]
        if written is None:
            continue
        if part == 3 and abs(written - whole) <= 1.5:
            reasons.append(f"Bass {diag.midi_name(written)} matches whole-beat pyin within 1.5")
            continue
        written_bp = bp_at(note, times, t0, mid, written)
        for cand in range(RANGES[part][0], RANGES[part][1] + 1):
            if cand % 12 != pc or cand == written:
                continue
            trial_now = list(now)
            trial_now[part] = cand
            if not diag.slot_ok(trial_now):
                continue
            after, kind = diag.apply_part(voices, part, slot, cand, False)
            if pc not in diag.pcs(diag.sounding(after, slot)):
                continue
            if diag.new_leap_on_part(voices, after, part):
                continue
            cand_bp = bp_at(note, times, t0, mid, cand)
            keep = cand_bp + 1e-9 >= written_bp and cand_bp >= 0.25
            legal_keep.append(
                (PARTS[part], diag.midi_name(written), diag.midi_name(cand), kind,
                 written_bp, cand_bp, keep)
            )
    if not legal_keep:
        reasons.append("no legal sounding one-part slot rewrite")
    elif not any(row[-1] for row in legal_keep):
        reasons.append("no legal rewrite keeps half BP at or above written and 0.25")
    return reasons, legal_keep


def silent_fills(voices, beat, pc, leaps):
    slot = beat * 2
    now = diag.sounding(voices, slot)
    rows = []
    for part in range(4):
        if now[part] is not None:
            continue
        for cand in diag.class_pitches(part):
            if cand % 12 != pc:
                continue
            trial_now = list(now)
            trial_now[part] = cand
            if not diag.slot_ok(trial_now):
                continue
            after, kind = diag.apply_part(voices, part, slot, cand, False)
            if pc not in diag.pcs(diag.sounding(after, slot)):
                continue
            rows.append({
                "desc": f"{PARTS[part]} r->{diag.midi_name(cand)} {kind}",
                "leaps": weak.real_leaps(after),
                "new_leap": diag.new_leap_on_part(voices, after, part),
                "before": leaps,
            })
    return rows


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    cqt = np.abs(cqt_z["cqt"])
    cqt_times = cqt_z["times"]
    fifths = int(report["sharps"])
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    pickup = report.get("pickup_beats", 0)
    sets = diag.miss_sets(voices, midi, beats)
    leaps = weak.real_leaps(voices)
    notes = sum(len(v) for v in voices)
    bass_hit, heard_b = weak.bass_match(voices, report["beat_seconds"])
    clash = weak.score_voices(voices, report)["clash"]
    finite = midi[np.isfinite(midi)]
    print(
        f"score notes {notes} class {sets['whole_hit']}/{sets['heard']} Bass {bass_hit}/{heard_b} "
        f"leaps {leaps} clash {clash} pickup {pickup} pyin_median {float(np.median(finite)):.2f} "
        f"key {report.get('key')} bpm {report.get('bpm')}",
        flush=True,
    )
    print(
        f"whole_miss {len(sets['whole_miss'])} down_miss {len(sets['down_miss'])} "
        f"real {len(sets['real'])} already {len(sets['already'])}",
        flush=True,
    )
    print("REAL beats:", " ".join(str(b) for b in sets["real"]))
    print("ALREADY beats:", " ".join(str(b) for b in sets["already"]))
    print(f"confirm12 {sets['real'] == [7, 39, 43, 68, 79, 85, 93, 107, 125, 150, 154, 178]}")
    print(f"91_104_cleared {91 not in sets['real'] and 104 not in sets['real']}")

    for beat in sets["real"]:
        whole = diag.beat_median(midi, beats, beat)
        down = diag.downbeat_median(midi, beats, beat)
        off = diag.offbeat_median(midi, beats, beat)
        now = diag.sounding(voices, beat * 2)
        off_now = diag.sounding(voices, beat * 2 + 1)
        prev = diag.sounding(voices, beat * 2 - 1) if beat else [None] * 4
        pc = int(round(down)) % 12
        whole_pc = int(round(whole)) % 12
        t0 = float(beats[beat])
        t1 = float(beats[beat + 1])
        mid = t0 + 0.5 * (t1 - t0)
        n_down, n_down_all, _ = voiced_share(midi, t0, mid)
        n_whole, n_whole_all, _ = voiced_share(midi, t0, t1)
        bp_half = bp_mean(cache["note"], cache["times"], t0, mid)
        bp_beat = bp_mean(cache["note"], cache["times"], t0, t1)
        on_half = bp_mean(cache["onset"], cache["times"], t0, mid)
        on_beat = bp_mean(cache["onset"], cache["times"], t0, t1)
        rank_h, cls_h, top_h = class_rank(bp_half, pc)
        rank_b, cls_b, top_b = class_rank(bp_beat, pc)
        on_rank, on_cls, on_top = class_rank(on_half, pc)
        cqt_half, loud_h, cqt_top_h = cqt_class(cqt, cqt_times, t0, mid)
        cqt_beat, loud_b, cqt_top_b = cqt_class(cqt, cqt_times, t0, t1)
        bp_half_best, bp_half_midi = diag.bp_class(cache["note"], cache["times"], t0, mid, pc)
        bp_beat_best, bp_beat_midi = diag.bp_class(cache["note"], cache["times"], t0, t1, pc)
        on_half_best, on_half_midi = 0.0, None
        for k, strength in enumerate(on_half):
            midi_n = 21 + k
            if midi_n % 12 == pc and float(strength) > on_half_best:
                on_half_best = float(strength)
                on_half_midi = midi_n
        print("=" * 72)
        print(
            f"beat {beat} m{diag.measure_of(beat, pickup)} t {t0:.3f}-{t1:.3f} mid {mid:.3f} "
            f"{'FROZEN79' if beat in SKIP else 'OPEN'}",
            flush=True,
        )
        print(
            f"  pyin down {down:.2f} {NAMES[pc]} ({n_down}/{n_down_all} voiced) "
            f"whole {whole:.2f} {NAMES[whole_pc]} ({n_whole}/{n_whole_all}) "
            f"off {('-' if off is None else f'{off:.2f} {NAMES[int(round(off)) % 12]}')} "
            f"same={int(pc == whole_pc)} key={int(pc in scale)}",
            flush=True,
        )
        print(
            f"  SATB[{diag.fmt_satb(now)}] off[{diag.fmt_satb(off_now)}] prev[{diag.fmt_satb(prev)}] "
            f"off_has={int(pc in diag.pcs(off_now))} written={sorted(NAMES[c] for c in diag.pcs(now))}",
            flush=True,
        )
        print(
            f"  BPhalf class {cls_h:.3f}@{diag.midi_name(bp_half_best) if bp_half_best else '-'} "
            f"rank {rank_h} top {', '.join(f'{n} {v:.3f}' for n, v in top_h)}",
            flush=True,
        )
        print(
            f"  BPbeat class {cls_b:.3f}@{diag.midi_name(bp_beat_best) if bp_beat_best else '-'} "
            f"rank {rank_b} top {', '.join(f'{n} {v:.3f}' for n, v in top_b)}",
            flush=True,
        )
        print(
            f"  ONSEThalf class {on_cls:.3f}@{diag.midi_name(on_half_midi) if on_half_midi else '-'} "
            f"rank {on_rank} top {', '.join(f'{n} {v:.3f}' for n, v in on_top)}",
            flush=True,
        )
        print(
            f"  CQThalf loudest {NAMES[loud_h] if loud_h is not None else '-'} "
            f"sung {cqt_half.get(pc, 0.0):.4f} "
            f"top {', '.join(f'{n} {v:.4f}@{m}' for n, v, m in cqt_top_h)}",
            flush=True,
        )
        print(
            f"  CQTbeat loudest {NAMES[loud_b] if loud_b is not None else '-'} "
            f"sung {cqt_beat.get(pc, 0.0):.4f} "
            f"top {', '.join(f'{n} {v:.4f}@{m}' for n, v, m in cqt_top_b)}",
            flush=True,
        )
        print("  written half BP / onset / CQT:")
        for p, written in enumerate(now):
            if written is None:
                print(f"    {PARTS[p]} rest")
                continue
            print(
                f"    {PARTS[p]} {diag.midi_name(written)} "
                f"BPhalf {bp_at(cache['note'], cache['times'], t0, mid, written):.3f} "
                f"BPbeat {bp_at(cache['note'], cache['times'], t0, t1, written):.3f} "
                f"ON {bp_at(cache['onset'], cache['times'], t0, mid, written):.3f} "
                f"CQT {float(cqt[written - BASE_MIDI, (cqt_times >= t0) & (cqt_times < mid)].mean()) if 36 <= written <= 83 and np.any((cqt_times >= t0) & (cqt_times < mid)) else 0.0:.4f}",
                flush=True,
            )
        print("  candidate pitches of heard class, half BP/onset/CQT:")
        for midi_n in range(36, 84):
            if midi_n % 12 != pc:
                continue
            mask = (cqt_times >= t0) & (cqt_times < mid)
            cqt_v = float(cqt[midi_n - BASE_MIDI, mask].mean()) if np.any(mask) else 0.0
            print(
                f"    {diag.midi_name(midi_n)} BPhalf {bp_at(cache['note'], cache['times'], t0, mid, midi_n):.3f} "
                f"BPbeat {bp_at(cache['note'], cache['times'], t0, t1, midi_n):.3f} "
                f"ON {bp_at(cache['onset'], cache['times'], t0, mid, midi_n):.3f} "
                f"CQT {cqt_v:.4f}",
                flush=True,
            )
        if beat in SKIP:
            print("  skip repair search: already under frozen unison-other candidate", flush=True)
            continue
        reasons, legal = cover_blockers(
            voices, beat, pc, whole, down, scale, cache["note"], cache["times"], beats
        )
        print("  cover_downbeat_class blockers:", "; ".join(reasons) if reasons else "none")
        for part, written, cand, kind, written_bp, cand_bp, keep in legal:
            print(
                f"    slot {part} {written}->{cand} {kind} BPhalf {written_bp:.3f}->{cand_bp:.3f} "
                f"keep={int(keep)}",
                flush=True,
            )
        one = diag.one_part_search(voices, beat, pc, leaps)
        seen = set()
        print("  legal one-part rewrites (no new leap):")
        any_one = False
        for row in one:
            if row["new_leap"] or row["bass91"]:
                continue
            key = (row["desc"], row["whole"])
            if key in seen:
                continue
            seen.add(key)
            any_one = True
            print(
                f"    {row['desc']} whole={int(row['whole'])} leaps {leaps}->{row['leaps']}",
                flush=True,
            )
        if not any_one:
            print("    none")
        fills = silent_fills(voices, beat, pc, leaps)
        print("  silent fills of heard class:")
        if not fills:
            print("    none")
        for row in fills:
            print(
                f"    {row['desc']} leaps {row['before']}->{row['leaps']} new_leap={int(row['new_leap'])}",
                flush=True,
            )
        leaps_here = diag.leaps_touching_downbeat(voices, beat)
        print("  leaps touching downbeat:", "; ".join(leaps_here) if leaps_here else "-")


if __name__ == "__main__":
    main()
