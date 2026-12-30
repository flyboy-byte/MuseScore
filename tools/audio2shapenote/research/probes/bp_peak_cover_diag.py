#!/usr/bin/env python3
"""Which Basic Pitch peaks are absent from the written Passed All Sorrow chord.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Does not score hymns unless a candidate rewrite survives the song gates.
Song pyin is rank3_cover_probe.load_pyin on passed-studio.pyin.npz.
Listen chroma lag is not applied. Basic Pitch MIDI of bin k is 21+k.
Vocal CQT bin 0 is MIDI 36. Half-beat windows come from JSON beat_seconds.
Current decoder path is rank3_cover_probe.decode_current.

A peak is a local maximum of the half-beat mean Basic Pitch note curve.
A peak is covered when some written pitch on that half-beat is within
1 semitone of the peak MIDI. Pyin class-in-chord is not a full match test.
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

SONG = Path(__file__).resolve().parent
PARTS = diag.PARTS
RANGES = diag.RANGES
NAMES = diag.NAMES
GATE_CLASS = 122
GATE_BASS = 90
GATE_CLASH = 4.5
GATE_LEAPS = 14
FLOOR_LO = 0.35
FLOOR_HI = 0.45
CQT_LO = 36
CQT_HI = 83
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


def octave_of_written(peak_midi, written):
    pc = int(peak_midi) % 12
    return any(w is not None and int(w) % 12 == pc and abs(int(w) - int(peak_midi)) >= 11 for w in written)


def class_cover(voices, beats, midi):
    hit = heard = 0
    misses = []
    matches = []
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        pc = int(round(sung)) % 12
        if pc in diag.pcs(diag.sounding(voices, i * 2)):
            hit += 1
            matches.append(i)
        else:
            misses.append(i)
    return hit, heard, misses, matches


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


def half_window(beats, slot):
    beat = slot // 2
    t0 = float(beats[beat])
    t1 = float(beats[beat + 1])
    mid = t0 + 0.5 * (t1 - t0)
    if slot % 2 == 0:
        return t0, mid
    return mid, t1


def slot_rewrite(voices, part, slot, pitch):
    idx, note = diag.note_at(voices[part], slot)
    if note is None:
        return insert_silent(voices, part, slot, pitch)
    if note[1] == 1 and note[0] == slot:
        return diag.rewrite_note(voices, part, idx, pitch)
    return diag.fill_silent(voices, slot, part, pitch)


def insert_silent(voices, part, slot, pitch):
    out = [list(notes) for notes in voices]
    out[part].append((slot, 1, int(pitch)))
    out[part] = sorted(out[part], key=lambda n: n[0])
    return out


def metrics(voices, beats, midi, report):
    klass, heard, _miss, _hit = class_cover(voices, beats, midi)
    bass, _ = bass_match(voices, beats, midi)
    return {
        "class": klass,
        "heard": heard,
        "bass": bass,
        "leaps": weak.real_leaps(voices),
        "clash": clash_of(voices, report),
        "notes": sum(len(v) for v in voices),
    }


def attack_class_written(voices, midi, beats, slot):
    beat = slot // 2
    down = diag.downbeat_median(midi, beats, beat)
    if down is None:
        return False
    pc = int(round(down)) % 12
    return pc in diag.pcs(diag.sounding(voices, beat * 2))


def cqt_agrees_peak(cqt_curve, peak_midi, written):
    peak_cqt = cqt_at(cqt_curve, peak_midi)
    if peak_cqt is None:
        return False, None, None, None
    near, dist = nearest_written(peak_midi, written)
    near_cqt = cqt_at(cqt_curve, near) if near is not None else None
    written_cqts = [cqt_at(cqt_curve, w) for w in written if w is not None]
    written_cqts = [v for v in written_cqts if v is not None]
    loudest_written = max(written_cqts) if written_cqts else 0.0
    agrees = peak_cqt >= loudest_written or (near_cqt is not None and peak_cqt > near_cqt)
    return agrees, peak_cqt, near, near_cqt


def scan_halves(voices, beats, note, times, cqt, cqt_times, floor):
    rows = []
    n_slots = 2 * (len(beats) - 1)
    for slot in range(n_slots):
        t0, t1 = half_window(beats, slot)
        mean = bp_mean(note, times, t0, t1)
        cqt_curve = cqt_mean_curve(cqt, cqt_times, t0, t1)
        now = diag.sounding(voices, slot)
        written = [m for m in now if m is not None]
        peaks = peaks_of(mean, floor)
        missing = []
        for midi_n, value in peaks:
            if covered(midi_n, written):
                continue
            agrees, peak_cqt, near, near_cqt = cqt_agrees_peak(cqt_curve, midi_n, written)
            missing.append({
                "midi": midi_n,
                "name": diag.midi_name(midi_n),
                "bp": value,
                "cqt": peak_cqt,
                "cqt_agrees": agrees,
                "near": near,
                "near_name": diag.midi_name(near) if near is not None else "r",
                "near_cqt": near_cqt,
                "near_dist": None if near is None else abs(int(near) - midi_n),
                "octave_ghost": octave_of_written(midi_n, written),
                "class_written": any(w is not None and int(w) % 12 == midi_n % 12 for w in written),
            })
        rows.append({
            "slot": slot,
            "beat": slot / 2,
            "t0": t0,
            "t1": t1,
            "satb": diag.fmt_satb(now),
            "written": now,
            "peaks": peaks,
            "missing": missing,
            "n_peaks": len(peaks),
            "n_missing": len(missing),
            "max_missing_bp": max((m["bp"] for m in missing), default=0.0),
            "sum_missing_bp": sum(m["bp"] for m in missing),
            "any_cqt_agree": any(m["cqt_agrees"] for m in missing),
            "all_cqt_agree": bool(missing) and all(m["cqt_agrees"] for m in missing),
        })
    return rows


def cover_fraction(rows):
    n = len(rows)
    full = sum(1 for r in rows if r["n_missing"] == 0)
    with_peaks = sum(1 for r in rows if r["n_peaks"] > 0)
    full_with_peaks = sum(1 for r in rows if r["n_peaks"] > 0 and r["n_missing"] == 0)
    return {
        "halves": n,
        "full": full,
        "frac": full / n if n else 0.0,
        "with_peaks": with_peaks,
        "full_with_peaks": full_with_peaks,
        "frac_with_peaks": (full_with_peaks / with_peaks) if with_peaks else 0.0,
        "missing_halves": n - full,
        "missing_peaks": sum(r["n_missing"] for r in rows),
        "peaks": sum(r["n_peaks"] for r in rows),
    }


def cluster(rows, class_miss, listen_match, unheard):
    miss_set = set(class_miss)
    match_set = set(listen_match)
    buckets = {
        "class_miss": {"halves": 0, "missing_halves": 0, "missing_peaks": 0, "cqt_agree_peaks": 0},
        "listen_match": {"halves": 0, "missing_halves": 0, "missing_peaks": 0, "cqt_agree_peaks": 0},
        "unheard": {"halves": 0, "missing_halves": 0, "missing_peaks": 0, "cqt_agree_peaks": 0},
    }
    for row in rows:
        beat = int(row["slot"] // 2)
        if beat in miss_set:
            key = "class_miss"
        elif beat in match_set:
            key = "listen_match"
        else:
            key = "unheard"
        buckets[key]["halves"] += 1
        if row["n_missing"]:
            buckets[key]["missing_halves"] += 1
            buckets[key]["missing_peaks"] += row["n_missing"]
            buckets[key]["cqt_agree_peaks"] += sum(1 for m in row["missing"] if m["cqt_agrees"])
    return buckets


def candidate_rows(voices, rows, note, times, cqt, cqt_times, beats, midi, report, floor):
    base = metrics(voices, beats, midi, report)
    found = []
    for row in rows:
        if not row["missing"]:
            continue
        slot = row["slot"]
        t0, t1 = row["t0"], row["t1"]
        mean = bp_mean(note, times, t0, t1)
        cqt_curve = cqt_mean_curve(cqt, cqt_times, t0, t1)
        now = row["written"]
        for miss in row["missing"]:
            cand = int(miss["midi"])
            if miss["bp"] < floor:
                continue
            for part in range(4):
                lo, hi = RANGES[part]
                if not (lo <= cand <= hi):
                    continue
                written = now[part]
                if written is not None and int(written) == cand:
                    continue
                trial_now = list(now)
                trial_now[part] = cand
                if not diag.slot_ok(trial_now):
                    continue
                bp_c = bp_at(mean, cand)
                cqt_c = cqt_at(cqt_curve, cand)
                if written is None:
                    bp_w = 0.0
                    cqt_w = 0.0
                    bp_pref = bp_c >= floor
                    cqt_pref = cqt_c is not None and cqt_c > 0.0
                else:
                    bp_w = bp_at(mean, written)
                    cqt_w = cqt_at(cqt_curve, written)
                    bp_pref = bp_c > bp_w
                    cqt_pref = cqt_c is not None and cqt_w is not None and cqt_c > cqt_w
                if not (bp_pref and cqt_pref):
                    continue
                after = slot_rewrite(voices, part, slot, cand)
                if not diag.slot_ok(diag.sounding(after, slot)):
                    continue
                after_m = metrics(after, beats, midi, report)
                leaps_ok = after_m["leaps"] <= base["leaps"] or (
                    after_m["leaps"] > base["leaps"] and attack_class_written(after, midi, beats, slot)
                    and not attack_class_written(voices, midi, beats, slot)
                )
                gates = (
                    after_m["clash"] <= GATE_CLASH
                    and after_m["bass"] >= GATE_BASS
                    and after_m["class"] >= GATE_CLASS
                    and leaps_ok
                )
                after_now = diag.sounding(after, slot)
                after_written = [m for m in after_now if m is not None]
                after_peaks = peaks_of(mean, floor)
                after_missing = [m for m, _v in after_peaks if not covered(m, after_written)]
                before_missing = {m["midi"] for m in row["missing"]}
                newly = [m for m in after_missing if m not in before_missing]
                left_covered = written is None or covered(written, after_written)
                half = diag.window_median(midi, t0, t1)
                beat = slot // 2
                down = diag.downbeat_median(midi, beats, beat)
                whole = diag.beat_median(midi, beats, beat)
                down_written = (
                    None if down is None
                    else int(round(down)) % 12 in diag.pcs(diag.sounding(voices, beat * 2))
                )
                mixed = (
                    slot % 2 == 0
                    and down is not None
                    and whole is not None
                    and int(round(down)) % 12 != int(round(whole)) % 12
                )
                octave_ghost = octave_of_written(cand, now)
                counts = {}
                for midi_n in now:
                    if midi_n is not None:
                        counts[int(midi_n)] = counts.get(int(midi_n), 0) + 1
                unison_lift = written is not None and counts.get(int(written), 0) >= 2
                reasons = []
                if not gates:
                    reasons.append("song_gates")
                if after_m["leaps"] > base["leaps"]:
                    reasons.append("leaps_rise")
                if cand % 12 not in SCALE:
                    reasons.append("offkey")
                if not miss["cqt_agrees"]:
                    reasons.append("cqt_disagree")
                if len(after_missing) >= row["n_missing"] or newly:
                    reasons.append("cover_not_improved")
                if written is not None and bp_w >= floor and not left_covered:
                    reasons.append("drops_heard_peak")
                if written is not None and not left_covered and cqt_w is not None and cqt_c:
                    if cqt_w >= 0.5 * cqt_c:
                        reasons.append("cqt_still_hears_written")
                if written is not None and bp_w >= floor and not left_covered:
                    reasons.append("bp_still_hears_written")
                if octave_ghost:
                    reasons.append("octave_of_written")
                if mixed:
                    reasons.append("mixed_downbeat")
                if after_m["class"] > base["class"] and down_written:
                    reasons.append("class_gain_downbeat_already_written")
                if half is not None and written is not None and abs(written - half) <= 1.5 and not left_covered:
                    reasons.append("drops_pyin_pitch")
                if unison_lift:
                    reasons.append("unison_lift")
                if written is not None and bp_w < 0.25 and cqt_w is not None and cqt_w >= 0.5:
                    reasons.append("bp_cqt_disagree_written")
                metric_move = (
                    after_m["class"] > base["class"]
                    or after_m["bass"] > base["bass"]
                    or after_m["leaps"] < base["leaps"]
                    or after_m["clash"] < base["clash"]
                )
                if not metric_move:
                    reasons.append("song_metrics_unchanged")
                match = gates and not reasons
                found.append({
                    "slot": slot,
                    "beat": slot / 2,
                    "t0": t0,
                    "part": PARTS[part],
                    "written": diag.midi_name(written),
                    "cand": diag.midi_name(cand),
                    "bp_w": bp_w,
                    "bp_c": bp_c,
                    "cqt_w": cqt_w,
                    "cqt_c": cqt_c,
                    "class": after_m["class"],
                    "bass": after_m["bass"],
                    "leaps": after_m["leaps"],
                    "clash": after_m["clash"],
                    "gates": gates,
                    "match": match,
                    "reasons": reasons,
                    "after_missing": len(after_missing),
                    "bp_still_prefers_written": written is not None and bp_w >= bp_c,
                })
    return found, base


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
    klass, hcls, class_miss, listen_match = class_cover(voices, beats, midi)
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
    print("listen_match_n", len(listen_match), "unheard", (len(beats) - 1) - hcls)
    print("beat39", diag.fmt_satb(diag.sounding(voices, 78)))
    print("decode_current_ends", rank3.decode_current.__code__.co_names[-3:])

    rows35 = scan_halves(voices, beats, note, times, cqt, cqt_times, FLOOR_LO)
    rows45 = scan_halves(voices, beats, note, times, cqt, cqt_times, FLOOR_HI)
    cov35 = cover_fraction(rows35)
    cov45 = cover_fraction(rows45)
    print(
        f"cover35 full {cov35['full']}/{cov35['halves']} frac {cov35['frac']:.4f} "
        f"with_peaks {cov35['full_with_peaks']}/{cov35['with_peaks']} "
        f"missing_halves {cov35['missing_halves']} missing_peaks {cov35['missing_peaks']} "
        f"peaks {cov35['peaks']}"
    )
    print(
        f"cover45 full {cov45['full']}/{cov45['halves']} frac {cov45['frac']:.4f} "
        f"with_peaks {cov45['full_with_peaks']}/{cov45['with_peaks']} "
        f"missing_halves {cov45['missing_halves']} missing_peaks {cov45['missing_peaks']} "
        f"peaks {cov45['peaks']}"
    )

    unheard = [i for i in range(len(beats) - 1) if diag.beat_median(midi, beats, i) is None]
    clus35 = cluster(rows35, class_miss, listen_match, unheard)
    clus45 = cluster(rows45, class_miss, listen_match, unheard)
    print("cluster35", json.dumps(clus35))
    print("cluster45", json.dumps(clus45))

    octave_ghosts = sum(1 for r in rows35 for m in r["missing"] if m["octave_ghost"])
    class_already = sum(1 for r in rows35 for m in r["missing"] if m["class_written"])
    cqt_agree = sum(1 for r in rows35 for m in r["missing"] if m["cqt_agrees"])
    print(
        f"missing35 octave_ghost {octave_ghosts} class_already_written {class_already} "
        f"cqt_agrees {cqt_agree} of {cov35['missing_peaks']}"
    )

    worst = sorted(
        [r for r in rows35 if r["n_missing"]],
        key=lambda r: (-r["n_missing"], -r["max_missing_bp"], -r["sum_missing_bp"], r["slot"]),
    )[:12]
    print("--- worst12 ---")
    for r in worst:
        miss_txt = "; ".join(
            f"{m['name']} bp {m['bp']:.3f} cqt {('%.3f' % m['cqt']) if m['cqt'] is not None else 'na'} "
            f"agree {m['cqt_agrees']} near {m['near_name']}"
            + (" octave" if m["octave_ghost"] else "")
            for m in r["missing"]
        )
        beat = int(r["slot"] // 2)
        kind = "class_miss" if beat in class_miss else ("listen_match" if beat in listen_match else "unheard")
        print(
            f"half {r['beat']:g} t {r['t0']:.3f} SATB {r['satb']} {kind} "
            f"missing {r['n_missing']} | {miss_txt}"
        )

    found, base = candidate_rows(
        voices, rows35, note, times, cqt, cqt_times, beats, midi, report, FLOOR_LO
    )
    gate_survivors = [c for c in found if c["gates"]]
    match_survivors = [c for c in found if c["match"]]
    print(
        f"candidates_bp_cqt_prefer {len(found)} gate_survivors {len(gate_survivors)} "
        f"match_survivors {len(match_survivors)}"
    )
    for c in found:
        print(
            f"  cand half {c['beat']:g} {c['part']} {c['written']}->{c['cand']} "
            f"bp {c['bp_w']:.3f}->{c['bp_c']:.3f} cqt {c['cqt_w']}->{c['cqt_c']} "
            f"class {c['class']} bass {c['bass']} leaps {c['leaps']} clash {c['clash']} "
            f"gates {c['gates']} match {c['match']} {c['reasons']}"
        )
    print("match_survivors", json.dumps(match_survivors, default=str))
    print("VERDICT", "CANDIDATE" if match_survivors else "NO RULE")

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
        "cover35": cov35,
        "cover45": cov45,
        "cluster35": clus35,
        "cluster45": clus45,
        "octave_ghosts": octave_ghosts,
        "class_already": class_already,
        "cqt_agree": cqt_agree,
        "worst12": [
            {
                "beat": r["beat"],
                "t0": r["t0"],
                "satb": r["satb"],
                "missing": r["missing"],
                "kind": (
                    "class_miss" if int(r["slot"] // 2) in class_miss
                    else ("listen_match" if int(r["slot"] // 2) in listen_match else "unheard")
                ),
            }
            for r in worst
        ],
        "candidates": found,
        "gate_survivors": gate_survivors,
        "match_survivors": match_survivors,
        "verdict": "CANDIDATE" if match_survivors else "NO RULE",
    }
    (SONG / "bp-peak-cover.json").write_text(json.dumps(out, indent=2, default=str))
    print("wrote", SONG / "bp-peak-cover.json")


if __name__ == "__main__":
    main()
