#!/usr/bin/env python3
"""Lab-only Cuesta Late/Deep multif0 trial on the 10-20 s vocal slice.

Published weights exp3multif0.pkl and published peak threshold 0.5.
Does not edit the engine, reconvert the MP3, or retune the threshold.
Stop rule: MULTIF0-stop-rule.md, written before this run.
"""
import json
import os
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("MKL_NUM_THREADS", "4")
os.environ.setdefault("TF_NUM_INTRAOP_THREADS", "4")
os.environ.setdefault("TF_NUM_INTEROP_THREADS", "1")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")

import h5py
import numpy as np
import librosa
import tensorflow as tf
from scipy.signal import argrelmax

HERE = Path(__file__).resolve().parent
SLICE = HERE / "slice-10s.wav"
WEIGHTS = HERE / ".multif0" / "exp3multif0.pkl"
REPORT = HERE / "passed-studio.json"
CACHE = HERE / "v2-cache.npz"
OUT = HERE / "multif0-slice.json"
WINDOW = (10.0, 20.0)
THRESH = 0.5
SR = 22050
HOP = 256
FMIN = 32.7
N_OCTAVES = 6
OVER_SAMPLE = 5
HARMONICS = [1, 2, 3, 4, 5]
BINS_PER_OCTAVE = 60
N_BINS = N_OCTAVES * 12 * OVER_SAMPLE
NAMES = "C C# D D# E F F# G G# A A# B".split()
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def pitch_name_to_midi(name):
    letter, rest, alter = name[0], name[1:], 0
    while rest[:1] in "-#":
        alter += -1 if rest[0] == "-" else 1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + STEP[letter] + alter


def beat_to_sec(beats, beat):
    if beat <= 0:
        return float(beats[0])
    i = int(np.floor(beat))
    frac = beat - i
    if i >= len(beats) - 1:
        return float(beats[-1])
    return float(beats[i] + frac * (beats[i + 1] - beats[i]))


def hz_to_midi(hz):
    return 69.0 + 12.0 * np.log2(np.asarray(hz, float) / 440.0)


def freq_grid():
    return librosa.cqt_frequencies(N_BINS, fmin=FMIN, bins_per_octave=BINS_PER_OCTAVE)


def phase_diff(phase):
    dphase = np.empty(phase.shape, dtype=phase.dtype)
    dphase[0] = phase[0]
    dphase[1:] = np.diff(np.unwrap(phase, axis=0), axis=0)
    return dphase


def hcqt_features(audio_path):
    y, _ = librosa.load(str(audio_path), sr=SR, mono=True)
    duration = librosa.get_duration(y=y, sr=SR)
    n_frames = int(librosa.time_to_frames(duration, sr=SR, hop_length=HOP))
    mags, phases = [], []
    for harmonic in HARMONICS:
        cqt = librosa.cqt(
            y=y,
            sr=SR,
            hop_length=HOP,
            fmin=FMIN * harmonic,
            n_bins=N_BINS,
            bins_per_octave=BINS_PER_OCTAVE,
        )
        cqt = librosa.util.fix_length(cqt, size=n_frames, axis=1)
        mag, phase = librosa.magphase(cqt)
        mag = librosa.amplitude_to_db(mag, ref=np.max)
        mags.append(mag)
        phases.append(np.angle(phase))
    # pumpp HCQTPhaseDiff, channels_last: (n_frames, n_bins, n_harmonics)
    mag = np.transpose(np.asarray(mags, np.float32), (2, 1, 0))
    phase = np.transpose(np.asarray(phases, np.float32), (2, 1, 0))
    dphase = phase_diff(phase).astype(np.float32)
    times = librosa.frames_to_time(np.arange(mag.shape[0]), sr=SR, hop_length=HOP)
    return mag, dphase, times


def published_model_input(pump_feat):
    """Same tensor predict_on_audio.py feeds model3.

    pump_feat is dphase/mag[0] or dphase/dphase[0], shape (frames, bins, 5).
    Published path:
      x = feat.transpose(1, 2, 0)[newaxis]          # (1, bins, 5, frames)
      model.predict(transpose(x, (0, 1, 3, 2)))     # (1, bins, frames, 5)
    Training patches and the saved Conv2D kernels use (freq, time, 5):
    harm1 is (70, 3) and distribution is (360, 1).
    """
    x = pump_feat.transpose(1, 2, 0)[np.newaxis, :, :, :]
    return np.transpose(x, (0, 1, 3, 2))


# Checkpoint BatchNormalization names, in graph order, from exp3multif0.pkl.
BN_NAMES = [
    "batch_normalization_1",
    "batch_normalization_8",
    "batch_normalization_2",
    "batch_normalization_9",
    "batch_normalization_3",
    "batch_normalization_10",
    "batch_normalization_4",
    "batch_normalization_11",
    "batch_normalization_5",
    "batch_normalization_12",
    "batch_normalization_6",
    "batch_normalization_13",
    "batch_normalization_7",
    "batch_normalization_14",
    "batch_normalization_15",
    "batch_normalization_16",
    "batch_normalization_17",
]


def build_model3():
    inputs1 = tf.keras.Input(shape=(None, None, 5), name="input_1")
    inputs2 = tf.keras.Input(shape=(None, None, 5), name="input_2")
    bn = {"i": 0}

    def next_bn(x):
        name = BN_NAMES[bn["i"]]
        bn["i"] += 1
        return tf.keras.layers.BatchNormalization(name=name)(x)

    # Interleave the two branches so BatchNormalization names match the checkpoint.
    xa = next_bn(inputs1)
    xb = next_bn(inputs2)
    for filters, kernel, stem in (
        (16, (5, 5), "conv1"),
        (32, (5, 5), "conv2"),
        (32, (5, 5), "conv3"),
        (32, (5, 5), "conv4"),
        (32, (70, 3), "harm1"),
        (32, (70, 3), "harm2"),
    ):
        xa = tf.keras.layers.Conv2D(filters, kernel, padding="same", activation="relu", name=f"{stem}a")(xa)
        xb = tf.keras.layers.Conv2D(filters, kernel, padding="same", activation="relu", name=f"{stem}b")(xb)
        xa = next_bn(xa)
        xb = next_bn(xb)

    merged = tf.keras.layers.Concatenate(name="concatenate_1")([xa, xb])
    x = tf.keras.layers.Conv2D(64, (3, 3), padding="same", activation="relu", name="conv7")(merged)
    x = next_bn(x)
    x = tf.keras.layers.Conv2D(64, (3, 3), padding="same", activation="relu", name="conv8")(x)
    x = next_bn(x)
    x = tf.keras.layers.Conv2D(8, (360, 1), padding="same", activation="relu", name="distribution")(x)
    x = next_bn(x)
    x = tf.keras.layers.Conv2D(1, (1, 1), padding="same", activation="sigmoid", name="squishy")(x)
    outputs = tf.keras.layers.Lambda(lambda t: tf.squeeze(t, axis=3), name="lambda_1")(x)
    if bn["i"] != len(BN_NAMES):
        raise RuntimeError(f"BatchNormalization count {bn['i']} != {len(BN_NAMES)}")
    return tf.keras.Model(inputs=[inputs1, inputs2], outputs=outputs)


def load_checkpoint(model, path):
    with h5py.File(path, "r") as handle:
        weights = handle["model_weights"]
        for layer in model.layers:
            if not layer.weights:
                continue
            if layer.name not in weights:
                raise KeyError(f"checkpoint missing layer {layer.name}")
            group = weights[layer.name]
            if layer.name in group:
                group = group[layer.name]
            arrays = []
            for weight in layer.weights:
                key = weight.name.split("/")[-1]
                if key not in group:
                    alt = key[:-2] if key.endswith(":0") else key + ":0"
                    if alt not in group:
                        raise KeyError(f"{layer.name} missing {key}; have {list(group.keys())}")
                    key = alt
                arrays.append(np.asarray(group[key]))
            layer.set_weights(arrays)


def activations_to_mf0(salience, thresh):
    freqs = freq_grid()
    peak_mat = np.zeros(salience.shape)
    peaks = argrelmax(salience, axis=0)
    peak_mat[peaks] = salience[peaks]
    idx = np.where(peak_mat >= thresh)
    est = [[] for _ in range(salience.shape[1])]
    for freq_i, time_i in zip(idx[0], idx[1]):
        est[time_i].append(float(freqs[freq_i]))
    return [np.asarray(row, float) for row in est]


def sounding_score_midis(spans, t):
    return {midi for start, end, midi, _w in spans if start <= t < end}


def bp_midis_at(note, times, t, floor=0.25):
    i = int(np.searchsorted(times, t, side="right") - 1)
    i = min(max(i, 0), len(times) - 1)
    row = note[i]
    return {21 + k for k, val in enumerate(row) if val >= floor}


def frame_end(rec_times, i):
    if i + 1 < len(rec_times):
        return float(rec_times[i + 1])
    return WINDOW[1]


def duration_weighted_cover(spans, rec_times, covered_at):
    """Share of written-note time covered, as MULTIF0-stop-rule.md defines it."""
    covered = 0.0
    total = 0.0
    hit_n = 0
    for start, end, midi, _weight in spans:
        note_total = 0.0
        note_covered = 0.0
        for i, t in enumerate(rec_times):
            a = max(start, float(t))
            b = min(end, frame_end(rec_times, i), WINDOW[1])
            if b <= a:
                continue
            dt = b - a
            note_total += dt
            if covered_at(i, midi, float(t)):
                note_covered += dt
        total += note_total
        covered += note_covered
        if note_total > 0 and note_covered >= 0.5 * note_total:
            hit_n += 1
    cover = covered / total if total else 0.0
    return cover, hit_n


def main():
    tf.config.threading.set_intra_op_parallelism_threads(4)
    tf.config.threading.set_inter_op_parallelism_threads(1)

    mag, dphase, times = hcqt_features(SLICE)
    print(f"hcqt frames {mag.shape} dphase {dphase.shape} t {times[0]:.3f}-{times[-1]:.3f}", flush=True)

    model = build_model3()
    weights_loaded = False
    try:
        model.load_weights(str(WEIGHTS))
        weights_loaded = True
        print("keras load_weights succeeded", flush=True)
    except Exception as exc:
        print(f"keras load_weights failed: {type(exc).__name__}: {exc}", flush=True)
        load_checkpoint(model, WEIGHTS)
        weights_loaded = True
        print("weights loaded", flush=True)

    x1 = published_model_input(mag)
    x2 = published_model_input(dphase)
    print(f"model input {x1.shape} {x2.shape}", flush=True)
    salience = model.predict([x1, x2], verbose=0)[0]
    print(f"salience {salience.shape} min {salience.min():.3f} max {salience.max():.3f}", flush=True)

    est_freqs = activations_to_mf0(salience, THRESH)
    # Slice times are relative to the wav; recording times add 10 s.
    rec_times = times + WINDOW[0]

    report = json.loads(REPORT.read_text())
    beats = np.asarray(report["beat_seconds"], float)
    spans = []
    for note in report["notes"]:
        start = beat_to_sec(beats, note["beat"])
        end = beat_to_sec(beats, note["beat"] + note["beats"])
        if end <= WINDOW[0] or start >= WINDOW[1]:
            continue
        a = max(start, WINDOW[0])
        b = min(end, WINDOW[1])
        spans.append((a, b, pitch_name_to_midi(note["pitch"]), max(0.0, b - a)))

    cache = np.load(CACHE)
    bp_note, bp_times = cache["note"], cache["times"]

    counts = []
    extra_n = 0
    ghost_n = 0
    frame_rows = []
    for t, freqs in zip(rec_times, est_freqs):
        midis = sorted({int(np.rint(m)) for m in hz_to_midi(freqs)}) if len(freqs) else []
        counts.append(len(midis))
        written = sounding_score_midis(spans, float(t))
        bp = bp_midis_at(bp_note, bp_times, float(t))
        extras = [m for m in midis if m not in written]
        ghosts = [
            m for m in extras
            if any((m % 12) == (other % 12) and abs(m - other) >= 12 for other in bp)
        ]
        extra_n += len(extras)
        ghost_n += len(ghosts)
        frame_rows.append({
            "t": round(float(t), 4),
            "midis": midis,
            "n": len(midis),
        })

    counts = np.asarray(counts)
    share_ge3 = float(np.mean(counts >= 3)) if len(counts) else 0.0
    median_n = float(np.median(counts)) if len(counts) else 0.0
    print(
        f"frames {len(counts)} median pitches {median_n:.1f} "
        f"share >=3 {share_ge3:.3f} max {int(counts.max()) if len(counts) else 0} "
        f"silent {int(np.sum(counts == 0))}",
        flush=True,
    )

    def multif0_covers(i, midi, _t):
        if not len(est_freqs[i]):
            return False
        return midi in {int(np.rint(m)) for m in hz_to_midi(est_freqs[i])}

    def bp_covers(_i, midi, t):
        return midi in bp_midis_at(bp_note, bp_times, t)

    cover, hit_n = duration_weighted_cover(spans, rec_times, multif0_covers)
    bp_cover, bp_hit_n = duration_weighted_cover(spans, rec_times, bp_covers)

    ghost_rate = (ghost_n / extra_n) if extra_n else 1.0
    print(
        f"written-note cover multif0 {100 * cover:.1f}% {hit_n}/{len(spans)}  "
        f"Basic Pitch floor 0.25 {100 * bp_cover:.1f}% {bp_hit_n}/{len(spans)}",
        flush=True,
    )
    print(f"extra frame-notes {extra_n} octave ghosts {ghost_n} rate {ghost_rate:.3f}", flush=True)

    stop_parts = share_ge3 <= 0.5
    stop_octaves = extra_n == 0 or ghost_rate >= 0.5
    verdict = "STOP" if (stop_parts or stop_octaves) else "CONTINUE"
    print(f"stop_parts {stop_parts} stop_octaves {stop_octaves} verdict {verdict}", flush=True)

    payload = {
        "model": "Cuesta Late/Deep model3",
        "weights": str(WEIGHTS.name),
        "threshold": THRESH,
        "window": list(WINDOW),
        "frames": int(len(counts)),
        "median_pitches": median_n,
        "share_ge3": share_ge3,
        "max_pitches": int(counts.max()) if len(counts) else 0,
        "silent_frames": int(np.sum(counts == 0)),
        "weights_loaded": weights_loaded,
        "input_shape": [int(v) for v in x1.shape],
        "written_note_cover": cover,
        "written_notes_hit": hit_n,
        "written_notes": len(spans),
        "basic_pitch_cover": bp_cover,
        "basic_pitch_hit": bp_hit_n,
        "extra_frame_notes": extra_n,
        "octave_ghosts": ghost_n,
        "octave_ghost_rate": ghost_rate,
        "stop_parts": stop_parts,
        "stop_octaves": stop_octaves,
        "verdict": verdict,
        "frames_detail": frame_rows,
    }
    OUT.write_text(json.dumps(payload, indent=2))
    print(f"wrote {OUT}", flush=True)


if __name__ == "__main__":
    main()
