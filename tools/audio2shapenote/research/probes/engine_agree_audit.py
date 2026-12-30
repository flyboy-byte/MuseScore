#!/usr/bin/env python3
"""Independent remesure of the engine-agree survey. Does not edit the engine.

Does not reconvert the MP3. Does not write passed-studio.json or passed-octave.json.
Song pyin is loaded from passed-studio.pyin.npz as MIDI. Listen chroma lag is not
applied. Half windows use JSON beat_seconds. Parent counts are not copied.
"""
import hashlib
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

SONG = Path(__file__).resolve().parent
ROOT = SONG.parents[2]
sys.path.insert(0, str(ROOT))
import v2

NAMES = "C C# D D# E F F# G G# A A# B".split()
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
SR, HOP = 22050, 512
CHORDS = [{0, 4, 7}, {0, 3, 7}, {0, 4, 7, 10}]
RARE = [{0, 3, 6}, {0, 4, 8}, {0, 3, 7, 10}, {0, 4, 7, 11}, {0, 3, 6, 10}, {0, 3, 6, 9}]
FRAME_HALVES = (68.5, 85.5, 157.0)
MOVES = (
    (31.5, 3, 42),
    (68.5, 3, 43),
    (85.5, 2, 47),
    (85.5, 3, 47),
    (154.5, 3, 43),
    (157.0, 2, 56),
    (162.0, 2, 56),
    (178.5, 3, 43),
)


def midi_of(name):
    letter, rest, alter = name[0], name[1:], 0
    while rest[:1] in "-#":
        alter += -1 if rest[0] == "-" else 1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + STEP[letter] + alter


def name_of(midi_n):
    if midi_n is None:
        return "-"
    midi_n = int(midi_n)
    return f"{NAMES[midi_n % 12]}{midi_n // 12 - 1}"


def voices_from_json(report):
    names = report["voices"]
    parts = [[] for _ in names]
    for note in report["notes"]:
        part = names.index(note["voice"])
        start = int(round(float(note["beat"]) * 2))
        dur = max(1, int(round(float(note["beats"]) * 2)))
        parts[part].append((start, dur, midi_of(note["pitch"])))
    return [sorted(part, key=lambda item: item[0]) for part in parts]


def sounding(voices, slot):
    now = []
    for part in voices:
        pitch = None
        for start, dur, midi_n in part:
            if start <= slot < start + dur:
                pitch = int(midi_n)
                break
        now.append(pitch)
    return now


def order_ok(now):
    heard = [m for m in now if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def window_slice(midi, t0, t1):
    a = int(round(float(t0) * SR / HOP))
    b = int(round(float(t1) * SR / HOP))
    return midi[max(0, a):max(a + 1, b)], a, b


def window_median(midi, t0, t1):
    window, a, b = window_slice(midi, t0, t1)
    voiced = window[np.isfinite(window)]
    if len(voiced) == 0:
        return None, 0, int(len(window)), a, b
    return float(np.median(voiced)), int(len(voiced)), int(len(window)), a, b


def half_bounds(beats, beat, half):
    t0 = float(beats[beat])
    t1 = float(beats[beat + 1])
    mid = t0 + 0.5 * (t1 - t0)
    if half == 0:
        return t0, mid
    return mid, t1


def bp_mean(note, times, t0, t1):
    i, j = np.searchsorted(times, [t0, t1])
    window = note[i:max(j, i + 1)]
    return window.mean(axis=0)


def cqt_mean(cqt, times, t0, t1):
    mask = (times >= t0) & (times < t1)
    if not np.any(mask):
        return np.zeros(cqt.shape[0], float)
    return np.abs(cqt)[:, mask].mean(axis=1)


def loudest_class(curve, midi0):
    best = {}
    for i, value in enumerate(curve):
        midi_n = midi0 + i
        pc = midi_n % 12
        strength = float(value)
        if pc not in best or strength > best[pc][0]:
            best[pc] = (strength, midi_n)
    pc = max(best, key=lambda item: best[item][0])
    return pc, best[pc][1], best[pc][0]


def class_octave(curve, midi0, pc):
    best_v, best_m = -1.0, None
    for i, value in enumerate(curve):
        midi_n = midi0 + i
        if midi_n % 12 == pc and float(value) > best_v:
            best_v, best_m = float(value), midi_n
    return best_m, best_v


def strength_at(curve, midi0, midi_n):
    idx = int(midi_n) - midi0
    if idx < 0 or idx >= len(curve):
        return 0.0
    return float(curve[idx])


def rewrite_half(voices, part, slot, pitch):
    idx = None
    note = None
    for i, item in enumerate(voices[part]):
        if item[0] <= slot < item[0] + item[1]:
            idx, note = i, item
            break
    if note is None:
        return None
    out = [list(notes) for notes in voices]
    start, dur, old = note
    if dur == 1 and start == slot:
        out[part][idx] = (start, dur, int(pitch))
        return out
    rebuilt = []
    for j, (su, du, midi_n) in enumerate(out[part]):
        if j != idx:
            rebuilt.append((su, du, midi_n))
            continue
        if slot > su:
            rebuilt.append((su, slot - su, midi_n))
        rebuilt.append((slot, 1, int(pitch)))
        end = su + du
        if slot + 1 < end:
            rebuilt.append((slot + 1, end - (slot + 1), midi_n))
    out[part] = rebuilt
    return out


def legal_moves(voices, slot, pc, target):
    now = sounding(voices, slot)
    found = []
    for part, old in enumerate(now):
        if old is None or old == target:
            continue
        lo, hi = RANGES[part]
        if not lo <= target <= hi:
            continue
        trial = rewrite_half(voices, part, slot, target)
        if trial is None:
            continue
        after = sounding(trial, slot)
        pcs = {m % 12 for m in after if m is not None}
        if pc not in pcs:
            continue
        if not v2.is_chord(pcs) or not order_ok(after):
            continue
        in_range = all(
            m is None or RANGES[i][0] <= m <= RANGES[i][1] for i, m in enumerate(after)
        )
        if not in_range:
            continue
        found.append((PARTS[part], name_of(old), name_of(target)))
    return found


def real_leaps(voices):
    count = 0
    for notes in voices:
        for prev, dest in zip(notes, notes[1:]):
            gap = dest[0] - (prev[0] + prev[1])
            if gap <= 4 and abs(int(dest[2]) - int(prev[2])) >= 8:
                count += 1
    return count


def local_is_chord(pcs):
    shapes = CHORDS + RARE if len(pcs) >= 3 else CHORDS[:2]
    return any(pcs <= {(x + r) % 12 for x in s} for s in shapes for r in range(12))


def clash_pct(voices):
    parts = [[[su / 2.0, du / 2.0, m] for su, du, m in part] for part in voices]
    edges = sorted({e for part in parts for t, d, _ in part for e in (t, t + d)})
    sounding_len = clash_len = 0.0
    index = [0] * len(parts)
    for a, b in zip(edges, edges[1:]):
        now = []
        for i, part in enumerate(parts):
            while index[i] < len(part) and part[index[i]][0] + part[index[i]][1] <= a:
                index[i] += 1
            if index[i] < len(part) and part[index[i]][0] <= a:
                now.append(part[index[i]][2])
        length = float(b - a)
        if len(now) >= 3:
            sounding_len += length
            clash_len += 0 if local_is_chord({m % 12 for m in now}) else length
    return round(100 * clash_len / sounding_len, 1) if sounding_len else 0.0


def score_metrics(voices, beats, midi):
    notes = sum(len(part) for part in voices)
    heard = class_hit = bass_hit = 0
    for i in range(len(beats) - 1):
        sung, _, _, _, _ = window_median(midi, beats[i], beats[i + 1])
        if sung is None:
            continue
        heard += 1
        pc = int(round(sung)) % 12
        if pc in {m % 12 for m in sounding(voices, i * 2) if m is not None}:
            class_hit += 1
        bass = sounding(voices, i * 2)[3]
        if bass is not None and abs(bass - sung) <= 1.5:
            bass_hit += 1
    return {
        "notes": notes,
        "class": class_hit,
        "heard": heard,
        "bass": bass_hit,
        "leaps": real_leaps(voices),
        "clash": clash_pct(voices),
    }


def slot_of(beat_half):
    beat = int(beat_half)
    half = 0 if beat_half == beat else 1
    return beat, half, beat * 2 + half


def main():
    studio_path = SONG / "passed-studio.json"
    octave_path = SONG / "passed-octave.json"
    studio_bytes = studio_path.read_bytes()
    octave_bytes = octave_path.read_bytes()
    identical = studio_bytes == octave_bytes
    print(
        f"JSON identical {identical} sha256 {hashlib.sha256(studio_bytes).hexdigest()} "
        f"bytes {len(studio_bytes)}",
        flush=True,
    )
    report = json.loads(studio_bytes)
    voices = voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    pyin = np.load(SONG / "passed-studio.pyin.npz")["midi"]
    pyin_med = float(np.nanmedian(pyin))
    print(
        f"pyin frames {len(pyin)} nanmedian {pyin_med:.5f} already MIDI, not converted",
        flush=True,
    )
    cache = np.load(SONG / "v2-cache.npz")
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    print(
        f"bp note {cache['note'].shape} times {cache['times'].shape} "
        f"cqt {cqt_z['cqt'].shape} times {cqt_z['times'].shape} "
        f"wav {(SONG / 'vocals.wav').stat().st_size} beats {len(beats)}",
        flush=True,
    )
    print(
        f"engine {report.get('engine')} key {report.get('key')} bpm {report.get('bpm')} "
        f"meter {report.get('meter')} pickup {report.get('pickup')}",
        flush=True,
    )

    base = score_metrics(voices, beats, pyin)
    print(
        f"BASE notes {base['notes']} json_notes {len(report['notes'])} "
        f"class {base['class']}/{base['heard']} bass {base['bass']} "
        f"leaps {base['leaps']} clash {base['clash']}",
        flush=True,
    )

    halves = engine_agree = missing = pyin_same = pyin_other = pyin_silent = 0
    legal_halves = blocked_halves = 0
    rows = []
    for beat in range(len(beats) - 1):
        for half in (0, 1):
            slot = beat * 2 + half
            t0, t1 = half_bounds(beats, beat, half)
            bp = bp_mean(cache["note"], cache["times"], t0, t1)
            curve = cqt_mean(cqt_z["cqt"], cqt_z["times"], t0, t1)
            bp_pc, bp_midi, bp_v = loudest_class(bp, 21)
            cq_pc, cq_midi, cq_v = loudest_class(curve, 36)
            halves += 1
            if bp_pc != cq_pc:
                continue
            engine_agree += 1
            now = sounding(voices, slot)
            written = {m % 12 for m in now if m is not None}
            if bp_pc in written:
                continue
            missing += 1
            med, n_voiced, n_frames, _, _ = window_median(pyin, t0, t1)
            if med is None:
                pyin_silent += 1
                pyin_name = "silent"
                pyin_pc = None
            else:
                pyin_pc = int(round(float(med))) % 12
                pyin_name = f"{NAMES[pyin_pc]} {med:.2f}"
                if pyin_pc == bp_pc:
                    pyin_same += 1
                else:
                    pyin_other += 1
            target, target_v = class_octave(bp, 21, bp_pc)
            moves = legal_moves(voices, slot, bp_pc, target)
            if moves:
                legal_halves += 1
            else:
                blocked_halves += 1
            row = {
                "beat": beat + 0.5 * half,
                "half": "down" if half == 0 else "off",
                "pc": NAMES[bp_pc],
                "bp": (name_of(bp_midi), bp_v),
                "cqt": (name_of(cq_midi), cq_v),
                "pyin": pyin_name,
                "pyin_pc": pyin_pc,
                "voiced": n_voiced,
                "frames": n_frames,
                "chord": [name_of(m) for m in now],
                "target": (name_of(target), target_v),
                "moves": moves,
            }
            rows.append(row)
            print(
                f"{row['beat']:6.1f} {row['half']} engine {row['pc']} "
                f"BP {row['bp'][0]} {bp_v:.3f} CQT {row['cqt'][0]} {cq_v:.3f} "
                f"pyin {pyin_name} voiced {n_voiced}/{n_frames} "
                f"chord {' '.join(row['chord'])} target {row['target'][0]} "
                f"legal_moves {len(moves)} {moves}",
                flush=True,
            )

    print(
        f"halves {halves} engine-agree {engine_agree} missing {missing} "
        f"pyin-same {pyin_same} pyin-other {pyin_other} pyin-silent {pyin_silent}",
        flush=True,
    )
    print(f"legal one-part {legal_halves} blocked {blocked_halves}", flush=True)
    print(
        "missing halves:",
        " ".join(f"{row['beat']:.1f}" for row in rows),
        flush=True,
    )
    print(
        "legal halves:",
        " ".join(f"{row['beat']:.1f}" for row in rows if row["moves"]) or "none",
        flush=True,
    )
    print(
        "blocked halves:",
        " ".join(f"{row['beat']:.1f}" for row in rows if not row["moves"]) or "none",
        flush=True,
    )

    print("MOVE SCORES", flush=True)
    for beat_half, part, target in MOVES:
        beat, half, slot = slot_of(beat_half)
        now = sounding(voices, slot)
        old = now[part]
        trial = rewrite_half(voices, part, slot, target)
        after = sounding(trial, slot)
        met = score_metrics(trial, beats, pyin)
        t0, t1 = half_bounds(beats, beat, half)
        bp = bp_mean(cache["note"], cache["times"], t0, t1)
        curve = cqt_mean(cqt_z["cqt"], cqt_z["times"], t0, t1)
        bp_old = strength_at(bp, 21, old)
        bp_new = strength_at(bp, 21, target)
        cq_old = strength_at(curve, 36, old)
        cq_new = strength_at(curve, 36, target)
        bp_pref = bp_new > bp_old
        cq_pref = cq_new > cq_old
        med, n_voiced, n_frames, a, b = window_median(pyin, t0, t1)
        whole, _, _, _, _ = window_median(pyin, beats[beat], beats[beat + 1])
        print(
            f"{beat_half:.1f} {PARTS[part]} {name_of(old)}->{name_of(target)} "
            f"chord {' '.join(name_of(m) for m in after)} "
            f"notes {met['notes']} class {met['class']} bass {met['bass']} "
            f"leaps {met['leaps']} clash {met['clash']} "
            f"BP {bp_old:.3f}->{bp_new:.3f} prefer_new {bp_pref} "
            f"CQT {cq_old:.3f}->{cq_new:.3f} prefer_new {cq_pref} "
            f"pyin half {None if med is None else round(med, 2)} "
            f"whole {None if whole is None else round(whole, 2)} "
            f"voiced {n_voiced}/{n_frames}",
            flush=True,
        )

    print("PYIN FRAMES", flush=True)
    for beat_half in FRAME_HALVES:
        beat, half, slot = slot_of(beat_half)
        t0, t1 = half_bounds(beats, beat, half)
        window, a, b = window_slice(pyin, t0, t1)
        med, n_voiced, n_frames, _, _ = window_median(pyin, t0, t1)
        print(
            f"half {beat_half:.1f} t0 {t0:.5f} t1 {t1:.5f} frames {a}:{b} "
            f"n {n_frames} voiced {n_voiced} median "
            f"{None if med is None else round(med, 2)} "
            f"round {None if med is None else int(round(med))} "
            f"class {None if med is None else NAMES[int(round(med)) % 12]}",
            flush=True,
        )
        for i, value in enumerate(window):
            if np.isfinite(value):
                midi_n = float(value)
                print(
                    f"  frame {a + i} midi {midi_n:.3f} "
                    f"round {int(round(midi_n))} {NAMES[int(round(midi_n)) % 12]}",
                    flush=True,
                )
            else:
                print(f"  frame {a + i} silent", flush=True)
        voiced = window[np.isfinite(window)]
        if len(voiced):
            nearer = {}
            for value in voiced:
                pc = int(round(float(value))) % 12
                nearer[NAMES[pc]] = nearer.get(NAMES[pc], 0) + 1
            print(f"  rounded-class counts {nearer}", flush=True)

    after_studio = studio_path.read_bytes()
    after_octave = octave_path.read_bytes()
    print(
        f"score files unchanged {after_studio == studio_bytes and after_octave == octave_bytes} "
        f"still identical {after_studio == after_octave}",
        flush=True,
    )


if __name__ == "__main__":
    main()
