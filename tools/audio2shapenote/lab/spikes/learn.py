"""Spike 2: a small network that says which part sings each candidate pitch, trained on songs outside both test sets."""
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import decode as d  # noqa: E402
from decode import lab, music, night  # noqa: E402

OFFSETS = [-24, -19, -12, -7, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 7, 12, 19, 24]
TOP = 12
rng = np.random.default_rng(0)
songs = night.all_songs()
base = {h["name"]: h["split"] for h in lab.fetch_hymns()}
train = [n for n in songs if songs[n]["split"] == "dev" and n not in base]
ranges = d.part_ranges(songs, train, "quartet")


def features(obs, onset_at, fifths):
    slots = len(obs)
    pad = np.zeros((slots + 4, 88 + 48))
    pad[2:-2, 24:112] = obs
    cands = np.sort(np.argsort(obs, axis=1)[:, ::-1][:, :TOP], axis=1)[:, ::-1]  # pitch indices, high to low
    k = np.repeat(np.arange(slots), TOP)
    p = cands.reshape(-1)
    window = np.stack([pad[k + 2 + dk, p + 24 + dp] for dk in range(-2, 3) for dp in OFFSETS], axis=1)
    strong = np.where(obs > 0.25, obs, 0)
    above = strong[:, ::-1].cumsum(axis=1)[:, ::-1] - strong
    below = strong.cumsum(axis=1) - strong
    centre = (strong * np.arange(88)).sum() / max(strong.sum(), 1e-9)
    tonic = (7 * fifths) % 12
    extra = np.column_stack([onset_at[k, p], (p + 21 - 57) / 10, (p - centre) / 10, above[k, p] / 2, below[k, p] / 2,
                             np.eye(12)[(p + 21 - tonic) % 12]])
    return np.hstack([window, extra]).astype(np.float32), cands + 21


def slot_onsets(onset, times, edges):
    out = np.zeros((len(edges) - 1, 88), np.float32)
    for k, when in enumerate(edges[:-1]):
        i, j = np.searchsorted(times, [when - 0.07, when + 0.07])
        if i < len(onset):
            out[k] = onset[i:j + 1].max(axis=0)
    return out


def prepare(name, cond):
    score, obs, edges, truth, onset, times = d.hymn_data(songs[name], cond)
    x, cands = features(obs, slot_onsets(onset, times, edges), score["fifths"])
    y = np.zeros((len(obs), TOP, 4), np.float32)
    mids = [(a + b) / 2 for a, b in zip(edges, edges[1:])]
    for part, s, e, m in truth:
        for k, t in enumerate(mids):
            if s <= t < e:
                y[k, :, part] = np.maximum(y[k, :, part], cands[k] == m)
    return {"score": score, "obs": obs, "edges": edges, "truth": truth, "x": x, "y": y.reshape(-1, 4), "cands": cands}


started = time.time()
data = [prepare(n, c) for n in train for c in ("quartet", "rough")]
X = np.concatenate([s["x"] for s in data])
Y = np.concatenate([s["y"] for s in data])
del data
mean, std = X.mean(axis=0), X.std(axis=0) + 1e-6
X = (X - mean) / std
print(f"training on {len(train)} songs, {len(X)} examples ({time.time() - started:.0f} s to prepare)", flush=True)

sizes = [X.shape[1], 128, 128, 4]
W = [rng.standard_normal((a, b)).astype(np.float32) * np.sqrt(2 / a) for a, b in zip(sizes, sizes[1:])]
B = [np.zeros(b, np.float32) for b in sizes[1:]]
B[-1] -= 2.5
params = W + B
m = [np.zeros_like(p) for p in params]
v = [np.zeros_like(p) for p in params]
step = 0
for epoch in range(14):
    order = rng.permutation(len(X))
    total = 0.0
    for i in range(0, len(X) - 511, 512):
        idx = order[i:i + 512]
        a0 = X[idx]
        a1 = np.maximum(a0 @ W[0] + B[0], 0) * (rng.random((512, 128)) > 0.15) / 0.85
        a2 = np.maximum(a1 @ W[1] + B[1], 0)
        p = 1 / (1 + np.exp(-(a2 @ W[2] + B[2])))
        t = Y[idx]
        total += float(-(t * np.log(p + 1e-7) + (1 - t) * np.log(1 - p + 1e-7)).mean())
        g = (p - t).astype(np.float32) / 512
        gw2, gb2 = a2.T @ g, g.sum(0)
        g = (g @ W[2].T) * (a2 > 0)
        gw1, gb1 = a1.T @ g, g.sum(0)
        g = (g @ W[1].T) * (a1 > 0)
        gw0, gb0 = a0.T @ g, g.sum(0)
        step += 1
        lr = 1.5e-3 * (0.85 ** epoch)
        for j, grad in enumerate([gw0, gw1, gw2, gb0, gb1, gb2]):
            grad = grad.astype(np.float32) + 1e-5 * params[j]
            m[j] = 0.9 * m[j] + 0.1 * grad
            v[j] = 0.999 * v[j] + 0.001 * grad ** 2
            params[j] -= lr * (m[j] / (1 - 0.9 ** step)) / (np.sqrt(v[j] / (1 - 0.999 ** step)) + 1e-8)
    print(f"epoch {epoch + 1}: loss {total / (len(X) // 512):.4f} ({time.time() - started:.0f} s)", flush=True)
np.savez(d.CACHE / "model.npz", mean=mean, std=std, **{f"p{j}": p for j, p in enumerate(params)})


def predict(x):
    a = (x - mean) / std
    a = np.maximum(a @ W[0] + B[0], 0)
    a = np.maximum(a @ W[1] + B[1], 0)
    return 1 / (1 + np.exp(-(a @ W[2] + B[2])))


def viterbi(prob, cands, fifths, w, beam=120):
    """prob: slots x TOP x 4."""
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    states, scores, backs = [], [], []
    for k in range(len(prob)):
        lp = np.log(prob[k] + 1e-5)
        best = [np.argsort(lp[:, i])[::-1][:5] for i in range(4)]
        grid = np.stack(np.meshgrid(*best, indexing="ij"), axis=-1).reshape(-1, 4)
        combos = cands[k][grid]
        em = sum(lp[grid[:, i], i] for i in range(4))
        mask = np.bitwise_or.reduce(1 << (combos % 12), axis=1)
        em = em - w["clash"] * ~d.CHORD[mask] - w["offkey"] * np.isin(combos % 12, list(scale), invert=True).sum(1)
        keep = np.argsort(em)[::-1][:beam]
        combos, em = combos[keep], em[keep]
        if k:
            delta = np.abs(combos[:, None, :] - states[-1][None, :, :])
            cost = w["move"] * np.minimum(delta, 12).sum(2) + w["leap"] * (delta >= 8).sum(2)
            total = scores[-1][None, :] - cost
            b = total.argmax(1)
            em = em + total[np.arange(len(combos)), b]
            backs.append(b)
        states.append(combos)
        scores.append(em)
    path = [int(scores[-1].argmax())]
    for k in range(len(prob) - 1, 0, -1):
        path.append(int(backs[k - 1][path[-1]]))
    return np.array([states[k][i] for k, i in enumerate(path[::-1])])


STEPS = [("network alone", dict(clash=0, offkey=0, move=0, leap=0)),
         ("network + light smoothing", dict(clash=0, offkey=0, move=0.03, leap=0.3)),
         ("network + smoothing + chords", dict(clash=1.0, offkey=0.4, move=0.03, leap=0.3))]
for split in ("dev", "holdout"):
    for cond in ("quartet", "rough"):
        test = [prepare(n, cond) for n, s in base.items() if s == split]
        for label, w in STEPS:
            rows = []
            for s in test:
                prob = predict(s["x"]).reshape(-1, TOP, 4)
                path = viterbi(prob, s["cands"], s["score"]["fifths"], w)
                got = d.as_notes(path, s["edges"])
                parts = [[[k, 1, int(n)] for k, n in enumerate(path[:, i])] for i in range(4)]
                look = music.plausibility(parts, s["score"]["fifths"])
                per = [music.accuracy([t for t in s["truth"] if t[0] == i],
                                      [g for g in got if g[0] == i])["frames"] for i in range(4)]
                rows.append([music.accuracy(s["truth"], got)["frames"], look["clash"], *per])
            r = np.mean(rows, axis=0)
            print(f"{split:7} {cond:7} {label:29} part-time right {r[0]:5.1f}  non-chord {r[1]:4.1f}  "
                  f"by part {r[2:].round(0)}", flush=True)
