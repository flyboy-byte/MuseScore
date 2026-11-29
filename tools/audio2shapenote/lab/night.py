#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Overnight test-and-tune run: hundreds of songs, capped memory and CPU, resumable. No AI involved.

    python3 night.py faulttest             # prove the crash/hang/memory handling on this machine
    python3 night.py start --hours 9       # run in the background (systemd user service)
    python3 ui.py                          # the same controls in a browser page
    python3 night.py status                # progress, cheap to read
    python3 night.py stop                  # stop; `start` again resumes where it was
    python3 night.py report                # rebuild NIGHT.md from the results so far

Order of work, so that stopping early still leaves complete data:
  1 baseline   every song x 3 conditions x (engine decides | choir type and 4 parts given)
  2 one-knob   each setting changed alone
  3 search     random and mutated combinations until the time budget is nearly spent
  4 confirm    best candidates on all tuning songs, then held-out songs, then the real recording
Results: lab/out/night/<name>/ (NIGHT.md, results.jsonl, status.json, night.log).
"""
import argparse
import collections
import datetime
import fcntl
import hashlib
import json
import math
import os
import queue
import random
import re
import resource
import select
import shutil
import signal
import statistics
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))
import lab  # noqa: E402
import music  # noqa: E402

NIGHT = lab.OUT / "night"
UNIT = "shapenote-night"
CONDITIONS = ["choir", "quartet", "rough"]
SCREEN_CONDITIONS = ["quartet", "rough"]  # the target is a men's quartet
STAGES = ["detected", "merged", "slivers", "silence", "overtones", "range", "final"]

# name -> (default, other values to try). CLI options first, then constants inside the engine.
KNOBS = {
    "onset": (0.3, [0.15, 0.2, 0.25, 0.4, 0.5]), "frame": (0.2, [0.1, 0.15, 0.3]),
    "min-ms": (110.0, [60, 85, 150]), "legato": (1.0, [0, 0.5, 2]), "grid": (2, [4]),
    "merge_fragments.gap": (0.16, [0.06, 0.1, 0.25]), "merge_fragments.tol": (0.07, [0.03, 0.12]),
    "drop_slivers.min_len": (0.15, [0.08, 0.11, 0.22]), "drop_slivers.min_amp": (0.4, [0.2, 0.3, 0.5]),
    "drop_silent.floor_db": (50.0, [40, 60]),
    "remove_harmonics.min_lead": (0.12, [0.05, 0.2]), "remove_harmonics.tol": (0.06, [0.03, 0.1]),
}
LIMITS = {"MemoryHigh": "4G", "MemoryMax": "5G", "MemorySwapMax": "1G", "CPUQuota": "900%", "TasksMax": "600",
          "Nice": "10", "OOMPolicy": "continue", "Restart": "on-failure", "RestartSec": "30",
          "RestartPreventExitStatus": "3"}
STOP = threading.Event()


def log(message):
    print(f"{datetime.datetime.now():%m-%d %H:%M:%S} {message}", flush=True)


def write_atomic(path, text):
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


# ====================================================================== songs

def all_songs():
    """Every four-voice hymn in the collection. Split is fixed by name; the lab's songs keep their split."""
    path = lab.DATA / "hymns-all.json"
    if not path.exists():
        rows, offset = [], 0
        while True:
            for attempt in range(4):
                try:
                    request = urllib.request.Request(lab.HYMN_URL.format(offset),
                                                     headers={"User-Agent": "shapenote-lab"})
                    with urllib.request.urlopen(request, timeout=60) as r:
                        page = json.load(r)["rows"]
                    break
                except Exception as e:
                    if attempt == 3:
                        raise
                    log(f"download failed ({e}); retrying")
                    time.sleep(10 * (attempt + 1))
            rows += [x["row"]["abc"] for x in page]
            offset += len(page)
            if len(page) < 100:
                break
        known = {h["name"]: h["split"] for h in lab.fetch_hymns()}
        songs, seen = [], collections.Counter()
        for abc in rows:
            try:
                score = music.parse_abc(abc)
                if not score or not 5 < float(score["bars"][-1]) * 60 / score["bpm"] < 240:
                    continue
                title = re.search(r"^T:\s*(.*)$", abc, re.M)[1]
            except Exception:
                continue
            name = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "untitled"
            seen[name] += 1
            if seen[name] > 1:
                name = f"{name}-{seen[name]}"
            split = known.get(name) or ("dev" if hashlib.sha1(name.encode()).digest()[0] % 2 == 0 else "holdout")
            songs.append({"name": name, "split": split, "abc": abc})
        if len(songs) < 40:
            raise RuntimeError(f"only {len(songs)} usable songs downloaded")
        lab.DATA.mkdir(parents=True, exist_ok=True)
        write_atomic(path, json.dumps(songs))
    return {s["name"]: s for s in json.loads(path.read_text())}


def arrangement(song, condition):
    """-> (score as it will be sung, quarter-note position -> seconds, render options)."""
    score = music.parse_abc(song["abc"])
    if condition != "choir":  # men's quartet: alto becomes tenor, melody drops an octave to lead
        soprano, alto, tenor, bass = score["parts"]
        score["parts"] = [alto, [[t, d, m - 12] for t, d, m in soprano], tenor, bass]
    sec = 60 / score["bpm"]
    options = {}
    if condition == "rough":
        rng = random.Random(song["name"])
        phase, period = rng.uniform(0, 6.3), rng.uniform(24, 64)

        def clock(beat):  # tempo wanders +-3%
            swing = math.cos(phase) - math.cos(2 * math.pi * beat / period + phase)
            return 0.5 + sec * (beat + 0.03 * period / (2 * math.pi) * swing)

        options = {"jitter": 0.03, "cents": 18, "room_level": 0.6, "noise": 0.004, "vowels": True}
    else:
        def clock(beat):
            return 0.5 + beat * sec
    return score, clock, options


def wav_for(song, condition):
    path = lab.DATA / "night-audio" / f"{song['name']}.{condition}.wav"
    if not path.exists():
        import soundfile as sf
        score, clock, options = arrangement(song, condition)
        seed = int(hashlib.sha1(f"{song['name']}.{condition}".encode()).hexdigest()[:8], 16)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.stem}.{os.getpid()}.tmp.wav")
        sf.write(tmp, lab.render(score, seed, clock=clock, **options), lab.SR)
        os.replace(tmp, path)
    return path


# ====================================================================== worker (one long-lived process)

class Tracer:
    """Runs the engine unchanged apart from knob overrides, keeping the notes after each stage."""

    def __init__(self, engine_dir, cache):
        sys.path.insert(0, str(engine_dir))
        import numpy as np
        import onnxruntime as ort
        original = ort.InferenceSession

        def session(path, sess_options=None, *a, **k):
            if sess_options is None:
                sess_options = ort.SessionOptions()
                sess_options.intra_op_num_threads = 2
            return original(path, sess_options, *a, **k)

        ort.InferenceSession = session
        import audio2shapenote as engine
        import basic_pitch.inference as inference
        import separate
        self.engine, self.cache, self.stages, self.knobs, self.audio = engine, cache, {}, {}, None
        cache.mkdir(parents=True, exist_ok=True)

        # the neural model's output depends only on the audio, so every setting can share it
        run_inference = inference.run_inference

        def cached_inference(audio_path, *a, **k):
            if self.audio is None or Path(audio_path) != self.audio:
                return run_inference(audio_path, *a, **k)
            file = cache / f"{self.audio.stem}.npz"
            if file.exists():
                try:
                    with np.load(file) as z:
                        return {key: z[key] for key in z.files}
                except Exception:
                    file.unlink(missing_ok=True)
            result = run_inference(audio_path, *a, **k)
            if shutil.disk_usage(cache).free > 15e9:
                tmp = cache / f"{self.audio.stem}.{os.getpid()}.tmp.npz"
                np.savez(tmp, **result)
                os.replace(tmp, file)
            return result

        inference.run_inference = cached_inference

        separate_vocals = separate.separate_vocals

        def cached_vocals(audio_path, *a, **k):
            file = cache / f"vocals-{hashlib.sha1(Path(audio_path).read_bytes()).hexdigest()[:12]}.npz"
            if file.exists():
                with np.load(file) as z:
                    return z["voc"], int(z["sr"])
            voc, sr = separate_vocals(audio_path, *a, **k)
            tmp = file.with_name(f"{file.stem}.{os.getpid()}.tmp.npz")
            np.savez(tmp, voc=voc, sr=sr)
            os.replace(tmp, file)
            return voc, sr

        separate.separate_vocals = cached_vocals

        def wrap(name, stage=None):
            function = getattr(engine, name)

            def wrapped(*a, **k):
                prefix = name + "."
                k.update({key[len(prefix):]: v for key, v in self.knobs.items() if key.startswith(prefix)})
                result = function(*a, **k)
                if name == "quantise":
                    self.stages["range"] = [e[:3] for e in a[0]]
                elif name == "detect_ensemble":
                    self.stages["median_pitch"] = statistics.median(
                        [e[2] for e in a[0] for _ in range(max(1, int((e[1] - e[0]) * 10)))]) if a[0] else None
                elif stage and (name != "remove_harmonics" or "ceiling" in k):
                    self.stages[stage] = [e[:3] for e in result]
                return result

            setattr(engine, name, wrapped)

        for name, stage in (("transcribe", "detected"), ("merge_fragments", "merged"), ("drop_slivers", "slivers"),
                            ("drop_silent", "silence"), ("remove_harmonics", "overtones"), ("quantise", None),
                            ("detect_ensemble", None)):
            wrap(name, stage)

    def run(self, audio, args, knobs, folder):
        self.stages, self.knobs, self.audio = {}, knobs, Path(audio)
        options = [x for key, v in knobs.items() if "." not in key for x in (f"--{key}", str(v))]
        report = folder / f"{os.getpid()}.json"
        report.unlink(missing_ok=True)
        code = self.engine.main([str(audio), "-o", str(folder / f"{os.getpid()}.musicxml"), "--report", str(report),
                                 "-q", *args, *options])
        if code:
            raise RuntimeError(f"engine exit {code}" + (" (no notes found)" if code == 3 else ""))
        return json.loads(report.read_text()), self.stages


def midi_of(name):
    m = re.match(r"([A-G])([#\-]*)(-?\d+)$", name)
    return 12 * (int(m[3]) + 1) + music.STEP[m[1]] + m[2].count("#") - m[2].count("-")


def report_parts(report):
    parts = [[] for _ in report["voices"]]
    for n in report["notes"]:
        parts[report["voices"].index(n["voice"])].append([n["beat"], n["beats"], midi_of(n["pitch"])])
    return [sorted(p) for p in parts]


def final_notes(report):
    """Engine notes as [(part, start s, end s, midi)]."""
    beats = report["beat_seconds"]

    def at(b):
        i = min(max(int(b), 0), len(beats) - 2)
        return beats[i] + (b - i) * (beats[i + 1] - beats[i])

    return [(report["voices"].index(n["voice"]), at(n["beat"]), at(n["beat"] + n["beats"]), midi_of(n["pitch"]))
            for n in report["notes"]]


def funnel(truth, events, step=0.05):
    """How much of the truth the notes at one stage still carry. events: [(start, end, midi)]."""
    def frames(s, e):
        return range(int(s / step + 0.5), int(e / step + 0.5))

    got, want = collections.defaultdict(set), collections.defaultdict(set)
    onsets = collections.defaultdict(list)
    for s, e, midi in events:
        got[midi].update(frames(s, e))
        onsets[midi].append(s)
    covered, total = [0] * 4, [0] * 4
    started = 0
    for part, s, e, midi in truth:
        want[midi].update(frames(s, e))
        total[part] += len(frames(s, e))
        covered[part] += len(got[midi].intersection(frames(s, e)))
        started += any(abs(o - s) <= 0.12 for o in onsets[midi])
    useful = sum(len(f & want[m]) for m, f in got.items())
    heard = sum(len(f) for f in got.values())

    def pct(x, y):
        return round(100 * x / y, 1) if y else 0.0

    return {"covered": pct(sum(covered), sum(total)), "onsets": pct(started, len(truth)),
            "precise": pct(useful, heard), "parts": [pct(c, t) for c, t in zip(covered, total)]}


def measure_job(tracer, job, songs, folder):
    args = []
    if job["mode"] == "forced":
        args = ["--ensemble", "mixed" if job["cond"] == "choir" else "male", "--voices", "4"]
    if job["cond"] == "real":
        report, stages = tracer.run(job["audio"], args, job["knobs"], folder)
    elif job["cond"] == "singers":  # real singers, mixed choir, a cappella
        report, stages = tracer.run(job["audio"], ["--separate", "off", "--ensemble", "mixed", "--voices", "4"],
                                    job["knobs"], folder)
    else:
        audio = wav_for(songs[job["song"]], job["cond"])
        report, stages = tracer.run(audio, ["--separate", "off", *args], job["knobs"], folder)
    result = {**music.plausibility(report_parts(report), report["sharps"]), "notes": len(report["notes"]),
              "bpm": report["bpm"], "sharps": report["sharps"], "meter": report["time_signature"],
              "ensemble": report["ensemble"], "voices": len(report["voices"]),
              "median_pitch": stages.get("median_pitch"), "tempo_model": report["tempo_model"]}
    if job["cond"] == "real":
        return result
    if job["cond"] == "singers":
        result.update(singer_scores(json.loads(Path(job["truth"]).read_text()), final_notes(report)))
        return result
    score, clock, _ = arrangement(songs[job["song"]], job["cond"])
    truth = [(i, clock(float(t)), clock(float(t + d)), m) for i, part in enumerate(score["parts"]) for t, d, m in part]
    got = final_notes(report)
    result.update(music.accuracy(truth, got))
    stages["final"] = [(s, e, m) for _, s, e, m in got]
    result["funnel"] = {k: funnel(truth, stages[k]) for k in STAGES if k in stages}
    result["part_frames"] = [music.accuracy([n for n in truth if n[0] == i], [n for n in got if n[0] == i])["frames"]
                             for i in range(4)]
    result["parts_ok"] = 100.0 * (result["voices"] == 4)
    result["group_ok"] = 100.0 * (result["ensemble"] == ("mixed" if job["cond"] == "choir" else "male"))
    result["key_ok"] = 100.0 * (report["sharps"] == score["fifths"])
    if score["meter"].endswith("/4"):
        result["meter_ok"] = 100.0 * (report["time_signature"] == score["meter"])
    true_bpm = 60 * float(score["bars"][-1]) / (clock(float(score["bars"][-1])) - clock(0))
    result["tempo_ratio"] = round(report["bpm"] / true_bpm, 3)
    result["tempo_ok"] = 100.0 * (abs(result["tempo_ratio"] - 1) < 0.025)
    return result


def singer_scores(truth, got):
    """recall: share of true part-time at the right pitch; precision: share of the engine's part-time that is true."""
    truth = [tuple(n) for n in truth]
    lo, hi = min(s for _, s, _, _ in truth), max(e for _, _, e, _ in truth)
    got = [(p, max(s, lo), min(e, hi), m) for p, s, e, m in got if s < hi and e > lo]
    recall = music.accuracy(truth, got)["frames"]
    precision = music.accuracy(got, truth)["frames"]
    combined = round(2 * recall * precision / (recall + precision), 1) if recall + precision else 0.0
    return {"recall": recall, "precision": precision, "combined": combined}


def real_singers():
    """The real-choir mixes and answer keys, if the dataset has been downloaded."""
    if not (lab.OUT / "datasets" / "csd" / "csd.zip").exists():
        log("no real-singer dataset; skipping that check")
        return []
    p = subprocess.run([sys.executable, str(LAB / "spikes" / "csd_data.py"), "--prepare"], capture_output=True,
                       text=True, timeout=900)
    if p.returncode:
        log(f"real-singer data could not be prepared; skipping:\n{p.stderr[-800:]}")
        return []
    return json.loads(p.stdout.strip().splitlines()[-1])


def worker(a):
    """Read one job per line on stdin, answer one JSON line per job on the original stdout."""
    answers = os.fdopen(os.dup(1), "w")
    os.dup2(2, 1)  # anything the libraries print goes to the log, not into the answers
    try:
        Path("/proc/self/oom_score_adj").write_text("600")  # if memory runs out, die before the controller
    except OSError:
        pass
    run = Path(a.dir)
    scratch = run / "scratch"
    scratch.mkdir(parents=True, exist_ok=True)
    tracer = songs = None
    for line in sys.stdin:
        job = json.loads(line)
        started = time.time()
        try:
            fault = job.get("fault")
            if fault == "raise":
                raise ValueError("planned failure")
            if fault == "crash":
                os._exit(9)
            if fault == "hang":
                time.sleep(3600)
            if fault == "hog":
                hoard = []
                while True:
                    hoard.append(bytearray(50_000_000))
            if fault == "ok":
                result = {}
            else:
                if tracer is None:
                    tracer = Tracer(Path(a.engine), lab.DATA / "night-cache" / a.engine_id)
                    songs = all_songs()
                result = measure_job(tracer, job, songs, scratch)
            reply = {"ok": True, "result": result}
        except BaseException as e:  # includes SystemExit from the engine's option parser
            reply = {"ok": False, "error": f"{type(e).__name__}: {e}"[:300], "trace": traceback.format_exc()[-1500:]}
        reply.update(id=job["id"], seconds=round(time.time() - started, 2),
                     rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
        answers.write(json.dumps(reply) + "\n")
        answers.flush()


# ====================================================================== controller

class Worker:
    def __init__(self, run, command):
        self.run, self.command, self.process, self.done, self.buffer = run, command, None, 0, b""

    def start(self):
        env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
               "NUMBA_NUM_THREADS": "1", "TMPDIR": str(self.run / "scratch"), "PYTHONUNBUFFERED": "1"}
        errors = self.run / "workers.log"
        if errors.exists() and errors.stat().st_size > 20e6:
            os.replace(errors, errors.with_suffix(".log.old"))
        with errors.open("ab") as f:
            self.process = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=f,
                                            env=env, start_new_session=True)
        self.done, self.buffer = 0, b""

    def stop(self):
        if self.process:
            try:
                os.killpg(self.process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            self.process.wait()
            for stream in (self.process.stdin, self.process.stdout):
                try:
                    stream.close()
                except OSError:
                    pass
            self.process = None

    def ask(self, job, timeout):
        """-> reply dict. A dead or stuck worker is replaced; that is reported, never raised."""
        if self.process is None or self.process.poll() is not None or self.done >= 150:  # recycle: no slow leaks
            self.stop()
            self.start()
        self.done += 1
        try:
            self.process.stdin.write((json.dumps(job) + "\n").encode())
            self.process.stdin.flush()
        except OSError as e:
            self.stop()
            return {"ok": False, "error": f"worker would not take the job: {e}", "died": True}
        deadline = time.time() + timeout
        fd = self.process.stdout.fileno()
        while b"\n" not in self.buffer:
            left = deadline - time.time()
            if left <= 0:
                self.stop()
                return {"ok": False, "error": f"timed out after {timeout} s", "died": True}
            if STOP.is_set():
                self.stop()
                return {"ok": False, "error": "stopped", "stopped": True}
            if select.select([fd], [], [], min(left, 1.0))[0]:
                chunk = os.read(fd, 65536)
                if not chunk:
                    code = self.process.wait()
                    self.stop()
                    why = "killed (out of memory?)" if code == -signal.SIGKILL else f"exit {code}"
                    return {"ok": False, "error": f"worker died: {why}", "died": True}
                self.buffer += chunk
        line, self.buffer = self.buffer.split(b"\n", 1)
        try:
            return json.loads(line)
        except ValueError:
            self.stop()
            return {"ok": False, "error": "unreadable answer from worker", "died": True}


def free_memory_mb():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable"):
            return int(line.split()[1]) // 1024
    return 10 ** 6


def on_low_battery():
    try:
        mains = [p for p in Path("/sys/class/power_supply").glob("A*/online")]
        charge = [p for p in Path("/sys/class/power_supply").glob("BAT*/capacity")]
        return bool(mains and charge) and all(p.read_text().strip() == "0" for p in mains) \
            and int(charge[0].read_text()) < 30
    except (OSError, ValueError):
        return False


class Breaker(Exception):
    pass


class Controller:
    def __init__(self, run, workers, command):
        self.run, self.results_path = run, run / "results.jsonl"
        self.workers = [Worker(run, command) for _ in range(workers)]
        self.records = {}
        if self.results_path.exists():
            for line in self.results_path.read_text().splitlines():
                try:
                    r = json.loads(line)
                    self.records[r["id"]] = r
                except (ValueError, KeyError):
                    pass  # a half-written last line after a hard kill
        self.lock = threading.Lock()
        self.streak = self.trips = 0
        self.phase = "starting"
        self.started = time.time()
        self.done_now = 0
        self.threads = []
        self.last_report = time.time()

    def record(self, job, reply):
        r = {**job, **reply}
        r.pop("audio", None)
        r.pop("truth", None)
        if job.get("phase") not in ("check", "baseline", "single") and "result" in r:  # tens of thousands of these
            r["result"] = {k: v for k, v in r["result"].items() if k not in ("funnel", "part_frames")}
        with self.lock:
            self.records[job["id"]] = r
            with self.results_path.open("a") as f:
                f.write(json.dumps(r) + "\n")
                f.flush()
                os.fsync(f.fileno())
            self.done_now += 1
            self.streak = 0 if r["ok"] else self.streak + 1

    def pause_reason(self):
        if shutil.disk_usage(self.run).free < 5e9:
            return "less than 5 GB of disk free"
        if free_memory_mb() < 900:
            return "less than 900 MB of memory free"
        if on_low_battery():
            return "on battery below 30%"
        return None

    def status(self, todo=0, note=""):
        with self.lock:
            records = list(self.records.values())
        ok = sum(r["ok"] for r in records)
        peak = max((r.get("rss_mb", 0) for r in records), default=0)
        write_atomic(self.run / "status.json", json.dumps(
            {"updated": f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}", "phase": self.phase, "jobs_ok": ok,
             "jobs_failed": len(records) - ok, "left_in_phase": todo, "peak_worker_mb": peak,
             "free_memory_mb": free_memory_mb(), "note": note}, indent=1))

    def map(self, jobs, timeout=600, workers=None, deadline=None):
        """Run the jobs not already answered. A job that fails twice stays failed and the night goes on."""
        todo = queue.Queue()
        waiting = [j for j in jobs if j["id"] not in self.records]
        for j in waiting:
            todo.put((j, 1))
        errors = []

        def loop(w):
            while not STOP.is_set() and not errors:
                if deadline and time.time() > deadline:
                    return
                reason = self.pause_reason()
                if reason:
                    self.status(todo.qsize(), "paused: " + reason)
                    STOP.wait(30)
                    continue
                try:
                    job, attempt = todo.get_nowait()
                except queue.Empty:
                    return
                reply = w.ask(job, job.get("timeout", timeout))
                if reply.get("stopped"):
                    return
                if not reply["ok"] and attempt < 2 and reply.get("died"):
                    log(f"retrying {job.get('song')} ({reply['error']})")
                    todo.put((job, attempt + 1))
                    continue
                if not reply["ok"]:
                    log(f"FAILED {job.get('song')} {job.get('cond')} {job.get('knobs')}: {reply['error']}")
                self.record(job, reply)
                if self.streak >= 40:
                    errors.append("40 jobs failed in a row")

        threads = self.threads = [threading.Thread(target=loop, args=(w,), daemon=True)
                                  for w in self.workers[:workers]]
        for t in threads:
            t.start()
        while any(t.is_alive() for t in threads):
            for t in threads:
                t.join(timeout=5)
            self.status(todo.qsize())
            if time.time() - self.last_report > 600:
                self.report()
        self.status(todo.qsize())
        if errors:
            self.trips += 1
            self.report()
            if self.trips >= 3:
                raise Breaker(errors[0] + "; giving up after three tries, see results.jsonl and workers.log")
            log(f"{errors[0]}; waiting 5 minutes, then carrying on")
            self.streak = 0
            STOP.wait(300)
            return self.map(jobs, timeout, workers, deadline)
        return [self.records[j["id"]] for j in jobs if j["id"] in self.records]

    def report(self):
        self.last_report = time.time()
        try:
            write_report(self.run)
        except Exception:
            log("report failed (the run continues):\n" + traceback.format_exc())

    def close(self):
        if any(t.is_alive() for t in self.threads):  # leaving early: stop the threads first
            STOP.set()
            for t in self.threads:
                t.join(timeout=60)
        for w in self.workers:
            w.stop()


# ====================================================================== the plan

def make_job(engine_id, song, cond, mode, knobs, phase, **extra):
    key = json.dumps([engine_id, song, cond, mode, sorted(knobs.items())])
    return {"id": hashlib.sha1(key.encode()).hexdigest()[:16], "song": song, "cond": cond, "mode": mode,
            "knobs": knobs, "phase": phase, **extra}


def label(knobs):
    return " ".join(f"{k}={v}" for k, v in sorted(knobs.items())) or "default"


def score_of(records, expected):
    """Mean right-note-right-part. A failed job counts as zero, so settings that crash cannot win."""
    if len(records) < expected:
        return None
    return round(sum(r["result"]["part_f1"] if r["ok"] else 0.0 for r in records) / expected, 2)


def self_check(controller, engine_dir, engine_id, songs):
    """The workers cache and wrap things. Prove they give what the plain command line gives."""
    chosen = [s for s in songs if songs[s]["split"] == "dev"][:3]
    jobs = [make_job(engine_id, s, "quartet", "forced", {}, "check") for s in chosen]
    for record in controller.map(jobs, workers=1):
        if not record["ok"]:
            raise Breaker(f"self-check job failed: {record['error']}\n{record.get('trace', '')}")
        wav = wav_for(songs[record["song"]], "quartet")
        out = controller.run / "scratch" / "check.json"
        p = subprocess.run([sys.executable, str(engine_dir / "audio2shapenote.py"), str(wav), "-o",
                            str(out.with_suffix(".musicxml")), "--report", str(out), "-q", "--separate", "off",
                            "--ensemble", "male", "--voices", "4"], capture_output=True, text=True, timeout=900)
        if p.returncode:
            raise Breaker(f"self-check: plain engine failed: {p.stderr[-800:]}")
        report = json.loads(out.read_text())
        plain = (len(report["notes"]), report["bpm"], report["sharps"],
                 music.plausibility(report_parts(report), report["sharps"])["clash"])
        traced = tuple(record["result"][k] for k in ("notes", "bpm", "sharps", "clash"))
        if plain != traced:
            raise Breaker(f"self-check: results differ for {record['song']}: plain {plain}, worker {traced}")
    log(f"self-check passed: workers match the plain engine on {len(chosen)} songs")


def plan(controller, engine_dir, state):
    engine_id, deadline = state["engine"], state["deadline"]
    songs = all_songs()
    if state.get("songs"):
        songs = dict(list(songs.items())[:state["songs"]])
    dev = sorted((s for s in songs if songs[s]["split"] == "dev"), key=lambda s: hashlib.sha1(s.encode()).digest())
    holdout = [s for s in songs if songs[s]["split"] == "holdout"]
    screen = dev[:40]
    log(f"{len(songs)} songs ({len(dev)} tuning, {len(holdout)} held out); engine {engine_id}")
    controller.phase = "self-check"
    self_check(controller, engine_dir, engine_id, songs)

    def jobs_for(names, conds, knobs, phase, mode="forced"):
        return [make_job(engine_id, s, c, mode, knobs, phase) for s in names for c in conds]

    def evaluate(candidates, names, conds, phase, until=None):
        batch = [j for k in candidates for j in jobs_for(names, conds, k, phase)]
        controller.map(batch, deadline=until)
        out = []
        for k in candidates:
            found = [controller.records[j["id"]] for j in jobs_for(names, conds, k, phase)
                     if j["id"] in controller.records]
            value = score_of(found, len(names) * len(conds))
            if value is not None:
                out.append((value, k))
        return out

    real = []
    for case in lab.real_cases():
        real.append(make_job(engine_id, case["name"], "real", "auto", {}, "real", audio=str(case["audio"]),
                             timeout=1800))
    if real:
        controller.phase = "real recording (vocal isolation, one at a time)"
        controller.map(real, workers=1)

    controller.phase = "1 baseline"
    baseline = [make_job(engine_id, s, c, m, {}, "baseline") for s in songs for c in CONDITIONS
                for m in ("auto", "forced")]
    controller.map(baseline, deadline=deadline)
    controller.report()

    controller.phase = "2 one knob at a time"
    singles = [{k: v} for k, (_, values) in KNOBS.items() for v in values]
    single_scores = evaluate([{}] + singles, screen, SCREEN_CONDITIONS, "single", deadline)
    controller.report()

    singers = real_singers()[:3 if state.get("songs") else None]  # a rehearsal only needs to prove the path

    def on_singers(candidates):
        controller.map([make_job(engine_id, s["name"], "singers", "forced", k, "singers", audio=s["audio"],
                                 truth=s["truth"]) for k in candidates for s in singers], deadline=deadline + 3600)
        controller.report()

    controller.phase = "2b real singers, one knob at a time"
    on_singers([{}] + singles)

    controller.phase = "3 search"
    default = next((v for v, k in single_scores if not k), None)
    gain = {label(k): v - default for v, k in single_scores if k} if default is not None else {}
    found = list(single_scores)
    rng = random.Random(1)
    earlier = {label(r["knobs"]): r["knobs"] for r in list(controller.records.values()) if r["phase"] == "search"}
    found += evaluate(list(earlier.values()), screen, SCREEN_CONDITIONS, "search", time.time())  # saved, not rerun
    seen = {label(k) for _, k in found}
    # time kept back for confirming: measured speed x the jobs phase 4 needs
    def reserve():
        speed = controller.done_now / max(time.time() - controller.started, 1)
        need = (12 * len(dev) + 6 * len(holdout)) * len(CONDITIONS)
        return min(max(1.5 * need / max(speed, 0.05), 900), 0.4 * state["hours"] * 3600)

    while default is not None and not STOP.is_set() and time.time() < deadline - reserve() \
            and len(seen) < state["max_candidates"]:
        batch, tries = [], 0
        top = [k for _, k in sorted(found, key=lambda x: -x[0])[:8]]
        while len(batch) < 8 and tries < 2000:
            tries += 1
            if rng.random() < 0.6:  # change one or two things in a good one
                knobs = dict(rng.choice(top))
                for name in rng.sample(list(KNOBS), rng.choice([1, 1, 2])):
                    base, values = KNOBS[name]
                    pick = rng.choice([base, *values])
                    knobs.pop(name, None)
                    if pick != base:
                        knobs[name] = pick
            else:  # fresh mix, favouring settings that helped on their own
                knobs = {}
                for name, (_, values) in KNOBS.items():
                    if rng.random() < 0.3:
                        weights = [math.exp(min(max(gain.get(label({name: v}), 0), -10), 10) / 2) for v in values]
                        knobs[name] = rng.choices(values, weights)[0]
            if label(knobs) not in seen:
                seen.add(label(knobs))
                batch.append(knobs)
        if not batch:
            break
        found += evaluate(batch, screen, SCREEN_CONDITIONS, "search", deadline - reserve())

    controller.phase = "4 confirm"
    ranked = [k for _, k in sorted(found, key=lambda x: -x[0]) if k][:12]
    finalists = [{}] + ranked
    on_dev = evaluate(finalists, dev, CONDITIONS, "confirm-dev", deadline + 1800)
    controller.phase = "4 confirm on real singers"
    on_singers(ranked)
    controller.phase = "4 confirm"
    best = [k for _, k in sorted(on_dev, key=lambda x: -x[0]) if k][:5]
    evaluate([{}] + best, holdout, CONDITIONS, "confirm-holdout", deadline + 3600)
    controller.map([make_job(engine_id, s, c, "auto", k, "confirm-auto") for k in best[:1] for s in holdout
                    for c in CONDITIONS], deadline=deadline + 3600)
    controller.map([make_job(engine_id, j["song"], "real", "auto", k, "real", audio=j["audio"], timeout=1800)
                    for j in real for k in best], workers=1)
    controller.phase = "finished" if not STOP.is_set() else "stopped"


# ====================================================================== report

def mean(values):
    values = [v for v in values if v is not None]
    return round(sum(values) / len(values), 1) if values else None


def write_report(run):
    state = json.loads((run / "state.json").read_text())
    songs = all_songs()
    records = {}
    for line in (run / "results.jsonl").read_text().splitlines() if (run / "results.jsonl").exists() else []:
        try:
            r = json.loads(line)
            records[r["id"]] = r
        except (ValueError, KeyError):
            pass
    everything = list(records.values())
    good = [r for r in everything if r["ok"]]
    status = json.loads((run / "status.json").read_text()) if (run / "status.json").exists() else {}

    def pick(cond=None, mode="forced", knobs=None, split=None, pool=good, names=None):
        knobs = label(knobs or {})
        return [r for r in pool if r["cond"] in CONDITIONS and r["mode"] == mode and label(r["knobs"]) == knobs
                and (cond is None or r["cond"] == cond) and (names is None or r["song"] in names)
                and (split is None or songs.get(r["song"], {}).get("split") == split)]

    def get(rows, key):
        return mean([r["result"].get(key) for r in rows])

    def table(head, rows):
        return ["", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + \
               ["| " + " | ".join("-" if c is None else str(c) for c in row) + " |" for row in rows]

    out = [f"# Overnight run `{run.name}`", "",
           f"Updated {datetime.datetime.now():%Y-%m-%d %H:%M} · phase: {status.get('phase', '?')} · engine "
           f"{state['engine']} (git {state['git']}) · {len(good)} jobs ok, {len(everything) - len(good)} failed · "
           f"peak worker {status.get('peak_worker_mb', '?')} MB",
           "All audio except the real recording is synthetic singers: read percentages as an upper bound.",
           "Conditions: choir = mixed hymn as printed · quartet = same, voiced for men · rough = quartet with loose "
           "timing, out-of-tune singers, changing vowels, bigger room, wandering tempo.",
           "`forced` = the engine is told the choir type and 4 parts; `auto` = it decides."]

    failures = collections.Counter(r["error"] for r in everything if not r["ok"])
    if failures:
        out += ["", "## Failures"] + [f"- {n} x {e}" for e, n in failures.most_common(8)]
        out += ["", "Examples: " + "; ".join(sorted({f"{r['song']}/{r['cond']}" for r in everything
                                                     if not r["ok"]})[:8])]

    out += ["", "## Baseline (default settings, all songs)"]
    rows = []
    for cond in CONDITIONS:
        for mode in ("auto", "forced"):
            p = [r for r in pick(cond, mode) if r["phase"] in ("baseline", "check")]
            if p:
                rows.append([cond, mode, len(p)] + [get(p, k) for k in
                            ("part_f1", "pitch_f1", "frames", "group_ok", "parts_ok", "key_ok", "meter_ok",
                             "tempo_ok", "clash", "all_parts")])
    out += table(["condition", "mode", "songs", "note+part", "note", "frames", "type ok", "4 parts", "key", "meter",
                  "tempo", "non-chord", "all sounding"], rows)

    out += ["", "## Where notes are lost (forced mode, default settings)",
            "covered = share of true note-time still present at the right pitch; onsets = true note starts found; "
            "precise = share of the engine's note-time that is true."]
    rows = []
    for cond in CONDITIONS:
        p = [r for r in pick(cond) if r["phase"] in ("baseline", "check")]
        for stage in STAGES:
            f = [r["result"]["funnel"][stage] for r in p if stage in r["result"].get("funnel", {})]
            if f:
                parts = [mean([x["parts"][i] for x in f]) for i in range(4)]
                rows.append([cond, stage, mean([x["covered"] for x in f]), mean([x["onsets"] for x in f]),
                             mean([x["precise"] for x in f]), " / ".join(map(str, parts))])
    out += table(["condition", "after stage", "covered", "onsets", "precise", "covered by part (top to bass)"], rows)

    # choir type: which median-pitch cut would separate them
    def cut_score(cut, split):
        p = [r for r in good if r["phase"] in ("baseline", "check") and r["mode"] == "auto" and not r["knobs"]
             and r["cond"] != "real" and r["result"].get("median_pitch") is not None
             and songs.get(r["song"], {}).get("split") == split]
        return mean([100.0 * ((r["result"]["median_pitch"] < cut) == (r["cond"] != "choir")) for r in p])

    cuts = [(cut_score(c, "dev"), c) for c in range(52, 69)]
    if any(v is not None for v, _ in cuts):
        best_value, best_cut = max((v, c) for v, c in cuts if v is not None)
        out += ["", "## Men or mixed?", f"Engine cut (median pitch < 60 = men) right on {cut_score(60, 'holdout')}% of "
                f"held-out songs. Best cut on tuning songs: {best_cut} ({best_value}%), which gets "
                f"{cut_score(best_cut, 'holdout')}% on held-out."]

    singles = []
    base_rows = [r for r in pick() if r["cond"] in SCREEN_CONDITIONS]
    for name, (_, values) in KNOBS.items():
        for v in values:
            p = [r for r in pick(knobs={name: v}, pool=everything) if r["phase"] in ("single",)
                 and r["cond"] in SCREEN_CONDITIONS]
            ids = {(r["song"], r["cond"]) for r in p}
            b = [r for r in base_rows if (r["song"], r["cond"]) in ids]
            if p and b:
                value = mean([r["result"]["part_f1"] if r["ok"] else 0 for r in p])
                ok = [r for r in p if r["ok"]]
                singles.append([f"{name}={v}", len(p), value, round(value - get(b, "part_f1"), 1),
                                get(ok, "clash"), get(ok, "all_parts")])
    if singles:
        out += ["", "## One setting at a time (screening songs, forced)"]
        out += table(["setting", "jobs", "note+part", "change", "non-chord", "all sounding"],
                     sorted(singles, key=lambda r: -r[3]))

    for phase, title in (("confirm-dev", "Finalists on all tuning songs"),
                         ("confirm-holdout", "Best five on HELD-OUT songs (the numbers that count)")):
        split = "dev" if phase == "confirm-dev" else "holdout"
        keys = {label(r["knobs"]): r["knobs"] for r in everything if r.get("phase") == phase}
        rows = []
        if keys:
            keys.setdefault("default", {})
        for key, knobs in keys.items():
            p = pick(knobs=knobs, split=split, pool=everything)
            p = [r for r in p if r["cond"] in CONDITIONS]
            ok = [r for r in p if r["ok"]]
            if ok:
                rows.append([key, len(p), mean([r["result"]["part_f1"] if r["ok"] else 0 for r in p])]
                            + [get([r for r in ok if r["cond"] == c], "part_f1") for c in CONDITIONS]
                            + [get(ok, "clash"), get(ok, "all_parts")])
        if rows:
            out += ["", f"## {title}"]
            out += table(["settings", "jobs", "note+part", *CONDITIONS, "non-chord", "all sounding"],
                         sorted(rows, key=lambda r: -r[2]))

    sung = collections.defaultdict(list)
    for r in everything:
        if r["cond"] == "singers":
            sung[label(r["knobs"])].append(r)
    if sung:
        def value(rows, key):  # a failed job counts as zero
            return mean([r["result"][key] if r["ok"] else 0 for r in rows])

        base_value = value(sung["default"], "combined") if "default" in sung else None
        rows = [[k, len(v), value(v, "combined"),
                 None if base_value is None else round(value(v, "combined") - base_value, 1),
                 value(v, "recall"), value(v, "precision"), get([r for r in v if r["ok"]], "clash")]
                for k, v in sung.items()]
        out += ["", "## REAL SINGERS (12 quartet mixes, mixed voices): the check that matters",
                "combined = balance of recall and precision. Settings were chosen on synthetic voices; only trust a "
                "synthetic gain that also shows here."]
        out += table(["settings", "mixes", "combined", "change", "recall", "precision", "non-chord"],
                     sorted(rows, key=lambda r: -r[2]))

    real = [r for r in good if r["cond"] == "real"]
    if real:
        out += ["", "## Real recording (no answer key: looks only)"]
        out += table(["recording", "settings", "type", "parts", "bpm", "non-chord", "off key", "big leaps",
                      "all sounding", "together"],
                     [[r["song"][5:30], label(r["knobs"])] + [r["result"][k] for k in
                      ("ensemble", "voices", "bpm", "clash", "off_key", "big_leap", "all_parts", "together")]
                      for r in real])

    worst = sorted((r for r in pick() if r["phase"] in ("baseline", "check")),
                   key=lambda r: r["result"]["part_f1"])[:10]
    if worst:
        out += ["", "## Hardest songs (forced, default)"] + \
               [f"- {r['song']} ({r['cond']}): {r['result']['part_f1']}%" for r in worst]
    searched = len({label(r["knobs"]) for r in everything if r.get("phase") in ("single", "search")})
    out += ["", f"{searched} setting combinations screened. Raw data: `results.jsonl` (one JSON per job). "
            "A winner chosen from many tries flatters itself on tuning songs; trust the held-out table."]
    write_atomic(run / "NIGHT.md", "\n".join(out) + "\n")


# ====================================================================== commands

def latest_run():
    runs = sorted(p for p in NIGHT.glob("*") if (p / "state.json").exists())
    return runs[-1] if runs else None


def snapshot(run):
    """The night uses a frozen copy of the engine, so editing the code cannot mix versions into one table."""
    target = run / "engine"
    target.mkdir(parents=True, exist_ok=True)
    for name in ("audio2shapenote.py", "separate.py"):
        shutil.copy2(lab.ENGINE / name, target / name)
    if not (target / "models").exists():
        (target / "models").symlink_to(lab.ENGINE / "models")


def new_run(a, name=None):
    run = NIGHT / (name or f"{datetime.datetime.now():%Y%m%d-%H%M%S}")
    run.mkdir(parents=True)
    snapshot(run)
    state = {"engine": lab.digest(*[(run / "engine" / f).read_bytes() for f in ("audio2shapenote.py", "separate.py")]),
             "git": lab.git_state(), "hours": a.hours, "deadline": time.time() + a.hours * 3600,
             "workers": a.workers, "songs": a.songs, "max_candidates": a.max_candidates}
    write_atomic(run / "state.json", json.dumps(state, indent=1))
    return run


def cmd_run(a):
    run = Path(a.dir)
    state = json.loads((run / "state.json").read_text())
    (run / "scratch").mkdir(exist_ok=True)
    lock = (run / "lock").open("w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        log("another controller already has this run")
        return 3
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: STOP.set())
    cgroup = Path("/sys/fs/cgroup" + Path("/proc/self/cgroup").read_text().strip().split("::")[-1])
    limits = {f: (cgroup / f).read_text().strip() for f in ("memory.max", "cpu.max", "pids.max")
              if (cgroup / f).exists()}
    log(f"controller up, {state['workers']} workers, limits {limits}")
    command = [sys.executable, str(LAB / "night.py"), "worker", "--dir", str(run), "--engine", str(run / "engine"),
               "--engine-id", state["engine"]]
    controller = Controller(run, state["workers"], command)
    if controller.records:
        log(f"resuming: {len(controller.records)} jobs already answered")
    try:
        plan(controller, run / "engine", state)
        code = 0
    except Breaker as e:
        log(f"ABORT: {e}")
        controller.phase = f"aborted: {e}"[:300]
        code = 3
    finally:
        controller.close()
        controller.status()
        controller.report()
        shutil.rmtree(run / "scratch", ignore_errors=True)
    log(f"end ({controller.phase})")
    return code


def active():
    return subprocess.run(["systemctl", "--user", "is-active", "--quiet", UNIT]).returncode == 0


def cmd_start(a):
    if active():
        sys.exit(f"already running; see `python3 night.py status`")
    log("preparing song list (downloads once)")
    songs = all_songs()
    free = shutil.disk_usage(lab.OUT).free / 1e9
    if free < 20:
        sys.exit(f"only {free:.0f} GB free; need 20")
    if not (0.1 <= a.hours <= 24 and 1 <= a.workers <= 8 and 4 <= a.memory_gb <= 12 and 1 <= a.cores <= os.cpu_count()):
        sys.exit(f"out of range: hours 0.1-24, workers 1-8, memory 4-12 GB (vocal isolation needs 3), "
                 f"cores 1-{os.cpu_count()}")
    limits = {**LIMITS, "MemoryHigh": f"{a.memory_gb - 1}G", "MemoryMax": f"{a.memory_gb}G",
              "CPUQuota": f"{a.cores * 100}%"}
    if a.dry_run:
        print(f"would run {a.hours} h, {a.workers} workers, limits {limits}")
    run = None if a.new else latest_run()
    if run:
        state = json.loads((run / "state.json").read_text())
        status = json.loads((run / "status.json").read_text()) if (run / "status.json").exists() else {}
        engine_now = lab.digest(*[(lab.ENGINE / f).read_bytes() for f in ("audio2shapenote.py", "separate.py")])
        same = (state["songs"], state["max_candidates"], state["engine"]) == (a.songs, a.max_candidates, engine_now)
        if status.get("phase") == "finished" or not same:  # never continue a rehearsal or an older engine by accident
            run = None
        elif not a.dry_run:
            state["deadline"] = time.time() + a.hours * 3600
            state["hours"], state["workers"] = a.hours, a.workers
            write_atomic(run / "state.json", json.dumps(state, indent=1))
            log(f"resuming {run.name} (same frozen engine)")
    if a.dry_run:
        print(f"would {'resume ' + run.name if run else 'start a new run'}; nothing started")
        return 0
    run = run or new_run(a)
    subprocess.run(["systemctl", "--user", "reset-failed", UNIT], capture_output=True)
    command = ["systemd-run", "--user", f"--unit={UNIT}", "--collect"]
    command += [f"--property={k}={v}" for k, v in limits.items()]
    command += [f"--property=StandardOutput=append:{run / 'night.log'}",
                f"--property=StandardError=append:{run / 'night.log'}", f"--working-directory={LAB}"]
    inhibit = ["systemd-inhibit", "--what=sleep:idle:handle-lid-switch", "--who=shapenote",
               "--why=overnight test run", "--mode=block"]
    probe = subprocess.run(["systemd-run", "--user", "--wait", "--quiet", "--collect", *inhibit, "true"],
                           capture_output=True)
    if probe.returncode == 0:
        command += inhibit
    else:
        log("WARNING: cannot block sleep; keep the computer awake yourself")
    command += [sys.executable, str(LAB / "night.py"), "run", "--dir", str(run)]
    p = subprocess.run(command, capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"could not start the service:\n{p.stderr}")
    log(f"started for {a.hours} h with {len(songs)} songs: {run}")
    log("watch: python3 night.py status     results: " + str(run / "NIGHT.md"))
    return 0


def cmd_status(a):
    run = latest_run()
    if not run:
        sys.exit("no night run yet")
    print(f"service: {'running' if active() else 'not running'} · {run}")
    if (run / "status.json").exists():
        print((run / "status.json").read_text())
    if (run / "night.log").exists():
        print("".join((run / "night.log").read_text().splitlines(True)[-8:]))


def cmd_faulttest(a):
    """Crash, hang, exception and (under a small memory cap) runaway memory must not stop the controller."""
    if a.inside_cap is None:
        base = [sys.executable, str(LAB / "night.py"), "faulttest"]
        capped = ["systemd-run", "--user", "--wait", "--pipe", "--quiet", "--collect",
                  "--property=MemoryMax=700M", "--property=MemorySwapMax=0", "--property=OOMPolicy=continue",
                  *base, "--inside-cap", "700"]
        return subprocess.run(capped).returncode
    import tempfile
    with tempfile.TemporaryDirectory(dir=lab.OUT) as d:
        run = Path(d)
        (run / "scratch").mkdir()
        command = [sys.executable, str(LAB / "night.py"), "worker", "--dir", d, "--engine", str(lab.ENGINE),
                   "--engine-id", "faulttest"]
        controller = Controller(run, 2, command)
        controller.report = lambda: None
        faults = ["ok", "raise", "ok", "crash", "ok", "hang", "ok", "hog", "ok", "ok"]
        jobs = [{"id": f"f{i}", "song": f"fault-{f}", "cond": "-", "knobs": {}, "fault": f, "timeout": 8}
                for i, f in enumerate(faults)]
        records = controller.map(jobs)
        controller.close()
        for r in records:
            print(f"  {r['fault']:6} -> {'ok' if r['ok'] else r['error']}")
        assert len(records) == len(jobs)
        assert all(r["ok"] == (r["fault"] == "ok") for r in records)
        hog = next(r for r in records if r["fault"] == "hog")
        assert "memory" in hog["error"].lower() or "killed" in hog["error"].lower(), hog
        # resume: a new controller on the same folder, with a torn last line, repeats nothing
        with (run / "results.jsonl").open("a") as f:
            f.write('{"id": "torn')
        again = Controller(run, 2, command)
        again.report = lambda: None
        again.map(jobs)
        assert again.done_now == 0
        again.close()
    print(f"faulttest ok: errors, crash, hang and out-of-memory (cap {a.inside_cap} MB) contained; resume works")
    return 0


def main():
    if lab.VENV.exists() and Path(sys.prefix).resolve() != lab.VENV.parents[1].resolve():
        os.execv(lab.VENV, [str(lab.VENV), *sys.argv])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    s = sub.add_parser("start")
    s.add_argument("--hours", type=float, default=9)
    s.add_argument("--workers", type=int, default=4)
    s.add_argument("--songs", type=int, default=0, help="limit (0 = all)")
    s.add_argument("--max-candidates", type=int, default=2000)
    s.add_argument("--new", action="store_true", help="do not resume an unfinished run")
    s.add_argument("--memory-gb", type=int, default=5, help="hard memory cap")
    s.add_argument("--cores", type=int, default=9, help="CPU cap, in processor threads")
    s.add_argument("--dry-run", action="store_true", help="check the settings and start nothing")
    r = sub.add_parser("run")
    r.add_argument("--dir", required=True)
    w = sub.add_parser("worker")
    w.add_argument("--dir", required=True)
    w.add_argument("--engine", required=True)
    w.add_argument("--engine-id", required=True)
    f = sub.add_parser("faulttest")
    f.add_argument("--inside-cap")
    p = sub.add_parser("report")
    p.add_argument("dir", nargs="?")
    sub.add_parser("status")
    sub.add_parser("stop")
    a = ap.parse_args()
    if a.command == "report":
        run = Path(a.dir) if a.dir else latest_run()
        write_report(run)
        print((run / "NIGHT.md").read_text())
        return 0
    if a.command == "stop":
        return subprocess.run(["systemctl", "--user", "stop", UNIT]).returncode
    return {"start": cmd_start, "run": cmd_run, "worker": worker, "status": cmd_status,
            "faulttest": cmd_faulttest}[a.command](a)


if __name__ == "__main__":
    sys.exit(main())
