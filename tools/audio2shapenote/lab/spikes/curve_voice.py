"""A second synthetic singer (other vowels and tone, scoops, breath), used to vary training audio."""
import hashlib

import numpy as np


def stranger(song, night, lab, d):
    import soundfile as sf
    path = d.CACHE / f"stranger-{song['name']}.wav"
    if not path.exists():
        score, clock, _ = night.arrangement(song, "quartet")
        rng = np.random.default_rng(int(hashlib.sha1(song["name"].encode()).hexdigest()[:8], 16))
        sr = lab.SR
        mix = np.zeros(int((clock(float(score["bars"][-1])) + 1.5) * sr))
        for part in score["parts"]:
            formants = [(rng.uniform(350, 750), 110), (rng.uniform(900, 2100), 160), (rng.uniform(2600, 3300), 300)]
            slope, depth = rng.uniform(0.7, 1.9), rng.uniform(0.006, 0.012)
            for onset, length, midi in part:
                begin = clock(float(onset)) + rng.normal(0, 0.025)
                dur = max((clock(float(onset + length)) - clock(float(onset))) * 0.92, 0.08)
                t = np.arange(int(sr * dur)) / sr
                f0 = 440 * 2 ** ((midi - 69 + rng.normal(0, 0.1)) / 12)
                glide = 1 - 0.025 * np.exp(-t / 0.05)
                vib = 1 + depth * np.sin(2 * np.pi * rng.uniform(4.5, 6.5) * t) * np.minimum(1, t / 0.35)
                phase = 2 * np.pi * np.cumsum(f0 * vib * glide) / sr
                y = sum((0.15 + sum(np.exp(-0.5 * ((h * f0 - f) / w) ** 2) for f, w in formants)) / h ** slope
                        * np.sin(h * phase) for h in range(1, 20) if h * f0 < sr / 2.2)
                y = y + rng.standard_normal(len(t)) * 0.02
                y *= np.minimum(1, t / 0.09) * np.minimum(1, np.maximum(0, dur - t) / 0.12)
                i = max(int(begin * sr), 0)
                n = min(len(y), len(mix) - i)
                mix[i:i + n] += y[:n]
        sf.write(path, 0.5 * mix / np.abs(mix).max(), sr)
    return path
