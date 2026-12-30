#!/usr/bin/env python3
"""Lab-only band-pass Basic Pitch trial on the 10-20 s vocal slice.

jckuan/A-Cappella-Transcription runs Basic Pitch on band-passed vocal ranges
instead of only the full mix. This probe measures whether range-filtered
activations hear pitches the full-mix cache misses.

Does not edit the engine. Does not reconvert the MP3. Does not download models.
Thread cap AUDIO2SHAPENOTE_THREADS=4. One band at a time.

Stop rule, written into BANDPASS-trial.md before any band-pass numbers:
STOP and do not run the full song if union duration-weighted cover of written
notes in 10-20 s is not above full-mix cover, OR if extra band-pass peaks are
mostly octave ghosts of notes the full mix already heard. Also STOP if
band-pass cover of the sung class on class-miss beats is not higher than
full-mix cover.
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
import soundfile as sf
from scipy.signal import butter, sosfiltfilt

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]
import v2

HERE = Path(__file__).resolve().parent
SLICE = HERE / "slice-10s.wav"
VOCALS = HERE / "vocals.wav"
CACHE = HERE / "v2-cache.npz"
REPORT = HERE / "passed-studio.json"
PYIN = HERE / "passed-studio.pyin.npz"
WINDOW = (10.0, 20.0)
FLOOR = 0.25
MARGIN = 2
ORDER = 4
SR_PYIN, HOP_PYIN = 22050, 512
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))
NAMES = "C C# D D# E F F# G G# A A# B".split()
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi_hz(midi):
    return 440.0 * (2.0 ** ((float(midi) - 69.0) / 12.0))


def pitch_name_to_midi(name):
    letter, rest, alter = name[0], name[1:], 0
    while rest[:1] in "-#":
        alter += -1 if rest[0] == "-" else 1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + STEP[letter] + alter


def midi_name(m):
    m = int(round(m))
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def beat_to_sec(beats, beat):
    if beat <= 0:
        return float(beats[0])
    i = int(np.floor(beat))
    frac = beat - i
    if i >= len(beats) - 1:
        return float(beats[-1])
    return float(beats[i] + frac * (beats[i + 1] - beats[i]))


def pyin_median(midi, t0, t1):
    a = int(round(t0 * SR_PYIN / HOP_PYIN))
    b = int(round(t1 * SR_PYIN / HOP_PYIN))
    window = midi[max(0, a):max(0, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def mean_span(note, times, t0, t1):
    i, j = np.searchsorted(times, [t0, t1])
    if i >= len(note):
        return np.zeros(note.shape[1], dtype=np.float64)
    return note[i:max(j, i + 1)].mean(axis=0)


def class_strength(bp):
    strength = np.zeros(12)
    for midi in range(21, 109):
        pc = midi % 12
        val = float(bp[midi - 21])
        if val > strength[pc]:
            strength[pc] = val
    order = np.argsort(strength)[::-1]
    class_rank = {int(pc): i + 1 for i, pc in enumerate(order)}
    return strength, class_rank


def local_peaks(mean_act, floor=FLOOR):
    peaks = []
    n = len(mean_act)
    for i in range(n):
        val = float(mean_act[i])
        if val < floor:
            continue
        left = float(mean_act[i - 1]) if i else -1.0
        right = float(mean_act[i + 1]) if i + 1 < n else -1.0
        if val >= left and val >= right:
            peaks.append(21 + i)
    return peaks


def ensure_slice():
    if SLICE.is_file():
        return
    audio, sr = sf.read(str(VOCALS), always_2d=True)
    mono = audio.mean(axis=1)
    a = int(round(WINDOW[0] * sr))
    b = int(round(WINDOW[1] * sr))
    sf.write(str(SLICE), mono[a:b], sr, subtype="PCM_16")


def band_limits(lo_midi, hi_midi, sr):
    lo = midi_hz(lo_midi - MARGIN)
    hi = midi_hz(hi_midi + MARGIN)
    nyq = 0.5 * sr
    lo = max(lo, 20.0)
    hi = min(hi, nyq * 0.95)
    if not (0 < lo < hi < nyq):
        raise ValueError(f"bad band {lo_midi}-{hi_midi}: {lo}-{hi} Hz at sr={sr}")
    return lo, hi


def filter_slice():
    audio, sr = sf.read(str(SLICE), always_2d=False)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    audio = np.asarray(audio, dtype=np.float64)
    paths = {}
    for name, (lo_m, hi_m) in zip(PARTS, RANGES):
        lo, hi = band_limits(lo_m, hi_m, sr)
        sos = butter(ORDER, [lo, hi], btype="band", fs=sr, output="sos")
        filtered = sosfiltfilt(sos, audio)
        peak = np.max(np.abs(filtered))
        if peak > 1.0:
            filtered = filtered / peak
        out = HERE / f"slice-10s-{name.lower()}.wav"
        sf.write(str(out), filtered.astype(np.float32), sr, subtype="PCM_16")
        paths[name] = out
        print(f"filtered {name}: {lo:.1f}-{hi:.1f} Hz -> {out.name} ({out.stat().st_size} bytes)", flush=True)
    return paths


def run_band(name, wav):
    cache = HERE / f"slice-10s-{name.lower()}-bp.npz"
    if cache.is_file():
        z = np.load(cache)
        print(f"loaded cached activations {cache.name}", flush=True)
        return z["note"], z["onset"], z["times"]
    print(f"running v2.activations on {wav.name}", flush=True)
    note, onset, times = v2.activations(wav)
    np.savez_compressed(cache, note=note, onset=onset, times=times)
    print(f"wrote {cache.name} frames={len(times)}", flush=True)
    return note, onset, times


def slice_full_mix():
    z = np.load(CACHE)
    times = z["times"]
    mask = (times >= WINDOW[0]) & (times < WINDOW[1])
    return z["note"][mask], z["onset"][mask], times[mask]


def shift_times(times, offset):
    return np.asarray(times, float) + offset


def written_notes(report):
    beats = np.asarray(report["beat_seconds"], float)
    t0, t1 = WINDOW
    notes = []
    for note in report["notes"]:
        start = beat_to_sec(beats, note["beat"])
        end = beat_to_sec(beats, note["beat"] + note["beats"])
        if end <= t0 or start >= t1:
            continue
        a = max(start, t0)
        b = min(end, t1)
        notes.append({
            "voice": note["voice"],
            "midi": pitch_name_to_midi(note["pitch"]),
            "start": start,
            "end": end,
            "weight": max(0.0, b - a),
        })
    return notes


def duration_cover(note, times, notes):
    hit_w = 0.0
    total_w = 0.0
    hit_n = 0
    for item in notes:
        midi = item["midi"]
        if not (21 <= midi <= 108):
            continue
        a = max(item["start"], WINDOW[0])
        b = min(item["end"], WINDOW[1])
        w = item["weight"]
        total_w += w
        mean = mean_span(note, times, a, b)
        if float(mean[midi - 21]) >= FLOOR:
            hit_w += w
            hit_n += 1
    cover = hit_w / total_w if total_w else 0.0
    return cover, hit_n, len(notes), hit_w, total_w


def voices_from_json(report):
    parts = {name: [] for name in PARTS}
    for note in report["notes"]:
        parts[note["voice"]].append((float(note["beat"]), float(note["beats"]), pitch_name_to_midi(note["pitch"])))
    voices = []
    for name in PARTS:
        seq = []
        for beat, dur, midi in sorted(parts[name]):
            su = int(round(beat * 2))
            du = max(1, int(round(dur * 2)))
            seq.append((su, du, midi))
        voices.append(seq)
    return voices


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def class_miss_beats(report, pyin_midi):
    beats = np.asarray(report["beat_seconds"], float)
    voices = voices_from_json(report)
    rows = []
    for i, t0 in enumerate(beats[:-1]):
        t1 = float(beats[i + 1])
        if t1 <= WINDOW[0] or t0 >= WINDOW[1]:
            continue
        sung = pyin_median(pyin_midi, float(t0), t1)
        if sung is None:
            continue
        pc = int(round(sung)) % 12
        now = sounding(voices, i * 2)
        written = {int(m) % 12 for m in now if m is not None}
        rows.append({
            "beat": i,
            "t0": float(t0),
            "t1": t1,
            "sung": sung,
            "pc": pc,
            "hit": pc in written,
            "now": now,
        })
    return rows


def class_visible(note, times, t0, t1, pc):
    a = max(t0, WINDOW[0])
    b = min(t1, WINDOW[1])
    bp = mean_span(note, times, a, b)
    strength, class_rank = class_strength(bp)
    rank = class_rank.get(pc, 12)
    val = float(strength[pc])
    return rank <= 4 and val >= FLOOR, rank, val


def octave_ghosts(full_mean, union_mean):
    full_peaks = local_peaks(full_mean)
    union_peaks = local_peaks(union_mean)
    extra = []
    ghosts = []
    for midi in union_peaks:
        if float(full_mean[midi - 21]) >= FLOOR:
            continue
        extra.append(midi)
        ghost = False
        for other in full_peaks:
            if other % 12 == midi % 12 and abs(other - midi) >= 12:
                ghost = True
                break
        if ghost:
            ghosts.append(midi)
    rate = (len(ghosts) / len(extra)) if extra else 1.0
    return extra, ghosts, full_peaks, union_peaks, rate


def union_note(band_notes):
    stacked = np.stack(band_notes, axis=0)
    return stacked.max(axis=0)


def main():
    ensure_slice()
    report = json.loads(REPORT.read_text())
    pyin_midi = np.load(PYIN)["midi"]
    notes = written_notes(report)
    print(f"written notes overlapping {WINDOW[0]:.0f}-{WINDOW[1]:.0f}s: {len(notes)}", flush=True)

    full_note, _full_onset, full_times = slice_full_mix()
    print(f"full-mix slice frames {len(full_times)} t={full_times[0]:.3f}-{full_times[-1]:.3f}", flush=True)

    paths = filter_slice()
    band_notes = []
    band_times = None
    covers = {}
    for name in PARTS:
        note, _onset, times = run_band(name, paths[name])
        abs_times = shift_times(times, WINDOW[0])
        if band_times is None:
            band_times = abs_times
        band_notes.append(note)
        cover, hit_n, n, hit_w, total_w = duration_cover(note, abs_times, notes)
        covers[name] = (cover, hit_n, n)
        print(f"cover {name}: {100.0 * cover:.1f}%  notes {hit_n}/{n}  weight {hit_w:.3f}/{total_w:.3f}", flush=True)

    union = union_note(band_notes)
    full_cover, full_hit, n_notes, full_w, total_w = duration_cover(full_note, full_times, notes)
    union_cover, union_hit, _, union_w, _ = duration_cover(union, band_times, notes)
    print(f"cover full-mix: {100.0 * full_cover:.1f}%  notes {full_hit}/{n_notes}  weight {full_w:.3f}/{total_w:.3f}", flush=True)
    print(f"cover union: {100.0 * union_cover:.1f}%  notes {union_hit}/{n_notes}  weight {union_w:.3f}/{total_w:.3f}", flush=True)

    rows = class_miss_beats(report, pyin_midi)
    heard = [r for r in rows]
    misses = [r for r in rows if not r["hit"]]
    print(f"heard beats overlapping window {len(heard)}  class misses {len(misses)}", flush=True)

    full_vis = 0
    union_vis = 0
    became = []
    for row in misses:
        f_ok, f_rank, f_val = class_visible(full_note, full_times, row["t0"], row["t1"], row["pc"])
        u_ok, u_rank, u_val = class_visible(union, band_times, row["t0"], row["t1"], row["pc"])
        full_vis += int(f_ok)
        union_vis += int(u_ok)
        flag = "became-visible" if (u_ok and not f_ok) else ("still-hidden" if not u_ok else "already-visible")
        if u_ok and not f_ok:
            became.append(row["beat"])
        print(
            f"  miss b{row['beat']} t={row['t0']:.2f}s hear {NAMES[row['pc']]} "
            f"full rank {f_rank} {f_val:.3f} union rank {u_rank} {u_val:.3f} {flag}",
            flush=True,
        )
    n_miss = len(misses)
    print(f"class-miss sung class in top-4 floor {FLOOR}: full-mix {full_vis}/{n_miss}  union {union_vis}/{n_miss}", flush=True)
    print(f"class-miss became visible: {len(became)} {became}", flush=True)

    full_mean = mean_span(full_note, full_times, WINDOW[0], WINDOW[1])
    union_mean = mean_span(union, band_times, WINDOW[0], WINDOW[1])
    extra, ghosts, full_peaks, union_peaks, ghost_rate = octave_ghosts(full_mean, union_mean)
    print(f"full-mix peaks { [midi_name(m) for m in full_peaks] }", flush=True)
    print(f"union peaks { [midi_name(m) for m in union_peaks] }", flush=True)
    print(f"extra peaks { [midi_name(m) for m in extra] }", flush=True)
    print(f"octave ghosts { [midi_name(m) for m in ghosts] } rate {ghost_rate:.3f}", flush=True)

    best_band = max(covers[name][0] for name in PARTS)
    cover_raised = union_cover > full_cover
    mostly_ghosts = (len(extra) == 0) or (ghost_rate >= 0.5)
    class_raised = (n_miss == 0) or (union_vis > full_vis)
    # n_miss == 0 would make the class-miss clause vacuously untestable; treat as not higher.
    if n_miss == 0:
        class_raised = False
    stop = (not cover_raised) or mostly_ghosts or (not class_raised)
    verdict = "STOP" if stop else "CONTINUE"
    print(
        f"STOP_RULE cover_raised={cover_raised} union={union_cover:.4f} full={full_cover:.4f} "
        f"best_band={best_band:.4f} mostly_ghosts={mostly_ghosts} ghost_rate={ghost_rate:.3f} "
        f"class_raised={class_raised} union_vis={union_vis} full_vis={full_vis} n_miss={n_miss} "
        f"VERDICT={verdict}",
        flush=True,
    )

    np.savez_compressed(
        HERE / "bandpass-slice.npz",
        full_note=full_note,
        full_times=full_times,
        union_note=union,
        union_times=band_times,
        tenor=band_notes[0],
        lead=band_notes[1],
        baritone=band_notes[2],
        bass=band_notes[3],
    )
    print(f"wrote {HERE / 'bandpass-slice.npz'}", flush=True)
    return 0 if True else 1


if __name__ == "__main__":
    raise SystemExit(main())
