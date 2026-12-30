#!/usr/bin/env python3
"""Recount remaining sung-class misses on the 82.4% Passed All Sorrow score.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Does not score hymns. Song pyin is rank3_cover_probe.load_pyin.
Listen chroma lag is not applied. Basic Pitch MIDI of bin k is 21+k.
Vocal CQT bin 0 is MIDI 36.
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
GATE_CLASS = 122
GATE_BASS = 90
GATE_LEAPS = 14
GATE_CLASH = 4.5
PARENT_WHOLE = [
    7, 31, 35, 40, 43, 44, 55, 59, 64, 67, 68, 85, 93, 106, 107, 117, 126,
    145, 146, 150, 154, 167, 169, 170, 174, 178,
]
PARENT_REAL = [7, 43, 68, 85, 93, 107, 150, 154, 178]
PARENT_ALREADY = [35, 40, 44, 59, 64, 67, 117, 126, 145, 146, 167, 169, 170, 174]
MIXED = {68, 150, 154, 178}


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


def cqt_half(cqt, times, t0, t1, pc):
    mask = (times >= t0) & (times < t1)
    if not np.any(mask):
        return 0.0, None, 0.0, [], {}, {}
    mag = cqt[:, mask].mean(axis=1)
    mean_all = float(mag.mean())
    best = {}
    best_midi = {}
    by_midi = {}
    for i, value in enumerate(mag):
        midi_n = BASE_MIDI + i
        by_midi[midi_n] = float(value)
        cls = midi_n % 12
        if float(value) > best.get(cls, -1.0):
            best[cls] = float(value)
            best_midi[cls] = midi_n
    ordered = sorted(best, key=lambda c: -best[c])
    loudest = ordered[0] if ordered else None
    top = [(NAMES[c], best[c], diag.midi_name(best_midi[c])) for c in ordered[:6]]
    return best.get(pc, 0.0), loudest, mean_all, top, best, by_midi


def written_class_support(now, bp, cqt_best):
    rows = []
    for midi_n in now:
        if midi_n is None:
            continue
        pc = int(midi_n) % 12
        rank, strength, _ = class_rank(bp, pc)
        rows.append((NAMES[pc], diag.midi_name(midi_n), strength, rank, cqt_best.get(pc, 0.0)))
    return rows


def one_part_rows(voices, beat, pc, note, times, beats, midi, report):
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
                "part": part,
                "cand": cand,
            })
    return rows


def audio_verdict(pc, rank, cls_h, cqt_sung, cqt_loudest, cqt_best, now, voiced, voiced_all):
    written_pcs = diag.pcs(now)
    written_cqt = max((cqt_best.get(c, 0.0) for c in written_pcs), default=0.0)
    written_bp_best = None
    # Support if BP hears the class as a real chord tone and CQT is not far below written.
    bp_supports = rank <= 4 and cls_h >= 0.25
    cqt_supports = cqt_loudest == pc or (cqt_sung >= 0.5 * max(cqt_sung, written_cqt) and cqt_sung >= 0.4)
    cqt_weak = written_cqt > 0 and cqt_sung < 0.25 * written_cqt
    sparse = voiced_all and voiced / voiced_all < 0.25
    if bp_supports and (cqt_supports or not cqt_weak):
        kind = "SUPPORTS"
    elif (rank >= 7 or cls_h < 0.15) and (cqt_weak or cqt_loudest != pc):
        kind = "PYIN_DISAGREES"
    else:
        kind = "WEAK_OR_MIXED"
    return kind, written_cqt, sparse, bp_supports, cqt_supports, cqt_weak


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
        f"key {report.get('key')} bpm {report.get('bpm')} sharps {fifths} "
        f"meter {report.get('time_signature')}",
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
    print(f"parent_whole {sets['whole_miss'] == PARENT_WHOLE}")
    print(f"parent_real {sets['real'] == PARENT_REAL}")
    print(f"parent_already {sets['already'] == PARENT_ALREADY}")
    print(f"beat39_cleared {39 not in sets['whole_miss'] and 39 not in sets['real']}")
    now39 = diag.sounding(voices, 39 * 2)
    print(f"beat39 SATB {diag.fmt_satb(now39)}")

    silent_down = []
    for beat in sets["whole_miss"]:
        down = diag.downbeat_median(midi, beats, beat)
        if down is None:
            silent_down.append(beat)
    print("SILENT_DOWNBEAT_WHOLE_MISS", " ".join(str(b) for b in silent_down) or "none")

    print("--- already-written downbeat class ---")
    for beat in sets["already"]:
        whole = diag.beat_median(midi, beats, beat)
        down = diag.downbeat_median(midi, beats, beat)
        now = diag.sounding(voices, beat * 2)
        print(
            f"  beat {beat} whole {whole:.2f} {NAMES[int(round(whole)) % 12]} "
            f"down {down:.2f} {NAMES[int(round(down)) % 12]} SATB {diag.fmt_satb(now)} "
            f"written {sorted(NAMES[c] for c in diag.pcs(now))}",
            flush=True,
        )

    print("--- beats 40 and 126 ---")
    for beat in (40, 126):
        whole = diag.beat_median(midi, beats, beat)
        down = diag.downbeat_median(midi, beats, beat)
        now = diag.sounding(voices, beat * 2)
        bass = now[3]
        print(
            f"  beat {beat} whole {whole:.2f} {NAMES[int(round(whole)) % 12]} "
            f"down {down:.2f} {NAMES[int(round(down)) % 12]} SATB {diag.fmt_satb(now)} "
            f"Bass_dist {abs(bass - whole):.2f} G_legal_with_F#A "
            f"{int(v2.is_chord({6, 7, 9}))}",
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
        sung_cqt, loud_h, mean_cqt, cqt_top, cqt_best, cqt_midi = cqt_half(
            cqt, cqt_times, t0, mid, pc
        )
        kind, written_cqt, sparse, bp_sup, cqt_sup, cqt_weak = audio_verdict(
            pc, rank_h, cls_h, sung_cqt, loud_h, cqt_best, now, n_down, n_down_all
        )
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
        print(
            f"  CQThalf mean {mean_cqt:.4f} loudest {NAMES[loud_h] if loud_h is not None else '-'} "
            f"sung {sung_cqt:.4f} written_loudest {written_cqt:.4f} "
            f"top {', '.join(f'{n} {v:.4f}@{m}' for n, v, m in cqt_top)}",
            flush=True,
        )
        print(
            f"  AUDIO {kind} bp_supports={int(bp_sup)} cqt_supports={int(cqt_sup)} "
            f"cqt_weak={int(cqt_weak)} sparse={int(sparse)}",
            flush=True,
        )
        print("  written half BP / CQT class:")
        for p, written in enumerate(now):
            if written is None:
                print(f"    {PARTS[p]} rest")
                continue
            wpc = int(written) % 12
            wrank, wcls, _ = class_rank(bp_half, wpc)
            print(
                f"    {PARTS[p]} {diag.midi_name(written)} "
                f"BPhalf {bp_at(note, times, t0, mid, written):.3f} "
                f"classBP {wcls:.3f} rank {wrank} CQT {cqt_best.get(wpc, 0.0):.4f}",
                flush=True,
            )
        print("  heard-class half BP:")
        for midi_n in range(36, 84):
            if midi_n % 12 != pc:
                continue
            print(
                f"    {diag.midi_name(midi_n)} BPhalf {bp_at(note, times, t0, mid, midi_n):.3f} "
                f"CQT {cqt_midi.get(midi_n, 0.0):.4f}",
                flush=True,
            )
        rows = one_part_rows(voices, beat, pc, note, times, beats, midi, report)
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
                keepers.append((beat, row, kind, pc == whole_pc, pc in scale))
        if not any_legal:
            print("    none legal")
        if beat in MIXED:
            print("  family note: mixed-downbeat / attack-mode already rejected; not a candidate")

    print("=" * 72)
    print("GATE KEEPERS")
    if not keepers:
        print("  none")
    for beat, row, kind, same, in_key in keepers:
        print(
            f"  beat {beat} {row['desc']} class {row['class']} Bass {row['bass']} "
            f"leaps {row['leaps']} clash {row['clash']} BP {row['written_bp']:.3f}->{row['cand_bp']:.3f} "
            f"audio {kind} same_class={int(same)} in_key={int(in_key)} fill={int(row['fill'])}",
            flush=True,
        )

    print("=" * 72)
    print("BEAT43 Bass leap check")
    beat = 43
    slot = beat * 2
    now = diag.sounding(voices, slot)
    prev = diag.sounding(voices, slot - 1)
    print(f"  prev {diag.fmt_satb(prev)} now {diag.fmt_satb(now)}")
    for p in range(4):
        idx, item = diag.note_at(voices[p], slot)
        print(f"    {PARTS[p]} {item}")
        if idx:
            print(f"      prev_note {voices[p][idx - 1]}")

    print("=" * 72)
    print("BEATS 68/154/178 attack frames")
    for beat in (68, 154, 178):
        t0 = float(beats[beat])
        t1 = float(beats[beat + 1])
        mid = t0 + 0.5 * (t1 - t0)
        a = int(round(t0 * diag.SR / diag.HOP))
        b = int(round(mid * diag.SR / diag.HOP))
        window = midi[max(0, a):max(a + 1, b)]
        voiced = window[np.isfinite(window)]
        first4 = voiced[:4] if len(voiced) else np.array([])
        print(
            f"  beat {beat} first4 {', '.join(f'{x:.2f}' for x in first4)} "
            f"half_median {diag.downbeat_median(midi, beats, beat):.2f} "
            f"whole {diag.beat_median(midi, beats, beat):.2f} "
            f"SATB {diag.fmt_satb(diag.sounding(voices, beat * 2))}",
            flush=True,
        )


if __name__ == "__main__":
    main()
