#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Audio to notes, then a review, then lyrics.

    python3 pipeline.py song.mp3 --voices 4 --ensemble male
    python3 pipeline.py song.mp3 --out-dir lab/out/song

Stage 1 writes the score. Stage 2 prints the adjustment review. Stage 3
transcribes the vocal stem and places the words on the Lead, or on the highest
sounding part when Lead is silent. Each stage leaves its files in the output folder.
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(cmd):
    print("+ " + " ".join(str(c) for c in cmd), flush=True)
    subprocess.check_call(cmd)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Recording to notes, review, and lyrics")
    ap.add_argument("audio")
    ap.add_argument("-o", "--output", help="score to write; default is <out-dir>/score.mscz")
    ap.add_argument("--out-dir", help="folder for the score, review, and lyrics")
    ap.add_argument("--voices", type=int, default=0, choices=[0, 1, 2, 3, 4])
    ap.add_argument("--ensemble", choices=["auto", "mixed", "male"], default="auto")
    ap.add_argument("--separate", choices=["auto", "on", "off"], default="auto")
    ap.add_argument("--engine", choices=["auto", "classic", "v2"], default="auto")
    ap.add_argument("--system", choices=["aikin", "funk", "walker", "4shape"], default="aikin")
    ap.add_argument("--time-sig", default="auto")
    ap.add_argument("--bpm", type=float)
    ap.add_argument("--title")
    ap.add_argument("--skip-notes", action="store_true", help="reuse a score already in the output folder")
    ap.add_argument("--skip-lyrics", action="store_true")
    ap.add_argument("--no-open", action="store_true", help="accepted so the studio command can pass it through")
    a = ap.parse_args(argv)

    audio = Path(a.audio).expanduser().resolve()
    if not audio.is_file():
        raise SystemExit(f"no recording at {audio}")
    out = Path(a.out_dir).expanduser() if a.out_dir else audio.with_suffix("")
    out.mkdir(parents=True, exist_ok=True)
    score = Path(a.output).expanduser() if a.output else out / "score.mscz"
    musicxml = score if score.suffix.lower() != ".mscz" else score.with_suffix(".musicxml")
    report = musicxml.with_suffix(".json")
    py = sys.executable

    print("1  notes", flush=True)
    if a.skip_notes:
        if not (musicxml.is_file() and report.is_file()):
            raise SystemExit(f"--skip-notes needs {musicxml} and {report}")
        print(f"   reusing {musicxml}")
    else:
        cmd = [py, str(HERE / "studio.py"), str(audio), "-o", str(score), "--no-open",
               "--voices", str(a.voices), "--ensemble", a.ensemble, "--engine", a.engine,
               "--system", a.system, "--separate", a.separate, "--time-sig", a.time_sig,
               "--keep-vocals", str(out / "vocals.wav")]
        if a.bpm is not None:
            cmd += ["--bpm", str(a.bpm)]
        if a.title:
            cmd += ["--title", a.title]
        run(cmd)

    print("2  review", flush=True)
    run([py, str(HERE / "adjust.py"), "show", str(report)])

    print("3  lyrics", flush=True)
    final = score if score.exists() else musicxml
    if a.skip_lyrics:
        print("   skipped")
        print(f"score  {final}")
        open_score(final, a.no_open)
        return 0
    vocals = out / "vocals.wav"
    # The converter keeps the isolated vocal stem only when asked.
    # A stem saved beside the score is used when it is there.
    stem = vocals if vocals.is_file() else audio
    words = out / "words.json"
    lyric_py = HERE / ".lyrics-venv" / "bin" / "python"
    if not lyric_py.is_file():
        print("   lyric engine is not installed. Notes and review are ready.")
        print(f"   score  {final}")
        open_score(final, a.no_open)
        return 0
    run([str(lyric_py), str(HERE / "lyrics.py"), str(stem), "-o", str(words)])
    source_xml = musicxml if musicxml.is_file() else score
    placed = out / "score.lyrics.musicxml"
    run([py, str(HERE / "lyrics.py"), "--apply", str(words), str(source_xml),
         "--report", str(report), "-o", str(placed)])
    print(f"score  {placed}")
    open_score(placed, a.no_open)
    return 0


def open_score(path, no_open):
    if no_open:
        return
    import studio
    app = studio.find_musescore()
    if app is None:
        print("Open the score in MuseScore yourself.")
        return
    print(f"opening {Path(path).name}")
    studio.launch(app, path)


if __name__ == "__main__":
    sys.exit(main())
