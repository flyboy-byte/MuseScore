#!/usr/bin/env python3
"""Remeasure the nine real downbeat class misses on the 82.4% score.

Does not edit the engine. Does not reconvert the MP3. Does not score hymns
unless a rewrite survives the song gates and the audio-preference check.
Song pyin is rank3_cover_probe.load_pyin on passed-studio.pyin.npz.
That cache is already MIDI. Listen chroma lag is not applied.
beat_seconds are recording times. Basic Pitch MIDI of bin k is 21+k.
Vocal CQT bin 0 is MIDI 36. Half-beat windows come from JSON beat_seconds.
Current decoder path is rank3_cover_probe.decode_current, used only if needed.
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
import class_downbeat_diag as diag
import weak_leap_probe as weak

SONG = Path(__file__).resolve().parent
NAMES = diag.NAMES
PARTS = diag.PARTS
RANGES = diag.RANGES
SR, HOP = 22050, 512
CQT_LO = 36
GATE_CLASS = 122
GATE_BASS = 90
GATE_LEAPS = 14
GATE_CLASH = 4.5
NINE = [7, 43, 68, 85, 93, 107, 150, 154, 178]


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


def class_rank(bp, pc):
    best = {}
    best_midi = {}
    for k, strength in enumerate(bp):
        midi_n = 21 + k
        cls = midi_n % 12
        if float(strength) > best.get(cls, -1.0):
            best[cls] = float(strength)
            best_midi[cls] = midi_n
    ordered = sorted(best, key=lambda c: -best[c])
    rank = ordered.index(pc) + 1 if pc in ordered else 99
    top = [(NAMES[c], best[c], diag.midi_name(best_midi[c])) for c in ordered[:6]]
    return rank, best.get(pc, 0.0), best_midi.get(pc), top


def cqt_curve(cqt, times, t0, t1):
    mask = (times >= t0) & (times < t1)
    if not np.any(mask):
        return np.zeros(cqt.shape[0], float)
    return np.abs(cqt)[:, mask].mean(axis=1)


def cqt_at(curve, midi_n):
    k = int(midi_n) - CQT_LO
    if 0 <= k < len(curve):
        return float(curve[k])
    return 0.0


def cqt_class(curve, pc):
    best = 0.0
    best_midi = None
    for i, value in enumerate(curve):
        midi_n = CQT_LO + i
        if midi_n % 12 == pc and float(value) > best:
            best = float(value)
            best_midi = midi_n
    return best, best_midi


def cqt_top(curve, n=6):
    best = {}
    best_midi = {}
    for i, value in enumerate(curve):
        midi_n = CQT_LO + i
        cls = midi_n % 12
        if float(value) > best.get(cls, -1.0):
            best[cls] = float(value)
            best_midi[cls] = midi_n
    ordered = sorted(best, key=lambda c: -best[c])
    return [(NAMES[c], best[c], diag.midi_name(best_midi[c])) for c in ordered[:n]], best, best_midi


def voiced_share(midi, t0, t1):
    a = int(round(float(t0) * SR / HOP))
    b = int(round(float(t1) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    if len(window) == 0:
        return 0, 0
    return int(np.isfinite(window).sum()), len(window)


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


def clash_of(voices, report):
    parts = [[[su / 2, du / 2, m] for su, du, m in v] for v in voices]
    return float(music.plausibility(parts, report["sharps"])["clash"])


def metrics(voices, beats, midi, report):
    klass, heard = class_cover(voices, beats, midi)
    bass, _ = bass_match(voices, beats, midi)
    return {
        "class": klass,
        "heard": heard,
        "bass": bass,
        "leaps": weak.real_leaps(voices),
        "clash": clash_of(voices, report),
        "notes": sum(len(v) for v in voices),
    }


def insert_slot(voices, part, slot, pitch):
    out = [list(notes) for notes in voices]
    if diag.note_at(out[part], slot)[1] is not None:
        raise RuntimeError(f"slot {slot} already sounding on {PARTS[part]}")
    out[part].append((slot, 1, int(pitch)))
    out[part].sort(key=lambda x: x[0])
    return out


def split_slot(voices, part, slot, pitch):
    idx, note = diag.note_at(voices[part], slot)
    if note is None:
        return insert_slot(voices, part, slot, pitch)
    su, du, old = note
    if su == slot and du == 1:
        return diag.rewrite_note(voices, part, idx, pitch)
    out = [list(notes) for notes in voices]
    pieces = []
    if slot > su:
        pieces.append((su, slot - su, old))
    pieces.append((slot, 1, int(pitch)))
    end = su + du
    if slot + 1 < end:
        pieces.append((slot + 1, end - (slot + 1), old))
    out[part][idx:idx + 1] = pieces
    return out


def apply_rewrite(voices, part, slot, pitch, kind):
    idx, note = diag.note_at(voices[part], slot)
    if note is None:
        return insert_slot(voices, part, slot, pitch), "insert"
    if kind == "whole":
        return diag.rewrite_note(voices, part, idx, pitch), "whole"
    return split_slot(voices, part, slot, pitch), "slot"


def rewrite_legal(after, part, slot, kind, orig_note):
    if kind == "whole" and orig_note is not None:
        su, du, _ = orig_note
        slots = range(su, su + du)
    else:
        slots = [slot]
    return all(diag.slot_ok(diag.sounding(after, s)) for s in slots)


def prefer(new, old):
    return new > old + 1e-12


def first_voiced(midi, t0, t1, n=4):
    a = int(round(float(t0) * SR / HOP))
    b = int(round(float(t1) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    voiced = window[np.isfinite(window)]
    return voiced[:n], voiced


def half_mode(voiced):
    if len(voiced) == 0:
        return None
    counts = {}
    for value in voiced:
        pc = int(round(float(value))) % 12
        counts[pc] = counts.get(pc, 0) + 1
    return max(counts, key=counts.get)


def strongest_written(now, bp, curve):
    best_bp = 0.0
    best_cqt = 0.0
    best_bp_midi = None
    best_cqt_midi = None
    for midi_n in now:
        if midi_n is None:
            continue
        bp_v = bp_at(bp, midi_n)
        cqt_v = cqt_at(curve, midi_n)
        if bp_v > best_bp:
            best_bp = bp_v
            best_bp_midi = midi_n
        if cqt_v > best_cqt:
            best_cqt = cqt_v
            best_cqt_midi = midi_n
    return best_bp, best_bp_midi, best_cqt, best_cqt_midi


def one_part_rows(
    voices, beat, pc, note, times, cqt, cqt_times, beats, midi, report,
    engines_agree, bp_loudest, cqt_loudest, heard_name, cqt_mean,
):
    slot = beat * 2
    now = diag.sounding(voices, slot)
    t0 = float(beats[beat])
    mid = t0 + 0.5 * (float(beats[beat + 1]) - t0)
    bp = bp_mean(note, times, t0, mid)
    curve = cqt_curve(cqt, cqt_times, t0, mid)
    rows = []
    for part in range(4):
        written = now[part]
        idx, orig = diag.note_at(voices[part], slot)
        options = [m for m in range(RANGES[part][0], RANGES[part][1] + 1) if m % 12 == pc]
        kinds = ["insert"] if orig is None else (["slot", "whole"] if orig[1] > 1 or orig[0] != slot else ["slot"])
        for cand in options:
            if written is not None and cand == written:
                continue
            for kind in kinds:
                after, used = apply_rewrite(voices, part, slot, cand, kind)
                placed = diag.sounding(after, slot)
                if placed[part] != cand or pc not in diag.pcs(placed):
                    rows.append({
                        "desc": f"{PARTS[part]} {diag.midi_name(written)}->{diag.midi_name(cand)} {used}",
                        "legal": False,
                        "why": "rewrite did not place the pitch",
                    })
                    continue
                if not rewrite_legal(after, part, slot, used, orig):
                    rows.append({
                        "desc": f"{PARTS[part]} {diag.midi_name(written)}->{diag.midi_name(cand)} {used}",
                        "legal": False,
                        "why": "order or chord",
                    })
                    continue
                got = metrics(after, beats, midi, report)
                left_bp = 0.0 if written is None else bp_at(bp, written)
                left_cqt = 0.0 if written is None else cqt_at(curve, written)
                cand_bp = bp_at(bp, cand)
                cand_cqt = cqt_at(curve, cand)
                strong_bp, strong_bp_midi, strong_cqt, strong_cqt_midi = strongest_written(now, bp, curve)
                # A rest has no left pitch. Compare the new pitch with the strongest written pitch.
                ref_bp = strong_bp if written is None else left_bp
                ref_cqt = strong_cqt if written is None else left_cqt
                bp_pref = prefer(cand_bp, ref_bp)
                cqt_pref = prefer(cand_cqt, ref_cqt)
                both_pref = bp_pref and cqt_pref
                disagree = bp_pref != cqt_pref
                bp_still_written = prefer(strong_bp, cand_bp)
                cqt_still_written = prefer(strong_cqt, cand_cqt)
                puts_attack = pc in diag.pcs(placed)
                leaps_ok = got["leaps"] <= GATE_LEAPS or puts_attack
                gates = (
                    puts_attack
                    and got["clash"] <= GATE_CLASH + 1e-9
                    and got["bass"] >= GATE_BASS
                    and got["class"] >= GATE_CLASS
                    and leaps_ok
                )
                # If Basic Pitch and CQT disagree on the half, pyin is not the match.
                # A near-silent half is not a sung attack.
                silent_half = cqt_mean < 0.02
                engines_hear_new = (
                    engines_agree
                    and bp_loudest == heard_name
                    and cqt_loudest == heard_name
                )
                audio_ok = (
                    both_pref
                    and not disagree
                    and not bp_still_written
                    and not cqt_still_written
                    and engines_hear_new
                    and not silent_half
                )
                rows.append({
                    "desc": f"{PARTS[part]} {diag.midi_name(written)}->{diag.midi_name(cand)} {used}",
                    "legal": True,
                    "part": part,
                    "cand": cand,
                    "kind": used,
                    "written": written,
                    "written_bp": left_bp,
                    "cand_bp": cand_bp,
                    "written_cqt": left_cqt,
                    "cand_cqt": cand_cqt,
                    "ref_bp": ref_bp,
                    "ref_cqt": ref_cqt,
                    "strong_bp": strong_bp,
                    "strong_bp_midi": strong_bp_midi,
                    "strong_cqt": strong_cqt,
                    "strong_cqt_midi": strong_cqt_midi,
                    "bp_pref": bp_pref,
                    "cqt_pref": cqt_pref,
                    "both_pref": both_pref,
                    "disagree": disagree,
                    "bp_still_written": bp_still_written,
                    "cqt_still_written": cqt_still_written,
                    "engines_agree": engines_agree,
                    "engines_hear_new": engines_hear_new,
                    "silent_half": silent_half,
                    "puts_attack": puts_attack,
                    "class": got["class"],
                    "bass": got["bass"],
                    "leaps": got["leaps"],
                    "clash": got["clash"],
                    "notes": got["notes"],
                    "gates": gates,
                    "audio_ok": audio_ok,
                    "keep": gates and audio_ok,
                    "new_leap": diag.new_leap_on_part(voices, after, part),
                })
    return rows


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    studio = SONG / "passed-studio.json"
    octave = SONG / "passed-octave.json"
    print(f"JSON_IDENTICAL {studio.read_bytes() == octave.read_bytes()}", flush=True)
    report = json.loads(studio.read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    note, onset, times = cache["note"], cache["onset"], cache["times"]
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    cqt = cqt_z["cqt"]
    cqt_times = cqt_z["times"]
    fifths = int(report["sharps"])
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    pickup = report.get("pickup_beats", 0)
    sets = diag.miss_sets(voices, midi, beats)
    base = metrics(voices, beats, midi, report)
    finite = midi[np.isfinite(midi)]
    pyin_median = float(np.median(finite))
    print(
        f"SCORE notes {base['notes']} class {base['class']}/{base['heard']} "
        f"Bass {base['bass']}/{base['heard']} leaps {base['leaps']} clash {base['clash']} "
        f"pickup {pickup} pyin_median {pyin_median:.2f} converted={int(pyin_median > 80)} "
        f"key {report.get('key')} bpm {report.get('bpm')} sharps {fifths} "
        f"meter {report.get('time_signature')}",
        flush=True,
    )
    print(
        f"whole_miss {len(sets['whole_miss'])} down_miss {len(sets['down_miss'])} "
        f"real {len(sets['real'])} already {len(sets['already'])}",
        flush=True,
    )
    print("REAL", " ".join(str(b) for b in sets["real"]))
    print(f"nine_match {sets['real'] == NINE}")
    print(f"beat39_cleared {39 not in sets['whole_miss'] and 39 not in sets['real']}")
    print(f"beat39 SATB {diag.fmt_satb(diag.sounding(voices, 39 * 2))}")
    print(f"decode_current_used 0")

    keepers = []
    gate_rows = []
    for beat in NINE:
        whole = diag.beat_median(midi, beats, beat)
        down = diag.downbeat_median(midi, beats, beat)
        off = diag.offbeat_median(midi, beats, beat)
        now = diag.sounding(voices, beat * 2)
        pc = None if down is None else int(round(down)) % 12
        whole_pc = None if whole is None else int(round(whole)) % 12
        t0 = float(beats[beat])
        t1 = float(beats[beat + 1])
        mid = t0 + 0.5 * (t1 - t0)
        n_down, n_down_all = voiced_share(midi, t0, mid)
        n_whole, n_whole_all = voiced_share(midi, t0, t1)
        first, voiced = first_voiced(midi, t0, mid)
        mode = half_mode(voiced)
        bp = bp_mean(note, times, t0, mid)
        on = bp_mean(onset, times, t0, mid)
        curve = cqt_curve(cqt, cqt_times, t0, mid)
        rank_h, cls_h, bp_midi, top_h = class_rank(bp, pc) if pc is not None else (99, 0.0, None, [])
        on_rank, on_cls, on_midi, on_top = class_rank(on, pc) if pc is not None else (99, 0.0, None, [])
        sung_cqt, cqt_midi = cqt_class(curve, pc) if pc is not None else (0.0, None)
        top_c, cqt_best, cqt_best_midi = cqt_top(curve)
        bp_loudest = top_h[0][0] if top_h else None
        cqt_loudest = top_c[0][0] if top_c else None
        engines_agree = bp_loudest is not None and bp_loudest == cqt_loudest
        heard_name = None if pc is None else NAMES[pc]
        print("=" * 72)
        print(
            f"BEAT {beat} m{diag.measure_of(beat, pickup)} t {t0:.3f}-{t1:.3f} mid {mid:.3f}",
            flush=True,
        )
        print(
            f"  pyin down {('-' if down is None else f'{down:.2f}')} "
            f"{('-' if pc is None else NAMES[pc])} ({n_down}/{n_down_all} voiced) "
            f"whole {('-' if whole is None else f'{whole:.2f}')} "
            f"{('-' if whole_pc is None else NAMES[whole_pc])} ({n_whole}/{n_whole_all}) "
            f"off {('-' if off is None else f'{off:.2f} {NAMES[int(round(off)) % 12]}')} "
            f"same={int(pc == whole_pc)} key={int(pc in scale) if pc is not None else 0}",
            flush=True,
        )
        first_txt = ", ".join(f"{x:.2f}/{NAMES[int(round(float(x))) % 12]}" for x in first) or "-"
        print(
            f"  first4 {first_txt} half_mode {('-' if mode is None else NAMES[mode])} "
            f"attack_matches_down={int(mode == pc) if mode is not None and pc is not None else 0}",
            flush=True,
        )
        print(
            f"  SATB {diag.fmt_satb(now)} written={sorted(NAMES[c] for c in diag.pcs(now))} "
            f"down_in_chord={int(pc in diag.pcs(now) if pc is not None else 0)} "
            f"whole_in_chord={int(whole_pc in diag.pcs(now) if whole_pc is not None else 0)}",
            flush=True,
        )
        print(
            f"  BPhalf class {cls_h:.3f}@{diag.midi_name(bp_midi) if bp_midi else '-'} "
            f"rank {rank_h} top {', '.join(f'{n} {v:.3f}@{m}' for n, v, m in top_h)}",
            flush=True,
        )
        print(
            f"  ONSEThalf class {on_cls:.3f}@{diag.midi_name(on_midi) if on_midi else '-'} "
            f"rank {on_rank} top {', '.join(f'{n} {v:.3f}@{m}' for n, v, m in on_top)}",
            flush=True,
        )
        print(
            f"  CQThalf mean {float(curve.mean()):.4f} sung {sung_cqt:.4f}"
            f"@{diag.midi_name(cqt_midi) if cqt_midi else '-'} "
            f"top {', '.join(f'{n} {v:.4f}@{m}' for n, v, m in top_c)}",
            flush=True,
        )
        print(
            f"  ENGINE bp_loudest {bp_loudest} cqt_loudest {cqt_loudest} "
            f"agree={int(engines_agree)} heard {heard_name} "
            f"bp_hears_heard={int(bp_loudest == heard_name)} "
            f"cqt_hears_heard={int(cqt_loudest == heard_name)}",
            flush=True,
        )
        print("  written pitches half BP / CQT:")
        for p, written in enumerate(now):
            if written is None:
                print(f"    {PARTS[p]} rest")
                continue
            print(
                f"    {PARTS[p]} {diag.midi_name(written)} "
                f"BP {bp_at(bp, written):.3f} CQT {cqt_at(curve, written):.4f}",
                flush=True,
            )
        print("  heard-class octaves half BP / CQT:")
        if pc is not None:
            for midi_n in range(24, 85):
                if midi_n % 12 != pc:
                    continue
                print(
                    f"    {diag.midi_name(midi_n)} BP {bp_at(bp, midi_n):.3f} "
                    f"CQT {cqt_at(curve, midi_n):.4f}",
                    flush=True,
                )
        rows = one_part_rows(
            voices, beat, pc, note, times, cqt, cqt_times, beats, midi, report,
            engines_agree, bp_loudest, cqt_loudest, heard_name, float(curve.mean()),
        )
        print("  one-part downbeat-class trials:")
        any_legal = False
        for row in rows:
            if not row["legal"]:
                print(f"    ILLEGAL {row['desc']} {row['why']}")
                continue
            any_legal = True
            print(
                f"    {row['desc']} new_leap={int(row['new_leap'])} "
                f"BP {row['written_bp']:.3f}->{row['cand_bp']:.3f} bp_pref={int(row['bp_pref'])} "
                f"CQT {row['written_cqt']:.4f}->{row['cand_cqt']:.4f} cqt_pref={int(row['cqt_pref'])} "
                f"both={int(row['both_pref'])} disagree={int(row['disagree'])} "
                f"strongBP {row['strong_bp']:.3f}@{diag.midi_name(row['strong_bp_midi']) if row['strong_bp_midi'] else '-'} "
                f"strongCQT {row['strong_cqt']:.4f}@{diag.midi_name(row['strong_cqt_midi']) if row['strong_cqt_midi'] else '-'} "
                f"bp_still={int(row['bp_still_written'])} cqt_still={int(row['cqt_still_written'])} "
                f"engines_hear={int(row['engines_hear_new'])} silent={int(row['silent_half'])} "
                f"class {row['class']} Bass {row['bass']} leaps {row['leaps']} "
                f"clash {row['clash']} notes {row['notes']} "
                f"gates={int(row['gates'])} audio={int(row['audio_ok'])} keep={int(row['keep'])}",
                flush=True,
            )
            if row["gates"]:
                gate_rows.append((beat, row))
            if row["keep"]:
                keepers.append((beat, row))
        if not any_legal:
            print("    none legal")

    print("=" * 72)
    print("GATE SURVIVORS")
    if not gate_rows:
        print("  none")
    for beat, row in gate_rows:
        print(
            f"  beat {beat} {row['desc']} class {row['class']} Bass {row['bass']} "
            f"leaps {row['leaps']} clash {row['clash']} "
            f"BP {row['written_bp']:.3f}->{row['cand_bp']:.3f} "
            f"CQT {row['written_cqt']:.4f}->{row['cand_cqt']:.4f} "
            f"both={int(row['both_pref'])} disagree={int(row['disagree'])} "
            f"bp_still={int(row['bp_still_written'])} cqt_still={int(row['cqt_still_written'])} "
            f"engines_hear={int(row['engines_hear_new'])} silent={int(row['silent_half'])} "
            f"keep={int(row['keep'])}",
            flush=True,
        )
    print("AUDIO SURVIVORS")
    if not keepers:
        print("  none")
    for beat, row in keepers:
        print(
            f"  beat {beat} {row['desc']} class {row['class']} Bass {row['bass']} "
            f"leaps {row['leaps']} clash {row['clash']}",
            flush=True,
        )
    verdict = "KEEP" if keepers else "NO RULE"
    print(f"VERDICT {verdict}")


if __name__ == "__main__":
    main()
