"""Do more songs help the part model? Learning curve, plus a test on a singer voice never trained on.

Training songs never include the 17 lab hymns. Extra songs are the Bach chorales shipped with music21.
Run with the engine .venv from anywhere; needs decode.py beside it.
"""
import copy
import hashlib
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import decode as d  # noqa: E402
from decode import lab, music, night  # noqa: E402

OFFSETS = [-24, -19, -12, -7, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 7, 12, 19, 24]
TOP = 12
WEIGHTS = dict(clash=1.0, offkey=0.4, move=0.03, leap=0.3)

# the feature and decoding functions are the ones in learn.py (which trains on import, so take the source)
source = (Path(__file__).parent / "learn.py").read_text()
for name in ("features", "slot_onsets", "viterbi"):
    start = source.index(f"def {name}(")
    exec(source[start:source.find("\n\n\n", start)])


def bach_songs(limit):
    """Four-part chorales as the same kind of score dictionary the hymns give."""
    from fractions import Fraction as F
    from music21 import corpus
    out = {}
    for path in sorted(corpus.getComposer("bach"), key=lambda p: hashlib.sha1(str(p).encode()).digest()):
        if len(out) >= limit:
            break
        try:
            score = corpus.parse(path)
            if len(score.parts) != 4:
                continue
            parts = []
            for p in score.parts:
                notes = []
                for n in p.flatten().stripTies().notes:
                    top = max(n.pitches, key=lambda x: x.midi)
                    if n.quarterLength > 0:
                        notes.append([F(n.offset).limit_denominator(48), F(n.quarterLength).limit_denominator(48),
                                      top.midi])
                parts.append(notes)
            keys = score.parts[0].flatten().getElementsByClass("KeySignature")
            end = max(t + length for p in parts for t, length, _ in p)
            if not all(parts) or not keys or not 8 < end < 200:
                continue
            out[f"bach-{Path(str(path)).stem}"] = {"parts": parts, "fifths": keys[0].sharps, "meter": "4/4",
                                                   "bpm": 80.0, "bars": [F(0), end]}
        except Exception as e:  # a corpus file music21 cannot read
            print("skipped", Path(str(path)).stem, type(e).__name__)
    return out


songs = night.all_songs()
base = {h["name"]: h["split"] for h in lab.fetch_hymns()}
hymns = sorted((n for n in songs if songs[n]["split"] == "dev" and n not in base),
               key=lambda n: hashlib.sha1(n.encode()).digest())
chorales = bach_songs(160)
parse_abc = music.parse_abc
music.parse_abc = lambda text: copy.deepcopy(chorales[text]) if text in chorales else parse_abc(text)
songs.update({n: {"name": n, "split": "dev", "abc": n} for n in chorales})
ranges = d.part_ranges(songs, hymns, "quartet")


def prepare(name, cond, wav=None):
    score, obs, edges, truth, onset, times = d.hymn_data(songs[name], cond)
    if wav is not None:
        note, onset, times = d.activations(wav)
        obs = d.slot_obs(note, times, edges)
    x, cands = features(obs, slot_onsets(onset, times, edges), score["fifths"])  # noqa: F821
    y = np.zeros((len(obs), TOP, 4), np.float32)
    mids = [(a + b) / 2 for a, b in zip(edges, edges[1:])]
    for part, s, e, m in truth:
        for k, t in enumerate(mids):
            if s <= t < e:
                y[k, :, part] = np.maximum(y[k, :, part], cands[k] == m)
    return {"score": score, "edges": edges, "truth": truth, "x": x, "y": y.reshape(-1, 4), "cands": cands}


def stranger(name):
    """The same held-out song sung by a different synthetic voice: other vowels, brighter or duller tone,
    deeper vibrato, breath noise."""
    import soundfile as sf
    path = d.CACHE / f"stranger-{name}.wav"
    if not path.exists():
        score, clock, _ = night.arrangement(songs[name], "quartet")
        rng = np.random.default_rng(int(hashlib.sha1(name.encode()).hexdigest()[:8], 16))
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
                glide = 1 - 0.025 * np.exp(-t / 0.05)  # scoop into the note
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


def train(sets):
    rng = np.random.default_rng(0)
    X = np.concatenate([s["x"] for s in sets])
    Y = np.concatenate([s["y"] for s in sets])
    mean, std = X.mean(axis=0), X.std(axis=0) + 1e-6
    X = (X - mean) / std
    sizes = [X.shape[1], 128, 128, 4]
    p = [(rng.standard_normal((a, b)) * np.sqrt(2 / a)).astype(np.float32) for a, b in zip(sizes, sizes[1:])]
    p += [np.zeros(b, np.float32) for b in sizes[1:]]
    p[5] -= 2.5
    m, v = [np.zeros_like(q) for q in p], [np.zeros_like(q) for q in p]
    # the same number of updates for every size, so small sets are not simply trained less
    steps = 10000
    order, at = rng.permutation(len(X)), 0
    for step in range(1, steps + 1):
        if at + 512 > len(X):
            order, at = rng.permutation(len(X)), 0
        idx = order[at:at + 512]
        at += 512
        a0 = X[idx]
        a1 = np.maximum(a0 @ p[0] + p[3], 0) * (rng.random((len(idx), 128)) > 0.15) / 0.85
        a1 = a1.astype(np.float32)
        a2 = np.maximum(a1 @ p[1] + p[4], 0)
        g = ((1 / (1 + np.exp(-(a2 @ p[2] + p[5]))) - Y[idx]) / len(idx)).astype(np.float32)
        gw2, gb2 = a2.T @ g, g.sum(0)
        g = (g @ p[2].T) * (a2 > 0)
        gw1, gb1 = a1.T @ g, g.sum(0)
        g = (g @ p[1].T) * (a1 > 0)
        grads = [a0.T @ g, gw1, gw2, g.sum(0), gb1, gb2]
        lr = 1.5e-3 * 0.85 ** (14 * step / steps)
        for j, grad in enumerate(grads):
            grad = grad.astype(np.float32) + 1e-5 * p[j]
            m[j] = 0.9 * m[j] + 0.1 * grad
            v[j] = 0.999 * v[j] + 0.001 * grad ** 2
            p[j] -= lr * (m[j] / (1 - 0.9 ** step)) / (np.sqrt(v[j] / (1 - 0.999 ** step)) + 1e-8)

    def predict(x):
        a = (x - mean) / std
        a = np.maximum(a @ p[0] + p[3], 0)
        a = np.maximum(a @ p[1] + p[4], 0)
        return 1 / (1 + np.exp(-(a @ p[2] + p[5])))

    return predict, len(X)


def score_on(predict, tests):
    rows = []
    for s in tests:
        prob = predict(s["x"]).reshape(-1, TOP, 4)
        path = viterbi(prob, s["cands"], s["score"]["fifths"], WEIGHTS)  # noqa: F821
        rows.append(music.accuracy(s["truth"], d.as_notes(path, s["edges"]))["frames"])
    return np.mean(rows)


def main():
    started = time.time()
    held = [n for n, s in base.items() if s == "holdout"]
    familiar = [prepare(n, c) for n in held for c in ("quartet", "rough")]
    strange = [prepare(n, "quartet", stranger(n)) for n in held]
    cache = {}

    def sets(names):
        for n in names:
            if n not in cache:
                cache[n] = [prepare(n, c) for c in ("quartet", "rough")]
        return [s for n in names for s in cache[n]]

    plan = [("15 hymns", hymns[:15]), ("31 hymns", hymns[:31]), ("62 hymns", hymns[:62]),
            (f"{len(hymns)} hymns", hymns), (f"{len(hymns)} hymns + {len(chorales)} chorales",
                                              hymns + list(chorales))]
    print(f"{'trained on':32} {'examples':>9} {'held-out, same voice':>21} {'held-out, new voice':>20}", flush=True)
    for label, names in plan:
        runs = []
        predict, size = train(sets(names))
        runs = (score_on(predict, familiar), score_on(predict, strange))
        print(f"{label:32} {size:9} {runs[0]:20.1f}% {runs[1]:19.1f}%   ({time.time() - started:.0f} s)", flush=True)
    rules = dict(d.ZERO)
    for _, extra in d.STEPS:
        rules.update(extra)
    out = []
    for n in held:
        score, _, edges, truth, _, _ = d.hymn_data(songs[n], "quartet")
        note, _, times = d.activations(stranger(n))
        path = d.decode(d.slot_obs(note, times, edges), score["fifths"], ranges, rules)
        out.append(music.accuracy(truth, d.as_notes(path, edges))["frames"])
    print(f"{'hand-set rules (no training)':32} {'-':>9} {'':>21} {np.mean(out):19.1f}%")


if __name__ == "__main__":
    main()
