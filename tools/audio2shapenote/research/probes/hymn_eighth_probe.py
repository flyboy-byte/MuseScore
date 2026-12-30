#!/usr/bin/env python3
"""Compare Passed All Sorrow eighth-note and same-pitch shares with held-out hymns.

Diagnosis only. Does not edit the engine. Does not reconvert the song.
Does not change passed-studio.json. Does not rerun the model search.
Does not adopt an onset merge.

Held-out hymns are the split holdout entries in dev_leap_check.HYMNS.
Decode path: rank3_cover_probe.decode_current.
Hymn pyin caches are loaded with rank3_cover_probe.load_pyin.
explain_chord_probe.decode_cached is not used.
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
import dev_leap_check as dev
import explain_chord_probe as chord
import rank3_cover_probe as rank3

SONG = Path(__file__).resolve().parent
HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]


def share(n, d):
    return 0.0 if d == 0 else 100.0 * n / d


def count_voices(voices):
    notes = eighths = pairs = same = 0
    durs = Counter()
    for part in voices:
        ordered = sorted(part, key=lambda n: n[0])
        notes += len(ordered)
        for _su, du, _midi in ordered:
            durs[int(du)] += 1
            if int(du) == 1:
                eighths += 1
        for a, b in zip(ordered, ordered[1:]):
            pairs += 1
            if int(a[2]) == int(b[2]):
                same += 1
    return {
        "notes": notes,
        "eighths": eighths,
        "eighth_share": share(eighths, notes),
        "pairs": pairs,
        "same": same,
        "same_share": share(same, pairs),
        "durs": dict(sorted(durs.items())),
    }


def count_json(report):
    voices = chord.voices_from_json(report)
    got = count_voices(voices)
    json_eighths = sum(1 for n in report["notes"] if float(n["beats"]) == 0.5)
    got["json_notes"] = len(report["notes"])
    got["json_eighths"] = json_eighths
    return got


def count_truth(hymn):
    truth, score = dev.truth_notes(hymn)
    sec = 60.0 / float(score["bpm"])
    by_part = {}
    durs = Counter()
    slot_durs = Counter()
    notes = eighths = shorter = 0
    for part, t0, t1, midi in truth:
        d_beats = (t1 - t0) / sec
        d_slots = d_beats * 2.0
        durs[round(d_beats, 6)] += 1
        slot_durs[round(d_slots, 6)] += 1
        notes += 1
        if abs(d_slots - 1.0) < 1e-6:
            eighths += 1
        if d_slots < 1.0 - 1e-6:
            shorter += 1
        by_part.setdefault(part, []).append((t0, midi))
    pairs = same = 0
    for part, rows in by_part.items():
        rows = sorted(rows)
        for a, b in zip(rows, rows[1:]):
            pairs += 1
            if int(a[1]) == int(b[1]):
                same += 1
    integer_slots = all(abs(s - round(s)) < 1e-6 for s in slot_durs)
    return {
        "notes": notes,
        "eighths": eighths,
        "eighth_share": share(eighths, notes),
        "pairs": pairs,
        "same": same,
        "same_share": share(same, pairs),
        "durs_beats": dict(sorted(durs.items())),
        "durs_slots": dict(sorted(slot_durs.items())),
        "shorter_than_slot": shorter,
        "integer_slots": integer_slots,
        "bpm": score["bpm"],
        "meter": score["meter"],
        "fifths": score["fifths"],
    }


def pyin_cache_info(path, wav):
    raw = np.load(path)["midi"]
    finite = raw[np.isfinite(raw)]
    raw_median = float(np.median(finite)) if len(finite) else float("nan")
    converted = rank3.load_pyin(path, wav)
    conv_finite = converted[np.isfinite(converted)]
    conv_median = float(np.median(conv_finite)) if len(conv_finite) else float("nan")
    heuristic_converted = bool(len(finite) and raw_median > 80)
    return {
        "raw_median": raw_median,
        "converted_median": conv_median,
        "heuristic_converted": heuristic_converted,
        "n": int(len(raw)),
    }


def pooled(rows, key_n, key_e, key_p, key_s):
    notes = sum(r[key_n] for r in rows)
    eighths = sum(r[key_e] for r in rows)
    pairs = sum(r[key_p] for r in rows)
    same = sum(r[key_s] for r in rows)
    return notes, eighths, share(eighths, notes), pairs, same, share(same, pairs)


def main():
    print("HYMN eighth-note comparison", flush=True)
    print("decoder rank3_cover_probe.decode_current", flush=True)
    print("pyin rank3_cover_probe.load_pyin", flush=True)
    print("not used: explain_chord_probe.decode_cached", flush=True)
    print(f"holdout hymns: {', '.join(h['name'] for h in HOLD)}", flush=True)

    report = json.loads((SONG / "passed-studio.json").read_text())
    song = count_json(report)
    print(
        f"SONG notes {song['notes']} eighths {song['eighths']}/{song['notes']} "
        f"({song['eighth_share']:.2f}%) same-pitch {song['same']}/{song['pairs']} "
        f"({song['same_share']:.2f}%) json_eighths {song['json_eighths']}/{song['json_notes']} "
        f"durs {song['durs']}",
        flush=True,
    )

    decode_rows = []
    truth_rows = []
    for hymn in HOLD:
        name = hymn["name"]
        wav, hymn_report = dev.classic_report(name)
        note, onset, times = dev.activations(name, wav)
        cache = SONG / "dev-cache" / name / "pyin.npz"
        pyin = pyin_cache_info(cache, wav)
        print(
            f"PYIN {name}: raw_median {pyin['raw_median']:.2f} "
            f"load_pyin_median {pyin['converted_median']:.2f} "
            f"heuristic_converted {pyin['heuristic_converted']} n {pyin['n']}",
            flush=True,
        )
        voices = rank3.decode_current(
            note, onset, times, hymn_report["sharps"], hymn_report["beat_seconds"], wav
        )
        dec = count_voices(voices)
        dec["name"] = name
        decode_rows.append(dec)
        print(
            f"DECODE {name}: notes {dec['notes']} eighths {dec['eighths']}/{dec['notes']} "
            f"({dec['eighth_share']:.2f}%) same-pitch {dec['same']}/{dec['pairs']} "
            f"({dec['same_share']:.2f}%) durs {dec['durs']}",
            flush=True,
        )
        truth = count_truth(hymn)
        truth["name"] = name
        truth_rows.append(truth)
        print(
            f"TRUTH {name}: notes {truth['notes']} eighths {truth['eighths']}/{truth['notes']} "
            f"({truth['eighth_share']:.2f}%) same-pitch {truth['same']}/{truth['pairs']} "
            f"({truth['same_share']:.2f}%) meter {truth['meter']} bpm {truth['bpm']} "
            f"slot_durs {truth['durs_slots']} shorter_than_slot {truth['shorter_than_slot']} "
            f"integer_slots {truth['integer_slots']}",
            flush=True,
        )

    dn, de, des, dp, ds, dss = pooled(decode_rows, "notes", "eighths", "pairs", "same")
    tn, te, tes, tp, ts, tss = pooled(truth_rows, "notes", "eighths", "pairs", "same")
    d_e_shares = [r["eighth_share"] for r in decode_rows]
    d_s_shares = [r["same_share"] for r in decode_rows]
    t_e_shares = [r["eighth_share"] for r in truth_rows]
    t_s_shares = [r["same_share"] for r in truth_rows]
    print(
        f"DECODE POOLED notes {dn} eighths {de}/{dn} ({des:.2f}%) "
        f"same-pitch {ds}/{dp} ({dss:.2f}%) "
        f"eighth_range {min(d_e_shares):.2f}-{max(d_e_shares):.2f} "
        f"same_range {min(d_s_shares):.2f}-{max(d_s_shares):.2f}",
        flush=True,
    )
    print(
        f"TRUTH POOLED notes {tn} eighths {te}/{tn} ({tes:.2f}%) "
        f"same-pitch {ts}/{tp} ({tss:.2f}%) "
        f"eighth_range {min(t_e_shares):.2f}-{max(t_e_shares):.2f} "
        f"same_range {min(t_s_shares):.2f}-{max(t_s_shares):.2f}",
        flush=True,
    )
    song_out_decode = song["eighth_share"] > max(d_e_shares) or song["eighth_share"] < min(d_e_shares)
    song_out_truth = song["eighth_share"] > max(t_e_shares) or song["eighth_share"] < min(t_e_shares)
    print(
        f"SONG eighth {song['eighth_share']:.2f}% outside decode range {song_out_decode} "
        f"outside truth range {song_out_truth}",
        flush=True,
    )
    print(
        f"SONG same-pitch {song['same_share']:.2f}% decode range "
        f"{min(d_s_shares):.2f}-{max(d_s_shares):.2f} truth range "
        f"{min(t_s_shares):.2f}-{max(t_s_shares):.2f}",
        flush=True,
    )
    print("TRUTH durations: truth_notes returns seconds. parse_abc durations are quarter-note beats.", flush=True)
    print("A truth eighth is 0.5 quarter-note beats, which is 1 half-beat slot after *2.", flush=True)
    print("decode_current voices already use half-beat slots: du==1 is one half-beat slot.", flush=True)
    print("JSON beats==0.5 is one half-beat slot.", flush=True)


if __name__ == "__main__":
    main()
