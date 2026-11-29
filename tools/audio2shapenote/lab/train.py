#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Unattended model search. Start it, leave it for hours, read one report. No AI involved.

    python3 train.py start --hours 6     # background service (or use the button in ui.py)
    python3 train.py status | stop
    python3 train.py listen FILE         # scores of one recording: current engine and best three models
    python3 train.py smoke               # few-minute check of every step

Each round trains the part model with random settings and scores it on real singers (Choral Singing Dataset, leave one
piece out), including a rest threshold so parts can go quiet. When time is up, the best settings are retrained and
tested ONCE on Cantoria (singers never used for choosing anything). Resumable. Output: lab/out/train/REPORT.md.
"""
import argparse
import datetime
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

LAB = Path(__file__).resolve().parent
OUT = LAB / "out" / "train"
UNIT = "shapenote-train"
VENV = LAB.parent / ".venv" / "bin" / "python"
THRESHOLDS = [0, 0.03, 0.06, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5]
SPACE = {"hidden": [64, 128, 192, 256], "real_share": [0.1, 0.2, 0.35, 0.5], "steps": [6000, 10000, 18000],
         "rate": [7e-4, 1.5e-3, 3e-3], "dropout": [0.0, 0.15, 0.3], "decay": [1e-5, 1e-4, 1e-3],
         "voices": [1, 2], "smooth": [0.01, 0.03, 0.08]}
FIRST = {"hidden": 128, "real_share": 0.35, "steps": 10000, "rate": 1.5e-3, "dropout": 0.15, "decay": 1e-5,
         "voices": 1, "smooth": 0.03}
KEYS = {"locus": 0, "nino": -2, "rossinyol": -1}  # the current engine's key estimates


def status(**kw):
    OUT.mkdir(parents=True, exist_ok=True)
    kw["updated"] = f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}"
    (OUT / "status.tmp").write_text(json.dumps(kw, indent=1))
    os.replace(OUT / "status.tmp", OUT / "status.json")
    print(kw["updated"], kw.get("phase"), kw.get("note", ""), flush=True)


def run(hours, smoke, listen=None):
    import numpy as np
    sys.path[:0] = [str(LAB / "spikes"), str(LAB)]
    import cantoria_eval as ct
    import curve_voice
    ev, csd, d, lab, night = ct.ev, ct.csd, ct.d, ct.lab, ct.night
    started = time.time()
    folder = OUT / "smoke" if smoke else OUT
    folder.mkdir(parents=True, exist_ok=True)
    if not listen:
        status(phase="preparing data (first time takes about 15 minutes)", done=False)

    songs = night.all_songs()
    base = {h["name"] for h in lab.fetch_hymns()}
    names = [n for n in songs if songs[n]["split"] == "dev" and n not in base][:8 if smoke else None]

    def hymn(name, cond, wav=None):
        s, clock, _ = night.arrangement(songs[name], cond)
        note, onset, times = d.activations(wav or night.wav_for(songs[name], cond))
        edges = [clock(float(b)) for b in np.arange(0, float(s["bars"][-1]) + 1e-9, 0.5)]
        truth = [(i, clock(float(t)), clock(float(t + n)), m) for i, p in enumerate(s["parts"]) for t, n, m in p]
        return ev.labelled(note, onset, times, edges, s["fifths"], truth)

    def stack(sets):
        return (np.concatenate([s["x"] for s in sets]), np.concatenate([s["y"] for s in sets]))

    synth = {1: stack([hymn(n, c) for n in names for c in ("choir", "quartet", "rough")])}
    other = stack([hymn(n, "quartet", curve_voice.stranger(songs[n], night, lab, d)) for n in names])
    synth[2] = tuple(np.concatenate([a, b]) for a, b in zip(synth[1], other))
    real = {}
    for piece in csd.PIECES:
        truth = csd.truth(piece)
        real[piece] = []
        for k in range(4):
            note, onset, times = d.activations(csd.quartet(piece, k))
            real[piece].append(ev.labelled(note, onset, times, list(np.arange(0, times[-1], ev.SLOT)), KEYS[piece], truth))

    def train(piece_out, c):
        rng = np.random.default_rng(c.get("seed", 0))
        sx, sy = synth[c["voices"]]
        rx, ry = stack([s for p, v in real.items() if p != piece_out for s in v])
        mean, std = sx.mean(axis=0), sx.std(axis=0) + 1e-6
        h = c["hidden"]
        sizes = [sx.shape[1], h, h, 4]
        p = [(rng.standard_normal((a, b)) * np.sqrt(2 / a)).astype(np.float32) for a, b in zip(sizes, sizes[1:])]
        p += [np.zeros(b, np.float32) for b in sizes[1:]]
        p[5] -= 2.5
        m, v = [np.zeros_like(q) for q in p], [np.zeros_like(q) for q in p]
        steps = 300 if smoke else c["steps"]
        n_real = int(512 * c["real_share"])
        for step in range(1, steps + 1):
            i, j = rng.integers(len(sx), size=512 - n_real), rng.integers(len(rx), size=n_real)
            a0 = ((np.concatenate([sx[i], rx[j]]) - mean) / std).astype(np.float32)
            y = np.concatenate([sy[i], ry[j]])
            keep = ((rng.random((512, h)) >= c["dropout"]) / (1 - c["dropout"])).astype(np.float32)
            a1 = np.maximum(a0 @ p[0] + p[3], 0) * keep
            a2 = np.maximum(a1 @ p[1] + p[4], 0)
            g = (1 / (1 + np.exp(-np.clip(a2 @ p[2] + p[5], -30, 30))) - y).astype(np.float32) / 512
            gw2, gb2 = a2.T @ g, g.sum(0)
            g = (g @ p[2].T) * (a2 > 0)
            gw1, gb1 = a1.T @ g, g.sum(0)
            g = (g @ p[1].T) * (a1 > 0)
            grads = [a0.T @ g, gw1, gw2, g.sum(0), gb1, gb2]
            lr = c["rate"] * 0.1 ** (step / steps)
            for k, grad in enumerate(grads):
                grad = grad.astype(np.float32) + c["decay"] * p[k]
                m[k] = 0.9 * m[k] + 0.1 * grad
                v[k] = 0.999 * v[k] + 0.001 * grad ** 2
                p[k] -= lr * (m[k] / (1 - 0.9 ** step)) / (np.sqrt(v[k] / (1 - 0.999 ** step)) + 1e-8)
        return {"mean": mean, "std": std, **{f"p{k}": q for k, q in enumerate(p)}}

    def predict(net, x):
        a = (x - net["mean"]) / net["std"]
        a = np.maximum(a @ net["p0"] + net["p3"], 0)
        a = np.maximum(a @ net["p1"] + net["p4"], 0)
        return 1 / (1 + np.exp(-np.clip(a @ net["p2"] + net["p5"], -30, 30)))

    def decode(prob, s, c):
        """-> {threshold: notes}; a part rests in a slot where its chosen pitch is less likely than the threshold."""
        prob = prob.reshape(-1, ev.TOP, 4)
        weights = {**ev.WEIGHTS, "move": c["smooth"], "leap": c["smooth"] * 10}
        path = ev.viterbi(prob, s["cands"], s["fifths"], weights)
        sure = np.array([[prob[k, list(s["cands"][k]).index(path[k, i]), i] for i in range(4)]
                         for k in range(len(path))])
        notes = ev.decoded(path, s["edges"])
        flat = sure.reshape(-1)
        return {t: [n for n, q in zip(notes, flat) if q >= t] for t in THRESHOLDS}

    log = folder / "trials.jsonl"
    trials = [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []
    if listen:  # no search: retrain the best three and write scores for one recording
        import listen as writer
        ranked = sorted(trials, key=lambda t: -t["score"])
        writer.render([train(None, t["config"]) for t in ranked[:3]], predict, decode, ranked, Path(listen), ct)
        return
    deadline = started + hours * 3600
    if not smoke and (OUT / "deadline").exists():
        deadline = float((OUT / "deadline").read_text())
    rng = random.Random(len(trials))
    failures = 0
    while True:
        if smoke and len(trials) >= 2 or not smoke and trials and time.time() > deadline:
            break
        best = max((t for t in trials), key=lambda t: t["score"], default=None)
        if not trials:
            c = dict(FIRST)
        elif len(trials) < 15 or rng.random() < 0.4:
            c = {k: rng.choice(v) for k, v in SPACE.items()}
        else:  # change two things in one of the best five
            c = dict(rng.choice(sorted(trials, key=lambda t: -t["score"])[:5])["config"])
            for k in rng.sample(list(SPACE), 2):
                c[k] = rng.choice(SPACE[k])
        c["seed"] = len(trials)
        status(phase="searching", done=False, rounds=len(trials), best=best and best["score"],
               ends=f"{datetime.datetime.fromtimestamp(deadline):%H:%M}", note=f"round {len(trials) + 1}")
        try:
            rows = {t: [] for t in THRESHOLDS}
            for piece in csd.PIECES:
                net = train(piece, c)
                for s in real[piece]:
                    for t, notes in decode(predict(net, s["x"]), s, c).items():
                        rows[t].append(ev.measures(s["truth"], notes)[:3] if notes else [0, 0, 0])
            means = {t: np.mean(v, axis=0) for t, v in rows.items()}
            t = max(means, key=lambda k: means[k][2])
            trial = {"config": c, "threshold": t, "recall": round(float(means[t][0]), 2),
                     "precision": round(float(means[t][1]), 2), "score": round(float(means[t][2]), 2),
                     "no_rest": round(float(means[0][2]), 2)}
            trials.append(trial)
            with log.open("a") as f:
                f.write(json.dumps(trial) + "\n")
            failures = 0
        except Exception:
            traceback.print_exc()
            failures += 1
            if failures >= 5:
                raise RuntimeError("five rounds in a row failed; see train.log")
        if shutil.disk_usage(OUT).free < 3e9:
            break

    ranked = sorted(trials, key=lambda t: -t["score"])
    status(phase="final test", done=False, rounds=len(trials), best=ranked[0]["score"])
    nets = [train(None, t["config"]) for t in ranked[:3]]
    np.savez(folder / "model.npz", **nets[0], threshold=ranked[0]["threshold"], smooth=ranked[0]["config"]["smooth"])
    final = {}
    if True:
        root = ct.unpack()
        with tempfile.TemporaryDirectory(dir=d.CACHE) as tmp:
            tracer = night.Tracer(lab.ENGINE, Path(tmp) / "cache")
            for wav in sorted((root / "Audio").glob("Cantoria_*_Mix.wav"))[:1 if smoke else None]:
                song = wav.stem.split("_")[1]
                report, _ = tracer.run(wav, ["--separate", "off", "--ensemble", "mixed", "--voices", "4"], {},
                                       Path(tmp))
                note, onset, times = d.activations(wav)
                s = ev.labelled(note, onset, times, list(np.arange(0, times[-1], ev.SLOT)), report["sharps"], [])
                key, _ = ct.answer_key(root, song, int(times[-1] / ct.STEP))
                probs = [predict(n, s["x"]) for n in nets]
                got = {"current engine": night.final_notes(report),
                       "best model": decode(probs[0], s, ranked[0]["config"])[ranked[0]["threshold"]],
                       "best three averaged": decode(sum(probs) / len(probs), s, ranked[0]["config"])[ranked[0]["threshold"]]}
                for name, notes in got.items():
                    final.setdefault(name, []).append(ct.score(key, notes))
    if smoke:
        final = {}  # a check must not peek at the held-out singers
    lines = [f"# Model search: finished {datetime.datetime.now():%Y-%m-%d %H:%M}", "",
             f"{len(trials)} rounds in {(time.time() - started) / 3600:.1f} h (this session).", ""]
    if final:
        base_score = np.mean(final["current engine"], axis=0)[2]
        lines += ["## The test that counts: Cantoria, new singers", "",
                  "| approach | notes found | notes correct | combined | vs current |", "|---|---:|---:|---:|---:|"]
        for name, v in final.items():
            r = np.mean(v, axis=0)
            lines.append(f"| {name} | {r[0]:.1f} | {r[1]:.1f} | {r[2]:.1f} | {r[2] - base_score:+.1f} |")
        gain = max(np.mean(v, axis=0)[2] for n, v in final.items() if n != "current engine") - base_score
        lines += ["", f"**Gate (+10 over current): {'PASSED' if gain >= 10 else 'not passed'} ({gain:+.1f}).**",
                  "Each rerun of this search looks at Cantoria again, which slowly weakens it as a test."]
    lines += ["", "## Best settings on the Choral Singing Dataset (used for choosing, so optimistic)", "",
              "| combined | without rests | found | correct | rest threshold | settings |", "|---:|---:|---:|---:|---:|---|"]
    lines += [f"| {t['score']} | {t['no_rest']} | {t['recall']} | {t['precision']} | {t['threshold']} | "
              + " ".join(f"{k}={v}" for k, v in t["config"].items() if k != "seed") + " |" for t in ranked[:8]]
    (folder / "REPORT.md").write_text("\n".join(lines) + "\n")
    status(phase="finished", done=True, rounds=len(trials), best=ranked[0]["score"], note="read REPORT.md")


def active():
    return subprocess.run(["systemctl", "--user", "is-active", "--quiet", UNIT]).returncode == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["start", "run", "smoke", "status", "stop", "listen"])
    ap.add_argument("file", nargs="?")
    ap.add_argument("--hours", type=float, default=6)
    ap.add_argument("--fresh", action="store_true", help="forget earlier rounds")
    a = ap.parse_args()
    if a.command == "status":
        print(f"service: {'running' if active() else 'not running'}")
        print((OUT / "status.json").read_text() if (OUT / "status.json").exists() else "never started")
        return 0
    if a.command == "listen":
        if not a.file or not (OUT / "trials.jsonl").exists():
            sys.exit("listen needs a recording, and a finished search")
        run(0, False, listen=Path(a.file).resolve())
        return 0
    if a.command == "stop":
        subprocess.run(["systemctl", "--user", "stop", UNIT])
        status(phase="stopped", done=False, note="start again to resume")
        return 0
    if a.command in ("start", "smoke"):
        if active():
            sys.exit("already running")
        for need in ("csd", "cantoria"):
            if not (LAB / "out" / "datasets" / need / f"{need}.zip").exists():
                sys.exit(f"missing dataset: out/datasets/{need}/{need}.zip")
        if not 0 < a.hours <= 24:
            sys.exit("hours must be between 0 and 24")
        OUT.mkdir(parents=True, exist_ok=True)
        if a.fresh:
            (OUT / "trials.jsonl").unlink(missing_ok=True)
        command = ["systemd-run", "--user", f"--unit={UNIT}", "--collect"]
        if a.command == "smoke":
            command += ["--wait"]
        command += [f"--property={x}" for x in (
            "MemoryMax=7G", "MemorySwapMax=1G", "CPUQuota=900%", "Nice=10", "OOMPolicy=stop", "Restart=on-failure",
            "RestartSec=30", "StartLimitIntervalSec=3600", "StartLimitBurst=4",
            f"StandardOutput=append:{OUT / 'train.log'}", f"StandardError=append:{OUT / 'train.log'}")]
        command += ["--setenv=OPENBLAS_NUM_THREADS=6", "systemd-inhibit", "--what=sleep:idle:handle-lid-switch",
                    "--who=shapenote", "--why=model search", str(VENV), str(LAB / "train.py"), "run",
                    "--hours", "0.001" if a.command == "smoke" else str(a.hours)]
        if a.command == "start":
            (OUT / "deadline").write_text(str(time.time() + a.hours * 3600))
        subprocess.run(["systemctl", "--user", "reset-failed", UNIT], capture_output=True)
        if a.command == "smoke":
            command.insert(command.index("systemd-inhibit"), "--setenv=SHAPENOTE_SMOKE=1")
        code = subprocess.run(command).returncode
        print("check failed; see out/train/train.log" if code else
              "check passed" if a.command == "smoke" else f"started for {a.hours} h; watch ui.py or `train.py status`")
        return code
    try:
        run(a.hours, bool(os.environ.get("SHAPENOTE_SMOKE")))
    except BaseException as e:
        status(phase="failed", done=False, note=f"{type(e).__name__}: {e}"[:300])
        raise
    finally:
        if shutil.which("notify-send") and not os.environ.get("SHAPENOTE_SMOKE"):
            state = json.loads((OUT / "status.json").read_text()).get("phase")
            subprocess.run(["notify-send", "Shape-note model search", state], capture_output=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
