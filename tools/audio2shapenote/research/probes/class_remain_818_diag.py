#!/usr/bin/env python3
"""Recount remaining sung-class misses on the 81.8% Passed All Sorrow score.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Does not score hymns. Song pyin is rank3_cover_probe.load_pyin.
Listen chroma lag is not applied. Basic Pitch MIDI of bin k is 21+k.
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
GATE_CLASS = 121
GATE_BASS = 89
GATE_LEAPS = 14
GATE_CLASH = 4.5
REJECTED_MIXED = {68, 150, 154, 178}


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


def class_cover(voices, beats, midi):
    hit = heard = 0
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        pc = int(round(sung)) % 12
        if pc in diag.pcs(diag.sounding(voices, i * 2)):
            hit += 1
    return hit, heard


def slot_rewrite(voices, part, slot, pitch):
    idx, note = diag.note_at(voices[part], slot)
    if note is None:
        return diag.fill_silent(voices, slot, part, pitch)
    if note[1] == 1 and note[0] == slot:
        return diag.rewrite_note(voices, part, idx, pitch)
    return diag.fill_silent(voices, slot, part, pitch)


def metrics(voices, beats, midi, report):
    klass, heard = class_cover(voices, beats, midi)
    bass, _ = bass_match(voices, beats, midi)
    return {
        "class": klass,
        "heard": heard,
        "bass": bass,
        "leaps": weak.real_leaps(voices),
        "clash": weak.score_voices(voices, report)["clash"],
        "notes": sum(len(v) for v in voices),
    }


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
            after = slot_rewrite(voices, part, slot, cand)
            if pc not in diag.pcs(diag.sounding(after, slot)):
                continue
            if diag.new_leap_on_part(voices, after, part):
                continue
            cand_bp = bp_at(note, times, t0, mid, cand)
            keep = cand_bp + 1e-9 >= written_bp and cand_bp >= 0.25
            legal_keep.append(
                (PARTS[part], diag.midi_name(written), diag.midi_name(cand),
                 written_bp, cand_bp, keep)
            )
    if not legal_keep:
        reasons.append("no legal sounding one-part slot rewrite")
    elif not any(row[-1] for row in legal_keep):
        reasons.append("no legal rewrite keeps half BP at or above written and 0.25")
    return reasons, legal_keep


def lift_blockers(voices, beat, pc, scale, note, times, beats):
    slot = beat * 2
    now = diag.sounding(voices, slot)
    reasons = []
    if any(m is None for m in now):
        reasons.append("not all four parts sound")
    if pc not in scale:
        reasons.append("off-key")
    counts = {}
    for midi_n in now:
        if midi_n is None:
            continue
        counts[midi_n] = counts.get(midi_n, 0) + 1
    doubled = [midi_n for midi_n, n in counts.items() if n == 2]
    if len(doubled) != 1 or len(counts) != 3:
        reasons.append("not exactly one doubled pitch with three distinct pitches")
    t0 = float(beats[beat])
    t1 = float(beats[beat + 1])
    mid = t0 + 0.5 * (t1 - t0)
    # lift_other_unison uses slot Basic Pitch, not half-beat.
    edges_t0 = t0
    edges_t1 = mid
    bp = bp_mean(note, times, edges_t0, edges_t1)
    target = None
    for k in np.argsort(bp)[::-1][:8]:
        midi_n = 21 + int(k)
        if bp[k] < 0.45:
            break
        if midi_n not in now and midi_n % 12 == pc and (midi_n % 12) in scale:
            target = midi_n
            break
    if target is None:
        reasons.append("no in-key slot BP pitch of heard class at or above 0.45 in top 8")
    return reasons


def follow_blockers(voices, beat, down, note, times, beats, midi, report, before_bass):
    slot = beat * 2
    written = diag.sounding(voices, slot)[3]
    reasons = []
    if written is None:
        reasons.append("Bass silent")
        return reasons
    if abs(written - down) <= 1.5:
        reasons.append(f"Bass {diag.midi_name(written)} already within 1.5 of downbeat pyin")
        return reasons
    t0 = float(beats[beat])
    mid = t0 + 0.5 * (float(beats[beat + 1]) - t0)
    pc = int(round(down)) % 12
    written_bp = bp_at(note, times, t0, mid, written)
    found = False
    for cand in range(36, 56):
        if cand % 12 != pc or cand == written or abs(cand - down) > 1.5:
            continue
        found = True
        cand_bp = bp_at(note, times, t0, mid, cand)
        trial_now = list(diag.sounding(voices, slot))
        trial_now[3] = cand
        after = slot_rewrite(voices, 3, slot, cand)
        after_bass = bass_match(after, beats, midi)[0]
        print(
            f"    follow cand Bass {diag.midi_name(written)}->{diag.midi_name(cand)} "
            f"BPhalf {written_bp:.3f}->{cand_bp:.3f} "
            f"bp_ok={int(cand_bp + 1e-9 >= written_bp)} "
            f"slot_ok={int(diag.slot_ok(trial_now))} "
            f"new_leap={int(diag.new_leap_on_part(voices, after, 3))} "
            f"Bass {before_bass}->{after_bass}",
            flush=True,
        )
        if cand_bp + 1e-9 < written_bp:
            reasons.append(
                f"Bass {diag.midi_name(cand)} half BP {cand_bp:.3f} below written "
                f"{diag.midi_name(written)} {written_bp:.3f}"
            )
        if after_bass < before_bass:
            reasons.append(f"Bass match {before_bass}->{after_bass}")
        if not diag.slot_ok(trial_now):
            reasons.append(f"Bass {diag.midi_name(cand)} breaks order or chord")
        if diag.new_leap_on_part(voices, after, 3):
            reasons.append(f"Bass {diag.midi_name(cand)} adds a real leap")
    if not found:
        reasons.append("no Bass-range pitch of downbeat class within 1.5 of downbeat pyin")
    return reasons


def cqt_half(cqt, times, t0, t1, pc):
    mask = (times >= t0) & (times < t1)
    if not np.any(mask):
        return 0.0, None, 0.0, []
    mag = cqt[:, mask].mean(axis=1)
    mean_all = float(mag.mean())
    best = {}
    best_midi = {}
    for i, value in enumerate(mag):
        midi_n = BASE_MIDI + i
        cls = midi_n % 12
        if float(value) > best.get(cls, -1.0):
            best[cls] = float(value)
            best_midi[cls] = midi_n
    ordered = sorted(best, key=lambda c: -best[c])
    loudest = ordered[0] if ordered else None
    top = [(NAMES[c], best[c], diag.midi_name(best_midi[c])) for c in ordered[:4]]
    return best.get(pc, 0.0), loudest, mean_all, top


def one_part_rows(voices, beat, pc, note, times, beats, midi, report, base):
    slot = beat * 2
    now = diag.sounding(voices, slot)
    t0 = float(beats[beat])
    mid = t0 + 0.5 * (float(beats[beat + 1]) - t0)
    rows = []
    for part in range(4):
        written = now[part]
        options = [m for m in range(RANGES[part][0], RANGES[part][1] + 1) if m % 12 == pc]
        for cand in options:
            if written is not None and cand == written:
                continue
            trial_now = list(now)
            trial_now[part] = cand
            if not diag.slot_ok(trial_now):
                rows.append({
                    "desc": f"{PARTS[part]} {diag.midi_name(written)}->{diag.midi_name(cand)}",
                    "legal": False,
                    "why": "order or chord",
                })
                continue
            after = slot_rewrite(voices, part, slot, cand)
            if pc not in diag.pcs(diag.sounding(after, slot)):
                continue
            new_leap = diag.new_leap_on_part(voices, after, part)
            got = metrics(after, beats, midi, report)
            written_bp = 0.0 if written is None else bp_at(note, times, t0, mid, written)
            cand_bp = bp_at(note, times, t0, mid, cand)
            bp_ok = written is None or cand_bp + 1e-9 >= written_bp
            gates = (
                not new_leap
                and got["leaps"] <= GATE_LEAPS
                and got["clash"] <= GATE_CLASH + 1e-9
                and got["bass"] >= GATE_BASS
                and got["class"] >= GATE_CLASS
                and bp_ok
            )
            rows.append({
                "desc": f"{PARTS[part]} {diag.midi_name(written)}->{diag.midi_name(cand)}",
                "legal": True,
                "new_leap": new_leap,
                "written_bp": written_bp,
                "cand_bp": cand_bp,
                "bp_ok": bp_ok,
                "class": got["class"],
                "bass": got["bass"],
                "leaps": got["leaps"],
                "clash": got["clash"],
                "gates": gates,
                "fill": written is None,
            })
    return rows


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    note, onset, times = cache["note"], cache["onset"], cache["times"]
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    cqt = np.abs(cqt_z["cqt"])
    cqt_times = cqt_z["times"]
    fifths = int(report["sharps"])
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    pickup = report.get("pickup_beats", 0)
    sets = diag.miss_sets(voices, midi, beats)
    base = metrics(voices, beats, midi, report)
    finite = midi[np.isfinite(midi)]
    print(
        f"SCORE notes {base['notes']} class {base['class']}/{base['heard']} "
        f"Bass {base['bass']}/{base['heard']} leaps {base['leaps']} clash {base['clash']} "
        f"pickup {pickup} pyin_median {float(np.median(finite)):.2f} "
        f"key {report.get('key')} bpm {report.get('bpm')} sharps {fifths}",
        flush=True,
    )
    print(
        f"whole_miss {len(sets['whole_miss'])} down_miss {len(sets['down_miss'])} "
        f"real {len(sets['real'])} already {len(sets['already'])}",
        flush=True,
    )
    print("WHOLE_MISS", " ".join(str(b) for b in sets["whole_miss"]))
    print("DOWN_MISS", " ".join(str(b) for b in sets["down_miss"]))
    print("REAL", " ".join(str(b) for b in sets["real"]))
    print("ALREADY", " ".join(str(b) for b in sets["already"]))
    print(f"cleared_79 {79 not in sets['real']} cleared_125 {125 not in sets['real']}")
    print(f"40_126_already {40 in sets['already'] and 126 in sets['already']}")

    print("--- already-written downbeat class ---")
    for beat in sets["already"]:
        whole = diag.beat_median(midi, beats, beat)
        down = diag.downbeat_median(midi, beats, beat)
        now = diag.sounding(voices, beat * 2)
        print(
            f"  beat {beat} whole {whole:.2f} {NAMES[int(round(whole)) % 12]} "
            f"down {down:.2f} {NAMES[int(round(down)) % 12]} SATB {diag.fmt_satb(now)}",
            flush=True,
        )

    keepers = []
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
        bp_half = bp_mean(note, times, t0, mid)
        on_half = bp_mean(onset, times, t0, mid)
        rank_h, cls_h, top_h = class_rank(bp_half, pc)
        on_rank, on_cls, on_top = class_rank(on_half, pc)
        bp_half_best, bp_half_midi = diag.bp_class(note, times, t0, mid, pc)
        print("=" * 72)
        print(
            f"REAL beat {beat} m{diag.measure_of(beat, pickup)} t {t0:.3f}-{t1:.3f} mid {mid:.3f}",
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
            f"  BPhalf class {cls_h:.3f}@{diag.midi_name(bp_half_midi) if bp_half_midi else '-'} "
            f"rank {rank_h} top {', '.join(f'{n} {v:.3f}' for n, v in top_h)}",
            flush=True,
        )
        print(
            f"  ONSEThalf class {on_cls:.3f} rank {on_rank} "
            f"top {', '.join(f'{n} {v:.3f}' for n, v in on_top)}",
            flush=True,
        )
        sung_cqt, loud_h, mean_cqt, cqt_top = cqt_half(cqt, cqt_times, t0, mid, pc)
        print(
            f"  CQThalf mean {mean_cqt:.4f} loudest {NAMES[loud_h] if loud_h is not None else '-'} "
            f"sung {sung_cqt:.4f} top {', '.join(f'{n} {v:.4f}@{m}' for n, v, m in cqt_top)}",
            flush=True,
        )
        print("  written half BP:")
        for p, written in enumerate(now):
            if written is None:
                print(f"    {PARTS[p]} rest")
                continue
            print(
                f"    {PARTS[p]} {diag.midi_name(written)} "
                f"BPhalf {bp_at(note, times, t0, mid, written):.3f}",
                flush=True,
            )
        print("  heard-class half BP:")
        for midi_n in range(36, 84):
            if midi_n % 12 != pc:
                continue
            print(
                f"    {diag.midi_name(midi_n)} BPhalf {bp_at(note, times, t0, mid, midi_n):.3f}",
                flush=True,
            )
        reasons, legal = cover_blockers(
            voices, beat, pc, whole, down, scale, note, times, beats
        )
        print("  cover_downbeat_class:", "; ".join(reasons) if reasons else "none")
        for part, written, cand, written_bp, cand_bp, keep in legal:
            print(
                f"    slot {part} {written}->{cand} BPhalf {written_bp:.3f}->{cand_bp:.3f} "
                f"keep={int(keep)}",
                flush=True,
            )
        lift = lift_blockers(voices, beat, pc, scale, note, times, beats)
        print("  lift_other_unison:", "; ".join(lift) if lift else "would be eligible")
        print("  follow_downbeat_bass:")
        follow = follow_blockers(voices, beat, down, note, times, beats, midi, report, base["bass"])
        print("   ", "; ".join(follow) if follow else "no blocker printed")
        rows = one_part_rows(voices, beat, pc, note, times, beats, midi, report, base)
        print("  one-part downbeat-class slot trials:")
        any_legal = False
        for row in rows:
            if not row["legal"]:
                print(f"    ILLEGAL {row['desc']} {row['why']}")
                continue
            any_legal = True
            print(
                f"    {row['desc']} fill={int(row['fill'])} new_leap={int(row['new_leap'])} "
                f"BP {row['written_bp']:.3f}->{row['cand_bp']:.3f} bp_ok={int(row['bp_ok'])} "
                f"class {row['class']} Bass {row['bass']} leaps {row['leaps']} "
                f"clash {row['clash']} gates={int(row['gates'])}",
                flush=True,
            )
            if row["gates"]:
                keepers.append((beat, row))
        if not any_legal:
            print("    none legal")
        if beat in REJECTED_MIXED:
            print("  family note: mixed-downbeat / attack-mode already rejected; not a candidate")

    print("=" * 72)
    print("BEAT39 detail")
    beat = 39
    slot = beat * 2
    now = diag.sounding(voices, slot)
    t0 = float(beats[beat])
    mid = t0 + 0.5 * (float(beats[beat + 1]) - t0)
    print(f"  SATB {diag.fmt_satb(now)} slot {slot}")
    for part, pitch in ((0, 62), (0, 74), (1, 62), (2, 50), (2, 62), (3, 38), (3, 50)):
        written = now[part]
        trial_now = list(now)
        trial_now[part] = pitch
        trial = slot_rewrite(voices, part, slot, pitch)
        got = metrics(trial, beats, midi, report)
        print(
            f"  one {PARTS[part]} {diag.midi_name(written)}->{diag.midi_name(pitch)} "
            f"SATB {diag.fmt_satb(diag.sounding(trial, slot))} "
            f"order_chord {diag.slot_ok(trial_now)} is_chord {v2.is_chord(diag.pcs(trial_now))} "
            f"BP {bp_at(note, times, t0, mid, written):.3f}->{bp_at(note, times, t0, mid, pitch):.3f} "
            f"class {got['class']} Bass {got['bass']} leaps {got['leaps']} clash {got['clash']}",
            flush=True,
        )
    trial = slot_rewrite(voices, 1, slot, 62)
    trial = slot_rewrite(trial, 3, slot, 38)
    after = diag.sounding(trial, slot)
    got = metrics(trial, beats, midi, report)
    print(
        f"  two Lead C#4->D4 Bass E2->D2 SATB {diag.fmt_satb(after)} "
        f"chord {diag.slot_ok(after)} leaps {got['leaps']} class {got['class']} "
        f"Bass {got['bass']} clash {got['clash']} "
        f"LeadBP {bp_at(note, times, t0, mid, now[1]):.3f}->{bp_at(note, times, t0, mid, 62):.3f} "
        f"BassBP {bp_at(note, times, t0, mid, now[3]):.3f}->{bp_at(note, times, t0, mid, 38):.3f}",
        flush=True,
    )
    off = diag.sounding(voices, slot + 1)
    print(
        f"  offbeat SATB {diag.fmt_satb(off)} slot_ok {diag.slot_ok(off)} "
        f"is_chord {v2.is_chord(diag.pcs(off))}",
        flush=True,
    )
    print("  note spans:")
    for p in range(4):
        idx, item = diag.note_at(voices[p], slot)
        print(f"    {PARTS[p]} {item}")

    print("=" * 72)
    print("BEAT43 Bass leap check")
    beat = 43
    slot = beat * 2
    now = diag.sounding(voices, slot)
    prev = diag.sounding(voices, slot - 1)
    print(f"  prev {diag.fmt_satb(prev)} now {diag.fmt_satb(now)}")
    for p in range(4):
        idx, item = diag.note_at(voices[p], slot)
        print(f"    {PARTS[p]} {item} prev_note {None if idx is None or idx == 0 else voices[p][idx - 1]}")
    trial = slot_rewrite(voices, 3, slot, 45)
    got = metrics(trial, beats, midi, report)
    t0 = float(beats[beat])
    mid = t0 + 0.5 * (float(beats[beat + 1]) - t0)
    print(
        f"  Bass C#3->A2 SATB {diag.fmt_satb(diag.sounding(trial, slot))} "
        f"slot_ok {diag.slot_ok(diag.sounding(trial, slot))} "
        f"new_leap {diag.new_leap_on_part(voices, trial, 3)} "
        f"BP {bp_at(note, times, t0, mid, now[3]):.3f}->{bp_at(note, times, t0, mid, 45):.3f} "
        f"class {got['class']} Bass {got['bass']} leaps {got['leaps']} clash {got['clash']}",
        flush=True,
    )

    print("=" * 72)
    print("BEAT85 fill and rewrite")
    beat = 85
    slot = beat * 2
    now = diag.sounding(voices, slot)
    t0 = float(beats[beat])
    mid = t0 + 0.5 * (float(beats[beat + 1]) - t0)
    print(f"  SATB {diag.fmt_satb(now)}")
    for p in range(4):
        idx, item = diag.note_at(voices[p], slot)
        print(f"    {PARTS[p]} {item}")
    for part, pitch in ((0, 56), (0, 68), (1, 56), (1, 68), (2, 56), (3, 44)):
        trial_now = list(now)
        trial_now[part] = pitch
        trial = slot_rewrite(voices, part, slot, pitch)
        got = metrics(trial, beats, midi, report)
        written = now[part]
        written_bp = 0.0 if written is None else bp_at(note, times, t0, mid, written)
        print(
            f"  {PARTS[part]} {diag.midi_name(written)}->{diag.midi_name(pitch)} "
            f"SATB {diag.fmt_satb(diag.sounding(trial, slot))} "
            f"slot_ok {diag.slot_ok(trial_now)} "
            f"new_leap {diag.new_leap_on_part(voices, trial, part)} "
            f"BP {written_bp:.3f}->{bp_at(note, times, t0, mid, pitch):.3f} "
            f"class {got['class']} Bass {got['bass']} leaps {got['leaps']} clash {got['clash']}",
            flush=True,
        )

    print("=" * 72)
    print("BEAT39 vs adopted beat 125")
    for beat in (39, 125):
        now = diag.sounding(voices, beat * 2)
        off = diag.sounding(voices, beat * 2 + 1)
        down = diag.downbeat_median(midi, beats, beat)
        t0 = float(beats[beat])
        mid = t0 + 0.5 * (float(beats[beat + 1]) - t0)
        written = now[3]
        print(
            f"  beat {beat} down {down:.2f} SATB {diag.fmt_satb(now)} off {diag.fmt_satb(off)} "
            f"Bass {diag.midi_name(written)} BPhalf {bp_at(note, times, t0, mid, written):.3f} "
            f"D2 {bp_at(note, times, t0, mid, 38):.3f} D4 {bp_at(note, times, t0, mid, 62):.3f}",
            flush=True,
        )

    print("=" * 72)
    print("BEAT85 neighbor CQT")
    for beat in (84, 85, 86):
        t0 = float(beats[beat])
        t1 = float(beats[beat + 1])
        mid = t0 + 0.5 * (t1 - t0)
        mask = (cqt_times >= t0) & (cqt_times < mid)
        mean_all = float(cqt[:, mask].mean()) if np.any(mask) else 0.0
        print(
            f"  beat {beat} SATB {diag.fmt_satb(diag.sounding(voices, beat * 2))} "
            f"CQThalf mean {mean_all:.4f} t {t0:.3f}",
            flush=True,
        )
    print("  silent Tenor/Lead fill cannot land: chord.rebuild only rewrites existing notes")

    print("=" * 72)
    print("GATE-PASSING one-part rows (song metrics only; hymns not scored)")
    if not keepers:
        print("  none")
    for beat, row in keepers:
        print(f"  beat {beat} {row['desc']} class {row['class']} Bass {row['bass']} "
              f"leaps {row['leaps']} clash {row['clash']} BP {row['written_bp']:.3f}->{row['cand_bp']:.3f}")

    print("DONE")


if __name__ == "__main__":
    main()
