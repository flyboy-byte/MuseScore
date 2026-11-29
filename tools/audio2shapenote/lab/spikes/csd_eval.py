"""Current engine, rules decoder and trained network on REAL singers (Choral Singing Dataset quartet mixes).

Nobody is given timing or key: the decoders use fixed 0.2 s slots and the current engine's own key estimate.
Everybody is told: mixed choir, four parts. The network trained "with real singing" never sees the piece it is
tested on (leave one piece out), but it is the same sixteen singers.
"""
import ast
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import csd_data as csd  # noqa: E402
import decode as d  # noqa: E402
from decode import lab, music, night  # noqa: E402

TOP, SLOT = 12, 0.2
OFFSETS = [-24, -19, -12, -7, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 7, 12, 19, 24]
WEIGHTS = dict(clash=1.0, offkey=0.4, move=0.03, leap=0.3)


def borrow(file, *names):
    """Take functions from a spike script without running the script."""
    source = (HERE / file).read_text()
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            exec(ast.get_source_segment(source, node), globals())


borrow("learn.py", "features", "slot_onsets", "viterbi")
borrow("curve.py", "train")


def labelled(note, onset, times, edges, fifths, truth):
    obs = d.slot_obs(note, times, edges)
    x, cands = features(obs, slot_onsets(onset, times, edges), fifths)  # noqa: F821
    y = np.zeros((len(obs), TOP, 4), np.float32)
    mids = (np.asarray(edges[:-1]) + np.asarray(edges[1:])) / 2
    for part, s, e, m in truth:
        for k in np.nonzero((mids >= s) & (mids < e))[0]:
            y[k, :, part] = np.maximum(y[k, :, part], cands[k] == m)
    return {"obs": obs, "x": x, "y": y.reshape(-1, 4), "cands": cands, "edges": edges, "fifths": fifths,
            "truth": truth}


def measures(truth, got, step=0.05):
    """recall: share of true part-time at the right pitch. precision: share of the system's part-time that is
    right. Both only between the first and last true note."""
    lo, hi = min(s for _, s, _, _ in truth), max(e for _, _, e, _ in truth)
    clip = [(p, max(s, lo), min(e, hi), m) for p, s, e, m in got if s < hi and e > lo]
    recall = music.accuracy(truth, clip, step=step)["frames"]
    precision = music.accuracy(clip, truth, step=step)["frames"]
    both = 2 * recall * precision / (recall + precision) if recall + precision else 0
    anypart = music.accuracy([(0, s, e, m) for _, s, e, m in truth], [(0, s, e, m) for _, s, e, m in clip],
                             step=step)["frames"]
    return [recall, precision, both, anypart]


def decoded(path, edges):
    return [(p, edges[k], edges[k + 1], int(path[k, p])) for k in range(len(path)) for p in range(4)]


def main():
    started = time.time()
    songs = night.all_songs()
    base = {h["name"]: h["split"] for h in lab.fetch_hymns()}
    train_names = [n for n in songs if songs[n]["split"] == "dev" and n not in base]
    ranges = d.part_ranges(songs, train_names, "choir")

    def hymn(name, cond):
        score, clock, _ = night.arrangement(songs[name], cond)
        note, onset, times = d.activations(night.wav_for(songs[name], cond))
        edges = [clock(float(b)) for b in np.arange(0, float(score["bars"][-1]) + 1e-9, 0.5)]
        truth = [(i, clock(float(t)), clock(float(t + n)), m) for i, p in enumerate(score["parts"]) for t, n, m in p]
        return labelled(note, onset, times, edges, score["fifths"], truth)

    synthetic = [hymn(n, c) for n in train_names for c in ("choir", "quartet", "rough")]
    print(f"synthetic training data ready ({time.time() - started:.0f} s)", flush=True)
    net_synth, _ = train(synthetic)  # noqa: F821

    real = {}
    with tempfile.TemporaryDirectory(dir=d.CACHE) as tmp:
        tracer = night.Tracer(lab.ENGINE, Path(tmp) / "cache")
        for piece in csd.PIECES:
            truth = csd.truth(piece)
            for k in range(4):
                wav = csd.quartet(piece, k)
                report, _ = tracer.run(wav, ["--separate", "off", "--ensemble", "mixed", "--voices", "4"], {},
                                       Path(tmp))
                note, onset, times = d.activations(wav)
                edges = list(np.arange(0, times[-1], SLOT))
                s = labelled(note, onset, times, edges, report["sharps"], truth)
                s["current"] = night.final_notes(report)
                real[piece, k] = s
    print(f"real mixes ready ({time.time() - started:.0f} s); keys estimated: "
          + str({p: sorted({real[p, k]['fifths'] for k in range(4)}) for p in csd.PIECES}), flush=True)

    rules = dict(d.ZERO)
    for _, extra in d.STEPS:
        rules.update(extra)
    rows = {}
    for piece in csd.PIECES:
        others = [real[p, k] for p, k in real if p != piece]
        net_real, _ = train(synthetic + others * 6)  # noqa: F821  real data is small, so repeat it
        for k in range(4):
            s = real[piece, k]
            systems = {"current engine": s["current"]}
            systems["rules decoder"] = decoded(d.decode(s["obs"], s["fifths"], ranges, rules), s["edges"])
            for label, net in (("network, synthetic only", net_synth), ("network, + real singing", net_real)):
                prob = net(s["x"]).reshape(-1, TOP, 4)
                systems[label] = decoded(viterbi(prob, s["cands"], s["fifths"], WEIGHTS), s["edges"])  # noqa: F821
            for label, got in systems.items():
                rows.setdefault((label, piece), []).append(measures(s["truth"], got))
        print(f"tested {piece} ({time.time() - started:.0f} s)", flush=True)

    print("\nREAL SINGERS, 12 quartet mixes (mean %)")
    print(f"{'':26}{'recall':>8}{'precision':>11}{'combined':>10}{'any part':>10}   combined by piece")
    for label in ("current engine", "rules decoder", "network, synthetic only", "network, + real singing"):
        every = np.mean([r for (n, _), v in rows.items() if n == label for r in v], axis=0)
        by = "  ".join(f"{p} {np.mean([r[2] for r in rows[label, p]]):.0f}" for p in csd.PIECES)
        print(f"{label:26}{every[0]:8.1f}{every[1]:11.1f}{every[2]:10.1f}{every[3]:10.1f}   {by}")

    print("\nSYNTHETIC held-out hymns as printed (mixed voices), timing and key given to the decoders only")
    table = {}
    with tempfile.TemporaryDirectory(dir=d.CACHE) as tmp:
        tracer = night.Tracer(lab.ENGINE, Path(tmp) / "cache")
        for name in (n for n, split in base.items() if split == "holdout"):
            s = hymn(name, "choir")
            report, _ = tracer.run(night.wav_for(songs[name], "choir"),
                                   ["--separate", "off", "--ensemble", "mixed", "--voices", "4"], {}, Path(tmp))
            systems = {"current engine": night.final_notes(report),
                       "rules decoder": decoded(d.decode(s["obs"], s["fifths"], ranges, rules), s["edges"]),
                       "network, synthetic only": decoded(viterbi(  # noqa: F821
                           net_synth(s["x"]).reshape(-1, TOP, 4), s["cands"], s["fifths"], WEIGHTS), s["edges"])}
            for label, got in systems.items():
                table.setdefault(label, []).append(measures(s["truth"], got))
    for label, v in table.items():
        r = np.mean(v, axis=0)
        print(f"{label:26}{r[0]:8.1f}{r[1]:11.1f}{r[2]:10.1f}{r[3]:10.1f}")
    print(f"done in {time.time() - started:.0f} s")


if __name__ == "__main__":
    main()
