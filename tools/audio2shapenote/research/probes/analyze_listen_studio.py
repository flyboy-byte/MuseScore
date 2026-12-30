#!/usr/bin/env python3
"""Read-only measurements for LISTEN-studio.md. Writes only under this folder."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

import librosa
import numpy as np

OUT = Path("<repo>/tools/audio2shapenote/lab/out/audio-import-run")
REC = Path("<repo>/Doyle Lawson & Quicksilver - Passed All Sorrow - (original Kbps).mp3")
VOCALS = OUT / "vocals.wav"
SCORE = OUT / "passed-studio.mp3"
REPORT = OUT / "passed-studio.json"
SR = 22050
HOP = 512
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def midi_of(name: str) -> int:
    letter = name[0]
    rest = name[1:]
    alter = 0
    while rest[:1] in "-#":
        alter += -1 if rest[0] == "-" else 1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + STEP[letter] + alter


def load(path):
    y, sr = librosa.load(str(path), sr=SR, mono=True)
    return y, sr


def chroma(y, sr):
    return librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=HOP)


def align(a, b):
    n = min(a.shape[1], b.shape[1])
    a = a[:, :n]
    b = b[:, :n]
    best = (None, 0)
    for lag in range(-200, 201):
        if lag < 0:
            aa, bb = a[:, -lag:], b[:, : n + lag]
        elif lag > 0:
            aa, bb = a[:, : n - lag], b[:, lag:]
        else:
            aa, bb = a, b
        if aa.shape[1] < 20:
            continue
        num = np.sum(aa * bb, axis=0)
        den = np.linalg.norm(aa, axis=0) * np.linalg.norm(bb, axis=0) + 1e-9
        score = float(np.mean(num / den))
        if best[0] is None or score > best[0]:
            best = (score, lag)
    return best[1], best[0]


def part_at(notes, voice, beat):
    for n in notes:
        if n["voice"] == voice and n["beat"] <= beat < n["beat"] + n["beats"] - 1e-6:
            return midi_of(n["pitch"]), n["pitch"]
    return None, None


def sounding(notes, beat):
    now = []
    for n in notes:
        if n["beat"] <= beat < n["beat"] + n["beats"] - 1e-6:
            now.append(n)
    return now


def measure_of(beat, pickup, meter):
    if pickup and beat < pickup:
        return 0
    return int((beat - pickup) // meter) + 1


def cosine(a, b):
    return float(a @ b / ((np.linalg.norm(a) * np.linalg.norm(b)) + 1e-9))


def main():
    report = json.loads(REPORT.read_text())
    notes = report["notes"]
    beats = report["beat_seconds"]
    voices = report["voices"]
    pickup = float(report.get("pickup_beats") or 0)
    meter = int(str(report["time_signature"]).split("/")[0])

    rec, sr = load(REC)
    vocals, _ = load(VOCALS)
    score, _ = load(SCORE)
    rec_ch = chroma(rec, sr)
    voc_ch = chroma(vocals, sr)
    score_ch = chroma(score, sr)

    voc_lag, voc_align = align(voc_ch, score_ch)
    mix_lag, mix_align = align(rec_ch, score_ch)

    print("computing pyin on vocals...", flush=True)
    f0, voiced, _ = librosa.pyin(vocals, fmin=70, fmax=700, sr=sr, hop_length=HOP)
    midi = np.full_like(f0, np.nan, dtype=float)
    ok = voiced & np.isfinite(f0)
    midi[ok] = librosa.hz_to_midi(f0[ok])
    np.savez(
        OUT / "passed-studio.pyin.npz",
        f0=f0,
        voiced=voiced,
        midi=midi,
        voc_lag=voc_lag,
        mix_lag=mix_lag,
    )

    # RMS / voicing over time
    rec_rms = librosa.feature.rms(y=rec, hop_length=HOP)[0]
    voc_rms = librosa.feature.rms(y=vocals, hop_length=HOP)[0]
    score_rms = librosa.feature.rms(y=score, hop_length=HOP)[0]
    n_frames = min(len(voc_rms), voc_ch.shape[1], rec_ch.shape[1])
    voc_rms = voc_rms[:n_frames]
    rec_rms = rec_rms[:n_frames]
    times = librosa.frames_to_time(np.arange(n_frames), sr=sr, hop_length=HOP)

    voc_floor = float(np.percentile(voc_rms, 10))
    voc_hi = float(np.percentile(voc_rms, 90))
    active_thr = max(voc_floor * 3.0, 0.02 * voc_hi)
    voc_active = voc_rms > active_thr

    # chroma occupancy: how many pitch classes above 40% of the frame max
    def occupancy(ch):
        occ = []
        for i in range(ch.shape[1]):
            v = ch[:, i]
            peak = float(v.max()) + 1e-9
            occ.append(int(np.sum(v >= 0.4 * peak)))
        return np.array(occ)

    voc_occ = occupancy(voc_ch[:, :n_frames])
    rec_occ = occupancy(rec_ch[:, :n_frames])
    score_occ = occupancy(score_ch[:, : min(n_frames, score_ch.shape[1])])

    # harmonic peak count on vocal spectrum, a polyphony proxy
    S = np.abs(librosa.stft(vocals, n_fft=2048, hop_length=HOP))
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
    band = (freqs >= 80) & (freqs <= 1000)
    peak_counts = []
    for i in range(min(S.shape[1], n_frames)):
        spec = S[band, i]
        if spec.max() <= 0:
            peak_counts.append(0)
            continue
        thr = 0.25 * spec.max()
        peaks = 0
        for j in range(1, len(spec) - 1):
            if spec[j] >= thr and spec[j] > spec[j - 1] and spec[j] >= spec[j + 1]:
                peaks += 1
        peak_counts.append(peaks)
    peak_counts = np.array(peak_counts)

    # score simultaneous parts per beat
    score_parts = []
    for i, t in enumerate(beats[:-1]):
        now = sounding(notes, float(i))
        score_parts.append(
            {
                "beat": i,
                "seconds": round(t, 3),
                "measure": measure_of(float(i), pickup, meter),
                "n_parts": len({n["voice"] for n in now}),
                "pitches": sorted({n["pitch"] for n in now}),
            }
        )
    part_hist = Counter(p["n_parts"] for p in score_parts)

    # Beat-level pitch vs Bass, using listen.py lag on vocals
    lag = voc_lag
    bass_rows = []
    for i, t in enumerate(beats[:-1]):
        end = beats[i + 1]
        f0_a = int(round(t * sr / HOP)) - lag
        f0_b = int(round(end * sr / HOP)) - lag
        window = midi[max(0, f0_a) : max(0, f0_b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        sung = float(np.median(window))
        bass_midi, bass_pitch = part_at(notes, "Bass", float(i))
        dist = None if bass_midi is None else abs(bass_midi - sung)
        # also octave-folded distance, reported separately
        oct_dist = None
        if bass_midi is not None:
            d = abs(bass_midi - sung)
            oct_dist = min(d % 12, 12 - (d % 12))
        now = sounding(notes, float(i))
        closest = None
        closest_dist = 99
        closest_pitch = None
        for voice in voices:
            m, p = part_at(notes, voice, float(i))
            if m is None:
                continue
            d = abs(m - sung)
            if d < closest_dist:
                closest, closest_dist, closest_pitch = voice, d, p
        bass_rows.append(
            {
                "beat": i,
                "seconds": round(float(t), 2),
                "measure": measure_of(float(i), pickup, meter),
                "sung_midi": round(sung, 2),
                "sung_pc": NAMES[int(round(sung)) % 12],
                "bass_pitch": bass_pitch,
                "bass_midi": bass_midi,
                "bass_dist": None if dist is None else round(float(dist), 2),
                "bass_match": dist is not None and dist <= 1.5,
                "bass_pc_match": oct_dist is not None and oct_dist <= 1.5,
                "closest_voice": closest,
                "closest_pitch": closest_pitch,
                "closest_dist": None if closest is None else round(float(closest_dist), 2),
                "n_parts": len({n["voice"] for n in now}),
            }
        )

    heard = len(bass_rows)
    bass_present = [r for r in bass_rows if r["bass_midi"] is not None]
    bass_match_n = sum(r["bass_match"] for r in bass_rows)
    bass_match_present = sum(r["bass_match"] for r in bass_present)
    bass_pc_n = sum(r["bass_pc_match"] for r in bass_rows)

    # also without lag, because beat_seconds are recording times
    bass_rows_nolag = []
    for i, t in enumerate(beats[:-1]):
        end = beats[i + 1]
        f0_a = int(round(t * sr / HOP))
        f0_b = int(round(end * sr / HOP))
        window = midi[max(0, f0_a) : max(0, f0_b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        sung = float(np.median(window))
        bass_midi, bass_pitch = part_at(notes, "Bass", float(i))
        dist = None if bass_midi is None else abs(bass_midi - sung)
        bass_rows_nolag.append(
            {
                "beat": i,
                "seconds": round(float(t), 2),
                "measure": measure_of(float(i), pickup, meter),
                "sung_midi": round(sung, 2),
                "bass_pitch": bass_pitch,
                "bass_dist": None if dist is None else round(float(dist), 2),
                "bass_match": dist is not None and dist <= 1.5,
            }
        )
    nolag_heard = len(bass_rows_nolag)
    nolag_match = sum(r["bass_match"] for r in bass_rows_nolag)

    # worst measures vs bass
    by_m = defaultdict(list)
    for r in bass_rows:
        by_m[r["measure"]].append(r)
    measure_bass = []
    for m, group in sorted(by_m.items()):
        miss = sum(not r["bass_match"] for r in group) / len(group)
        dists = [r["bass_dist"] for r in group if r["bass_dist"] is not None]
        measure_bass.append(
            {
                "measure": m,
                "seconds": group[0]["seconds"],
                "heard": len(group),
                "bass_match_pct": round(100 * (1 - miss), 1),
                "miss_pct": round(100 * miss, 1),
                "median_dist": None if not dists else round(float(np.median(dists)), 2),
                "mean_dist": None if not dists else round(float(np.mean(dists)), 2),
                "sung": " ".join(r["sung_pc"] for r in group),
                "bass": " ".join((r["bass_pitch"] or "-") for r in group),
            }
        )
    worst_bass = sorted(measure_bass, key=lambda x: (-x["miss_pct"], -(x["mean_dist"] or 0)))

    # pitch histogram of tracked line
    sung_all = midi[np.isfinite(midi)]
    hist_bins = list(range(28, 73))
    hist, edges = np.histogram(sung_all, bins=hist_bins)

    # energy / voicing in 1-second bins and per measure
    def bin_stats(mask_or_arr, t0, t1, times_arr):
        sel = (times_arr >= t0) & (times_arr < t1)
        if not np.any(sel):
            return None
        return sel

    measure_audio = []
    # measure windows from beat_seconds
    measure_starts = {}
    for i, t in enumerate(beats):
        m = measure_of(float(i), pickup, meter) if i < len(beats) else None
        if i == len(beats) - 1:
            # last beat is end marker; assign to previous measure end
            continue
        m = measure_of(float(i), pickup, meter)
        measure_starts.setdefault(m, t)
    measure_ids = sorted(measure_starts)
    for idx, m in enumerate(measure_ids):
        t0 = measure_starts[m]
        t1 = measure_starts[measure_ids[idx + 1]] if idx + 1 < len(measure_ids) else beats[-1]
        sel = (times >= t0) & (times < t1)
        if not np.any(sel):
            continue
        # chroma frames corresponding to recording times; mix lag applied later
        voc_sel = voc_active[sel]
        measure_audio.append(
            {
                "measure": m,
                "seconds": round(float(t0), 2),
                "end": round(float(t1), 2),
                "voc_rms_mean": round(float(np.mean(voc_rms[sel])), 4),
                "voc_active_frac": round(float(np.mean(voc_sel)), 3),
                "voiced_frac": round(float(np.mean(np.isfinite(midi[:n_frames][sel]))), 3),
                "voc_occ_mean": round(float(np.mean(voc_occ[sel])), 2),
                "rec_occ_mean": round(float(np.mean(rec_occ[sel])), 2),
                "peak_count_mean": round(float(np.mean(peak_counts[sel][:])), 2)
                if len(peak_counts) >= n_frames
                else round(float(np.mean(peak_counts[sel[: len(peak_counts)]])), 2),
            }
        )

    # 1-second energy timeline for call/response inspection
    timeline = []
    t_end = float(times[-1])
    t = 0.0
    while t < t_end:
        sel = (times >= t) & (times < t + 1.0)
        if np.any(sel):
            timeline.append(
                {
                    "t": round(t, 1),
                    "voc_rms": round(float(np.mean(voc_rms[sel])), 4),
                    "rec_rms": round(float(np.mean(rec_rms[sel])), 4),
                    "active": round(float(np.mean(voc_active[sel])), 3),
                    "voiced": round(float(np.mean(np.isfinite(midi[:n_frames][sel]))), 3),
                    "voc_occ": round(float(np.mean(voc_occ[sel])), 2),
                    "peaks": round(float(np.mean(peak_counts[sel[: len(peak_counts)]])), 2)
                    if len(peak_counts)
                    else 0,
                }
            )
        t += 1.0

    # gaps: consecutive inactive vocal frames
    gaps = []
    in_gap = False
    gap_start = 0
    for i, a in enumerate(voc_active):
        if not a and not in_gap:
            in_gap = True
            gap_start = i
        elif a and in_gap:
            dur = (i - gap_start) * HOP / sr
            if dur >= 0.25:
                gaps.append({"start": round(float(times[gap_start]), 2), "dur": round(dur, 2)})
            in_gap = False
    if in_gap:
        dur = (len(voc_active) - gap_start) * HOP / sr
        if dur >= 0.25:
            gaps.append({"start": round(float(times[gap_start]), 2), "dur": round(dur, 2)})

    # Full-mix chroma vs score, per measure, using mix lag
    mix_measure = []
    n_mix = min(rec_ch.shape[1], score_ch.shape[1])
    for idx, m in enumerate(measure_ids):
        t0 = measure_starts[m]
        t1 = measure_starts[measure_ids[idx + 1]] if idx + 1 < len(measure_ids) else beats[-1]
        sims = []
        # sample at beat times inside the measure, plus mid-measure frames
        frames = []
        t = t0
        while t < t1 - 1e-6:
            frames.append(int(round(t * sr / HOP)))
            t += 0.25
        for fr in frames:
            rec_f = fr
            score_f = fr + mix_lag  # if mix_lag negative, score is ahead? follow listen.py
            # listen.py: rec frame = beat_frame - lag; chroma compared rec[frame] vs score[frame+lag]
            rec_f = fr - mix_lag
            score_f = rec_f + mix_lag
            if 0 <= rec_f < rec_ch.shape[1] and 0 <= score_f < score_ch.shape[1]:
                sims.append(cosine(rec_ch[:, rec_f], score_ch[:, score_f]))
        # also unlagged, beat times as recording times
        sims0 = []
        for fr in frames:
            if 0 <= fr < rec_ch.shape[1] and 0 <= fr < score_ch.shape[1]:
                sims0.append(cosine(rec_ch[:, fr], score_ch[:, fr]))
        mix_measure.append(
            {
                "measure": m,
                "seconds": round(float(t0), 2),
                "chroma_lagged": None if not sims else round(float(np.mean(sims)), 3),
                "chroma_unlagged": None if not sims0 else round(float(np.mean(sims0)), 3),
                "n": len(sims),
            }
        )

    # vocal-stem chroma vs score per measure, for comparison with listen.py
    voc_measure = []
    for idx, m in enumerate(measure_ids):
        t0 = measure_starts[m]
        t1 = measure_starts[measure_ids[idx + 1]] if idx + 1 < len(measure_ids) else beats[-1]
        sims = []
        t = t0
        while t < t1 - 1e-6:
            fr = int(round(t * sr / HOP))
            rec_f = fr - voc_lag
            score_f = rec_f + voc_lag
            if 0 <= rec_f < voc_ch.shape[1] and 0 <= score_f < score_ch.shape[1]:
                sims.append(cosine(voc_ch[:, rec_f], score_ch[:, score_f]))
            t += 0.25
        voc_measure.append(
            {
                "measure": m,
                "seconds": round(float(t0), 2),
                "chroma": None if not sims else round(float(np.mean(sims)), 3),
            }
        )

    mix_vals = [m["chroma_lagged"] for m in mix_measure if m["chroma_lagged"] is not None]
    mix_vals0 = [m["chroma_unlagged"] for m in mix_measure if m["chroma_unlagged"] is not None]
    mix_median = float(np.median(mix_vals)) if mix_vals else None
    # disagree: below 0.70, or more than 0.12 below the median
    disagree = []
    for m in mix_measure:
        c = m["chroma_lagged"]
        if c is None:
            continue
        if c < 0.70 or (mix_median is not None and c < mix_median - 0.12):
            disagree.append(m)
    disagree.sort(key=lambda x: x["chroma_lagged"])

    # accompaniment check: residual energy after vocals
    # vocals.wav is stereo-separated then loaded mono; compare rec vs vocals RMS
    # if a cappella, rec and vocals should track closely
    rec_n = rec_rms / (np.median(rec_rms) + 1e-9)
    voc_n = voc_rms / (np.median(voc_rms) + 1e-9)
    corr = float(np.corrcoef(rec_n, voc_n)[0, 1])

    # score parts sounding over time vs vocal activity
    sounding_when_active = []
    for p in score_parts:
        t = p["seconds"]
        fr = int(round(t * sr / HOP))
        if 0 <= fr < n_frames:
            sounding_when_active.append((p["n_parts"], bool(voc_active[fr]), float(voc_rms[fr])))

    # tracked pitch range
    result = {
        "durations": {
            "recording_s": round(len(rec) / sr, 2),
            "vocals_s": round(len(vocals) / sr, 2),
            "score_s": round(len(score) / sr, 2),
        },
        "align": {
            "vocals_vs_score_lag": voc_lag,
            "vocals_vs_score_chroma": round(voc_align, 3),
            "mix_vs_score_lag": mix_lag,
            "mix_vs_score_chroma": round(mix_align, 3),
        },
        "pyin": {
            "voiced_frac": round(float(np.mean(np.isfinite(midi))), 3),
            "median_midi": round(float(np.median(sung_all)), 2) if len(sung_all) else None,
            "p10_midi": round(float(np.percentile(sung_all, 10)), 2) if len(sung_all) else None,
            "p90_midi": round(float(np.percentile(sung_all, 90)), 2) if len(sung_all) else None,
            "min_midi": round(float(np.min(sung_all)), 2) if len(sung_all) else None,
            "max_midi": round(float(np.max(sung_all)), 2) if len(sung_all) else None,
            "hist_midi": {str(int(edges[i])): int(hist[i]) for i in range(len(hist)) if hist[i]},
        },
        "bass": {
            "heard_beats": heard,
            "beats_with_written_bass": len(bass_present),
            "match_within_1_5": bass_match_n,
            "match_rate_pct": round(100 * bass_match_n / heard, 1) if heard else 0,
            "match_rate_when_bass_written_pct": round(100 * bass_match_present / len(bass_present), 1)
            if bass_present
            else 0,
            "pc_match_rate_pct": round(100 * bass_pc_n / heard, 1) if heard else 0,
            "nolag_heard": nolag_heard,
            "nolag_match": nolag_match,
            "nolag_match_rate_pct": round(100 * nolag_match / nolag_heard, 1) if nolag_heard else 0,
            "median_abs_dist": round(
                float(np.median([r["bass_dist"] for r in bass_present])), 2
            )
            if bass_present
            else None,
            "mean_abs_dist": round(float(np.mean([r["bass_dist"] for r in bass_present])), 2)
            if bass_present
            else None,
            "worst_measures": worst_bass[:15],
            "all_measures": measure_bass,
        },
        "score_polyphony": {
            "beats": len(score_parts),
            "parts_hist": {str(k): int(v) for k, v in sorted(part_hist.items())},
            "frac_4_parts": round(part_hist.get(4, 0) / len(score_parts), 3) if score_parts else 0,
            "frac_3plus": round(
                (part_hist.get(3, 0) + part_hist.get(4, 0)) / len(score_parts), 3
            )
            if score_parts
            else 0,
            "frac_1_part": round(part_hist.get(1, 0) / len(score_parts), 3) if score_parts else 0,
        },
        "audio_texture": {
            "voc_active_thr": round(active_thr, 5),
            "voc_active_frac": round(float(np.mean(voc_active)), 3),
            "voc_occ_mean": round(float(np.mean(voc_occ)), 2),
            "voc_occ_active_mean": round(float(np.mean(voc_occ[voc_active])), 2)
            if np.any(voc_active)
            else None,
            "rec_occ_mean": round(float(np.mean(rec_occ)), 2),
            "score_occ_mean": round(float(np.mean(score_occ)), 2),
            "peak_count_mean": round(float(np.mean(peak_counts)), 2),
            "peak_count_active_mean": round(float(np.mean(peak_counts[voc_active[: len(peak_counts)]])), 2)
            if np.any(voc_active[: len(peak_counts)])
            else None,
            "rec_voc_rms_corr": round(corr, 3),
            "gaps_ge_0_25s": gaps,
            "n_gaps": len(gaps),
            "timeline_1s": timeline,
            "measure_audio": measure_audio,
        },
        "mix_chroma": {
            "median": None if mix_median is None else round(mix_median, 3),
            "mean": round(float(np.mean(mix_vals)), 3) if mix_vals else None,
            "min": round(float(np.min(mix_vals)), 3) if mix_vals else None,
            "unlagged_median": round(float(np.median(mix_vals0)), 3) if mix_vals0 else None,
            "unlagged_mean": round(float(np.mean(mix_vals0)), 3) if mix_vals0 else None,
            "disagree": disagree,
            "all_measures": mix_measure,
            "vocal_stem_measures": voc_measure,
        },
        "bass_rows": bass_rows,
    }

    (OUT / "passed-studio.analysis.json").write_text(json.dumps(result, indent=2) + "\n")

    print("ALIGN vocals", voc_lag, round(voc_align, 3), "mix", mix_lag, round(mix_align, 3))
    print(
        "BASS match",
        result["bass"]["match_rate_pct"],
        "% of",
        heard,
        "heard; nolag",
        result["bass"]["nolag_match_rate_pct"],
        "%; pc",
        result["bass"]["pc_match_rate_pct"],
        "%; median dist",
        result["bass"]["median_abs_dist"],
    )
    print("PYIN median", result["pyin"]["median_midi"], "p10", result["pyin"]["p10_midi"], "p90", result["pyin"]["p90_midi"])
    print("SCORE parts hist", result["score_polyphony"]["parts_hist"], "4-part frac", result["score_polyphony"]["frac_4_parts"])
    print(
        "TEXTURE active",
        result["audio_texture"]["voc_active_frac"],
        "occ",
        result["audio_texture"]["voc_occ_active_mean"],
        "peaks",
        result["audio_texture"]["peak_count_active_mean"],
        "gaps",
        result["audio_texture"]["n_gaps"],
        "corr",
        result["audio_texture"]["rec_voc_rms_corr"],
    )
    print("MIX chroma median", result["mix_chroma"]["median"], "mean", result["mix_chroma"]["mean"], "min", result["mix_chroma"]["min"])
    print("MIX disagree:")
    for m in disagree:
        print(" ", m)
    print("WORST BASS measures:")
    for m in worst_bass[:12]:
        print(" ", m)


if __name__ == "__main__":
    main()
