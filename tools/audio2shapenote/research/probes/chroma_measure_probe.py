#!/usr/bin/env python3
"""Per-measure chroma of the aligned recording against the score render.

Reuses listen.py load, chroma, align, midi_of, and sounding. Does not rewrite
listen.py. Does not edit the engine. Does not reconvert the MP3.

Chroma lag lines score audio up with the recording. Vocal pitch is sampled on
recording beat_seconds, with no lag. listen.py --vocals uses vocals.wav for
both chroma and pyin; this probe does the same so measure chroma matches
passed-studio.listen.fixed.txt.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("MKL_NUM_THREADS", "4")
os.environ.setdefault("NUMBA_NUM_THREADS", "4")

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT)]
import listen

NAMES = listen.NAMES
# E major: E F# G# A B C# D#
E_MAJOR = {4, 6, 8, 9, 11, 1, 3}
CHORDS = [{0, 4, 7}, {0, 3, 7}, {0, 4, 7, 10}]
RARE = [{0, 3, 6}, {0, 4, 8}, {0, 3, 7, 10}, {0, 4, 7, 11}, {0, 3, 6, 10}, {0, 3, 6, 9}]
SR = 22050
HOP = 512
LAG_EXPECTED = -49
CHROMA_LOW = 0.80
COVER_HIDE = 0.50
TOP_N = 4

RECORDING = Path("<repo>/Doyle Lawson & Quicksilver - Passed All Sorrow - (original Kbps).mp3")
SCORE_MP3 = HERE / "passed-studio.mp3"
REPORT = HERE / "passed-studio.json"
VOCALS = HERE / "vocals.wav"
PYIN_CACHE = HERE / "passed-studio.pyin.npz"
OUT_JSON = HERE / "chroma_measure_probe.json"


def is_chord(pcs):
    pcs = set(pcs)
    if not pcs:
        return True
    shapes = CHORDS + RARE if len(pcs) >= 3 else CHORDS[:2]
    return any(pcs <= {(x + r) % 12 for x in s} for s in shapes for r in range(12))


def legal_in_e_major(pcs):
    pcs = set(pcs)
    return bool(pcs) and pcs <= E_MAJOR and is_chord(pcs)


def pc_names(pcs):
    return " ".join(NAMES[p] for p in sorted(pcs))


def top_classes(vec, n=TOP_N):
    order = np.argsort(vec)[::-1]
    total = float(np.sum(vec) + 1e-9)
    return [
        {"pc": int(i), "name": NAMES[int(i)], "share": round(float(vec[i]) / total, 3)}
        for i in order[:n]
    ]


def cosine(a, b):
    return float(a @ b / ((np.linalg.norm(a) * np.linalg.norm(b)) + 1e-9))


def measure_of(beat, pickup, meter):
    if pickup and beat < pickup:
        return 0
    return int((beat - pickup) // meter) + 1


def chroma_at(rec_chroma, score_chroma, rec_frame, lag):
    score_frame = rec_frame + lag
    if 0 <= score_frame < score_chroma.shape[1] and 0 <= rec_frame < rec_chroma.shape[1]:
        return cosine(rec_chroma[:, rec_frame], score_chroma[:, score_frame]), rec_frame, score_frame
    return 0.0, rec_frame, score_frame


def window_mean_chroma(chroma, start, end):
    a = max(0, start)
    b = min(chroma.shape[1], max(a + 1, end))
    if a >= chroma.shape[1]:
        return np.zeros(12)
    return chroma[:, a:b].mean(axis=1)


def load_or_compute_pyin(vocals_y, sr):
    midi = listen.vocal_f0(vocals_y, sr)
    if PYIN_CACHE.exists():
        cached = np.load(PYIN_CACHE)["midi"]
        same = cached.shape == midi.shape and np.allclose(
            np.nan_to_num(cached, nan=-999), np.nan_to_num(midi, nan=-999), atol=1e-3
        )
    else:
        same = False
    return midi, same


def main():
    report = json.loads(REPORT.read_text())
    notes = report["notes"]
    beats = report["beat_seconds"]
    meter = int(str(report["time_signature"]).split("/")[0])
    pickup = float(report.get("pickup_beats") or 0)

    rec, sr = listen.load(VOCALS)
    mix, _ = listen.load(RECORDING, sr)
    score, _ = listen.load(SCORE_MP3, sr)
    rec_chroma = listen.chroma(rec, sr)
    mix_chroma = listen.chroma(mix, sr)
    score_chroma = listen.chroma(score, sr)
    lag, aligned = listen.align(rec_chroma, score_chroma)
    mix_lag, mix_aligned = listen.align(mix_chroma, score_chroma)

    midi, cache_matches = load_or_compute_pyin(rec, sr)

    rows = []
    heard = 0
    in_chord = 0
    for i, t in enumerate(beats[:-1]):
        end = beats[i + 1] if i + 1 < len(beats) else t + 0.4
        f0_a = int(round(t * sr / HOP))
        f0_b = int(round(end * sr / HOP))
        window = midi[max(0, f0_a):max(0, f0_b)]
        window = window[np.isfinite(window)]
        frame = int(round(t * sr / HOP))
        sim, rec_frame, score_frame = chroma_at(rec_chroma, score_chroma, frame, lag)
        mix_sim, _, _ = chroma_at(mix_chroma, score_chroma, frame, mix_lag)
        rec_win = window_mean_chroma(rec_chroma, f0_a, f0_b)
        score_win = window_mean_chroma(score_chroma, f0_a + lag, f0_b + lag)
        win_sim = cosine(rec_win, score_win)
        now = listen.sounding(notes, float(i))
        written_pcs = {listen.midi_of(n["pitch"]) % 12 for n in now}
        written_pitches = sorted({n["pitch"] for n in now})
        rec_top = top_classes(rec_chroma[:, rec_frame] if 0 <= rec_frame < rec_chroma.shape[1] else rec_win)
        rec_win_top = top_classes(rec_win)
        score_top = top_classes(
            score_chroma[:, score_frame] if 0 <= score_frame < score_chroma.shape[1] else score_win
        )
        sung = None
        pc = None
        in_score = None
        if len(window):
            heard += 1
            sung_midi = float(np.median(window))
            pc = int(round(sung_midi)) % 12
            sung = NAMES[pc]
            in_score = pc in written_pcs
            if in_score:
                in_chord += 1
        rec_vec = rec_chroma[:, rec_frame] if 0 <= rec_frame < rec_chroma.shape[1] else rec_win
        rec_rank = {NAMES[p]: int(np.argsort(rec_vec)[::-1].tolist().index(p) + 1) for p in written_pcs}
        rec_share = {
            NAMES[p]: round(float(rec_vec[p]) / float(np.sum(rec_vec) + 1e-9), 3) for p in written_pcs
        }
        absent = [
            NAMES[p]
            for p in sorted(written_pcs)
            if rec_share[NAMES[p]] < 0.06 and rec_rank[NAMES[p]] > 4
        ]
        rows.append({
            "beat": i,
            "seconds": round(float(t), 3),
            "measure": measure_of(i, pickup, meter),
            "heard": sung is not None,
            "sung": sung,
            "sung_midi": None if sung is None else round(float(np.median(window)), 1),
            "in_score": in_score,
            "chroma": round(sim, 3),
            "chroma_window": round(win_sim, 3),
            "mix_chroma": round(mix_sim, 3),
            "written": written_pitches,
            "written_pcs": sorted(written_pcs),
            "written_pc_names": pc_names(written_pcs),
            "legal_e_major": legal_in_e_major(written_pcs),
            "is_chord": is_chord(written_pcs),
            "in_key": written_pcs <= E_MAJOR if written_pcs else True,
            "rec_top": rec_top,
            "rec_win_top": rec_win_top,
            "score_top": score_top,
            "written_rec_rank": rec_rank,
            "written_rec_share": rec_share,
            "written_absent_from_rec": absent,
            "rec_frame": rec_frame,
            "score_frame": score_frame,
        })

    measures = {}
    for row in rows:
        measures.setdefault(row["measure"], []).append(row)

    measure_table = []
    for measure, group in sorted(measures.items()):
        heard_rows = [r for r in group if r["heard"]]
        chroma_rows = heard_rows if heard_rows else group
        chroma_mean = float(np.mean([r["chroma"] for r in chroma_rows]))
        window_mean = float(np.mean([r["chroma_window"] for r in chroma_rows]))
        mix_mean = float(np.mean([r["mix_chroma"] for r in chroma_rows]))
        cover = (
            sum(1 for r in heard_rows if r["in_score"]) / len(heard_rows) if heard_rows else None
        )
        written_pcs = set()
        rec_acc = np.zeros(12)
        score_acc = np.zeros(12)
        for r in group:
            written_pcs.update(r["written_pcs"])
            rf, sf = r["rec_frame"], r["score_frame"]
            if 0 <= rf < rec_chroma.shape[1]:
                rec_acc += rec_chroma[:, rf]
            if 0 <= sf < score_chroma.shape[1]:
                score_acc += score_chroma[:, sf]
        measure_table.append({
            "measure": measure,
            "seconds": group[0]["seconds"],
            "beats": [r["beat"] for r in group],
            "heard_beats": len(heard_rows),
            "chroma": round(chroma_mean, 3),
            "chroma_window": round(window_mean, 3),
            "mix_chroma": round(mix_mean, 3),
            "sung_class_cover": None if cover is None else round(cover, 3),
            "sung_missing": None if cover is None else round(100 * (1 - cover), 1),
            "written_pcs": pc_names(written_pcs),
            "rec_top": top_classes(rec_acc),
            "score_top": top_classes(score_acc),
            "legal_beats": sum(1 for r in group if r["legal_e_major"]),
            "n_beats": len(group),
        })

    low = [m for m in measure_table if m["chroma"] < CHROMA_LOW]
    hidden = [
        m for m in measure_table
        if m["chroma"] < CHROMA_LOW
        and m["sung_class_cover"] is not None
        and m["sung_class_cover"] >= COVER_HIDE
    ]

    # Measure 19 lag sweep: does a nearby lag restore chroma?
    m19 = next(m for m in measure_table if m["measure"] == 19)
    m19_rows = [r for r in rows if r["measure"] == 19]
    lag_sweep = []
    for trial in range(lag - 20, lag + 21):
        sims = []
        for r in m19_rows:
            if not r["heard"]:
                continue
            sim, _, _ = chroma_at(rec_chroma, score_chroma, r["rec_frame"], trial)
            sims.append(sim)
        if sims:
            lag_sweep.append({"lag": trial, "chroma": round(float(np.mean(sims)), 3)})
    best_local = max(lag_sweep, key=lambda x: x["chroma"]) if lag_sweep else None

    # Score-render chroma vs written pitch classes on m.19: is the MP3 the page?
    m19_detail = []
    for r in m19_rows:
        m19_detail.append({
            "beat": r["beat"],
            "seconds": r["seconds"],
            "heard": r["heard"],
            "sung": r["sung"],
            "in_score": r["in_score"],
            "chroma": r["chroma"],
            "chroma_window": r["chroma_window"],
            "mix_chroma": r["mix_chroma"],
            "written": r["written"],
            "written_pcs": r["written_pc_names"],
            "legal_e_major": r["legal_e_major"],
            "is_chord": r["is_chord"],
            "in_key": r["in_key"],
            "rec_top": r["rec_top"],
            "rec_win_top": r["rec_win_top"],
            "score_top": r["score_top"],
            "written_rec_rank": r["written_rec_rank"],
            "written_rec_share": r["written_rec_share"],
            "written_absent_from_rec": r["written_absent_from_rec"],
        })

    low_detail = []
    for m in low:
        beats_out = []
        for r in measures[m["measure"]]:
            beats_out.append({
                "beat": r["beat"],
                "seconds": r["seconds"],
                "heard": r["heard"],
                "sung": r["sung"],
                "in_score": r["in_score"],
                "chroma": r["chroma"],
                "chroma_window": r["chroma_window"],
                "written": r["written"],
                "written_pcs": r["written_pc_names"],
                "legal_e_major": r["legal_e_major"],
                "is_chord": r["is_chord"],
                "in_key": r["in_key"],
                "rec_top": r["rec_top"],
                "score_top": r["score_top"],
                "written_rec_rank": r["written_rec_rank"],
                "written_rec_share": r["written_rec_share"],
                "written_absent_from_rec": r["written_absent_from_rec"],
            })
        low_detail.append({
            "measure": m["measure"],
            "seconds": m["seconds"],
            "chroma": m["chroma"],
            "chroma_window": m["chroma_window"],
            "sung_class_cover": m["sung_class_cover"],
            "sung_missing": m["sung_missing"],
            "written_pcs": m["written_pcs"],
            "rec_top": m["rec_top"],
            "beats": beats_out,
        })

    # Repeated written-class absences on low-chroma, high-cover measures.
    absence_counts = {}
    for m in hidden:
        for b in next(d["beats"] for d in low_detail if d["measure"] == m["measure"]):
            for name in b["written_absent_from_rec"]:
                absence_counts[name] = absence_counts.get(name, 0) + 1

    summary = {
        "lag": lag,
        "align_chroma": None if aligned is None else round(aligned, 3),
        "lag_matches_listen": lag == LAG_EXPECTED,
        "mix_lag": mix_lag,
        "mix_align_chroma": None if mix_aligned is None else round(mix_aligned, 3),
        "pyin_cache_matches_current_vocals": cache_matches,
        "beats_heard": heard,
        "sung_pitch_in_score": round(100 * in_chord / heard, 1) if heard else 0,
        "n_measures": len(measure_table),
        "low_chroma_measures": [m["measure"] for m in low],
        "hidden_harmony_measures": [m["measure"] for m in hidden],
        "hidden_count": len(hidden),
        "measure_19": {
            "chroma": m19["chroma"],
            "chroma_window": m19["chroma_window"],
            "mix_chroma": m19["mix_chroma"],
            "sung_class_cover": m19["sung_class_cover"],
            "best_local_lag": best_local,
            "lag_sweep": lag_sweep,
            "beats": m19_detail,
        },
        "absence_counts_on_hidden": absence_counts,
        "measures": measure_table,
        "low_detail": low_detail,
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2) + "\n")

    print(f"lag {lag}  align_chroma {summary['align_chroma']}  expected {LAG_EXPECTED}")
    print(f"mix lag {mix_lag}  mix align {summary['mix_align_chroma']}")
    print(f"pyin cache matches current vocals: {cache_matches}")
    print(f"sung class in chord {in_chord}/{heard} = {summary['sung_pitch_in_score']}%")
    print(f"measures {len(measure_table)}  chroma<{CHROMA_LOW}: {summary['low_chroma_measures']}")
    print(f"hidden (chroma<{CHROMA_LOW} and cover>={COVER_HIDE}): {summary['hidden_count']} {summary['hidden_harmony_measures']}")
    print("measure  chroma  window  mix  cover  written_pcs  rec_top")
    for m in measure_table:
        cover = "  n/a" if m["sung_class_cover"] is None else f"{m['sung_class_cover']:.2f}"
        rec = " ".join(t["name"] for t in m["rec_top"])
        flag = " LOW" if m["chroma"] < CHROMA_LOW else ""
        print(
            f"  m.{m['measure']:<3} {m['chroma']:.3f}  {m['chroma_window']:.3f}  "
            f"{m['mix_chroma']:.3f}  {cover}  {m['written_pcs']:<16}  {rec}{flag}"
        )
    print("measure 19 beats:")
    for b in m19_detail:
        rec = " ".join(f"{t['name']}:{t['share']}" for t in b["rec_top"])
        print(
            f"  beat {b['beat']} {b['seconds']}s sung {b['sung']} chroma {b['chroma']} "
            f"win {b['chroma_window']} written {b['written']} pcs {b['written_pcs']} "
            f"legal {b['legal_e_major']} rec {rec} absent {b['written_absent_from_rec']}"
        )
    print(f"m.19 best local lag {best_local}")
    print(f"wrote {OUT_JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
