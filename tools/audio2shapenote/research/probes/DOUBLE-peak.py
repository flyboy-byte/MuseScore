#!/usr/bin/env python3
"""Doubled-part move onto a missing Basic Pitch peak.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Does not score hymns unless a survivor passes the song gates and the audio
checks. The rule is frozen in DOUBLE-peak.md before this probe scores.

Song pyin is rank3_cover_probe.load_pyin on passed-studio.pyin.npz.
Listen chroma lag is not applied. Basic Pitch MIDI of bin k is 21+k.
Vocal CQT bin 0 is MIDI 36. Half-beat windows come from JSON beat_seconds.
Current decoder path is rank3_cover_probe.decode_current.
This pass does not repeat the BP-peak-cover one-part search.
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
import dev_leap_check as dev
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import weak_leap_probe as weak
import class_downbeat_diag as diag

SONG = Path(__file__).resolve().parent
PARTS = diag.PARTS
RANGES = diag.RANGES
GATE_CLASS = 122
GATE_BASS = 90
GATE_CLASH = 4.5
GATE_LEAPS = 14
FLOOR = 0.45
CQT_LO = 36
HALF_33_5 = 67  # slot for beat 33.5
HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
PART_RANK = {"Baritone": 0, "Lead": 1, "Tenor": 2, "Bass": 3}
SCALE = {4, 6, 8, 9, 11, 1, 3}  # E major


def bp_mean(note, times, t0, t1):
    i, j = np.searchsorted(times, [t0, t1])
    window = note[i:max(j, i + 1)]
    if window.size == 0:
        return np.zeros(note.shape[1], float)
    return window.mean(axis=0)


def bp_at(mean, midi_n):
    k = int(midi_n) - 21
    if 0 <= k < len(mean):
        return float(mean[k])
    return 0.0


def cqt_mean_curve(cqt, times, t0, t1):
    mask = (times >= t0) & (times < t1)
    if not np.any(mask):
        return np.zeros(cqt.shape[0], float)
    return np.abs(cqt)[:, mask].mean(axis=1)


def cqt_at(curve, midi_n):
    if midi_n is None:
        return None
    k = int(midi_n) - CQT_LO
    if 0 <= k < len(curve):
        return float(curve[k])
    return None


def peaks_of(mean, floor):
    out = []
    n = len(mean)
    for k in range(n):
        value = float(mean[k])
        if value < floor:
            continue
        left = float(mean[k - 1]) if k else -1.0
        right = float(mean[k + 1]) if k + 1 < n else -1.0
        if value >= left and value >= right:
            out.append((21 + k, value))
    return out


def covered(peak_midi, written):
    return any(abs(int(peak_midi) - int(w)) <= 1 for w in written if w is not None)


def nearest_written(peak_midi, written):
    sounding = [int(w) for w in written if w is not None]
    if not sounding:
        return None, None
    best = min(sounding, key=lambda w: (abs(w - int(peak_midi)), w))
    return best, abs(best - int(peak_midi))


def cqt_agrees_peak(cqt_curve, peak_midi, written):
    peak_cqt = cqt_at(cqt_curve, peak_midi)
    if peak_cqt is None:
        return False, None, None, None
    near, _dist = nearest_written(peak_midi, written)
    near_cqt = cqt_at(cqt_curve, near) if near is not None else None
    written_cqts = [cqt_at(cqt_curve, w) for w in written if w is not None]
    written_cqts = [v for v in written_cqts if v is not None]
    loudest_written = max(written_cqts) if written_cqts else 0.0
    agrees = peak_cqt >= loudest_written or (near_cqt is not None and peak_cqt > near_cqt)
    return agrees, peak_cqt, near, near_cqt


def half_window(beats, slot):
    beat = slot // 2
    t0 = float(beats[beat])
    t1 = float(beats[beat + 1])
    mid = t0 + 0.5 * (t1 - t0)
    if slot % 2 == 0:
        return t0, mid
    return mid, t1


def class_cover(voices, beats, midi):
    hit = heard = 0
    misses = []
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        pc = int(round(sung)) % 12
        if pc in diag.pcs(diag.sounding(voices, i * 2)):
            hit += 1
        else:
            misses.append(i)
    return hit, heard, misses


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


def metrics(voices, beats, midi, report):
    klass, heard, misses = class_cover(voices, beats, midi)
    bass, _ = bass_match(voices, beats, midi)
    return {
        "class": klass,
        "heard": heard,
        "bass": bass,
        "leaps": weak.real_leaps(voices),
        "clash": clash_of(voices, report),
        "notes": sum(len(v) for v in voices),
        "class_miss": misses,
    }


def doubled_groups(now):
    counts = {}
    for midi_n in now:
        if midi_n is None:
            continue
        counts[int(midi_n)] = counts.get(int(midi_n), 0) + 1
    groups = []
    for midi_n, n in counts.items():
        if n >= 2:
            parts = [p for p, m in enumerate(now) if m is not None and int(m) == midi_n]
            groups.append((midi_n, parts))
    return groups


def in_range(part, midi_n):
    lo, hi = RANGES[part]
    return lo <= int(midi_n) <= hi


def part_leaps(notes):
    out = []
    for a, b in zip(notes, notes[1:]):
        gap = b[0] - (a[0] + a[1])
        if gap > 4:
            continue
        if abs(int(b[2]) - int(a[2])) >= 8:
            out.append((a[0], b[0], int(a[2]), int(b[2])))
    return out


def new_leap_on_half(before, after, part, slot):
    old = {(a, b) for a, b, _p, _q in part_leaps(before[part])}
    for a, b, _p, _q in part_leaps(after[part]):
        if (a, b) in old:
            continue
        if a <= slot < b or a == slot or (a < slot <= b):
            return True
        # A split can move the destination start onto this slot.
        if b == slot or a == slot:
            return True
    return False


def rewrite_half(voices, part, slot, pitch):
    idx, note = diag.note_at(voices[part], slot)
    if note is None:
        return diag.fill_silent(voices, slot, part, pitch), "fill"
    if note[1] == 1 and note[0] == slot:
        return diag.rewrite_note(voices, part, idx, pitch), "slot"
    return diag.fill_silent(voices, slot, part, pitch), "split"


def heard_old(bp_old, cqt_old, floor=FLOOR):
    bp_heard = bp_old >= floor
    cqt_heard = cqt_old is not None and cqt_old > 0.0
    return bp_heard, cqt_heard


def scan_candidates(voices, beats, note, times, cqt, cqt_times, midi, report):
    base = metrics(voices, beats, midi, report)
    n_slots = 2 * (len(beats) - 1)
    eligible_halves = 0
    doubled_halves = 0
    missing_peak_halves = 0
    found = []
    skipped = []
    for slot in range(n_slots):
        t0, t1 = half_window(beats, slot)
        mean = bp_mean(note, times, t0, t1)
        cqt_curve = cqt_mean_curve(cqt, cqt_times, t0, t1)
        now = diag.sounding(voices, slot)
        written = [m for m in now if m is not None]
        peaks = peaks_of(mean, FLOOR)
        missing = [(m, v) for m, v in peaks if not covered(m, written)]
        groups = doubled_groups(now)
        if groups:
            doubled_halves += 1
        if missing:
            missing_peak_halves += 1
        if not groups or not missing:
            continue
        eligible_halves += 1
        for peak_midi, peak_bp in missing:
            agrees, peak_cqt, near, near_cqt = cqt_agrees_peak(cqt_curve, peak_midi, written)
            for old_midi, members in groups:
                for part in members:
                    reasons = []
                    trial_now = list(now)
                    trial_now[part] = int(peak_midi)
                    old_stays = any(
                        p != part and trial_now[p] is not None and int(trial_now[p]) == int(old_midi)
                        for p in range(4)
                    )
                    if not old_stays:
                        reasons.append("old_pitch_uncovered")
                    if peak_bp < FLOOR:
                        reasons.append("bp_below_floor")
                    cqt_old = cqt_at(cqt_curve, old_midi)
                    cqt_ge_left = (
                        peak_cqt is not None and cqt_old is not None and peak_cqt >= cqt_old
                    )
                    if not (cqt_ge_left or agrees):
                        reasons.append("cqt_fail")
                    pcs = {int(m) % 12 for m in trial_now if m is not None}
                    chord_ok = v2.is_chord(pcs)
                    if not chord_ok:
                        reasons.append("illegal_chord")
                    range_ok = in_range(part, peak_midi)
                    if not range_ok:
                        reasons.append("out_of_range")
                    after, kind = rewrite_half(voices, part, slot, peak_midi)
                    after_now = diag.sounding(after, slot)
                    after_old_stays = any(
                        m is not None and int(m) == int(old_midi) for m in after_now
                    )
                    if not after_old_stays:
                        reasons.append("rewrite_lost_old_pitch")
                    after_m = metrics(after, beats, midi, report)
                    if after_m["leaps"] > base["leaps"]:
                        reasons.append("leaps_rise")
                    if after_m["clash"] > GATE_CLASH:
                        reasons.append("clash")
                    if after_m["bass"] < GATE_BASS:
                        reasons.append("bass")
                    if after_m["class"] < GATE_CLASS:
                        reasons.append("class")
                    new_leap = new_leap_on_half(voices, after, part, slot)
                    if new_leap:
                        reasons.append("new_real_leap")
                    bp_old = bp_at(mean, old_midi)
                    bp_old_heard, cqt_old_heard = heard_old(bp_old, cqt_old)
                    row = {
                        "slot": slot,
                        "beat": slot / 2,
                        "t0": t0,
                        "satb": diag.fmt_satb(now),
                        "part": PARTS[part],
                        "old": diag.midi_name(old_midi),
                        "old_midi": int(old_midi),
                        "new": diag.midi_name(peak_midi),
                        "new_midi": int(peak_midi),
                        "bp_old": bp_old,
                        "bp_new": float(peak_bp),
                        "cqt_old": cqt_old,
                        "cqt_new": peak_cqt,
                        "cqt_ge_left": cqt_ge_left,
                        "cqt_agrees": agrees,
                        "near": diag.midi_name(near) if near is not None else "r",
                        "near_cqt": near_cqt,
                        "old_stays": old_stays and after_old_stays,
                        "chord_ok": chord_ok,
                        "order_ok": diag.order_ok(trial_now),
                        "range_ok": range_ok,
                        "kind": kind,
                        "class": after_m["class"],
                        "bass": after_m["bass"],
                        "leaps": after_m["leaps"],
                        "clash": after_m["clash"],
                        "leap_change": after_m["leaps"] - base["leaps"],
                        "new_leap": new_leap,
                        "bp_old_heard": bp_old_heard,
                        "cqt_old_heard": cqt_old_heard,
                        "after_satb": diag.fmt_satb(after_now),
                        "reasons": reasons,
                        "survives": not reasons,
                    }
                    if row["survives"]:
                        found.append(row)
                    else:
                        skipped.append(row)
    return {
        "base": base,
        "eligible_halves": eligible_halves,
        "doubled_halves": doubled_halves,
        "missing_peak_halves": missing_peak_halves,
        "survivors": found,
        "rejected": skipped,
        "n_slots": n_slots,
    }


def remeasure_half_33_5(voices, beats, note, times, cqt, cqt_times, midi, report, base):
    slot = HALF_33_5
    t0, t1 = half_window(beats, slot)
    mean = bp_mean(note, times, t0, t1)
    cqt_curve = cqt_mean_curve(cqt, cqt_times, t0, t1)
    now = diag.sounding(voices, slot)
    written = [m for m in now if m is not None]
    peaks = peaks_of(mean, FLOOR)
    missing = [(m, v) for m, v in peaks if not covered(m, written)]
    lead = 1
    old = now[lead]
    b3 = 59
    csharp4 = 61
    after, kind = rewrite_half(voices, lead, slot, b3)
    after_m = metrics(after, beats, midi, report)
    after_now = diag.sounding(after, slot)
    bp_c4 = bp_at(mean, csharp4)
    bp_b3 = bp_at(mean, b3)
    cqt_c4 = cqt_at(cqt_curve, csharp4)
    cqt_b3 = cqt_at(cqt_curve, b3)
    writers_c4 = [PARTS[p] for p, m in enumerate(now) if m is not None and int(m) == csharp4]
    writers_c4_after = [PARTS[p] for p, m in enumerate(after_now) if m is not None and int(m) == csharp4]
    # Heard if Basic Pitch at C#4 is at least 0.45, or CQT still has C#4 at least
    # as loud as the nearest remaining written pitch after the move, or another
    # part still writes C#4. Report the raw numbers either way.
    still_written = bool(writers_c4_after)
    bp_still = bp_c4 >= FLOOR
    agrees_c4, _pc, near_c4, near_cqt_c4 = cqt_agrees_peak(cqt_curve, csharp4, written)
    return {
        "slot": slot,
        "beat": 33.5,
        "t0": t0,
        "t1": t1,
        "satb": diag.fmt_satb(now),
        "written": now,
        "lead_now": diag.midi_name(old),
        "kind": kind,
        "after_satb": diag.fmt_satb(after_now),
        "bp_c4": bp_c4,
        "bp_b3": bp_b3,
        "cqt_c4": cqt_c4,
        "cqt_b3": cqt_b3,
        "peaks45": [(diag.midi_name(m), v) for m, v in peaks],
        "missing45": [(diag.midi_name(m), v) for m, v in missing],
        "writers_c4": writers_c4,
        "writers_c4_after": writers_c4_after,
        "doubled_c4": len(writers_c4) >= 2,
        "class": after_m["class"],
        "bass": after_m["bass"],
        "leaps": after_m["leaps"],
        "clash": after_m["clash"],
        "base_class": base["class"],
        "base_bass": base["bass"],
        "base_leaps": base["leaps"],
        "base_clash": base["clash"],
        "still_written": still_written,
        "bp_still_heard_045": bp_still,
        "cqt_agrees_c4": agrees_c4,
        "near_c4": diag.midi_name(near_c4) if near_c4 is not None else "r",
        "near_cqt_c4": near_cqt_c4,
        "half_pyin": diag.window_median(midi, t0, t1),
        "in_range_lead_b3": in_range(lead, b3),
        "chord_after": v2.is_chord({int(m) % 12 for m in after_now if m is not None}),
        "new_leap": new_leap_on_half(voices, after, lead, slot),
    }


def pick_move(survivors):
    if not survivors:
        return None
    return sorted(
        survivors,
        key=lambda r: (
            -r["bp_new"],
            0 if r["order_ok"] else 1,
            PART_RANK[r["part"]],
            r["part"],
            r["new_midi"],
        ),
    )[0]


def apply_rule(voices, beats, note, times, cqt, cqt_times, midi, report, song_gates):
    """Apply at most one surviving doubled-part move per half-beat."""
    fires = []
    n_slots = 2 * (len(beats) - 1)
    for slot in range(n_slots):
        t0, t1 = half_window(beats, slot)
        mean = bp_mean(note, times, t0, t1)
        cqt_curve = cqt_mean_curve(cqt, cqt_times, t0, t1)
        now = diag.sounding(voices, slot)
        written = [m for m in now if m is not None]
        peaks = peaks_of(mean, FLOOR)
        missing = [(m, v) for m, v in peaks if not covered(m, written)]
        groups = doubled_groups(now)
        if not groups or not missing:
            continue
        base = metrics(voices, beats, midi, report) if song_gates else None
        before_leaps = weak.real_leaps(voices)
        before_clash = clash_of(voices, report)
        local = []
        for peak_midi, peak_bp in missing:
            agrees, peak_cqt, _near, _near_cqt = cqt_agrees_peak(cqt_curve, peak_midi, written)
            for old_midi, members in groups:
                for part in members:
                    trial_now = list(now)
                    trial_now[part] = int(peak_midi)
                    old_stays = any(
                        p != part and trial_now[p] is not None and int(trial_now[p]) == int(old_midi)
                        for p in range(4)
                    )
                    if not old_stays or peak_bp < FLOOR:
                        continue
                    cqt_old = cqt_at(cqt_curve, old_midi)
                    cqt_ge_left = (
                        peak_cqt is not None and cqt_old is not None and peak_cqt >= cqt_old
                    )
                    if not (cqt_ge_left or agrees):
                        continue
                    if not v2.is_chord({int(m) % 12 for m in trial_now if m is not None}):
                        continue
                    if not in_range(part, peak_midi):
                        continue
                    after, kind = rewrite_half(voices, part, slot, peak_midi)
                    after_now = diag.sounding(after, slot)
                    if not any(m is not None and int(m) == int(old_midi) for m in after_now):
                        continue
                    after_leaps = weak.real_leaps(after)
                    if after_leaps > before_leaps:
                        continue
                    if new_leap_on_half(voices, after, part, slot):
                        continue
                    after_clash = clash_of(after, report)
                    if song_gates:
                        after_m = metrics(after, beats, midi, report)
                        if after_m["clash"] > GATE_CLASH:
                            continue
                        if after_m["bass"] < GATE_BASS or after_m["class"] < GATE_CLASS:
                            continue
                    elif after_clash > before_clash + 1e-9:
                        continue
                    local.append({
                        "slot": slot,
                        "beat": slot / 2,
                        "part": PARTS[part],
                        "part_i": part,
                        "old": diag.midi_name(old_midi),
                        "new": diag.midi_name(peak_midi),
                        "new_midi": int(peak_midi),
                        "bp_new": float(peak_bp),
                        "order_ok": diag.order_ok(trial_now),
                        "kind": kind,
                        "after": after,
                        "in_key": int(peak_midi) % 12 in SCALE,
                    })
        chosen = pick_move(local)
        if chosen is None:
            continue
        voices = chosen["after"]
        fires.append({k: chosen[k] for k in chosen if k != "after"})
    return voices, fires


def score_hymns():
    before, after = [], []
    moved = 0
    rows = []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = rank3.decode_current(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        midi = rank3.load_pyin(SONG / "dev-cache" / hymn["name"] / "pyin.npz", wav)
        cqt_z = np.load(SONG / "dev-cache" / hymn["name"] / "cqt.npz")
        cqt, cqt_times = np.abs(cqt_z["cqt"]), cqt_z["times"]
        beats = np.asarray(report["beat_seconds"], float)
        fixed, fires = apply_rule(
            base, beats, note, times, cqt, cqt_times, midi, report, song_gates=False
        )
        moved += len(fires)
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        rows.append({
            "name": hymn["name"],
            "frames_before": b["frames"],
            "frames_after": a["frames"],
            "part_before": b["part_f1"],
            "part_after": a["part_f1"],
            "moved": len(fires),
            "fires": fires,
        })
        print(
            f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
            f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} clash {b['clash']:.1f}->{a['clash']:.1f} "
            f"leaps {b['leaps']}->{a['leaps']} moved {len(fires)}",
            flush=True,
        )
        for fire in fires:
            print(
                f"  hymn half {fire['beat']:g} {fire['part']} {fire['old']}->{fire['new']} "
                f"bp {fire['bp_new']:.3f} order {fire['order_ok']} in_key {fire['in_key']}",
                flush=True,
            )
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(
        f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} "
        f"part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
        f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f} "
        f"moved {moved}",
        flush=True,
    )
    return {
        "before": bm,
        "after": am,
        "moved": moved,
        "rows": rows,
        "frames_ok": am["frames"] + 1e-9 >= 94.05,
    }


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    octave = json.loads((SONG / "passed-octave.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    note, times = cache["note"], cache["times"]
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    cqt, cqt_times = np.abs(cqt_z["cqt"]), cqt_z["times"]

    notes = sum(len(v) for v in voices)
    leaps = weak.real_leaps(voices)
    bass, heard = bass_match(voices, beats, midi)
    klass, hcls, class_miss = class_cover(voices, beats, midi)
    clash = clash_of(voices, report)
    listen_pct = round(100.0 * klass / hcls, 1) if hcls else 0.0
    pyin_med = float(np.nanmedian(midi))
    identical = report["notes"] == octave["notes"] and report["beat_seconds"] == octave["beat_seconds"]

    print(
        f"score notes {notes} leaps {leaps} clash {clash} "
        f"Bass {bass}/{heard} class {klass}/{hcls} listen {listen_pct}% "
        f"pyin_median {pyin_med:.2f} identical_octave {identical}"
    )
    print("class_miss", class_miss)
    print("decode_current_ends", rank3.decode_current.__code__.co_names[-3:])
    print("v2_ranges", RANGES)
    print("rule_frozen", True)

    scan = scan_candidates(voices, beats, note, times, cqt, cqt_times, midi, report)
    base = scan["base"]
    print(
        f"halves {scan['n_slots']} doubled {scan['doubled_halves']} "
        f"missing45 {scan['missing_peak_halves']} eligible {scan['eligible_halves']}"
    )
    print(f"survivors {len(scan['survivors'])} rejected_candidates {len(scan['rejected'])}")
    for row in scan["survivors"]:
        print(
            f"  SURVIVE half {row['beat']:g} {row['part']} {row['old']}->{row['new']} "
            f"bp {row['bp_old']:.3f}->{row['bp_new']:.3f} "
            f"cqt {row['cqt_old']}->{row['cqt_new']} "
            f"class {row['class']} bass {row['bass']} leaps {row['leaps']} "
            f"clash {row['clash']} leap_change {row['leap_change']} "
            f"old_stays {row['old_stays']} satb {row['satb']} -> {row['after_satb']}"
        )
    # Print rejected rows that passed audio/CQT/chord/range so the report can
    # name the nearest misses without repeating the old one-part search.
    near = [
        r for r in scan["rejected"]
        if r["old_stays"] and r["bp_new"] >= FLOOR and (r["cqt_ge_left"] or r["cqt_agrees"])
        and r["chord_ok"] and r["range_ok"]
    ]
    print(f"near_miss_audio_chord_range {len(near)}")
    for row in near:
        print(
            f"  NEAR half {row['beat']:g} {row['part']} {row['old']}->{row['new']} "
            f"bp {row['bp_old']:.3f}->{row['bp_new']:.3f} "
            f"cqt {row['cqt_old']}->{row['cqt_new']} "
            f"class {row['class']} bass {row['bass']} leaps {row['leaps']} "
            f"clash {row['clash']} reasons {row['reasons']} "
            f"satb {row['satb']} -> {row['after_satb']}"
        )
    print("--- all rejected ---")
    for row in scan["rejected"]:
        print(
            f"  REJ half {row['beat']:g} {row['part']} {row['old']}->{row['new']} "
            f"bp {row['bp_old']:.3f}->{row['bp_new']:.3f} "
            f"cqt {row['cqt_old']}->{row['cqt_new']} "
            f"cqt_ge_left {row['cqt_ge_left']} cqt_agrees {row['cqt_agrees']} "
            f"chord {row['chord_ok']} range {row['range_ok']} order {row['order_ok']} "
            f"class {row['class']} bass {row['bass']} leaps {row['leaps']} "
            f"clash {row['clash']} reasons {row['reasons']} satb {row['satb']}"
        )

    half = remeasure_half_33_5(voices, beats, note, times, cqt, cqt_times, midi, report, base)
    print("--- half 33.5 ---")
    print(json.dumps(half, default=str))
    old_heard = half["bp_still_heard_045"] or half["still_written"] or (
        half["cqt_c4"] is not None and half["cqt_b3"] is not None and half["cqt_c4"] >= half["cqt_b3"]
    )
    print(
        f"half33.5 SATB {half['satb']} Lead {half['lead_now']} "
        f"bp C#4 {half['bp_c4']:.3f} B3 {half['bp_b3']:.3f} "
        f"cqt C#4 {half['cqt_c4']} B3 {half['cqt_b3']} "
        f"writers_c4 {half['writers_c4']} after {half['after_satb']} "
        f"class {half['class']} bass {half['bass']} leaps {half['leaps']} clash {half['clash']} "
        f"old_c4_still_heard {old_heard}"
    )

    survivors = scan["survivors"]
    hymns_scored = False
    hymn = None
    combined = None
    if survivors:
        print("--- combined song apply ---", flush=True)
        fixed, fires = apply_rule(
            voices, beats, note, times, cqt, cqt_times, midi, report, song_gates=True
        )
        after_m = metrics(fixed, beats, midi, report)
        combined = {
            "moved": len(fires),
            "fires": fires,
            "class": after_m["class"],
            "bass": after_m["bass"],
            "leaps": after_m["leaps"],
            "clash": after_m["clash"],
            "notes": after_m["notes"],
        }
        print(
            f"SONG combined moved {len(fires)} class {after_m['class']}/{after_m['heard']} "
            f"Bass {after_m['bass']} leaps {after_m['leaps']} clash {after_m['clash']} "
            f"notes {after_m['notes']}",
            flush=True,
        )
        for fire in fires:
            print(
                f"  song half {fire['beat']:g} {fire['part']} {fire['old']}->{fire['new']} "
                f"bp {fire['bp_new']:.3f} order {fire['order_ok']} in_key {fire['in_key']}",
                flush=True,
            )
        print("--- hymns ---", flush=True)
        hymn = score_hymns()
        hymns_scored = True
        frames_ok = hymn["frames_ok"]
        hymns_unmoved = hymn["moved"] == 0
        song_ok = (
            after_m["clash"] <= GATE_CLASH
            and after_m["bass"] >= GATE_BASS
            and after_m["class"] >= GATE_CLASS
            and after_m["leaps"] <= GATE_LEAPS
        )
        # KEEP only if frames hold, hymns do not move unsafely, and song gates hold.
        # Real leaps did not fall on any independent survivor, so KEEP stays closed
        # unless the combined rewrite also keeps every other evening gate.
        if frames_ok and hymns_unmoved and song_ok and after_m["leaps"] < GATE_LEAPS:
            verdict = "KEEP"
        else:
            verdict = "REJECTED"
    else:
        verdict = "NO RULE"
    print("hymns_scored", hymns_scored)
    print("VERDICT", verdict)

    out = {
        "notes": notes,
        "leaps": leaps,
        "clash": clash,
        "bass": bass,
        "heard": heard,
        "class": klass,
        "listen_pct": listen_pct,
        "pyin_median": pyin_med,
        "identical_octave": identical,
        "class_miss": class_miss,
        "scan": {
            "n_slots": scan["n_slots"],
            "doubled_halves": scan["doubled_halves"],
            "missing_peak_halves": scan["missing_peak_halves"],
            "eligible_halves": scan["eligible_halves"],
            "survivors": survivors,
            "rejected": scan["rejected"],
            "near": near,
        },
        "half_33_5": half,
        "combined": combined,
        "hymn": hymn,
        "hymns_scored": hymns_scored,
        "verdict": verdict,
    }
    (SONG / "DOUBLE-peak.json").write_text(json.dumps(out, indent=2, default=str))
    print("wrote", SONG / "DOUBLE-peak.json")


if __name__ == "__main__":
    main()
