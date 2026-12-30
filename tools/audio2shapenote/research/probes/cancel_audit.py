#!/usr/bin/env python3
"""Subtract each singer's harmonics and see which written notes are only overtones.

The vocal CQT is dominated by the lowest line. A written upper note can look
present because a lower singer's harmonic lands on the same bin. This audit
cancels lower harmonics before it asks whether the upper note is really there.
"""
import json
import os
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")

import numpy as np

ROOT = Path(__file__).resolve().parent
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NAMES = "C C# D D# E F F# G G# A A# B".split()
BASE = 40  # E2
HARMONICS = ((0, 1.0), (12, 0.55), (19, 0.35), (24, 0.22), (28, 0.14))


def midi_of(name):
    letter, rest, alter = name[0], name[1:], 0
    while rest[:1] in "-#":
        alter += -1 if rest[0] == "-" else 1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + STEP[letter] + alter


def name_of(midi):
    midi = int(round(midi))
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def template(midi, n):
    t = np.zeros(n)
    root = int(round(midi)) - BASE
    for off, w in HARMONICS:
        j = root + off
        if 0 <= j < n:
            t[j] = w
    return t


def cancel(spec, midi):
    t = template(midi, len(spec))
    denom = float(t @ t) + 1e-9
    gain = max(0.0, float(t @ spec) / denom)
    return np.maximum(spec - gain * t, 0), gain


def peaks(spec, count=4, floor=0.18):
    if spec.max() <= 0:
        return []
    found = []
    for idx in np.argsort(spec)[::-1]:
        if spec[idx] < floor * spec.max() and found:
            break
        midi = BASE + int(idx)
        if any(abs(midi - p) < 2 for p in found):
            continue
        found.append(midi)
        if len(found) == count:
            break
    return found


def main():
    import librosa

    report = json.loads((ROOT / "passed-studio.json").read_text())
    beats = np.asarray(report["beat_seconds"], float)
    y, sr = librosa.load(str(ROOT / "vocals.wav"), sr=22050, mono=True)
    hop = 512
    cqt = np.abs(librosa.cqt(y, sr=sr, hop_length=hop, fmin=librosa.note_to_hz("E2"),
                             n_bins=48, bins_per_octave=12))
    times = librosa.frames_to_time(np.arange(cqt.shape[1]), sr=sr, hop_length=hop)

    notes = []
    for n in report["notes"]:
        notes.append((n["voice"], float(n["beat"]), float(n["beats"]), midi_of(n["pitch"])))

    def sounding(mid_t):
        out = {}
        for voice, s, d, m in notes:
            ts = float(np.interp(s, np.arange(len(beats)), beats))
            te = float(np.interp(s + d, np.arange(len(beats)), beats))
            if ts <= mid_t < te:
                out[voice] = m
        return out

    voices = report["voices"]
    raw_hit = {v: 0 for v in voices}
    own_hit = {v: 0 for v in voices}
    heard = 0
    recovered_cover = 0
    examples = []
    pyin = np.load(ROOT / "passed-studio.pyin.npz")["midi"]

    for i, t0 in enumerate(beats[:-1]):
        t1 = beats[i + 1]
        a, b = np.searchsorted(times, [t0, t1])
        if b <= a:
            continue
        spec = cqt[:, a:b].mean(axis=1)
        if spec.max() < 1e-4:
            continue
        mid_t = (t0 + t1) / 2
        now = sounding(mid_t)
        if len(now) < 3:
            continue
        heard += 1
        raw = peaks(spec, 6, 0.25)

        # Cancel written voices from low to high, then ask if each voice still
        # has its own energy before the higher voices are removed.
        remain = spec.copy()
        order = sorted(now, key=lambda v: now[v])
        own = {}
        for voice in order:
            midi = now[voice]
            bin_i = midi - BASE
            own[voice] = float(remain[bin_i]) if 0 <= bin_i < len(remain) else 0.0
            remain, _ = cancel(remain, midi)
        leftover = peaks(remain, 3, 0.30)

        scale = spec.max()
        for voice, midi in now.items():
            bin_i = midi - BASE
            if 0 <= bin_i < len(spec) and spec[bin_i] >= 0.25 * scale:
                raw_hit[voice] += 1
            if own.get(voice, 0) >= 0.12 * scale:
                own_hit[voice] += 1

        # Recover four pitches by cancelling the strongest remaining peak each time.
        work = spec.copy()
        recovered = []
        for _ in range(4):
            found = peaks(work, 1, 0.2)
            if not found:
                break
            recovered.append(found[0])
            work, _ = cancel(work, found[0])
        written = list(now.values())
        recovered_cover += sum(any(abs(p - m) <= 1 for m in written) for p in recovered) / max(len(recovered), 1)

        if i < 8 or leftover:
            if len(examples) < 10:
                examples.append((i, recovered, leftover, {v: now.get(v) for v in voices}))

    print(f"scored beats: {heard}")
    print("written note has raw CQT energy / still has energy after lower voices are cancelled")
    for voice in voices:
        print(f"  {voice}: raw {raw_hit[voice]}/{heard}  own {own_hit[voice]}/{heard}")
    print(f"cancelled peaks already on the page: {100 * recovered_cover / max(heard, 1):.1f}%")
    print("examples beat, recovered, leftover after written cancel, written:")
    for row in examples:
        rec = [name_of(p) for p in row[1]]
        left = [name_of(p) for p in row[2]]
        writ = {v: name_of(m) if m else "-" for v, m in row[3].items()}
        print(f"  {row[0]}: recovered {rec} leftover {left} written {writ}")

    # Does the lowest cancelled peak follow pyin?
    agree = heard_p = 0
    for i, t0 in enumerate(beats[:-1]):
        a = int(round(t0 * sr / hop))
        b = int(round(beats[i + 1] * sr / hop))
        window = pyin[max(0, a):max(0, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        sung = float(np.median(window))
        fa, fb = np.searchsorted(times, [t0, beats[i + 1]])
        if fb <= fa:
            continue
        spec = cqt[:, fa:fb].mean(axis=1)
        found = peaks(spec, 1, 0.2)
        if not found:
            continue
        heard_p += 1
        if abs(found[0] - sung) <= 1.5 or abs(found[0] - sung) % 12 <= 1:
            agree += 1
    print(f"strongest raw peak matches pyin or its pitch class: {agree}/{heard_p}")


if __name__ == "__main__":
    main()
