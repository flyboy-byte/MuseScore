#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Shape-note lab: test the engine on this machine and leave a short report. No AI involved.

    python3 lab.py setup                   # once: fetch hymns (public domain), render them to audio
    python3 lab.py run [--quick] [--label "what changed"]
    python3 lab.py sweep onset=0.2,0.3,0.4 frame=0.1,0.2
    python3 lab.py baseline                # make the last run the one to beat
    python3 lab.py show CASE [MEASURE...]  # known answer next to engine output
    python3 lab.py score FILE              # judge any .musicxml / .mscz, or audio through MuseScore
    python3 lab.py selftest

Everything it writes goes in lab/out/ (not committed). Read lab/out/LATEST.md first.
"""
import argparse
import concurrent.futures
import datetime
import glob
import hashlib
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

LAB = Path(__file__).resolve().parent
ENGINE = LAB.parent
REPO = ENGINE.parents[1]
OUT = LAB / "out"
DATA, CACHE, RUNS = OUT / "data", OUT / "cache", OUT / "runs"
LEDGER, BASELINE = OUT / "ledger.jsonl", OUT / "baseline.json"
VENV = ENGINE / ".venv" / "bin" / "python"
SR = 22050
HYMN_URL = ("https://datasets-server.huggingface.co/rows?dataset=noahtye/openhymnal&config=default"
            "&split=train&offset={}&length=100")
# gospel-song composers of the shape-note book era
GOSPEL = re.compile(r"Showalter|Lowry|Doane|Kirkpatrick|Bliss|Sweney|Towner|Stebbins|C(?:harles|has\.)? ?H\.? Gabriel|"
                    r"Bradbury|Webster|Sankey|McGranahan|Excell|Fischer|Knapp|Stockton|Hudson|Ackley|Hoffman|"
                    r"Tillman|Unseld|Kieffer")
QUICK = 3  # hymns per split in --quick
KNOBS = {"onset", "frame", "min-ms", "legato", "grid"}

sys.path.insert(0, str(LAB))
import music  # noqa: E402

# metric -> (label, higher is better)
ACCURACY = [("part_f1", "right note, right part", True), ("pitch_f1", "right note, any part", True),
            ("frames", "time each part is correct", True), ("key_ok", "key right", True),
            ("meter_ok", "meter right", True), ("tempo_ok", "tempo right", True),
            ("parts_ok", "found all four parts", True), ("group_ok", "choir type right (mixed)", True)]
LOOKS = [("clash", "not a chord", False), ("off_key", "outside the key", False),
         ("big_leap", "leaps of a 6th+", False), ("all_parts", "all parts sounding", True),
         ("together", "parts start together", True)]


# ------------------------------------------------------------------ setup

def fetch_hymns():
    path = DATA / "hymns.json"
    if path.exists():
        return json.loads(path.read_text())
    rows, offset = [], 0
    while True:
        request = urllib.request.Request(HYMN_URL.format(offset), headers={"User-Agent": "shapenote-lab"})
        with urllib.request.urlopen(request, timeout=60) as r:
            page = json.load(r)["rows"]
        rows += [x["row"]["abc"] for x in page]
        offset += len(page)
        if len(page) < 100:
            break
    hymns = []
    for abc in rows:
        credit = " ".join(re.findall(r"^C:\s*(.*(?:Music|Setting).*)$", abc, re.M))
        if "Music" not in credit or not GOSPEL.search(credit[credit.find("Music"):]):
            continue
        try:
            ok = music.parse_abc(abc)
        except (KeyError, ValueError, TypeError, ZeroDivisionError):
            ok = None
        if ok:
            title = re.search(r"^T:\s*(.*)$", abc, re.M)[1]
            hymns.append({"name": re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"), "title": title, "abc": abc})
    if not hymns:
        sys.exit("no usable hymns in the download")
    hymns.sort(key=lambda h: hashlib.sha1(h["name"].encode()).hexdigest())  # stable shuffle
    for i, h in enumerate(hymns):
        h["split"] = "dev" if i % 2 == 0 else "holdout"
    DATA.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(hymns, indent=1))
    return hymns


# first three formants (Hz, width) of "ah", "eh", "ee", "oh", "oo"
VOWELS = [[(600, 90), (1040, 110), (2400, 200)], [(530, 80), (1840, 120), (2480, 200)],
          [(280, 60), (2250, 130), (2900, 200)], [(500, 80), (850, 100), (2500, 200)],
          [(320, 60), (800, 90), (2400, 200)]]


def render(score, seed, jitter=0.012, cents=6, room_level=0.35, noise=0.0015, clock=None, vowels=False):
    """Four synthetic singers with vowel-like colour, vibrato, loose starts and a small room."""
    import numpy as np
    rng = np.random.default_rng(seed)
    sec = 60 / score["bpm"]
    lead = 0.5
    clock = clock or (lambda beat: lead + beat * sec)  # quarter-note position -> seconds
    total = clock(float(score["bars"][-1])) + 1.5
    mix = np.zeros(int(total * SR))
    formants = VOWELS[0]
    for vi, part in enumerate(score["parts"]):
        detune = 2 ** (rng.uniform(-cents, cents) / 1200)
        level = (1.0, 0.8, 0.85, 0.95)[vi]
        for onset, length, midi in part:
            start = clock(float(onset)) + rng.normal(0, jitter)
            dur = max((clock(float(onset + length)) - clock(float(onset))) * 0.95, 0.08)
            if vowels:
                formants = VOWELS[rng.integers(len(VOWELS))]
            t = np.arange(int(SR * dur)) / SR
            f0 = 440 * 2 ** ((midi - 69) / 12) * detune
            vib = 1 + 0.004 * np.sin(2 * np.pi * rng.uniform(5, 6.2) * t + rng.uniform(0, 6)) * np.minimum(1, t / 0.25)
            phase = 2 * np.pi * np.cumsum(f0 * vib) / SR
            y = np.zeros_like(t)
            for h in range(1, 17):
                if h * f0 > SR / 2.2:
                    break
                gain = 0.25 + sum(np.exp(-0.5 * ((h * f0 - f) / w) ** 2) for f, w in formants)
                y += gain / h ** 1.1 * np.sin(h * phase)
            y *= level * np.minimum(1, t / 0.04) * np.minimum(1, np.maximum(0, dur - t) / 0.07)
            i = max(int(start * SR), 0)
            n = min(len(y), len(mix) - i)
            mix[i:i + n] += y[:n]
    tail = int(0.6 * SR)
    room = rng.standard_normal(tail) * np.exp(-np.arange(tail) / (0.12 * SR))
    room *= room_level / np.sqrt(np.sum(room ** 2))
    size = len(mix) + tail
    wet = np.fft.irfft(np.fft.rfft(mix, size) * np.fft.rfft(room, size), size)[:len(mix)]
    mix = mix + wet
    mix += rng.standard_normal(len(mix)) * np.abs(mix).max() * noise
    return 0.5 * mix / np.abs(mix).max()


def hymn_cases():
    cases = []
    for h in fetch_hymns():
        wav = DATA / "audio" / f"{h['name']}.wav"
        if not wav.exists():
            import soundfile as sf
            wav.parent.mkdir(parents=True, exist_ok=True)
            sf.write(wav, render(music.parse_abc(h["abc"]), int(hashlib.sha1(h["name"].encode()).hexdigest()[:8], 16)), SR)
        cases.append({"name": h["name"], "split": h["split"], "audio": wav, "abc": h["abc"], "args": ["--separate", "off"]})
    return cases


def real_cases():
    found = sorted(p for ext in ("mp3", "flac", "m4a", "ogg") for p in glob.glob(str(REPO / f"*.{ext}")))
    return [{"name": "real-" + re.sub(r"[^a-z0-9]+", "-", Path(p).stem.lower())[:40].strip("-"), "split": "real",
             "audio": Path(p), "abc": None, "args": []} for p in found]


# ------------------------------------------------------------------ running

def digest(*chunks):
    h = hashlib.sha1()
    for c in chunks:
        h.update(c if isinstance(c, bytes) else str(c).encode())
    return h.hexdigest()[:12]


def engine_hash():
    return digest(*[(ENGINE / f).read_bytes() for f in ("audio2shapenote.py", "separate.py")])


def transcribe(case, extra):
    """Run the engine once, or reuse the result if engine, audio and options are unchanged."""
    args = case["args"] + extra
    key = digest(engine_hash(), case["audio"].read_bytes(), json.dumps(args))
    folder = CACHE / key
    xml, report = folder / "out.musicxml", folder / "report.json"
    if not report.exists():
        folder.mkdir(parents=True, exist_ok=True)
        started = time.time()
        p = subprocess.run([sys.executable, str(ENGINE / "audio2shapenote.py"), str(case["audio"]), "-o", str(xml),
                            "--report", str(report), "-q", *args], capture_output=True, text=True, timeout=1800)
        (folder / "engine.log").write_text(f"exit {p.returncode}, {time.time() - started:.0f}s\n{p.stdout}{p.stderr}")
        if p.returncode:
            report.unlink(missing_ok=True)
            last = (p.stderr.strip().splitlines() or ["no message"])[-1]
            raise RuntimeError(f"engine exit {p.returncode}: {last[:160]} (log: {folder / 'engine.log'})")
    return folder


def timed_notes(case, report):
    """-> (truth, engine) as [(part, start s, end s, midi)] in audio time, plus the parsed truth."""
    import numpy as np
    from music21 import pitch
    score = music.parse_abc(case["abc"])
    sec = 60 / score["bpm"]
    truth = [(i, 0.5 + float(t) * sec, 0.5 + float(t + d) * sec, m)
             for i, part in enumerate(score["parts"]) for t, d, m in part]
    beats = np.array(report["beat_seconds"])
    index = np.arange(len(beats))
    slope = beats[-1] - beats[-2]

    def at(b):
        return float(np.interp(b, index, beats)) if b <= index[-1] else float(beats[-1] + (b - index[-1]) * slope)

    got = [(report["voices"].index(n["voice"]), at(n["beat"]), at(n["beat"] + n["beats"]),
            pitch.Pitch(n["pitch"]).midi) for n in report["notes"]]
    return truth, got, score


def evaluate(case, folder):
    report = json.loads((folder / "report.json").read_text())
    parts, fifths = music.parse_xml(folder / "out.musicxml")
    result = {"split": case["split"], "folder": folder.name, **music.plausibility(parts, fifths),
              "bpm": report["bpm"], "key": report["sharps"], "parts": len(report["voices"])}
    if case["abc"]:
        truth, got, score = timed_notes(case, report)
        result.update(music.accuracy(truth, got))
        result["parts_ok"] = 100.0 * (len(report["voices"]) == 4)
        result["group_ok"] = 100.0 * (report["ensemble"] == "mixed")
        result["key_ok"] = 100.0 * (report["sharps"] == score["fifths"])
        if score["meter"].endswith("/4"):
            result["meter_ok"] = 100.0 * (report["time_signature"] == score["meter"])
        ratio = report["bpm"] / score["bpm"]
        result["tempo_ok"] = 100.0 * (abs(ratio - 1) < 0.02)
        result["tempo_ratio"] = round(ratio, 3)
        bars = []
        for k, (a, b) in enumerate(zip(score["bars"], score["bars"][1:]), 1):
            lo, hi = 0.5 + float(a) * 60 / score["bpm"], 0.5 + float(b) * 60 / score["bpm"]
            t = [(p, max(s, lo), min(e, hi), m) for p, s, e, m in truth if s < hi and e > lo]
            if t:
                bars.append((music.accuracy(t, got)["frames"], k))
        result["worst_bars"] = [k for _, k in sorted(bars)[:3]]
    return result


def run_cases(cases, extra, jobs):
    results, failures = {}, {}
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        futures = {pool.submit(transcribe, c, extra): c for c in cases}
        for i, future in enumerate(concurrent.futures.as_completed(futures), 1):
            case = futures[future]
            try:
                results[case["name"]] = evaluate(case, future.result())
                status = "ok"
            except Exception as e:  # one bad case must not lose the rest of the run
                failures[case["name"]] = str(e)[:300]
                status = "FAILED"
            print(f"  [{i}/{len(cases)}] {case['name']}: {status}", file=sys.stderr, flush=True)
    return results, failures


def mean(results, split, metric, names=None):
    values = [r[metric] for n, r in results.items()
              if r["split"] == split and metric in r and (names is None or n in names)]
    return round(sum(values) / len(values), 1) if values else None


def ledger():
    return [json.loads(x) for x in LEDGER.read_text().splitlines()] if LEDGER.exists() else []


def table(run, base, prev):
    lines = []
    for split, title, metrics in (("dev", "Hymns, tuning set (known answers)", ACCURACY + LOOKS),
                                  ("holdout", "Hymns, held-out set (never tune on these)", ACCURACY[:3] + LOOKS[:1]),
                                  ("real", "Real recording (no answer key: looks only)", LOOKS)):
        names = {n for n, r in run["results"].items() if r["split"] == split}
        if not names:
            continue
        lines += ["", f"## {title}, {len(names)} case(s), all %", "",
                  "| measure | now | vs baseline | vs previous | want |", "|---|---:|---:|---:|---|"]
        for key, label, up in metrics:
            now = mean(run["results"], split, key)
            if now is None:
                continue
            cells = []
            for other in (base, prev):
                common = names & set(other["results"]) if other else set()
                a = mean(run["results"], split, key, common) if common else None
                b = mean(other["results"], split, key, common) if common else None
                if a is None or b is None:
                    cells.append("-")
                    continue
                d = round(a - b, 1)
                word = "same" if d == 0 else ("better" if (d > 0) == up else "WORSE")
                cells.append("same" if d == 0 else f"{d:+} {word}")
                if len(common) < len(names):
                    cells[-1] += f" ({len(common)} shared)"
            lines.append(f"| {label} | {now} | {cells[0]} | {cells[1]} | {'high' if up else 'low'} |")
    return lines


def write_latest(run):
    history = [r for r in ledger() if r["id"] != run["id"]]
    base = json.loads(BASELINE.read_text()) if BASELINE.exists() else None
    lines = [f"# Shape-note lab: run {run['id']}", "",
             f"Label: {run['label'] or '(none)'} · engine {run['engine']} · git {run['git']} · "
             f"options `{' '.join(run['args']) or 'default'}` · {run['seconds']} s",
             f"Baseline: {base['id'] + ' (' + (base['label'] or 'no label') + ')' if base else 'none set'}"]
    lines += table(run, base, history[-1] if history else None)
    worst = sorted((r["part_f1"], n) for n, r in run["results"].items() if r["split"] == "dev" and "part_f1" in r)[:3]
    if worst:
        lines += ["", "## Worst tuning-set cases", ""]
        for f1, name in worst:
            r = run["results"][name]
            lines.append(f"- {name}: {f1}% (tempo x{r['tempo_ratio']}) → `python3 lab.py show {name} "
                         f"{' '.join(map(str, r['worst_bars']))}`")
    if run["failures"]:
        lines += ["", "## FAILED", ""] + [f"- {n}: {m}" for n, m in run["failures"].items()]
    lines += ["", "Hymn audio is synthetic singers, so real-recording accuracy will be lower than these numbers.",
              "Outputs: `lab/out/cache/<folder>/`, folder per case in `lab/out/runs/" + run["id"] + ".json`."]
    text = "\n".join(lines) + "\n"
    (OUT / "LATEST.md").write_text(text)
    print(text)


def git_state():
    def git(*a):
        return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True).stdout.strip()
    return git("rev-parse", "--short", "HEAD") + ("+changes" if git("status", "--porcelain", "--", "tools") else "")


def pick_cases(quick, only):
    cases = hymn_cases()
    if quick:
        cases = [c for s in ("dev", "holdout") for c in [x for x in cases if x["split"] == s][:QUICK]]
    else:
        cases += real_cases()
    if only:
        cases = [c for c in hymn_cases() + real_cases() if any(o in c["name"] for o in only)]
    return cases


def cmd_run(a):
    cases = pick_cases(a.quick, a.case)
    if not cases:
        sys.exit("no matching cases")
    started = time.time()
    extra = a.engine_args.split() if a.engine_args else []
    results, failures = run_cases(cases, extra, a.jobs)
    run = {"id": datetime.datetime.now().strftime("%Y%m%d-%H%M%S"), "label": a.label, "engine": engine_hash(),
           "git": git_state(), "args": extra, "seconds": round(time.time() - started), "results": results,
           "failures": failures}
    RUNS.mkdir(parents=True, exist_ok=True)
    (RUNS / f"{run['id']}.json").write_text(json.dumps(run, indent=1))
    write_latest(run)
    with LEDGER.open("a") as f:
        f.write(json.dumps(run) + "\n")
    return 1 if failures else 0


def cmd_baseline(a):
    runs = ledger()
    chosen = [r for r in runs if a.run in (None, r["id"])]
    if not chosen:
        sys.exit("no such run")
    BASELINE.write_text(json.dumps(chosen[-1]))
    print(f"baseline = {chosen[-1]['id']} ({chosen[-1]['label'] or 'no label'}, {len(chosen[-1]['results'])} cases)")


def cmd_sweep(a):
    grid = {}
    for item in a.knob:
        name, _, values = item.partition("=")
        if name not in KNOBS or not values:
            sys.exit(f"knobs: {', '.join(sorted(KNOBS))}; write them like onset=0.2,0.3")
        grid[name] = values.split(",")
    cases = hymn_cases()
    dev = [c for c in cases if c["split"] == "dev"]
    rows = []
    for combo in [()] + list(itertools.product(*grid.values())):
        extra = [x for k, v in zip(grid, combo) for x in (f"--{k}", v)]
        print(f"options: {' '.join(extra) or 'default'}", file=sys.stderr)
        results, failures = run_cases(dev, extra, a.jobs)
        if failures:
            print(f"  skipped, {len(failures)} failed: {next(iter(failures.values()))}", file=sys.stderr)
            continue
        rows.append((mean(results, "dev", "part_f1"), mean(results, "dev", "clash"), extra))
    if not rows or rows[0][2]:
        sys.exit("the default options failed; nothing to compare against")
    default = rows[0]
    rows.sort(key=lambda r: (-r[0], r[1]))
    lines = [f"# Sweep {datetime.date.today()} · engine {engine_hash()} · {len(dev)} tuning hymns", "",
             "| options | right note+part % | not a chord % |", "|---|---:|---:|"]
    lines += [f"| {' '.join(e) or 'default'} | {f} | {c} |" for f, c, e in rows[:10]]
    best = rows[0]
    if best[2]:
        hold = [c for c in cases if c["split"] == "holdout"]
        d, b = run_cases(hold, [], a.jobs)[0], run_cases(hold, best[2], a.jobs)[0]
        lines += ["", f"Held-out check of the winner `{' '.join(best[2])}`: right note+part "
                      f"{mean(b, 'holdout', 'part_f1')}% vs default {mean(d, 'holdout', 'part_f1')}% "
                      f"(tuning set: {best[0]}% vs {default[0]}%).",
                  "Adopt it only if the held-out set improves too, then confirm on the real recording with "
                  f"`python3 lab.py run --engine-args \"{' '.join(best[2])}\"`."]
    else:
        lines += ["", "Nothing beat the default options."]
    text = "\n".join(lines) + "\n"
    OUT.mkdir(exist_ok=True)
    (OUT / "SWEEP.md").write_text(text)
    print(text)


# ------------------------------------------------------------------ looking closer

def cmd_show(a):
    from music21 import pitch
    runs = ledger()
    found = [(r, n) for r in reversed(runs) for n in r["results"] if n == a.name]
    if not found:
        sys.exit("that case is not in any run yet")
    result = found[0][0]["results"][a.name]
    case = next(c for c in hymn_cases() + real_cases() if c["name"] == a.name)
    folder = CACHE / result["folder"]
    print(f"{a.name} · run {found[0][0]['id']} · {folder / 'out.musicxml'}")
    if not case["abc"]:
        print(json.dumps(result))
        return
    report = json.loads((folder / "report.json").read_text())
    truth, got, score = timed_notes(case, report)
    sec = 60 / score["bpm"]
    print(f"truth: {score['meter']} {score['bpm']} bpm, {score['fifths']} sharps · engine: "
          f"{report['time_signature']} {report['bpm']} bpm, {report['sharps']} sharps")
    for k in a.measure or result.get("worst_bars", [1]):
        if not 1 <= k < len(score["bars"]):
            continue
        lo, hi = (0.5 + float(score["bars"][k - 1]) * sec, 0.5 + float(score["bars"][k]) * sec)
        print(f"\nmeasure {k} ({lo:.2f}-{hi:.2f} s) as pitch@beats-into-measure")
        for part, label in enumerate(["top", "2nd", "3rd", "bass"]):
            for who, notes in (("truth ", truth), ("engine", got)):
                row = [f"{pitch.Pitch(midi=m).nameWithOctave}@{max(s - lo, 0) / sec:.1f}"
                       for p, s, e, m in sorted(notes, key=lambda n: n[1]) if p == part and s < hi - 0.1 and e > lo + 0.1]
                print(f"  {label:4} {who}: {' '.join(row) or '-'}")


def musescore():
    found = os.environ.get("MSCORE") or next(iter(sorted(
        glob.glob(str(Path.home() / "Applications" / "MuseScore-Studio-5*.AppImage")), reverse=True)), None)
    if not found:
        sys.exit("MuseScore not found; set MSCORE to the app or AppImage")
    return found


def cmd_score(a):
    path = Path(a.file).resolve()
    with tempfile.TemporaryDirectory() as d:
        if path.suffix.lower() not in (".musicxml", ".xml"):
            target = Path(d) / "converted.musicxml"
            # the release AppImage ships only the X11 backend: use the desktop's, or a virtual one
            command, env = [musescore(), "-o", str(target), str(path)], dict(os.environ)
            if not env.get("DISPLAY"):
                if shutil.which("xvfb-run"):
                    command = ["xvfb-run", "-a", *command]
                else:  # a locally built app has the offscreen backend
                    env.update(QT_QPA_PLATFORM="offscreen", MU_QT_QPA_PLATFORM="offscreen")
            p = subprocess.run(command, env=env, capture_output=True, text=True, timeout=1900)
            if not target.exists():
                sys.exit(f"MuseScore did not convert it (exit {p.returncode}):\n{p.stderr[-1500:]}")
            path = target
        parts, fifths = music.parse_xml(path)
    values = music.plausibility(parts, fifths)
    print(f"{Path(a.file).name}: {len(parts)} parts, {sum(map(len, parts))} notes, {fifths} sharps")
    for key, label, up in LOOKS:
        print(f"  {label:22} {values[key]:5}%  (want {'high' if up else 'low'})")
    reference = [music.parse_abc(h["abc"]) for h in fetch_hymns()]
    typical = [music.plausibility(s["parts"], s["fifths"]) for s in reference]
    print("  real hymns average: " + ", ".join(
        f"{label} {sum(t[key] for t in typical) / len(typical):.1f}%" for key, label, _ in LOOKS))


def cmd_selftest(a):
    cases = hymn_cases()
    for case in cases:
        s = music.parse_abc(case["abc"])
        notes = [(i, float(t), float(t + d), m) for i, p in enumerate(s["parts"]) for t, d, m in p]
        got = music.accuracy(notes, notes)
        assert min(got.values()) == 100.0, (case["name"], got)
        shifted = [(p, x, y, m + 1) for p, x, y, m in notes]
        assert music.accuracy(notes, shifted)["pitch_f1"] < 20, case["name"]
    assert music.is_chord({0, 4, 7}) and music.is_chord({7, 11, 2, 5}) and not music.is_chord({0, 1, 7})
    print(f"selftest ok ({len(cases)} hymns)")


def main():
    if VENV.exists() and Path(sys.prefix).resolve() != VENV.parents[1].resolve():
        os.execv(VENV, [str(VENV), *sys.argv])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("setup")
    r = sub.add_parser("run")
    r.add_argument("--quick", action="store_true", help=f"{QUICK} hymns per set, no real recording")
    r.add_argument("--case", action="append", help="only cases whose name contains this")
    r.add_argument("--label", default="")
    r.add_argument("--engine-args", default="", help='e.g. "--onset 0.4"')
    r.add_argument("--jobs", type=int, default=3)
    s = sub.add_parser("sweep")
    s.add_argument("knob", nargs="+")
    s.add_argument("--jobs", type=int, default=3)
    b = sub.add_parser("baseline")
    b.add_argument("run", nargs="?")
    w = sub.add_parser("show")
    w.add_argument("name")
    w.add_argument("measure", nargs="*", type=int)
    c = sub.add_parser("score")
    c.add_argument("file")
    sub.add_parser("selftest")
    a = ap.parse_args()
    if a.command == "setup":
        cases = hymn_cases()
        print(f"{len(cases)} hymns ready in {DATA}; real recordings found: {len(real_cases())}")
        return 0
    return {"run": cmd_run, "sweep": cmd_sweep, "baseline": cmd_baseline, "show": cmd_show, "score": cmd_score,
            "selftest": cmd_selftest}[a.command](a)


if __name__ == "__main__":
    sys.exit(main())
