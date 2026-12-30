#!/usr/bin/env python3
"""Lab-only Cuesta Late/Deep multif0 trial on the full vocal stem.

Same published weights, HCQT features, and peak threshold 0.5 as
multif0_slice_trial.py. Predicts in overlapping time slices only because
RAM is tight; the model and threshold are unchanged.

Does not edit the engine, reconvert the MP3, or retune the threshold.
"""
import json
import os
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = HERE / ".tmp"
TMP.mkdir(exist_ok=True)
os.environ["TMPDIR"] = str(TMP)
os.environ["TMP"] = str(TMP)
os.environ["TEMP"] = str(TMP)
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

AUDIO = HERE / "vocals.wav"
WEIGHTS = HERE / ".multif0" / "exp3multif0.pkl"
REPORT = HERE / "passed-studio.json"
PYIN = HERE / "passed-studio.pyin.npz"
CACHE = HERE / "v2-cache.npz"
OUT = HERE / "multif0-song.json"
THRESH = 0.5
SR = 22050
HOP = 256
FMIN = 32.7
N_OCTAVES = 6
OVER_SAMPLE = 5
HARMONICS = [1, 2, 3, 4, 5]
BINS_PER_OCTAVE = 60
N_BINS = N_OCTAVES * 12 * OVER_SAMPLE
PYIN_HOP = 512
BP_FLOOR = 0.25
# Time receptive field of model3 is 12 frames each side. 32 is a safe overlap.
SLICE_FRAMES = 800
OVERLAP = 32
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NAMES = "C C# D D# E F F# G G# A A# B".split()


def pitch_name_to_midi(name):
    letter, rest, alter = name[0], name[1:], 0
    while rest[:1] in "-#":
        alter += -1 if rest[0] == "-" else 1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + STEP[letter] + alter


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
        mags.append(mag.astype(np.float32))
        phases.append(np.angle(phase).astype(np.float32))
        del cqt, mag, phase
    del y
    mag = np.transpose(np.asarray(mags, np.float32), (2, 1, 0))
    phase = np.transpose(np.asarray(phases, np.float32), (2, 1, 0))
    del mags, phases
    dphase = phase_diff(phase).astype(np.float32)
    del phase
    times = librosa.frames_to_time(np.arange(mag.shape[0]), sr=SR, hop_length=HOP)
    return mag, dphase, times, float(duration)


def published_model_input(pump_feat):
    """Same tensor predict_on_audio.py feeds model3.

    pump_feat is mag or dphase, shape (frames, bins, 5).
    Published path:
      x = feat.transpose(1, 2, 0)[newaxis]          # (1, bins, 5, frames)
      model.predict(transpose(x, (0, 1, 3, 2)))     # (1, bins, frames, 5)
    """
    x = pump_feat.transpose(1, 2, 0)[np.newaxis, :, :, :]
    return np.transpose(x, (0, 1, 3, 2))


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


def predict_sliced(model, mag, dphase):
    n_frames = mag.shape[0]
    salience = np.empty((N_BINS, n_frames), np.float32)
    start = 0
    slice_i = 0
    while start < n_frames:
        end = min(n_frames, start + SLICE_FRAMES)
        left = max(0, start - OVERLAP)
        right = min(n_frames, end + OVERLAP)
        x1 = published_model_input(mag[left:right])
        x2 = published_model_input(dphase[left:right])
        pred = model.predict([x1, x2], verbose=0)[0]
        keep_a = start - left
        keep_b = keep_a + (end - start)
        salience[:, start:end] = pred[:, keep_a:keep_b]
        slice_i += 1
        print(
            f"slice {slice_i} frames {start}:{end} context {left}:{right} "
            f"salience {pred.shape}",
            flush=True,
        )
        del x1, x2, pred
        start = end
    return salience


def sounding_pcs(notes, beat):
    pcs = set()
    for note in notes:
        if note["beat"] <= beat < note["beat"] + note["beats"] - 1e-6:
            pcs.add(pitch_name_to_midi(note["pitch"]) % 12)
    return pcs


def cache_covers_song(cache_times, song_end):
    return float(cache_times[0]) <= 0.0 + 1e-6 and float(cache_times[-1]) + 1e-3 >= song_end


def measure(frame_midis, times):
    report = json.loads(REPORT.read_text())
    beats = np.asarray(report["beat_seconds"], float)
    notes = report["notes"]
    pyin = np.load(PYIN)["midi"]
    cache = np.load(CACHE)
    bp_note, bp_times = cache["note"], cache["times"]
    song_end = float(beats[-1])
    covers = cache_covers_song(bp_times, song_end)

    heard = 0
    class_hits = 0
    misses = []
    for i, t0 in enumerate(beats[:-1]):
        t1 = float(beats[i + 1])
        a = int(round(float(t0) * SR / PYIN_HOP))
        b = int(round(t1 * SR / PYIN_HOP))
        window = pyin[max(0, a):max(0, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        sung = float(np.median(window))
        heard += 1
        pc = int(round(sung)) % 12
        written = sounding_pcs(notes, float(i))
        if pc in written:
            class_hits += 1
            continue

        mf0_hit = False
        for t, midis in zip(times, frame_midis):
            if float(t0) <= float(t) < t1 and any((m % 12) == pc for m in midis):
                mf0_hit = True
                break

        bp_hit = None
        if covers:
            bp_hit = False
            mask = (bp_times >= float(t0)) & (bp_times < t1)
            if np.any(mask):
                rows = bp_note[mask]
                for k in range(rows.shape[1]):
                    if (21 + k) % 12 != pc:
                        continue
                    if np.any(rows[:, k] >= BP_FLOOR):
                        bp_hit = True
                        break

        misses.append({
            "beat": i,
            "t0": round(float(t0), 3),
            "t1": round(t1, 3),
            "sung_midi": round(sung, 2),
            "sung_class": NAMES[pc],
            "multif0_hit": mf0_hit,
            "basic_pitch_hit": bp_hit,
        })

    mf0_recover = sum(1 for row in misses if row["multif0_hit"])
    if covers:
        bp_recover = sum(1 for row in misses if row["basic_pitch_hit"])
        mf0_only = sum(1 for row in misses if row["multif0_hit"] and not row["basic_pitch_hit"])
    else:
        bp_recover = None
        mf0_only = None
    return {
        "heard_beats": heard,
        "class_in_chord": class_hits,
        "class_misses": len(misses),
        "misses_multif0_has_class": mf0_recover,
        "misses_basic_pitch_has_class": bp_recover,
        "misses_multif0_not_basic_pitch": mf0_only,
        "cache_covers_song": covers,
        "cache_times": [float(bp_times[0]), float(bp_times[-1])],
        "song_end": song_end,
        "miss_rows": misses,
    }


def main():
    t_start = time.time()
    tf.config.threading.set_intra_op_parallelism_threads(4)
    tf.config.threading.set_inter_op_parallelism_threads(1)

    mag, dphase, times, duration = hcqt_features(AUDIO)
    print(
        f"hcqt frames {mag.shape} dphase {dphase.shape} "
        f"t {times[0]:.3f}-{times[-1]:.3f} duration {duration:.3f}",
        flush=True,
    )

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

    salience = predict_sliced(model, mag, dphase)
    del mag, dphase, model
    print(f"salience {salience.shape} min {salience.min():.3f} max {salience.max():.3f}", flush=True)

    est_freqs = activations_to_mf0(salience, THRESH)
    del salience
    frame_midis = []
    counts = []
    for freqs in est_freqs:
        midis = sorted({int(np.rint(m)) for m in hz_to_midi(freqs)}) if len(freqs) else []
        frame_midis.append(midis)
        counts.append(len(midis))
    counts = np.asarray(counts)
    share_ge3 = float(np.mean(counts >= 3)) if len(counts) else 0.0
    print(
        f"frames {len(counts)} median pitches {float(np.median(counts)):.1f} "
        f"share >=3 {share_ge3:.3f} silent {int(np.sum(counts == 0))}",
        flush=True,
    )

    payload = {
        "model": "Cuesta Late/Deep model3",
        "weights": WEIGHTS.name,
        "threshold": THRESH,
        "audio": AUDIO.name,
        "duration": round(duration, 3),
        "sr": SR,
        "hop": HOP,
        "frames": int(len(frame_midis)),
        "slice_frames": SLICE_FRAMES,
        "overlap": OVERLAP,
        "weights_loaded": weights_loaded,
        "times": [round(float(t), 4) for t in times],
        "midis": frame_midis,
    }
    OUT.write_text(json.dumps(payload, separators=(",", ":")))
    print(f"wrote {OUT} bytes {OUT.stat().st_size}", flush=True)

    stats = measure(frame_midis, times)
    runtime = time.time() - t_start
    stats["runtime_seconds"] = round(runtime, 1)
    print(
        f"heard {stats['heard_beats']} class {stats['class_in_chord']}/{stats['heard_beats']} "
        f"misses {stats['class_misses']} "
        f"multif0 {stats['misses_multif0_has_class']} "
        f"basic_pitch {stats['misses_basic_pitch_has_class']} "
        f"multif0_only {stats['misses_multif0_not_basic_pitch']} "
        f"cache_covers {stats['cache_covers_song']} "
        f"runtime {runtime:.1f}s",
        flush=True,
    )
    (HERE / "multif0-song-measure.json").write_text(json.dumps(stats, indent=2))
    print(f"wrote {HERE / 'multif0-song-measure.json'}", flush=True)


if __name__ == "__main__":
    main()
