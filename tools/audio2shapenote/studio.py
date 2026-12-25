#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Turn a recording into a shape-note score and open it in MuseScore.

    python3 studio.py song.mp3
    python3 studio.py song.mp3 --ensemble male --voices 4
    python3 studio.py song.mp3 --no-open
    python3 studio.py --app

The score card describes the writing: chords, key, leaps, and whether the parts
move together. It does not say the notes match the recording. Listening is that check.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
AUDIO_SUFFIXES = {".wav", ".mp3", ".flac", ".ogg", ".m4a", ".aif", ".aiff"}

CHORDS = [{0, 4, 7}, {0, 3, 7}, {0, 4, 7, 10}]
RARE = [{0, 3, 6}, {0, 4, 8}, {0, 3, 7, 10}, {0, 4, 7, 11}, {0, 3, 6, 10}, {0, 3, 6, 9}]
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def engine_python():
    candidates = [
        HERE / ".venv" / "bin" / "python",
        Path.home() / ".local" / "share" / "audio2shapenote" / ".venv" / "bin" / "python",
    ]
    for path in candidates:
        if path.is_file():
            return path
    return Path(sys.executable)


def find_musescore():
    env = os.environ.get("MUSESCORE")
    if env and Path(env).exists():
        return Path(env)
    apps = Path.home() / "Applications"
    if apps.is_dir():
        found = sorted(apps.glob("MuseScore*.AppImage"), key=lambda p: p.stat().st_mtime, reverse=True)
        if found:
            return found[0]
    for name in ("mscore", "musescore", "musescore4", "MuseScore"):
        path = shutil.which(name)
        if path:
            return Path(path)
    return None


def midi_of(name):
    # music21: C4, B-3, F#5
    letter = name[0]
    rest = name[1:]
    alter = 0
    while rest.startswith("-") or rest.startswith("#"):
        alter += -1 if rest[0] == "-" else 1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + STEP[letter] + alter


def is_chord(pcs):
    shapes = CHORDS + RARE if len(pcs) >= 3 else CHORDS[:2]
    return any(pcs <= {(x + r) % 12 for x in s} for s in shapes for r in range(12))


def writing(report):
    """Same percentages the lab uses for hymn-like writing."""
    names = report["voices"]
    parts = [[] for _ in names]
    for n in report["notes"]:
        parts[names.index(n["voice"])].append([n["beat"], n["beats"], midi_of(n["pitch"])])
    parts = [sorted(p) for p in parts]
    fifths = report["sharps"]
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    notes = [n for p in parts for n in p]
    moves = [abs(b[2] - a[2]) for p in parts for a, b in zip(p, p[1:]) if b[0] - a[0] - a[1] <= 2]
    onsets = {}
    for p in parts:
        for t, _, _ in p:
            onsets[t] = onsets.get(t, 0) + 1
    edges = sorted({e for p in parts for t, d, _ in p for e in (t, t + d)})
    sounding = clash = full = total = 0.0
    index = [0] * len(parts)
    for a, b in zip(edges, edges[1:]):
        now = []
        for i, p in enumerate(parts):
            while index[i] < len(p) and p[index[i]][0] + p[index[i]][1] <= a:
                index[i] += 1
            if index[i] < len(p) and p[index[i]][0] <= a:
                now.append(p[index[i]][2])
        length = float(b - a)
        total += length if now else 0
        full += length if len(now) == len(parts) else 0
        if len(now) >= 3:
            sounding += length
            clash += 0 if is_chord({m % 12 for m in now}) else length

    def pct(x, y):
        return round(100 * x / y, 1) if y else 0.0

    return {
        "clash": pct(clash, sounding),
        "off_key": pct(sum(n[2] % 12 not in scale for n in notes), len(notes)),
        "big_leap": pct(sum(m >= 8 for m in moves), len(moves)),
        "all_parts": pct(full, total),
        "together": pct(sum(c for c in onsets.values() if c == len(parts)), sum(onsets.values())),
    }


def score_card(report):
    look = writing(report)
    key = report.get("key") or f"{report['sharps']} fifths"
    parts = ", ".join(report["voices"])
    lines = [
        f"engine     {report.get('engine', 'classic')}",
        f"parts      {len(report['voices'])}  {parts}  ({report.get('ensemble', '?')})",
        f"key        {key}",
        f"tempo      {report['bpm']} BPM",
        f"meter      {report['time_signature']}   pickup {report['pickup_beats']}",
        f"notes      {len(report['notes'])}",
        f"vocals     {'isolated' if report.get('separated') else 'original mix'}",
        "writing    (the page, not a match to the recording)",
        f"  not a chord          {look['clash']}%",
        f"  outside the key      {look['off_key']}%",
        f"  leaps of a 6th+      {look['big_leap']}%",
        f"  all parts sounding   {look['all_parts']}%",
        f"  parts start together {look['together']}%",
    ]
    return "\n".join(lines), look


def musescore_env():
    env = os.environ.copy()
    env["MUSESCORE_AUDIO2SHAPENOTE"] = str(HERE / "audio2shapenote.py")
    env["MUSESCORE_AUDIO_PYTHON"] = str(engine_python())
    env.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
    env.setdefault("APPIMAGE_EXTRACT_AND_RUN", "1")
    return env


def launch(app, target, wait=False):
    cmd = [str(app), str(target)]
    if app.suffix == ".AppImage" and not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        xvfb = shutil.which("xvfb-run")
        if xvfb:
            cmd = [xvfb, "-a", *cmd]
    proc = subprocess.Popen(cmd, env=musescore_env())
    if wait:
        return proc.wait()
    return 0


def convert_to_mscz(app, musicxml, mscz):
    cmd = [str(app), "-o", str(mscz), str(musicxml)]
    env = musescore_env()
    if app.suffix == ".AppImage":
        env["APPIMAGE_EXTRACT_AND_RUN"] = "1"
        xvfb = shutil.which("xvfb-run")
        if xvfb:
            cmd = [xvfb, "-a", *cmd]
    subprocess.check_call(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def apply_shape_scheme(mscz, scheme):
    """Make an .mscz use a dynamic shape-note scheme, so shapes follow later edits."""
    tmp = mscz.with_suffix(".mscz.part")
    with zipfile.ZipFile(mscz, "r") as src, zipfile.ZipFile(tmp, "w") as dst:
        for info in src.infolist():
            data = src.read(info.filename)
            if info.filename.endswith(".mscx"):
                root = ElementTree.fromstring(data)
                for staff in root.iter("Staff"):
                    props = staff.find("StaffType")
                    if props is None:
                        continue
                    node = props.find("noteheadScheme")
                    if node is None:
                        node = ElementTree.SubElement(props, "noteheadScheme")
                    node.text = scheme
                for note in root.iter("Note"):
                    for tag in ("head", "headScheme"):
                        child = note.find(tag)
                        if child is not None:
                            note.remove(child)
                data = ElementTree.tostring(root, encoding="utf-8", xml_declaration=True)
            dst.writestr(info, data)
    tmp.replace(mscz)


def run_engine(args, audio, musicxml, report):
    py = engine_python()
    cmd = [
        str(py), str(HERE / "audio2shapenote.py"), str(audio),
        "--output", str(musicxml),
        "--report", str(report),
        "--system", args.system,
        "--engine", args.engine,
        "--voices", str(args.voices),
        "--ensemble", args.ensemble,
        "--separate", args.separate,
        "--progress",
        "--quiet",
    ]
    if args.time_sig != "auto":
        cmd += ["--time-sig", args.time_sig]
    if args.bpm:
        cmd += ["--bpm", str(args.bpm)]
    if args.title:
        cmd += ["--title", args.title]
    if getattr(args, "keep_vocals", None):
        cmd += ["--keep-vocals", str(args.keep_vocals)]
    print(f"converting {audio.name}", flush=True)
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    assert proc.stderr is not None
    err = []
    for line in proc.stderr:
        err.append(line)
        if line.startswith("progress "):
            print("  " + line.split(" ", 2)[-1].rstrip(), flush=True)
        elif line.startswith("warning:") or line.startswith("note:") or line.startswith("error:"):
            print("  " + line.rstrip(), flush=True)
    code = proc.wait()
    if code != 0:
        sys.stderr.write("".join(err[-20:]))
        return code
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Recording to shape-note score")
    ap.add_argument("audio", nargs="?", help="recording to convert")
    ap.add_argument("-o", "--output", help="score to write (.mscz or .musicxml)")
    ap.add_argument("--system", choices=["aikin", "funk", "walker", "4shape"], default="aikin")
    ap.add_argument("--voices", type=int, default=0, choices=[0, 1, 2, 3, 4])
    ap.add_argument("--ensemble", choices=["auto", "mixed", "male"], default="auto")
    ap.add_argument("--separate", choices=["auto", "on", "off"], default="auto")
    ap.add_argument("--engine", choices=["auto", "classic", "v2"], default="auto")
    ap.add_argument("--time-sig", default="auto")
    ap.add_argument("--bpm", type=float)
    ap.add_argument("--title")
    ap.add_argument("--keep-vocals", help="also write the isolated vocal stem here")
    ap.add_argument("--no-open", action="store_true", help="write the score and do not open MuseScore")
    ap.add_argument("--app", action="store_true", help="start MuseScore with this engine, ready for File > Open")
    a = ap.parse_args(argv)

    app = find_musescore()
    if a.app:
        if app is None:
            sys.exit("MuseScore was not found. Set MUSESCORE to the AppImage or binary.")
        print(f"starting {app.name} with engine {HERE / 'audio2shapenote.py'}")
        return subprocess.call([str(app)], env=musescore_env())

    if not a.audio:
        ap.error("give a recording, or pass --app to start MuseScore")
    audio = Path(a.audio).expanduser().resolve()
    if not audio.is_file():
        sys.exit(f"no recording at {audio}")
    if audio.suffix.lower() not in AUDIO_SUFFIXES:
        sys.exit(f"not an audio file: {audio.suffix}")

    out = Path(a.output).expanduser() if a.output else audio.with_suffix(".mscz")
    if out.suffix.lower() not in {".mscz", ".musicxml", ".xml"}:
        sys.exit("output must be .mscz or .musicxml")
    out.parent.mkdir(parents=True, exist_ok=True)
    musicxml = out if out.suffix.lower() != ".mscz" else out.with_suffix(".musicxml")
    report_path = out.with_suffix(".json")

    code = run_engine(a, audio, musicxml, report_path)
    if code != 0:
        return code
    report = json.loads(report_path.read_text())
    card, _ = score_card(report)
    print(flush=True)
    print(card, flush=True)
    print(f"wrote {musicxml}", flush=True)
    print(flush=True)

    scheme = {"aikin": "shape-7-aikin", "funk": "shape-7-funk",
              "walker": "shape-7-walker", "4shape": "shape-4"}[a.system]
    opened = musicxml
    if out.suffix.lower() == ".mscz":
        if app is None:
            print("MuseScore was not found, so the MusicXML is the score.")
        else:
            try:
                convert_to_mscz(app, musicxml, out)
                apply_shape_scheme(out, scheme)
                opened = out
                print(f"wrote {out}")
            except (subprocess.CalledProcessError, OSError, ElementTree.ParseError) as e:
                detail = e.stderr.decode("utf-8", "replace").strip().splitlines()[-1] if isinstance(e, subprocess.CalledProcessError) and e.stderr else e
                print(f"could not write {out.name} ({detail}); the MusicXML is the score")
                opened = musicxml

    if not a.no_open:
        if app is None:
            print("Open the score in MuseScore yourself.")
        else:
            print(f"opening {opened.name}")
            launch(app, opened)
    return 0


if __name__ == "__main__":
    sys.exit(main())
