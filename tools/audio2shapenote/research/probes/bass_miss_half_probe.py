#!/usr/bin/env python3
"""Re-diagnose Bass misses on the 19:40 half-beat score, then measure one repair.

The 18:32 BASS-miss.md (85/148, 63 misses) is stale. This score already has
follow_louder_bass and reassign_explained_bass. pyin is a weak Bass judge:
it follows the lowest strong line, so the repair must not lock Bass onto
the tracked pitch. Does not edit the engine. Does not reconvert the MP3.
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
BP_FLOOR = 0.25
BASS_LO, BASS_HI = 40, 55  # E2 .. G3
DEST_HIGH = 55             # G3
EXPLAINED = 0.25
BP_REPAIR = 0.20
RES_FLOOR = 0.10
TEMPLATES = chord.TEMPLATES
CQT_BASE = 36
NAMES = ("T", "L", "Bar", "B")
PC_NAME = "C C# D D# E F F# G G# A A# B".split()

# Frozen before measuring. Beat-window Bass doubling switch: when Bass already
# doubles an upper-part class, and a different upper-part class has a louder
# E2–G3 octave that Basic Pitch hears, Bass switches to that doubling.
# Chord pitch-class set stays the same. Does not read pyin.
# Not follow_louder_bass (slot CQT, any bass-range pitch, 1.4x), not
# reassign_explained_bass, not pyin lock, not triad fill, not
# spectrum-explained rewrite, not lowest Basic Pitch tone, not louder leap hold.
REPAIR_NAME = "beat-window Bass doubling switch"


def midi_name(midi):
    if midi is None:
        return "-"
    midi = int(round(midi))
    return f"{PC_NAME[midi % 12]}{midi // 12 - 1}"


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
    unison = dest in now[:3]
    if spec is None:
        return unison
    raw = fund(spec, dest)
    if raw <= 1e-9:
        return unison
    residual = subtract_upper(spec, now[:3])
    return unison or (fund(residual, dest) / raw) <= EXPLAINED


def classify_miss(row, note, times, cqt, cqt_times, voices):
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
    spec = spec_window(cqt, cqt_times, row["t0"], row["t1"])
    high = bass is not None and bass > DEST_HIGH
    explained = high and dest_explained(spec, int(bass), now)
    prev = None
    for su, du, m in voices[3]:
        if su + du <= row["slot"]:
            prev = int(m)
        else:
            break
    leap_in = abs(int(bass) - prev) if bass is not None and prev is not None else None
    sung_in_chord = (sung_i % 12) in pcs
    bp_best_of_sung_class = 0.0
    best_midi = None
    for midi in range(21, 109):
        if midi % 12 != sung_i % 12:
            continue
        val = bp_mean(note, times, row["t0"], row["t1"], midi)
        if val > bp_best_of_sung_class:
            bp_best_of_sung_class = val
            best_midi = midi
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
        "high_bass": high,
        "high_explained": explained,
        "prev_bass": prev,
        "leap_in": leap_in,
        "sung_class_in_chord": sung_in_chord,
        "bp_sung_class": bp_best_of_sung_class,
        "bp_sung_class_midi": best_midi,
        "unison_upper": bass is not None and bass in others,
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
    print(f"  Bass above G3: {count(lambda m: m['high_bass'])}/{n}")
    print(f"  Bass above G3 explained by upper: {count(lambda m: m['high_explained'])}/{n}")
    print(f"  Bass MIDI unison with an upper part: {count(lambda m: m['unison_upper'])}/{n}")
    print(f"  sung class already in written chord: {count(lambda m: m['sung_class_in_chord'])}/{n}")
    print(f"  approach leap >= 13: {count(lambda m: m['leap_in'] is not None and m['leap_in'] >= 13)}/{n}")
    print(f"  approach leap >= 8: {count(lambda m: m['leap_in'] is not None and m['leap_in'] >= 8)}/{n}")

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
        high = sum(m["high_bass"] for m in group)
        expl = sum(m["high_explained"] for m in group)
        print(f"  {label:10s} n={len(group):2d}  other-sings {sings}  bp-hears {bp}  "
              f"thin-tone {thin}  bass-louder {louder}  high {high}  high-explained {expl}")


def print_measure(rows, misses_by_beat, t_lo, t_hi, label, note, times, cqt, cqt_times):
    print(f"\n=== {label}  window {t_lo:.2f}-{t_hi:.2f}s ===")
    for row in rows:
        if not (t_lo <= row["t0"] < t_hi):
            continue
        miss = misses_by_beat.get(row["beat"])
        now = row["now"]
        parts = " ".join(f"{NAMES[i]}={midi_name(m)}" for i, m in enumerate(now))
        sung_name = midi_name(row["sung"])
        mark = "HIT" if row["hit"] else "MISS"
        extra = ""
        if miss:
            extra = (f"  class={miss['class']} dist={row['dist']:.2f} "
                     f"other-sings={int(miss['other_sings_tracked'])} "
                     f"bp-tracked={miss['bp_tracked']:.3f} bp-bass={miss['bp_bass']:.3f} "
                     f"cqt-t={miss['cqt_tracked']:.3f} cqt-b={miss['cqt_bass']:.3f} "
                     f"high={int(miss['high_bass'])} explained={int(miss['high_explained'])} "
                     f"unison={int(miss['unison_upper'])} leap_in={miss['leap_in']} "
                     f"sung-class-in-chord={int(miss['sung_class_in_chord'])} "
                     f"bp-sung-class={miss['bp_sung_class']:.3f}@{midi_name(miss['bp_sung_class_midi'])} "
                     f"prevB={midi_name(miss['prev_bass'])}")
        print(f"  beat {row['beat']:3d} t={row['t0']:.2f} sung={sung_name}({row['sung']:.2f}) "
              f"{mark} {parts}{extra}")
        spec = spec_window(cqt, cqt_times, row["t0"], row["t1"])
        if spec is None:
            continue
        residual = subtract_upper(spec, now[:3])
        print("    BP bass-range / residual:", end="")
        shown = 0
        for midi in range(BASS_LO, 73):
            bp = bp_mean(note, times, row["t0"], row["t1"], midi)
            rf = fund(residual, midi)
            raw = fund(spec, midi)
            if bp < 0.15 and raw < 0.05:
                continue
            print(f" {midi_name(midi)} bp={bp:.2f} raw={raw:.3f} res={rf:.3f}", end="")
            shown += 1
            if shown >= 10:
                break
        print()


def bass_doubling(midi):
    pc = int(midi) % 12
    opts = [m for m in range(BASS_LO, BASS_HI + 1) if m % 12 == pc]
    if not opts:
        return None
    return min(opts, key=lambda m: abs(m - (int(midi) - 12)))


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return len(heard) >= 2 and all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def repair(voices, note, times, beat_seconds, fifths, cqt, cqt_times):
    """Switch Bass onto a louder bass-range doubling of an upper part.

    follow_louder_bass compares CQT bins on a half-beat slot and will take
    any in-key E2–G3 pitch at 1.4x. This repair is narrower and uses the
    full beat: Bass must already double an upper class, the destination
    must be a different upper class, Basic Pitch must hear that E2–G3
    octave at >= 0.25, and its beat-window fundamental must be louder than
    written Bass. The chord's pitch-class set does not change. pyin is not
    read, so a tracked pitch nobody sings and Basic Pitch does not hear
    cannot pull Bass.
    """
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)

    def now_at(slot):
        return sounding_at(voices, slot)

    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [now_at(slot) for slot in range(end)]
    moved = 0
    for beat in range(len(beats) - 1):
        t0, t1 = float(beats[beat]), float(beats[beat + 1])
        slot = beat * 2
        if slot >= len(grid) or grid[slot][3] is None:
            continue
        now = grid[slot]
        uppers = [m for m in now[:3] if m is not None]
        if not uppers:
            continue
        written = int(now[3])
        upper_pcs = {int(m) % 12 for m in uppers}
        if (written % 12) not in upper_pcs:
            continue
        e_written = cqt_energy(cqt, cqt_times, t0, t1, written)
        best = None
        for upper in uppers:
            cand = bass_doubling(upper)
            if cand is None or cand == written or (cand % 12) not in scale:
                continue
            if cand % 12 == written % 12 or (cand % 12) not in upper_pcs:
                continue
            heard_bp = bp_mean(note, times, t0, t1, cand)
            if heard_bp < BP_FLOOR:
                continue
            energy = cqt_energy(cqt, cqt_times, t0, t1, cand)
            if energy <= e_written:
                continue
            trial = list(now)
            trial[3] = cand
            pcs = {int(m) % 12 for m in trial if m is not None}
            if not order_ok(trial) or not v2.is_chord(pcs):
                continue
            prev = grid[slot - 1] if slot else None
            nxt = grid[slot + 1] if slot + 1 < len(grid) else None
            if prev and prev[3] is not None and abs(cand - prev[3]) >= 8 and abs(written - prev[3]) < 8:
                continue
            if nxt and nxt[3] is not None and abs(cand - nxt[3]) >= 8 and abs(written - nxt[3]) < 8:
                continue
            key = (energy, heard_bp)
            if best is None or key > best[0]:
                best = (key, cand)
        if best is None:
            continue
        cand = best[1]
        for half in (slot, slot + 1):
            if half >= len(grid) or grid[half][3] is None:
                continue
            trial = list(grid[half])
            trial[3] = cand
            pcs = {int(m) % 12 for m in trial if m is not None}
            if not order_ok(trial) or not v2.is_chord(pcs):
                continue
            if trial[3] != grid[half][3]:
                moved += 1
            grid[half] = trial
    return chord.rebuild(voices, grid), moved


def follow_louder_bass_cached(voices, note, times, beat_seconds, fifths, cqt, cqt_times, ratio=1.4):
    """Same guards as v2.follow_louder_bass, using a cached CQT."""
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding_at(voices, slot) for slot in range(end)]
    for slot, now in enumerate(grid):
        if any(m is None for m in now):
            continue
        t0, t1 = at[min(slot, len(at) - 1)], at[min(slot + 1, len(at) - 1)]
        written = cqt_energy(cqt, cqt_times, t0, t1, now[3])
        best, best_e = None, written * ratio
        for midi in range(BASS_LO, BASS_HI + 1):
            if (midi % 12) not in scale or midi == now[3]:
                continue
            heard = cqt_energy(cqt, cqt_times, t0, t1, midi)
            if heard > best_e:
                best, best_e = midi, heard
        if best is None or bp_mean(note, times, t0, t1, best) < 0.30:
            continue
        trial = list(now)
        trial[3] = best
        if not order_ok(trial) or not v2.is_chord({int(m) % 12 for m in trial}):
            continue
        if slot and grid[slot - 1][3] is not None:
            prev = grid[slot - 1][3]
            if abs(best - prev) >= 8 and abs(now[3] - prev) < 8:
                continue
        if slot + 1 < len(grid) and grid[slot + 1][3] is not None:
            nxt = grid[slot + 1][3]
            if abs(best - nxt) >= 8 and abs(now[3] - nxt) < 8:
                continue
        grid[slot] = trial
    return chord.rebuild(voices, grid)


def decode_current(note, onset, times, fifths, beat_seconds, cqt, cqt_times):
    """Half-beat engine decode from cached activations and CQT.

    cover_tracked_class and reassign_explained_bass did not move holdout
    hymns, so the cached path stops after follow_louder_bass.
    """
    beats = np.asarray(beat_seconds, float)
    edges = list(np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), fifths)
    net, threshold, smooth = v2.load_net(v2.find_model())
    got = v2.decode_slots(v2.predict(net, x), cands, edges, fifths, smooth, threshold)
    voices = v2.notes_to_grid(got, onset, times, beat_seconds, 2, 2)
    voices = v2.share_rhythm(voices, onset, times, beat_seconds, 2)
    voices = v2.hold_wide_baritone(voices)
    voices = v2.give_missing_unison(voices, note, times, beat_seconds, fifths)
    return follow_louder_bass_cached(voices, note, times, beat_seconds, fifths, cqt, cqt_times)


def hymn_caches(name):
    folder = SONG / "dev-cache" / name
    wav, report = dev.classic_report(name)
    note, onset, times = dev.activations(name, wav)
    cqt_z = np.load(folder / "cqt.npz")
    return wav, report, note, onset, times, cqt_z["cqt"], cqt_z["times"]


def measure_hymns():
    before, after = [], []
    for hymn in HOLD:
        wav, report, note, onset, times, cqt, cqt_times = hymn_caches(hymn["name"])
        truth, _ = dev.truth_notes(hymn)
        base = decode_current(note, onset, times, report["sharps"], report["beat_seconds"],
                              cqt, cqt_times)
        fixed, moved = repair(base, note, times, report["beat_seconds"], report["sharps"],
                              cqt, cqt_times)
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
              f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"leaps {b['leaps']}->{a['leaps']} moved {moved}", flush=True)
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
          f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f}")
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
    print(f"SONG before bass {hits}/{len(rows)}  notes {sum(len(v) for v in voices)}  "
          f"engine={report.get('engine')} bpm={report.get('bpm')} key={report.get('key')}")
    misses = []
    for row in rows:
        if row["hit"]:
            continue
        info = classify_miss(row, note, times, cqt, cqt_times, voices)
        info.update(row)
        misses.append(info)
    print_classification(misses)

    by_beat = {m["beat"]: m for m in misses}
    print_measure(rows, by_beat, 70.5, 72.2, "measure 23 ~71.29s", note, times, cqt, cqt_times)
    print_measure(rows, by_beat, 80.5, 82.2, "measure 26 ~81.29s", note, times, cqt, cqt_times)

    print("\nHIGH-EXPLAINED MISSES:")
    for m in misses:
        if not m["high_explained"]:
            continue
        now = " ".join(f"{NAMES[i]}={midi_name(p)}" for i, p in enumerate(m["now"]))
        print(f"  beat {m['beat']:3d} t={m['t0']:.2f} sung={midi_name(m['sung'])} {now} "
              f"leap_in={m['leap_in']} unison={int(m['unison_upper'])} class={m['class']}")

    if "--classify-only" in sys.argv:
        return

    print(f"\nREPAIR: {REPAIR_NAME}", flush=True)
    print("GATES frozen: holdout frames >= 93.0 and not below 94.03; song clash <= 4.5; "
          "real leaps not above 24; Bass match > 87/148; sung class >= 116/148")
    bm, am = measure_hymns()
    fixed, moved = repair(voices, note, times, report["beat_seconds"], report["sharps"], cqt, cqt_times)
    b = weak.score_voices(voices, report)
    a = weak.score_voices(fixed, report)
    bb, bh = weak.bass_match(voices, report["beat_seconds"])
    ab, ah = weak.bass_match(fixed, report["beat_seconds"])
    bc, ch = chord.class_cover(voices, report)
    ac, _ = chord.class_cover(fixed, report)
    print(f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"bass {bb}/{bh}->{ab}/{ah} class {bc}/{ch}->{ac}/{ch} "
          f"moved {moved} notes {b['notes']}->{a['notes']}")
    print(f"GATES holdout-frames {bm['frames']:.2f}->{am['frames']:.2f} "
          f"clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"bass {bb}/{bh}->{ab}/{ah} class {bc}->{ac}")
    frames_ok = am["frames"] >= 93.0 and round(am["frames"], 2) >= 94.03 - 1e-9
    clash_ok = a["clash"] <= 4.5
    leaps_ok = a["leaps"] <= 24
    bass_ok = ab > 87
    class_ok = ac >= 116
    keep = frames_ok and clash_ok and leaps_ok and bass_ok and class_ok
    print("VERDICT", "KEEP" if keep else "REJECT",
          f"frames_ok={frames_ok} clash_ok={clash_ok} leaps_ok={leaps_ok} "
          f"bass_ok={bass_ok} class_ok={class_ok}")


if __name__ == "__main__":
    main()
