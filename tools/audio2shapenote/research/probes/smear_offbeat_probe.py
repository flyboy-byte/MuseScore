#!/usr/bin/env python3
"""Measure offbeat halves of whole-beat class smears on the 82.4% score.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Does not pull an offbeat class onto the downbeat. Two-part class rewrite
and Lead-rest class fill are rejected families and are not searched.
Song pyin is rank3_cover_probe.load_pyin on passed-studio.pyin.npz.
That cache is already MIDI. Listen chroma lag is not applied.
beat_seconds are recording times. Basic Pitch MIDI of bin k is 21+k.
Vocal CQT bin 0 is MIDI 36. Current decoder path is
rank3_cover_probe.decode_current, used only if a hymn score is required.
explain_chord_probe.decode_cached and class_gap_half_probe.decode_current
are not used.
"""
import json
import os
import subprocess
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
ALREADY = [35, 40, 44, 59, 64, 67, 117, 126, 145, 146, 167, 169, 170, 174]
SILENT_DOWN = [31, 55, 106]
CLAIMED_SILENT_OFF = {31: "F#", 55: "F", 106: "E"}
RECORDING = Path(
    "<repo>/Doyle Lawson & Quicksilver - Passed All Sorrow - (original Kbps).mp3"
)
EXPECTED = {
    "notes": 1199,
    "class": 122,
    "heard": 148,
    "bass": 90,
    "leaps": 14,
    "clash": 4.5,
    "listen": 82.4,
}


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
    return rank, best.get(pc, 0.0), best_midi.get(pc), top, best, best_midi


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
    top = [(NAMES[c], best[c], diag.midi_name(best_midi[c])) for c in ordered[:n]]
    return top, best, best_midi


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


def remasure_listen():
    out_json = SONG / "smear-offbeat.listen.json"
    cmd = [
        str(ROOT / ".venv/bin/python"),
        str(ROOT / "listen.py"),
        str(RECORDING),
        str(SONG / "passed-studio.mp3"),
        "--report",
        str(SONG / "passed-studio.json"),
        "--vocals",
        str(SONG / "vocals.wav"),
        "--out",
        str(out_json),
    ]
    proc = subprocess.run(cmd, check=True, capture_output=True, text=True)
    (SONG / "smear-offbeat.listen.txt").write_text(proc.stdout)
    data = json.loads(out_json.read_text())
    return data, proc.stdout


def half_audio(beat, midi, beats, note, times, cqt, cqt_times):
    t0 = float(beats[beat])
    t1 = float(beats[beat + 1])
    mid = t0 + 0.5 * (t1 - t0)
    off = diag.offbeat_median(midi, beats, beat)
    n_off, n_off_all = voiced_share(midi, mid, t1)
    bp = bp_mean(note, times, mid, t1)
    curve = cqt_curve(cqt, cqt_times, mid, t1)
    pc = None if off is None else int(round(off)) % 12
    rank, cls_h, bp_midi, top_h, bp_best, bp_best_midi = (
        class_rank(bp, pc) if pc is not None else (99, 0.0, None, [], {}, {})
    )
    sung_cqt, cqt_midi = cqt_class(curve, pc) if pc is not None else (0.0, None)
    top_c, cqt_best, cqt_best_midi = cqt_top(curve)
    bp_loudest = top_h[0][0] if top_h else None
    cqt_loudest = top_c[0][0] if top_c else None
    heard_name = None if pc is None else NAMES[pc]
    return {
        "t0": t0,
        "t1": t1,
        "mid": mid,
        "off": off,
        "pc": pc,
        "heard_name": heard_name,
        "n_off": n_off,
        "n_off_all": n_off_all,
        "bp": bp,
        "curve": curve,
        "rank": rank,
        "cls_h": cls_h,
        "bp_midi": bp_midi,
        "top_h": top_h,
        "bp_best": bp_best,
        "bp_best_midi": bp_best_midi,
        "sung_cqt": sung_cqt,
        "cqt_midi": cqt_midi,
        "top_c": top_c,
        "cqt_best": cqt_best,
        "cqt_best_midi": cqt_best_midi,
        "bp_loudest": bp_loudest,
        "cqt_loudest": cqt_loudest,
        "cqt_mean": float(curve.mean()) if curve.size else 0.0,
        "bp_agree": bp_loudest is not None and bp_loudest == heard_name,
        "cqt_agree": cqt_loudest is not None and cqt_loudest == heard_name,
        "engines_agree": bp_loudest is not None and bp_loudest == cqt_loudest,
    }


def print_half(label, beat, pickup, voices, audio, midi, beats):
    down = diag.downbeat_median(midi, beats, beat)
    whole = diag.beat_median(midi, beats, beat)
    now = diag.sounding(voices, beat * 2)
    off_now = diag.sounding(voices, beat * 2 + 1)
    off_in = audio["pc"] is not None and audio["pc"] in diag.pcs(off_now)
    print("=" * 72)
    print(
        f"{label} beat {beat} m{diag.measure_of(beat, pickup)} "
        f"t {audio['t0']:.3f}-{audio['t1']:.3f} mid {audio['mid']:.3f}",
        flush=True,
    )
    print(
        f"  pyin whole {('-' if whole is None else f'{whole:.2f} {NAMES[int(round(whole)) % 12]}')} "
        f"down {('-' if down is None else f'{down:.2f} {NAMES[int(round(down)) % 12]}')} "
        f"off {('-' if audio['off'] is None else f'{audio['off']:.2f} {audio['heard_name']}')} "
        f"({audio['n_off']}/{audio['n_off_all']} voiced)",
        flush=True,
    )
    print(
        f"  downSATB {diag.fmt_satb(now)} offSATB {diag.fmt_satb(off_now)} "
        f"off_written={sorted(NAMES[c] for c in diag.pcs(off_now))} "
        f"off_in_chord={int(off_in)}",
        flush=True,
    )
    print(
        f"  BPoff class {audio['cls_h']:.3f}"
        f"@{diag.midi_name(audio['bp_midi']) if audio['bp_midi'] else '-'} "
        f"rank {audio['rank']} loudest {audio['bp_loudest']} "
        f"top {', '.join(f'{n} {v:.3f}@{m}' for n, v, m in audio['top_h'])}",
        flush=True,
    )
    print(
        f"  CQToff mean {audio['cqt_mean']:.4f} sung {audio['sung_cqt']:.4f}"
        f"@{diag.midi_name(audio['cqt_midi']) if audio['cqt_midi'] else '-'} "
        f"loudest {audio['cqt_loudest']} "
        f"top {', '.join(f'{n} {v:.4f}@{m}' for n, v, m in audio['top_c'])}",
        flush=True,
    )
    print(
        f"  agree pyin/BP={int(audio['bp_agree'])} pyin/CQT={int(audio['cqt_agree'])} "
        f"BP/CQT={int(audio['engines_agree'])}",
        flush=True,
    )
    return off_now, off_in


def one_part_rows(voices, beat, pc, audio, beats, midi, report):
    slot = beat * 2 + 1
    down_slot = beat * 2
    now = diag.sounding(voices, slot)
    down_now = diag.sounding(voices, down_slot)
    bp = audio["bp"]
    curve = audio["curve"]
    rows = []
    for part in range(4):
        written = now[part]
        idx, orig = diag.note_at(voices[part], slot)
        options = [m for m in range(RANGES[part][0], RANGES[part][1] + 1) if m % 12 == pc]
        if orig is None:
            kinds = ["insert"]
        elif orig[0] != slot:
            kinds = ["slot"]
        elif orig[1] > 1:
            kinds = ["slot", "whole"]
        else:
            kinds = ["slot"]
        for cand in options:
            if written is not None and cand == written:
                continue
            for kind in kinds:
                after, used = apply_rewrite(voices, part, slot, cand, kind)
                placed = diag.sounding(after, slot)
                desc = f"{PARTS[part]} {diag.midi_name(written)}->{diag.midi_name(cand)} {used}"
                if diag.sounding(after, down_slot) != down_now:
                    rows.append({"desc": desc, "legal": False, "why": "moved_downbeat"})
                    continue
                if placed[part] != cand or pc not in diag.pcs(placed):
                    rows.append({"desc": desc, "legal": False, "why": "rewrite did not place the pitch"})
                    continue
                if not rewrite_legal(after, part, slot, used, orig):
                    rows.append({"desc": desc, "legal": False, "why": "order or chord"})
                    continue
                got = metrics(after, beats, midi, report)
                left_bp = 0.0 if written is None else bp_at(bp, written)
                left_cqt = 0.0 if written is None else cqt_at(curve, written)
                class_bp = audio["cls_h"]
                class_cqt = audio["sung_cqt"]
                cand_bp = bp_at(bp, cand)
                cand_cqt = cqt_at(curve, cand)
                strong_bp, strong_bp_midi, strong_cqt, strong_cqt_midi = strongest_written(now, bp, curve)
                ref_bp = strong_bp if written is None else left_bp
                ref_cqt = strong_cqt if written is None else left_cqt
                bp_pref_class = prefer(class_bp, ref_bp)
                cqt_pref_class = prefer(class_cqt, ref_cqt)
                bp_pref_midi = prefer(cand_bp, ref_bp)
                cqt_pref_midi = prefer(cand_cqt, ref_cqt)
                both_pref = bp_pref_class and cqt_pref_class
                disagree = (bp_pref_class != cqt_pref_class) or (not audio["engines_agree"])
                puts_attack = pc in diag.pcs(placed)
                leaps_ok = got["leaps"] <= GATE_LEAPS or puts_attack
                gates = (
                    puts_attack
                    and got["clash"] <= GATE_CLASH + 1e-9
                    and got["bass"] >= GATE_BASS
                    and got["class"] >= GATE_CLASS
                    and leaps_ok
                )
                silent_half = audio["cqt_mean"] < 0.02
                engines_hear_new = audio["bp_agree"] and audio["cqt_agree"]
                audio_ok = both_pref and not disagree and engines_hear_new and not silent_half
                rejected_fill = used == "insert"
                rows.append({
                    "desc": desc,
                    "legal": True,
                    "part": part,
                    "cand": cand,
                    "kind": used,
                    "written": written,
                    "written_bp": left_bp,
                    "written_cqt": left_cqt,
                    "cand_bp": cand_bp,
                    "cand_cqt": cand_cqt,
                    "class_bp": class_bp,
                    "class_cqt": class_cqt,
                    "ref_bp": ref_bp,
                    "ref_cqt": ref_cqt,
                    "strong_bp": strong_bp,
                    "strong_bp_midi": strong_bp_midi,
                    "strong_cqt": strong_cqt,
                    "strong_cqt_midi": strong_cqt_midi,
                    "bp_pref_class": bp_pref_class,
                    "cqt_pref_class": cqt_pref_class,
                    "bp_pref_midi": bp_pref_midi,
                    "cqt_pref_midi": cqt_pref_midi,
                    "both_pref": both_pref,
                    "disagree": disagree,
                    "puts_attack": puts_attack,
                    "class": got["class"],
                    "bass": got["bass"],
                    "leaps": got["leaps"],
                    "clash": got["clash"],
                    "notes": got["notes"],
                    "gates": gates,
                    "audio_ok": audio_ok,
                    "silent_half": silent_half,
                    "rejected_fill": rejected_fill,
                    "keep": gates and audio_ok and not rejected_fill,
                    "new_leap": diag.new_leap_on_part(voices, after, part),
                })
    return rows


def score_hymns_if_needed(survivors):
    if not survivors:
        print("HYMNS skipped: no song survivor passed the song gates and the audio checks", flush=True)
        return None
    print("HYMNS scoring because a song survivor passed", flush=True)
    import dev_leap_check as dev
    hold = [h for h in dev.HYMNS if h["split"] == "holdout"]
    before = []
    after = []
    moved_total = 0
    for hymn in hold:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = rank3.decode_current(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        midi = rank3.load_pyin(SONG / "dev-cache" / hymn["name"] / "pyin.npz", wav)
        beats = np.asarray(report["beat_seconds"], float)
        # Apply the same offbeat-class rewrite only where the song rule would fire.
        # Hymn scoring is a hold check, not a new search.
        fixed = [list(part) for part in base]
        moved = 0
        cache_cqt = SONG / "dev-cache" / hymn["name"] / "cqt.npz"
        if cache_cqt.exists():
            cqt_z = np.load(cache_cqt)
            cqt = np.abs(cqt_z["cqt"])
            cqt_times = cqt_z["times"]
        else:
            cqt = None
            cqt_times = None
        sets = diag.miss_sets(base, midi, beats)
        for beat in sets["already"]:
            audio = half_audio(beat, midi, beats, note, times, cqt if cqt is not None else np.zeros((48, 1)), cqt_times if cqt_times is not None else np.array([0.0]))
            if audio["pc"] is None:
                continue
            off_now = diag.sounding(fixed, beat * 2 + 1)
            if audio["pc"] in diag.pcs(off_now):
                continue
            if not (audio["bp_agree"] and audio["cqt_agree"]):
                continue
            rows = one_part_rows(fixed, beat, audio["pc"], audio, beats, midi, report)
            keepers = [r for r in rows if r.get("keep")]
            if not keepers:
                continue
            row = keepers[0]
            after_voices, _ = apply_rewrite(fixed, row["part"], beat * 2 + 1, row["cand"], row["kind"])
            fixed = after_voices
            moved += 1
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        moved_total += moved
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
        f"moved {moved_total}",
        flush=True,
    )
    return {"before": bm, "after": am, "moved": moved_total}


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    studio = SONG / "passed-studio.json"
    octave = SONG / "passed-octave.json"
    identical = studio.read_bytes() == octave.read_bytes()
    print(f"JSON_IDENTICAL {identical}", flush=True)
    report = json.loads(studio.read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    note, onset, times = cache["note"], cache["onset"], cache["times"]
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    cqt = np.abs(cqt_z["cqt"])
    cqt_times = cqt_z["times"]
    fifths = int(report["sharps"])
    pickup = report.get("pickup_beats", 0)
    sets = diag.miss_sets(voices, midi, beats)
    base = metrics(voices, beats, midi, report)
    finite = midi[np.isfinite(midi)]
    pyin_median = float(np.median(finite))
    listen, listen_txt = remasure_listen()
    listen_pct = float(listen["sung_pitch_in_score"])
    print(
        f"SCORE notes {base['notes']} class {base['class']}/{base['heard']} "
        f"Bass {base['bass']}/{base['heard']} leaps {base['leaps']} clash {base['clash']} "
        f"listen {listen_pct} lag {listen.get('align_frames')} chroma {listen.get('align_chroma')} "
        f"pickup {pickup} pyin_median {pyin_median:.2f} converted={int(pyin_median > 80)} "
        f"key {report.get('key')} bpm {report.get('bpm')} sharps {fifths} "
        f"meter {report.get('time_signature')}",
        flush=True,
    )
    mismatch = []
    if not identical:
        mismatch.append("passed-studio.json is not identical to passed-octave.json")
    if base["notes"] != EXPECTED["notes"]:
        mismatch.append(f"notes {base['notes']} != {EXPECTED['notes']}")
    if base["class"] != EXPECTED["class"] or base["heard"] != EXPECTED["heard"]:
        mismatch.append(f"class {base['class']}/{base['heard']} != {EXPECTED['class']}/{EXPECTED['heard']}")
    if base["bass"] != EXPECTED["bass"]:
        mismatch.append(f"Bass {base['bass']} != {EXPECTED['bass']}")
    if base["leaps"] != EXPECTED["leaps"]:
        mismatch.append(f"leaps {base['leaps']} != {EXPECTED['leaps']}")
    if abs(base["clash"] - EXPECTED["clash"]) > 1e-9:
        mismatch.append(f"clash {base['clash']} != {EXPECTED['clash']}")
    if abs(listen_pct - EXPECTED["listen"]) > 1e-9:
        mismatch.append(f"listen {listen_pct} != {EXPECTED['listen']}")
    if mismatch:
        print("SCORE_MISMATCH " + "; ".join(mismatch), flush=True)
        print("STOP scoring because the current numbers differ", flush=True)
        return 2
    print("SCORE_MATCH expected 1199 / 122/148 / Bass 90/148 / leaps 14 / clash 4.5 / listen 82.4", flush=True)
    print(
        f"whole_miss {len(sets['whole_miss'])} down_miss {len(sets['down_miss'])} "
        f"real {len(sets['real'])} already {len(sets['already'])}",
        flush=True,
    )
    print("ALREADY", " ".join(str(b) for b in sets["already"]))
    print(f"already_match {sets['already'] == ALREADY}")
    print(f"beat39 SATB {diag.fmt_satb(diag.sounding(voices, 39 * 2))}")
    print("decode_current_used 0")
    print("offbeat_pull 0")
    print("two_part_search 0")

    already_write = []
    missing = []
    table = []
    for beat in ALREADY:
        audio = half_audio(beat, midi, beats, note, times, cqt, cqt_times)
        off_now, off_in = print_half("ALREADY", beat, pickup, voices, audio, midi, beats)
        row = {
            "beat": beat,
            "off": audio["off"],
            "heard_name": audio["heard_name"],
            "off_now": off_now,
            "off_in": off_in,
            "bp_loudest": audio["bp_loudest"],
            "cqt_loudest": audio["cqt_loudest"],
            "bp_agree": audio["bp_agree"],
            "cqt_agree": audio["cqt_agree"],
            "engines_agree": audio["engines_agree"],
            "audio": audio,
        }
        table.append(row)
        if off_in:
            already_write.append(beat)
        else:
            missing.append(beat)

    print("--- silent-downbeat whole-beat misses ---")
    silent_rows = []
    for beat in SILENT_DOWN:
        down = diag.downbeat_median(midi, beats, beat)
        audio = half_audio(beat, midi, beats, note, times, cqt, cqt_times)
        off_now, off_in = print_half("SILENT_DOWN", beat, pickup, voices, audio, midi, beats)
        claimed = CLAIMED_SILENT_OFF[beat]
        print(
            f"  claimed_off {claimed} remasured {audio['heard_name']} "
            f"match={int(audio['heard_name'] == claimed)} down_voiced={int(down is not None)} "
            f"off_in_chord={int(off_in)}",
            flush=True,
        )
        silent_rows.append({
            "beat": beat,
            "claimed": claimed,
            "heard_name": audio["heard_name"],
            "off": audio["off"],
            "match": audio["heard_name"] == claimed,
            "down_silent": down is None,
            "off_in": off_in,
            "off_now": off_now,
            "audio": audio,
        })

    print(
        f"OFFBEAT_ALREADY_WRITTEN {len(already_write)}/{len(ALREADY)} "
        + " ".join(str(b) for b in already_write),
        flush=True,
    )
    print(
        f"OFFBEAT_CLASS_MISSING {len(missing)} "
        + (" ".join(str(b) for b in missing) if missing else "none"),
        flush=True,
    )

    survivors = []
    gate_rows = []
    if missing:
        print("--- offbeat rewrite search, missing classes only ---", flush=True)
        for row in table:
            if row["off_in"]:
                continue
            beat = row["beat"]
            audio = row["audio"]
            print(
                f"SEARCH beat {beat} off {audio['heard_name']} "
                f"BP {audio['bp_loudest']} CQT {audio['cqt_loudest']} "
                f"engines_agree={int(audio['engines_agree'])}",
                flush=True,
            )
            rows = one_part_rows(voices, beat, audio["pc"], audio, beats, midi, report)
            legal = [r for r in rows if r.get("legal")]
            print(f"  legal {len(legal)} of {len(rows)}", flush=True)
            for r in rows:
                if not r.get("legal"):
                    print(f"    ILLEGAL {r['desc']} {r['why']}", flush=True)
                    continue
                print(
                    f"    {r['desc']} class {r['class']} Bass {r['bass']} leaps {r['leaps']} "
                    f"clash {r['clash']} gates={int(r['gates'])} "
                    f"classBP {r['class_bp']:.3f} vs left {r['ref_bp']:.3f} "
                    f"classCQT {r['class_cqt']:.4f} vs left {r['ref_cqt']:.4f} "
                    f"both_pref={int(r['both_pref'])} disagree={int(r['disagree'])} "
                    f"audio_ok={int(r['audio_ok'])} keep={int(r['keep'])}",
                    flush=True,
                )
                if r["gates"]:
                    gate_rows.append((beat, r))
                if r["keep"]:
                    survivors.append((beat, r))
    else:
        print("REWRITE_SEARCH skipped: every listed offbeat already writes the offbeat class", flush=True)

    hymn = score_hymns_if_needed(survivors)
    if survivors and hymn is not None and hymn["after"]["frames"] + 1e-9 >= 94.05:
        verdict = "KEEP"
    elif missing and not survivors:
        verdict = "NO RULE"
    elif not missing:
        verdict = "NO RULE"
    else:
        verdict = "REJECTED"
    print(f"GATE_ROWS {len(gate_rows)} SURVIVORS {len(survivors)}", flush=True)
    print(f"VERDICT {verdict}", flush=True)
    print(
        f"SUMMARY already_written {len(already_write)} missing {len(missing)} "
        f"rewrite_passed {len(survivors)}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
