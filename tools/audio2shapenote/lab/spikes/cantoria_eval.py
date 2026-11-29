"""New-singer test (gate G3): Cantoria (CC BY-NC 4.0, zenodo.org/records/5878677), never used for training.

Same setup as csd_eval.py, fixed before the first run: training data is the synthetic hymns plus all of the Choral
Singing Dataset (repeated 6 times); nobody gets timing or key; everybody is told mixed choir, four parts.
Answer key: each singer's pitch track from pYIN and CREPE. A 50 ms frame counts as sung only where both hear the same
semitone, as silent only where both hear nothing, and is ignored otherwise.
"""
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import csd_data as csd  # noqa: E402
import csd_eval as ev  # noqa: E402

d, lab, night = ev.d, ev.lab, ev.night
ROOT = lab.OUT / "datasets" / "cantoria"
STEP = 0.05
UNKNOWN, SILENT = -2, -1
PARTS = "SATB"


def unpack():
    target = ROOT / "x"
    if not target.exists():
        with zipfile.ZipFile(ROOT / "cantoria.zip") as z:
            names = [n for n in z.namelist() if (n.endswith("_Mix.wav") or n.endswith(".csv"))
                     and not n.startswith(("/", "__")) and ".." not in n.split("/")]
            z.extractall(target, names)
    return target


def answer_key(root, song, frames):
    """-> (4 x frames array of midi / SILENT / UNKNOWN, tuning offsets in semitones)."""
    key = np.full((4, frames), UNKNOWN)
    grid = (np.arange(frames) + 0.5) * STEP
    offsets = []
    for i, part in enumerate(PARTS):
        tracks = {}
        for kind in ("pyin", "crepe"):
            data = np.loadtxt(root / f"F0_{kind}" / f"Cantoria_{song}_{part}.csv", delimiter=",")
            at = np.clip(np.searchsorted(data[:, 0], grid), 0, len(data) - 1)
            f0, conf = data[at, 1], data[at, 2]
            voiced = (f0 > 0) if kind == "pyin" else (conf > 0.5) & (f0 > 0)
            with np.errstate(divide="ignore", invalid="ignore"):
                tracks[kind] = np.where(voiced, 69 + 12 * np.log2(np.maximum(f0, 1e-6) / 440), np.nan)
        a, b = tracks["pyin"], tracks["crepe"]
        agree = ~np.isnan(a) & ~np.isnan(b) & (np.round(a) == np.round(b))
        key[i, agree] = np.round(b[agree])
        key[i, np.isnan(a) & np.isnan(b)] = SILENT
        offsets += list(b[agree] - np.round(b[agree]))
    return key, offsets


def score(key, notes):
    """recall, precision, combined, any-part recall (percent) for [(part, start, end, midi)]."""
    frames = key.shape[1]
    held = [[set() for _ in range(frames)] for _ in range(4)]
    for part, start, end, midi in notes:
        for k in range(max(int(start / STEP + 0.5), 0), min(int(end / STEP + 0.5), frames)):
            held[part][k].add(midi)
    sung = right = claimed = correct = anywhere = 0
    for i in range(4):
        for k in range(frames):
            truth = key[i, k]
            if truth == UNKNOWN:
                continue
            claimed += len(held[i][k])
            if truth == SILENT:
                continue
            sung += 1
            hit = truth in held[i][k]
            right += hit
            correct += hit
            anywhere += any(truth in held[j][k] for j in range(4))
    recall, precision = 100 * right / max(sung, 1), 100 * correct / max(claimed, 1)
    both = 2 * recall * precision / (recall + precision) if recall + precision else 0
    return [recall, precision, both, 100 * anywhere / max(sung, 1)]


def main():
    started = time.time()
    root = unpack()
    songs = night.all_songs()
    base = {h["name"]: h["split"] for h in lab.fetch_hymns()}
    train_names = [n for n in songs if songs[n]["split"] == "dev" and n not in base]
    ranges = d.part_ranges(songs, train_names, "choir")

    def hymn(name, cond):
        s, clock, _ = night.arrangement(songs[name], cond)
        note, onset, times = d.activations(night.wav_for(songs[name], cond))
        edges = [clock(float(b)) for b in np.arange(0, float(s["bars"][-1]) + 1e-9, 0.5)]
        truth = [(i, clock(float(t)), clock(float(t + n)), m) for i, p in enumerate(s["parts"]) for t, n, m in p]
        return ev.labelled(note, onset, times, edges, s["fifths"], truth)

    synthetic = [hymn(n, c) for n in train_names for c in ("choir", "quartet", "rough")]
    sung = []
    for piece in csd.PIECES:
        truth = csd.truth(piece)
        for k in range(4):
            note, onset, times = d.activations(csd.quartet(piece, k))
            fifths = {"locus": 0, "nino": -2, "rossinyol": -1}[piece]  # the engine's estimates (csd_eval run)
            sung.append(ev.labelled(note, onset, times, list(np.arange(0, times[-1], ev.SLOT)), fifths, truth))
    net_synth, _ = ev.train(synthetic)
    net_real, _ = ev.train(synthetic + sung * 6)
    del synthetic, sung
    print(f"networks trained ({time.time() - started:.0f} s)", flush=True)

    rules = dict(d.ZERO)
    for _, extra in d.STEPS:
        rules.update(extra)
    rows, tuning = {}, []
    mixes = sorted((root / "Audio").glob("Cantoria_*_Mix.wav"))
    with tempfile.TemporaryDirectory(dir=d.CACHE) as tmp:
        tracer = night.Tracer(lab.ENGINE, Path(tmp) / "cache")
        for wav in mixes:
            song = wav.stem.split("_")[1]
            report, _ = tracer.run(wav, ["--separate", "off", "--ensemble", "mixed", "--voices", "4"], {}, Path(tmp))
            note, onset, times = d.activations(wav)
            edges = list(np.arange(0, times[-1], ev.SLOT))
            s = ev.labelled(note, onset, times, edges, report["sharps"], [])
            key, offsets = answer_key(root, song, int(times[-1] / STEP))
            tuning.append(float(np.median(offsets)))
            systems = {"current engine": night.final_notes(report),
                       "rules decoder": ev.decoded(d.decode(s["obs"], s["fifths"], ranges, rules), edges)}
            for label, net in (("network, synthetic only", net_synth), ("network, + other real singers", net_real)):
                prob = net(s["x"]).reshape(-1, ev.TOP, 4)
                systems[label] = ev.decoded(ev.viterbi(prob, s["cands"], s["fifths"], ev.WEIGHTS), edges)
            for label, got in systems.items():
                rows.setdefault(label, {})[song] = score(key, got)
            usable = 100 * np.mean(key != UNKNOWN)
            print(f"{song:5} usable frames {usable:3.0f}%  tuning {100 * tuning[-1]:+3.0f} cents  combined: "
                  + "  ".join(f"{rows[n][song][2]:.0f}" for n in systems), flush=True)

    print(f"\nCANTORIA, {len(mixes)} recordings, singers never trained on (mean %)")
    print(f"{'':32}{'recall':>8}{'precision':>11}{'combined':>10}{'any part':>10}{'beats current':>15}")
    now = rows["current engine"]
    for label, by_song in rows.items():
        mean = np.mean(list(by_song.values()), axis=0)
        wins = sum(by_song[s][2] > now[s][2] for s in by_song)
        print(f"{label:32}{mean[0]:8.1f}{mean[1]:11.1f}{mean[2]:10.1f}{mean[3]:10.1f}"
              + ("" if label == "current engine" else f"{wins:>9} of {len(by_song)}"))
    print(f"done in {time.time() - started:.0f} s")


if __name__ == "__main__":
    main()
