"""Feasibility spike: decode four parts jointly from the model's raw activations, slot by slot.

Timing is given (truth eighth-note grid on hymns, the engine's beat grid on the real song), so this isolates
the question "can notes be chosen much better than the current pipeline does?".
"""
import sys
from pathlib import Path

import numpy as np

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))
import lab, music, night  # noqa: E402

from basic_pitch import ICASSP_2022_MODEL_PATH  # noqa: E402
from basic_pitch.inference import Model, run_inference  # noqa: E402
from basic_pitch.note_creation import model_frames_to_time  # noqa: E402

CACHE = LAB / "out" / "spikes"
CACHE.mkdir(parents=True, exist_ok=True)
_model = None


def activations(wav):
    global _model
    f = CACHE / (Path(wav).stem + ".npz")
    if not f.exists():
        if _model is None:
            _model = Model(Path(ICASSP_2022_MODEL_PATH).parent / "nmp.onnx")
        out = run_inference(wav, _model)
        np.savez(f, note=out["note"], onset=out["onset"])
    z = np.load(f)
    return z["note"], z["onset"], model_frames_to_time(len(z["note"]))


def slot_obs(note, times, edges):
    obs = np.zeros((len(edges) - 1, 88))
    for k, (a, b) in enumerate(zip(edges, edges[1:])):
        i, j = np.searchsorted(times, [a + 0.15 * (b - a), b - 0.1 * (b - a)])
        obs[k] = note[i:max(j, i + 1)].mean(axis=0) if i < len(note) else 0
    return obs


def chord_table():
    table = np.zeros(4096, bool)
    for m in range(4096):
        table[m] = music.is_chord({i for i in range(12) if m >> i & 1}) if m else True
    return table


CHORD = chord_table()


def decode(obs, fifths, ranges, w, top=9, beam=120):
    """Viterbi over voicings (one midi per part). ranges: [(mean, sd)] per part, top to bottom."""
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    lp = np.clip(obs, 0.01, 0.97)
    on, off = np.log(lp), np.log(1 - lp)
    states, scores, backs = [], [], []
    for k in range(len(obs)):
        cand = np.sort(np.argsort(obs[k])[::-1][:top] + 21)[::-1]
        per_part = [[int(m) for m in cand if abs(m - mu) <= 3 * sd] or [int(round(mu))] for mu, sd in ranges]
        combos = np.stack(np.meshgrid(*per_part, indexing="ij"), axis=-1).reshape(-1, 4)
        ok = np.all(combos[:, :-1] >= combos[:, 1:] - w["cross"], axis=1)
        combos = combos[ok] if ok.any() else np.array([[int(round(mu)) for mu, _ in ranges]])
        idx = combos - 21
        first = np.ones(combos.shape, bool)
        for i in range(1, 4):
            for j in range(i):
                first[:, i] &= combos[:, i] != combos[:, j]
        em = off[k, cand - 21].sum() + ((on[k, idx] - off[k, idx]) * first).sum(axis=1)
        em += w["double"] * (on[k, idx] * ~first).sum(axis=1)  # unisons: weaker evidence twice
        mu, sd = np.array(ranges).T
        em -= w["range"] * (((combos - mu) / sd) ** 2).sum(axis=1)
        mask = np.bitwise_or.reduce(1 << (combos % 12), axis=1)
        em -= w["clash"] * ~CHORD[mask]
        em -= w["offkey"] * np.isin(combos % 12, list(scale), invert=True).sum(axis=1)
        keep = np.argsort(em)[::-1][:beam]
        combos, em = combos[keep], em[keep]
        if k == 0:
            scores.append(em)
            backs.append(None)
        else:
            d = np.abs(combos[:, None, :] - states[-1][None, :, :]).astype(float)
            cost = w["move"] * np.minimum(d, 12).sum(axis=2) + w["leap"] * (d >= 8).sum(axis=2) \
                + w["change"] * (d > 0).sum(axis=2)
            total = scores[-1][None, :] - cost
            best = total.argmax(axis=1)
            scores.append(em + total[np.arange(len(combos)), best])
            backs.append(best)
        states.append(combos)
    path = [int(scores[-1].argmax())]
    for k in range(len(obs) - 1, 0, -1):
        path.append(int(backs[k][path[-1]]))
    return np.array([states[k][i] for k, i in enumerate(path[::-1])])


ZERO = dict(cross=24, double=0.0, range=0.0, clash=0.0, offkey=0.0, move=0.0, leap=0.0, change=0.0)
STEPS = [("1 evidence only", {}),
         ("2 + part ranges", {"range": 0.5, "cross": 4}),
         ("3 + smooth lines", {"move": 0.08, "leap": 0.8, "change": 0.4}),
         ("4 + chord and key", {"clash": 1.5, "offkey": 0.7, "double": 0.3})]


def hymn_data(song, cond):
    score, clock, _ = night.arrangement(song, cond)
    wav = night.wav_for(song, cond)
    note, onset, times = activations(wav)
    end = float(score["bars"][-1])
    beats = np.arange(0, end + 1e-9, 0.5)
    edges = [clock(float(b)) for b in beats]
    truth = [(i, clock(float(t)), clock(float(t + d)), m) for i, p in enumerate(score["parts"]) for t, d, m in p]
    return score, slot_obs(note, times, edges), edges, truth, onset, times


def as_notes(path, edges):
    return [(p, edges[k], edges[k + 1], int(path[k, p])) for k in range(len(path)) for p in range(4)]


def part_ranges(songs, names, cond):
    pit = [[] for _ in range(4)]
    for n in names:
        s, _, _ = night.arrangement(songs[n], cond)
        for i, p in enumerate(s["parts"]):
            for _, d, m in p:
                pit[i] += [m] * max(1, int(d * 2))
    return [(float(np.mean(p)), float(np.std(p)) + 1.0) for p in pit]


def main():
    songs = night.all_songs()
    base = {h["name"]: h["split"] for h in lab.fetch_hymns()}
    dev, hold = [n for n in base if base[n] == "dev"], [n for n in base if base[n] == "holdout"]
    other_dev = [n for n in songs if songs[n]["split"] == "dev" and n not in base]
    ranges = part_ranges(songs, other_dev, "quartet")  # priors learnt from songs in neither test set
    print("ranges learnt from", len(other_dev), "other songs:", [(round(a), round(b, 1)) for a, b in ranges])
    for split, names in (("tuning", dev), ("held out", hold)):
        for cond in ("quartet", "rough"):
            data = [hymn_data(songs[n], cond) for n in names]
            w = dict(ZERO)
            for label, extra in STEPS:
                w.update(extra)
                acc = []
                for score, obs, edges, truth, _, _ in data:
                    path = decode(obs, score["fifths"], ranges if w["range"] else
                                  [(60, 14)] * 4, w)
                    got = as_notes(path, edges)
                    a = music.accuracy(truth, got)["frames"]
                    parts = [[] for _ in range(4)]
                    for p, s, e, m in got:
                        k = len(parts[p])
                        parts[p].append([k, 1, m])
                    # merge held slots so leap/together figures mean the same as elsewhere
                    look = music.plausibility(parts, score["fifths"])
                    acc.append((a, look["clash"], look["big_leap"]))
                f, c, l = np.mean(acc, axis=0)
                print(f"{split:8} {cond:7} {label:20} part-time right {f:5.1f}  non-chord {c:5.1f}  big leaps {l:4.1f}",
                      flush=True)

    # can repeated notes be found? onset activation at a slot boundary: re-struck same pitch vs held
    pos, neg = [], []
    for n in dev + hold:
        score, obs, edges, truth, onset, times = hymn_data(songs[n], "rough")
        for part in score["parts"]:
            starts = {float(t) for t, _, _ in part}
            for j, (t, d, m) in enumerate(part):
                for g in np.arange(float(t), float(t + d), 0.5):
                    again = g == float(t) and j and part[j - 1][2] == m
                    held = float(g) not in starts
                    if not (again or held):
                        continue
                    when = edges[int(round(g * 2))]
                    i, k = np.searchsorted(times, [when - 0.07, when + 0.07])
                    v = onset[i:k + 1, m - 21].max() if i < len(onset) else 0
                    (pos if again else neg).append(v)
    pos, neg = np.array(pos), np.sort(neg)
    auc = (np.searchsorted(neg, pos, "left") + np.searchsorted(neg, pos, "right")).mean() / 2 / len(neg)
    print(f"repeated-note detection from onset activation: AUC {auc:.2f} ({len(pos)} repeats, {len(neg)} holds)")


if __name__ == "__main__":
    main()
