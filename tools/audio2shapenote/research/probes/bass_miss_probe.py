#!/usr/bin/env python3
"""Classify Bass misses, then measure one new Bass repair.

pyin is a weak Bass judge: on most misses the written Bass fundamental is
louder than the pitch it tracked. This first labels each miss, then tries a
repair that is not on the rejected list. The triad-fill repair already
failed the leap gate. This file now measures Bass explained-unison
wide-leap reassignment. Does not edit the engine. Does not reconvert the MP3.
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

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import dev_leap_check as dev
import weak_leap_probe as weak
import explain_chord_probe as chord

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
SR, HOP = 22050, 512
BP_FLOOR = 0.25            # classification: Basic Pitch hears tracked
BASS_LO, BASS_HI = 40, 55  # E2 .. G3
LEAP_MIN = 13              # larger than an octave; 12-st E2↔E3 stays
DEST_HIGH = 55             # G3
EXPLAINED = 0.25           # residual/raw after subtracting upper templates
BP_REPAIR = 0.20           # repair: leftover Bass-range support
RES_FLOOR = 0.10
TEMPLATES = chord.TEMPLATES
CQT_BASE = 36


def sounding_at(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def heard_beats(voices, beat_seconds, pyin):
    beats = np.asarray(beat_seconds, float)
    midi = pyin["midi"] if isinstance(pyin, np.lib.npyio.NpzFile) else pyin
    rows = []
    for i, t in enumerate(beats[:-1]):
        a = int(round(t * SR / HOP))
        b = int(round(beats[i + 1] * SR / HOP))
        window = midi[max(0, a):max(0, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        sung = float(np.median(window))
        half = i * 2
        now = sounding_at(voices, half)
        bass = now[3]
        hit = bass is not None and abs(bass - sung) <= 1.5
        dist = abs(bass - sung) if bass is not None else None
        rows.append({
            "beat": i,
            "t0": float(t),
            "t1": float(beats[i + 1]),
            "slot": half,
            "sung": sung,
            "now": now,
            "bass": bass,
            "hit": hit,
            "dist": dist,
        })
    return rows


def distance_class(row):
    if row["bass"] is None:
        return "no-bass"
    d = row["dist"]
    same = int(round(row["sung"])) % 12 == int(row["bass"]) % 12
    if same and 9 <= d <= 15:
        return "octave"
    if 2 <= d <= 4:
        return "neighbour"
    return "other"


def bp_mean(note, times, t0, t1, midi):
    if midi is None or not (21 <= int(midi) <= 108):
        return 0.0
    i, j = np.searchsorted(times, [t0, t1])
    bp = note[i:max(j, i + 1)].mean(axis=0)
    return float(bp[int(round(midi)) - 21])


def cqt_energy(cqt, cqt_times, t0, t1, midi):
    if midi is None:
        return 0.0
    a, b = np.searchsorted(cqt_times, [t0, t1])
    idx = int(round(midi)) - 36
    if not (0 <= idx < cqt.shape[0]) or b <= a:
        return 0.0
    return float(cqt[idx, a:b].mean())


def classify_miss(row, note, times, cqt, cqt_times):
    sung = row["sung"]
    sung_i = int(round(sung))
    now = row["now"]
    bass = row["bass"]
    others = [m for m in now[:3] if m is not None]
    pcs = {int(m) % 12 for m in now if m is not None}
    upper = {int(m) % 12 for m in others}
    other_sings = any(abs(m - sung) <= 1.5 for m in others)
    other_octave = any(int(m) % 12 == sung_i % 12 for m in others)
    bp_tracked = bp_mean(note, times, row["t0"], row["t1"], sung_i)
    bp_bass = bp_mean(note, times, row["t0"], row["t1"], bass)
    e_tracked = cqt_energy(cqt, cqt_times, row["t0"], row["t1"], sung_i)
    e_bass = cqt_energy(cqt, cqt_times, row["t0"], row["t1"], bass)
    thin = len(pcs) <= 2
    bass_tone = bass is not None and (int(bass) % 12) in pcs and v2.is_chord(pcs)
    thin_tone = thin and bass_tone
    upper_thin = len(upper) <= 2
    bass_of_upper = bass is not None and v2.is_chord(upper | {int(bass) % 12})
    return {
        "class": distance_class(row),
        "other_sings_tracked": other_sings,
        "other_octave_tracked": other_octave,
        "bp_hears_tracked": bp_tracked >= BP_FLOOR,
        "bp_tracked": bp_tracked,
        "bp_bass": bp_bass,
        "cqt_tracked": e_tracked,
        "cqt_bass": e_bass,
        "bass_louder": e_bass > e_tracked,
        "thin": thin,
        "thin_tone": thin_tone,
        "n_pcs": len(pcs),
        "upper_thin": upper_thin,
        "bass_chord_tone_of_upper": bass_of_upper,
        "bass_pc_in_upper": bass is not None and (int(bass) % 12) in upper,
        "pcs": pcs,
        "sung_i": sung_i,
    }


def print_classification(misses):
    n = len(misses)
    dist = Counter(m["class"] for m in misses)
    print(f"HEARD misses {n}  octave {dist['octave']}  neighbour {dist['neighbour']}  "
          f"other {dist['other']}  no-bass {dist['no-bass']}")

    def count(pred):
        return sum(1 for m in misses if pred(m))

    print("FLAGS on misses:")
    print(f"  other part sings tracked pitch (within 1.5 st): {count(lambda m: m['other_sings_tracked'])}/{n}")
    print(f"  other part has tracked pitch class (any octave): {count(lambda m: m['other_octave_tracked'])}/{n}")
    print(f"  Basic Pitch hears tracked (mean>={BP_FLOOR}): {count(lambda m: m['bp_hears_tracked'])}/{n}")
    print(f"  written Bass CQT louder than tracked: {count(lambda m: m['bass_louder'])}/{n}")
    print(f"  sounding chord thin (<=2 pitch classes): {count(lambda m: m['thin'])}/{n}")
    print(f"  Bass is chord tone of that thin chord: {count(lambda m: m['thin_tone'])}/{n}")
    print(f"  upper parts thin (<=2 pcs): {count(lambda m: m['upper_thin'])}/{n}")
    print(f"  Bass is chord tone of upper chord: {count(lambda m: m['bass_chord_tone_of_upper'])}/{n}")
    print(f"  Bass pitch class already in an upper part: {count(lambda m: m['bass_pc_in_upper'])}/{n}")
    print(f"  thin-tone AND Bass class already upper: {count(lambda m: m['thin_tone'] and m['bass_pc_in_upper'])}/{n}")
    print(f"  not other-sings AND not bp-hears: {count(lambda m: not m['other_sings_tracked'] and not m['bp_hears_tracked'])}/{n}")

    print("CROSSES:")
    keys = (
        ("other_sings_tracked", "bp_hears_tracked", "thin_tone"),
        ("other_sings_tracked", "bp_hears_tracked", "not thin_tone"),
        ("other_sings_tracked", "not bp_hears_tracked", "thin_tone"),
        ("other_sings_tracked", "not bp_hears_tracked", "not thin_tone"),
        ("not other_sings_tracked", "bp_hears_tracked", "thin_tone"),
        ("not other_sings_tracked", "bp_hears_tracked", "not thin_tone"),
        ("not other_sings_tracked", "not bp_hears_tracked", "thin_tone"),
        ("not other_sings_tracked", "not bp_hears_tracked", "not thin_tone"),
    )
    for a, b, c in keys:
        def flag(m, name):
            if name.startswith("not "):
                return not m[name[4:]]
            return m[name]
        k = sum(1 for m in misses if flag(m, a) and flag(m, b) and flag(m, c))
        print(f"  {a:28s} {b:24s} {c:16s} {k}")

    print("BY DISTANCE CLASS:")
    for label in ("octave", "neighbour", "other", "no-bass"):
        group = [m for m in misses if m["class"] == label]
        if not group:
            continue
        sings = sum(m["other_sings_tracked"] for m in group)
        bp = sum(m["bp_hears_tracked"] for m in group)
        thin = sum(m["thin_tone"] for m in group)
        louder = sum(m["bass_louder"] for m in group)
        print(f"  {label:10s} n={len(group):2d}  other-sings {sings}  bp-hears {bp}  "
              f"thin-tone {thin}  bass-louder {louder}")


def spec_window(cqt, cqt_times, t0, t1):
    a, b = np.searchsorted(cqt_times, [t0, t1])
    if b <= a:
        return None
    return cqt[:, a:b].mean(axis=1)


def subtract_upper(spec, uppers):
    residual = np.array(spec, float, copy=True)
    for midi in sorted(int(m) for m in uppers if m is not None):
        if not 36 <= midi < 84:
            continue
        t = TEMPLATES[midi]
        denom = float(t @ t) + 1e-12
        amp = max(0.0, float(residual @ t) / denom)
        residual = np.clip(residual - amp * t, 0.0, None)
    return residual


def fund(spec, midi):
    idx = int(midi) - CQT_BASE
    if spec is None or not (0 <= idx < len(spec)):
        return 0.0
    return float(spec[idx])


def dest_explained(spec, dest, now):
    """True when dest energy is owned by an upper part, not by Bass."""
    unison = dest in now[:3]
    if spec is None:
        return unison
    raw = fund(spec, dest)
    if raw <= 1e-9:
        return unison
    residual = subtract_upper(spec, now[:3])
    return unison or (fund(residual, dest) / raw) <= EXPLAINED


def pick_bass(now, prev, spec, note, times, t0, t1, scale):
    residual = subtract_upper(spec, now[:3]) if spec is not None else None
    cands = []
    for midi in range(BASS_LO, BASS_HI + 1):
        if (midi % 12) not in scale:
            continue
        trial = list(now)
        trial[3] = midi
        if not chord.satb(trial) or not v2.is_chord({int(m) % 12 for m in trial}):
            continue
        rf = fund(residual, midi)
        bp = bp_mean(note, times, t0, t1, midi)
        near = abs(midi - prev) < 8
        if midi != prev and not near and rf < RES_FLOOR and bp < BP_REPAIR:
            continue
        cands.append((midi, rf, bp, midi == prev, abs(midi - prev), near))
    if not cands:
        return None
    prevs = [c for c in cands if c[3]]
    if prevs:
        return prevs[0][0]
    near = [c for c in cands if c[5]]
    pool = near or cands
    return min(pool, key=lambda c: (c[4], -c[1], -c[2]))[0]


def repair(voices, note, times, beat_seconds, fifths, cqt, cqt_times):
    """Reassign Bass after a wider-than-octave leap onto energy an upper part owns.

    pyin is a weak Bass judge on this recording, so this does not follow it.
    Classification: 41 of 63 misses already share Bass's class with an upper
    part, and high Bass notes (G#3/A3/B3) are often MIDI unisons with
    Baritone. After subtracting the upper three harmonic templates from the
    CQT, residual energy at those unison pitches is ~0, so the high note is
    the upper singer. Bass then takes an in-key E2–G3 pitch that still
    chords, preferring the previous Bass, else the nearest chord tone within
    a fifth. Consecutive notes above G3 keep that replacement while the
    chord and SATB order survive.

    Not octave fold (those dests are E3, at or below G3). Not a whole-line
    Bass rewrite. Not louder-fundamental leap hold (that required the
    previous bin to be louder than dest). Not leap-destination harmonic pick
    among dest±12. Not follow_louder_bass, unison split, or triad fill.
    """
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)

    def now_at(slot):
        return sounding_at(voices, slot)

    bass = []
    moved = 0
    notes = [(su, du, int(m)) for su, du, m in voices[3]]
    i = 0
    while i < len(notes):
        su, du, midi = notes[i]
        if bass:
            prev = bass[-1]
            gap = su - (prev[0] + prev[1])
            if abs(midi - prev[2]) >= LEAP_MIN and gap <= 4 and midi > DEST_HIGH:
                t0 = at[min(su, len(at) - 1)]
                t1 = at[min(su + 1, len(at) - 1)]
                spec = spec_window(cqt, cqt_times, t0, t1)
                now = now_at(su)
                if not any(m is None for m in now) and dest_explained(spec, midi, now):
                    want = pick_bass(now, prev[2], spec, note, times, t0, t1, scale)
                    if want is not None:
                        bass.append((su, du, want))
                        moved += 1
                        i += 1
                        while i < len(notes):
                            su2, du2, m2 = notes[i]
                            if m2 <= DEST_HIGH:
                                break
                            now2 = now_at(su2)
                            if any(x is None for x in now2):
                                break
                            trial = list(now2)
                            trial[3] = want
                            if not chord.satb(trial) or not v2.is_chord({int(x) % 12 for x in trial}):
                                break
                            bass.append((su2, du2, want))
                            moved += 1
                            i += 1
                        continue
        bass.append((su, du, midi))
        i += 1
    out = [list(part) for part in voices]
    out[3] = bass
    return out, moved


def measure_hymns():
    before, after = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = chord.decode_cached(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        cqt_z = np.load(SONG / "dev-cache" / hymn["name"] / "cqt.npz")
        fixed, moved = repair(base, note, times, report["beat_seconds"], report["sharps"],
                              cqt_z["cqt"], cqt_z["times"])
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
              f"part {b['part_f1']:.1f}->{a['part_f1']:.1f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"leaps {b['leaps']}->{a['leaps']} moved {moved}", flush=True)
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(f"HOLDOUT frames {bm['frames']:.1f}->{am['frames']:.1f} part {bm['part_f1']:.1f}->{am['part_f1']:.1f} "
          f"clash {bm['clash']:.1f}->{am['clash']:.1f} leaps {bm['leaps']:.1f}->{am['leaps']:.1f}")
    return bm, am


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    cache = np.load(SONG / "v2-cache.npz")
    note, times = cache["note"], cache["times"]
    pyin = np.load(SONG / "passed-studio.pyin.npz")
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    cqt, cqt_times = cqt_z["cqt"], cqt_z["times"]

    rows = heard_beats(voices, report["beat_seconds"], pyin)
    hits = sum(r["hit"] for r in rows)
    print(f"SONG before bass {hits}/{len(rows)}")
    misses = []
    for row in rows:
        if row["hit"]:
            continue
        info = classify_miss(row, note, times, cqt, cqt_times)
        info.update(row)
        misses.append(info)
    print_classification(misses)

    if "--classify-only" in sys.argv:
        return

    print("\nREPAIR: Bass explained-unison wide-leap reassignment", flush=True)
    bm, am = measure_hymns()
    fixed, moved = repair(voices, note, times, report["beat_seconds"], report["sharps"], cqt, cqt_times)
    b = weak.score_voices(voices, report)
    a = weak.score_voices(fixed, report)
    bb, bh = weak.bass_match(voices, report["beat_seconds"])
    ab, ah = weak.bass_match(fixed, report["beat_seconds"])
    bc, _ = chord.class_cover(voices, report)
    ac, ch = chord.class_cover(fixed, report)
    print(f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"bass {bb}/{bh}->{ab}/{ah} class {bc}/{ch}->{ac}/{ch} "
          f"moved {moved} notes {b['notes']}->{a['notes']}")
    print(f"GATES holdout-frames {bm['frames']:.1f}->{am['frames']:.1f} "
          f"clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"bass {bb}/{bh}->{ab}/{ah}")
    frames_ok = round(am["frames"], 1) >= 93.7
    frames_floor = am["frames"] >= 93.0
    clash_ok = a["clash"] <= 4.5
    leaps_ok = a["leaps"] < 63
    bass_ok = ab >= 85
    keep = frames_ok and clash_ok and leaps_ok and bass_ok
    print("VERDICT", "KEEP" if keep else "REJECT",
          f"frames_ok={frames_ok} frames_floor={frames_floor} "
          f"clash_ok={clash_ok} leaps_ok={leaps_ok} bass_ok={bass_ok}")


if __name__ == "__main__":
    main()
