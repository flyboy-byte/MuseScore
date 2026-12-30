#!/usr/bin/env python3
"""Read the vocal stem as sound, not as Basic Pitch notes.

Asks four things the decoder has not used:
1. Which harmonic pitches the CQT actually hears on each beat, and whether the page writes them.
2. Whether partial loudness envelopes split into separate singers.
3. Whether the song repeats, so a later phrase could vote with an earlier one.
4. Where the rendered score and the vocal stem disagree in chroma.
"""
import json
import os
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")

import numpy as np

ROOT = Path(__file__).resolve().parent
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NAMES = "C C# D D# E F F# G G# A A# B".split()


def midi_of(name):
    letter, rest, alter = name[0], name[1:], 0
    while rest[:1] in "-#":
        alter += -1 if rest[0] == "-" else 1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + STEP[letter] + alter


def name_of(midi):
    return f"{NAMES[int(midi) % 12]}{int(midi) // 12 - 1}"


def main():
    import librosa

    report = json.loads((ROOT / "passed-studio.json").read_text())
    beats = np.asarray(report["beat_seconds"], float)
    y, sr = librosa.load(str(ROOT / "vocals.wav"), sr=22050, mono=True)
    hop = 512
    cqt = np.abs(librosa.cqt(y, sr=sr, hop_length=hop, fmin=librosa.note_to_hz("E2"),
                             n_bins=48, bins_per_octave=12))
    # MIDI of CQT bin 0 is E2 = 40.
    base = 40
    times = librosa.frames_to_time(np.arange(cqt.shape[1]), sr=sr, hop_length=hop)

    written = {v: [] for v in report["voices"]}
    for n in report["notes"]:
        written[n["voice"]].append((float(n["beat"]), float(n["beats"]), midi_of(n["pitch"])))

    def sounding(beat):
        out = []
        for voice in report["voices"]:
            hit = next((m for s, d, m in written[voice] if s <= beat < s + d), None)
            out.append(hit)
        return out

    def salience(frame):
        spec = cqt[:, frame]
        score = np.zeros(len(spec))
        for i in range(len(spec)):
            total = spec[i]
            for h, w in ((2, 0.5), (3, 0.33), (4, 0.25)):
                j = i + 12 * int(np.log2(h))
                if j < len(spec):
                    total += w * spec[j]
            score[i] = total
        return score

    heard_n = cover = bass_low = 0
    missing = []
    peak_counts = []
    for i, t0 in enumerate(beats[:-1]):
        t1 = beats[i + 1]
        a, b = np.searchsorted(times, [t0, t1])
        if b <= a:
            continue
        sal = np.mean([salience(f) for f in range(a, b)], axis=0)
        if sal.max() < 1e-4:
            continue
        # local peaks, strongest first, at least a whole tone apart
        order = np.argsort(sal)[::-1]
        peaks = []
        for idx in order:
            if sal[idx] < 0.35 * sal.max():
                break
            midi = base + int(idx)
            if any(abs(midi - p) < 2 for p in peaks):
                continue
            peaks.append(midi)
            if len(peaks) == 6:
                break
        if not peaks:
            continue
        heard_n += 1
        peak_counts.append(len(peaks))
        now = sounding(i)  # beat index; notes use beat numbers from 0?
        # report beats are musical beats. beat_seconds[i] is the i-th detected beat.
        # notes' "beat" field: check a sample. Use time instead.
        now = []
        for voice in report["voices"]:
            hit = None
            for s, d, m in written[voice]:
                ts = float(np.interp(s, np.arange(len(beats)), beats))
                te = float(np.interp(s + d, np.arange(len(beats)), beats))
                if ts <= (t0 + t1) / 2 < te:
                    hit = m
                    break
            now.append(hit)
        written_midi = [m for m in now if m is not None]
        hit_peaks = sum(any(abs(p - m) <= 1 for m in written_midi) for p in peaks[:4])
        cover += hit_peaks / min(4, len(peaks))
        low = min(peaks)
        bass = now[3]
        if bass is not None and abs(bass - low) <= 1:
            bass_low += 1
        if hit_peaks < min(3, len(peaks)):
            missing.append((i, [name_of(p) for p in peaks[:4]],
                            [name_of(m) if m else "-" for m in now]))

    print(f"beats with vocal peaks: {heard_n}")
    print(f"median peaks per beat: {np.median(peak_counts):.1f}")
    print(f"top peaks written within 1 semitone: {100 * cover / max(heard_n, 1):.1f}%")
    print(f"lowest peak matches written Bass: {bass_low}/{heard_n} = {100 * bass_low / max(heard_n, 1):.1f}%")
    print("worst beats (peak pitches vs Tenor/Lead/Baritone/Bass):")
    for row in missing[:12]:
        print(f"  beat {row[0]}: heard {row[1]} written {row[2]}")

    # Partial-envelope correlation: do loudness curves split into singers?
    # Take bins that are local peaks often, build envelope, correlate.
    env = cqt / (cqt.max(axis=0, keepdims=True) + 1e-9)
    # smooth
    kernel = np.ones(5) / 5
    smooth = np.vstack([np.convolve(env[i], kernel, mode="same") for i in range(env.shape[0])])
    active = smooth.mean(axis=1) > 0.08
    idx = np.where(active)[0]
    if len(idx) >= 4:
        corr = np.corrcoef(smooth[idx])
        # greedy groups: a bin joins the group whose mean correlation is highest, if > 0.55
        groups = []
        for k, bin_i in enumerate(idx):
            placed = False
            for g in groups:
                if np.mean([corr[k, j] for j in g]) > 0.55:
                    g.append(k)
                    placed = True
                    break
            if not placed:
                groups.append([k])
        sizes = sorted((len(g) for g in groups), reverse=True)
        print(f"active partials: {len(idx)}; envelope groups: {len(groups)}; largest {sizes[:6]}")
    else:
        print("too few active partials for envelope groups")

    # Phrase repeat: chroma self-similarity at 4-beat blocks.
    chroma = librosa.feature.chroma_cqt(C=cqt, bins_per_octave=12)
    blocks = []
    for i in range(0, len(beats) - 4, 4):
        a, b = np.searchsorted(times, [beats[i], beats[min(i + 4, len(beats) - 1)]])
        if b > a:
            v = chroma[:, a:b].mean(axis=1)
            blocks.append(v / (np.linalg.norm(v) + 1e-9))
    repeats = 0
    pairs = []
    for i in range(len(blocks)):
        for j in range(i + 2, len(blocks)):
            sim = float(blocks[i] @ blocks[j])
            if sim > 0.92:
                repeats += 1
                if len(pairs) < 8:
                    pairs.append((i, j, round(sim, 3)))
    print(f"4-beat blocks: {len(blocks)}; pairs with chroma similarity > 0.92: {repeats}")
    print(f"example repeats: {pairs}")

    # Score render vs vocal chroma, measure by measure, after the known lead-in.
    score_y, _ = librosa.load(str(ROOT / "passed-studio.mp3"), sr=22050, mono=True)
    score_c = librosa.feature.chroma_cqt(y=score_y, sr=22050, hop_length=hop)
    vocal_c = librosa.feature.chroma_cqt(y=y, sr=22050, hop_length=hop)
    # lag from the listen check: score starts early by about 1.14 s = 49 frames
    lag = 49
    n = min(vocal_c.shape[1], score_c.shape[1] + lag)
    gaps = []
    for i, t0 in enumerate(beats[:-1]):
        t1 = beats[i + 1]
        a, b = np.searchsorted(times, [t0, t1])
        sa, sb = a - lag, b - lag
        if sa < 0 or sb > score_c.shape[1] or b > vocal_c.shape[1] or b <= a:
            continue
        va = vocal_c[:, a:b].mean(axis=1)
        sc = score_c[:, sa:sb].mean(axis=1)
        va = va / (np.linalg.norm(va) + 1e-9)
        sc = sc / (np.linalg.norm(sc) + 1e-9)
        gaps.append((float(va @ sc), i))
    gaps.sort()
    print(f"beat chroma agreement vocal vs score render: median {np.median([g[0] for g in gaps]):.3f}")
    print("worst chroma beats:", [(i, round(s, 3)) for s, i in gaps[:10]])


if __name__ == "__main__":
    main()
