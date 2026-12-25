#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Review a converted score and rewrite it after a small tweak.

    python3 adjust.py score.json
    python3 adjust.py show score.json
    python3 adjust.py rewrite score.json -o score.adjusted.musicxml
    python3 adjust.py rewrite score.json --key 3 --bpm 72 -o score.adjusted.musicxml
    python3 adjust.py score.json --move Lead 79.0 up
    python3 adjust.py listen recording.mp3 score.mp3 --report score.json --vocals vocals.wav

The review describes the writing. A rewrite rebuilds MusicXML from the report
and does not run the transcription engine. Key and tempo changes keep every
MIDI pitch. The original files stay as they are.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
CHORDS = [{0, 4, 7}, {0, 3, 7}, {0, 4, 7, 10}]
RARE = [{0, 3, 6}, {0, 4, 8}, {0, 3, 7, 10}, {0, 4, 7, 11}, {0, 3, 6, 10}, {0, 3, 6, 9}]


def midi_of(name):
    letter, rest, alter = name[0], name[1:], 0
    while rest[:1] in "-#":
        alter += -1 if rest[0] == "-" else 1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + STEP[letter] + alter


def name_of(midi):
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def is_chord(pcs):
    shapes = CHORDS + RARE if len(pcs) >= 3 else CHORDS[:2]
    return any(pcs <= {(x + r) % 12 for x in s} for s in shapes for r in range(12))


def load(path):
    report = json.loads(Path(path).read_text())
    if "notes" not in report or "voices" not in report:
        raise SystemExit(f"{path} is not a conversion report")
    return report


def grid_of(report):
    steps = [n["beats"] for n in report["notes"]] + [n["beat"] for n in report["notes"]]
    if any(abs(x * 4 - round(x * 4)) > 1e-6 for x in steps):
        return 4
    if any(abs(x * 2 - round(x * 2)) < 1e-6 and abs(x - round(x)) > 1e-6 for x in steps):
        return 2
    return 1


def sounding(report, beat):
    now = {}
    for note in report["notes"]:
        if note["beat"] <= beat < note["beat"] + note["beats"]:
            now[note["voice"]] = midi_of(note["pitch"])
    return now


def key_label(sharps):
    from music21 import key as m21key
    tonic = m21key.KeySignature(int(sharps)).asKey("major").tonic
    name = tonic.name.replace("-", "b")
    return f"{name} major"


def review(report):
    voices = report["voices"]
    fifths = report["sharps"]
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats_per_bar = int(str(report["time_signature"]).split("/")[0])
    pickup = float(report.get("pickup_beats") or 0)
    end = max(n["beat"] + n["beats"] for n in report["notes"])
    grid = grid_of(report)
    step = 1 / grid

    clashes, leaps, unisons = [], [], []
    beat = 0.0
    while beat < end - 1e-9:
        now = sounding(report, beat)
        pitches = [now[v] for v in voices if v in now]
        if len(pitches) >= 3 and not is_chord({p % 12 for p in pitches}):
            clashes.append(beat)
        if "Lead" in now and "Baritone" in now and now["Lead"] == now["Baritone"]:
            unisons.append(beat)
        beat += step

    by_voice = {v: [] for v in voices}
    for note in report["notes"]:
        by_voice[note["voice"]].append(note)
    for voice, notes in by_voice.items():
        notes.sort(key=lambda n: n["beat"])
        for a, b in zip(notes, notes[1:]):
            gap = b["beat"] - (a["beat"] + a["beats"])
            dist = abs(midi_of(b["pitch"]) - midi_of(a["pitch"]))
            if gap <= 2 and dist >= 8:
                leaps.append((voice, b["beat"], a["pitch"], b["pitch"], dist))

    def measure(beat):
        if pickup and beat < pickup:
            return 0
        return int((beat - pickup) // beats_per_bar) + 1

    lines = [
        f"score     {report.get('key', '?')}  {report['bpm']} BPM  {report['time_signature']}  pickup {pickup}",
        f"parts     {', '.join(voices)}  ({report.get('ensemble', '?')})",
        f"engine    {report.get('engine', '?')}",
        f"notes     {len(report['notes'])}",
        f"clashes   {len(clashes)} half-beats" + (f"  first measure {measure(clashes[0])}" if clashes else ""),
        f"leaps     {len(leaps)} of a sixth or more",
        f"unisons   Lead=Baritone on {len(unisons)} half-beats",
    ]
    if leaps:
        lines.append("worst leaps:")
        for voice, beat, src, dst, dist in sorted(leaps, key=lambda r: -r[4])[:8]:
            lines.append(f"  m.{measure(beat)}  {voice}  {src} -> {dst}  ({dist} semitones)  beat {beat:g}")
    off = [n for n in report["notes"] if midi_of(n["pitch"]) % 12 not in scale]
    if off:
        lines.append(f"outside the key: {len(off)} notes")
    lines.append("tweaks: rewrite --key N --bpm N --move PART BEAT STEP --octave PART BEAT DIR --drop PART BEAT --join")
    lines.append("listen: adjust.py listen recording.mp3 score.mp3 --report score.json --vocals vocals.wav")
    return "\n".join(lines), {"clashes": clashes, "leaps": leaps, "unisons": unisons}


def listen_beside(report_path):
    report_path = Path(report_path)
    found = []
    for name in (
        report_path.with_suffix(".listen.json"),
        report_path.parent / f"{report_path.stem}.listen.fixed.json",
        report_path.parent / f"{report_path.stem}.listen.window.json",
    ):
        if name.is_file():
            found.append(name)
    if not found:
        return None
    return max(found, key=lambda path: path.stat().st_mtime)


def listen_review(path):
    data = json.loads(Path(path).read_text())
    lines = [
        f"against the recording  sung class in the chord {data.get('sung_pitch_in_score')}% "
        f"of {data.get('beats_heard')} heard beats",
    ]
    within = data.get("part_within") or {}
    if within:
        parts = "  ".join(f"{name} {within[name]}%" for name in within)
        lines.append(f"written part within 1.5 semitones  {parts}")
    weak = data.get("weak_measures") or []
    if not weak:
        lines.append("measures where the recording and the score disagree: none over the thresholds")
    else:
        lines.append("measures where the recording and the score disagree:")
        for row in weak[:8]:
            lines.append(
                f"  m.{row['measure']:<3} {row['seconds']:6.1f}s  "
                f"sung pitch missing {row['sung_missing']:4.1f}%  heard {row['heard']}"
            )
    return "\n".join(lines)


def find_note(report, voice, beat):
    hits = [n for n in report["notes"] if n["voice"] == voice and abs(n["beat"] - float(beat)) < 1e-6]
    if len(hits) != 1:
        raise SystemExit(f"no single {voice} note starts at beat {float(beat):g}")
    return hits[0]


def apply_move(report, voice, beat, delta):
    note = find_note(report, voice, beat)
    midi = midi_of(note["pitch"]) + delta
    if not 24 <= midi <= 96:
        raise SystemExit(f"{name_of(midi)} is outside the written range")
    note["pitch"] = name_of(midi)
    note.pop("shape", None)


def apply_drop(report, voice, beat):
    note = find_note(report, voice, beat)
    report["notes"].remove(note)


def apply_join(report, voice=None, beat=None):
    joined = 0
    kept = []
    by_voice = {}
    for note in report["notes"]:
        by_voice.setdefault(note["voice"], []).append(note)
    for name, notes in by_voice.items():
        notes.sort(key=lambda n: n["beat"])
        current = None
        for note in notes:
            same = (current and current["pitch"] == note["pitch"]
                    and abs(current["beat"] + current["beats"] - note["beat"]) < 1e-6)
            chosen = voice is None or (name == voice and current and abs(current["beat"] - float(beat)) < 1e-6)
            if same and chosen:
                current["beats"] += note["beats"]
                joined += 1
            else:
                current = dict(note)
                kept.append(current)
    if voice is not None and joined != 1:
        raise SystemExit(f"cannot join {voice} at beat {float(beat):g}")
    report["notes"] = kept
    return joined


def note_keys(report):
    return [(n["voice"], n["beat"], midi_of(n["pitch"]), n["beats"]) for n in report["notes"]]


def rewrite(report, musicxml, report_path):
    from audio2shapenote import ENSEMBLES, build_score

    grid = grid_of(report)
    voices = []
    for name in report["voices"]:
        part = []
        for note in report["notes"]:
            if note["voice"] != name:
                continue
            start = int(round(note["beat"] * grid))
            dur = max(1, int(round(note["beats"] * grid)))
            part.append((start, dur, midi_of(note["pitch"])))
        voices.append(part)
    beats = int(str(report["time_signature"]).split("/")[0])
    ensemble = report.get("ensemble") or "mixed"
    count = len(report["voices"])
    voice_set = ENSEMBLES.get(ensemble, ENSEMBLES["mixed"])[count]
    title = Path(musicxml).stem
    score, written = build_score(
        voices, voice_set, report["bpm"], beats, report.get("pickup_beats") or 0,
        grid, report["sharps"], report.get("system") or "aikin", title)
    score.write("musicxml", fp=str(musicxml))
    report["notes"] = written
    report["key"] = key_label(report["sharps"])
    report["output"] = str(musicxml)
    Path(report_path).write_text(json.dumps(report, indent=2) + "\n")


def parse_step(step):
    delta = {"up": 1, "down": -1}.get(step)
    if delta is None:
        delta = int(step)
    return delta


def apply_tweaks(report, move=None, octave=None, drop=None, join=False, join_one=None,
                 key=None, bpm=None):
    changed = False
    if key is not None:
        report["sharps"] = int(key)
        report["key"] = key_label(report["sharps"])
        changed = True
    if bpm is not None:
        report["bpm"] = float(bpm)
        changed = True
    if move:
        apply_move(report, move[0], float(move[1]), parse_step(move[2]))
        changed = True
    if octave:
        direction = {"up": 12, "down": -12}.get(octave[2])
        if direction is None:
            raise SystemExit("--octave wants up or down")
        apply_move(report, octave[0], float(octave[1]), direction)
        changed = True
    if drop:
        apply_drop(report, drop[0], float(drop[1]))
        changed = True
    if join_one:
        print(f"joined    {apply_join(report, join_one[0], join_one[1])} repeated notes")
        changed = True
    elif join:
        print(f"joined    {apply_join(report)} repeated notes")
        changed = True
    return changed


def write_result(report, report_path, output):
    out = Path(output).expanduser() if output else report_path.with_suffix(".adjusted.musicxml")
    out_report = out.with_suffix(".json")
    if out.resolve() == report_path.resolve():
        raise SystemExit("choose a new output path")
    rewrite(report, out, out_report)
    print(f"wrote {out}")
    print(f"wrote {out_report}")
    print(review(load(out_report))[0])
    return 0


def add_tweak_flags(ap):
    ap.add_argument("--move", nargs=3, metavar=("PART", "BEAT", "STEP"),
                    help="move one note up, down, or by a signed semitone count")
    ap.add_argument("--octave", nargs=3, metavar=("PART", "BEAT", "DIR"),
                    help="move one note up or down an octave")
    ap.add_argument("--drop", nargs=2, metavar=("PART", "BEAT"))
    ap.add_argument("--join", nargs="*", metavar="PART",
                    help="join neighbouring notes of the same pitch; optionally PART BEAT")
    ap.add_argument("--key", type=int, help="respell into this many sharps; MIDI stays put")
    ap.add_argument("--bpm", type=float, help="rewrite the metronome mark only")
    ap.add_argument("-o", "--output", help="MusicXML to write; default is beside the report")


def join_args(value):
    if value is None:
        return False, None
    if len(value) == 0:
        return True, None
    if len(value) == 2:
        return False, (value[0], value[1])
    raise SystemExit("--join wants either no arguments or PART BEAT")


def run_show(report_path):
    report = load(report_path)
    print(review(report)[0])
    return 0


def run_listen(argv):
    import listen
    return listen.main(argv)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "listen":
        return run_listen(argv[1:])
    if argv and argv[0] in {"show", "rewrite"}:
        command = argv[0]
        ap = argparse.ArgumentParser(description="Review a converted score and apply a small tweak")
        ap.add_argument("report", help="conversion report (.json)")
        if command == "rewrite":
            add_tweak_flags(ap)
        a = ap.parse_args(argv[1:])
        report_path = Path(a.report).expanduser().resolve()
        report = load(report_path)
        print(review(report)[0])
        heard = listen_beside(report_path)
        if heard is not None:
            print(listen_review(heard))
        if command == "show":
            return 0
        join, join_one = join_args(a.join)
        changed = apply_tweaks(report, a.move, a.octave, a.drop, join, join_one, a.key, a.bpm)
        # An identity rewrite is the proof that the report can rebuild the page.
        if not changed and a.output is None:
            a.output = str(report_path.with_suffix(".adjusted.musicxml"))
        return write_result(report, report_path, a.output)

    ap = argparse.ArgumentParser(description="Review a converted score and apply a small tweak")
    ap.add_argument("report", help="conversion report (.json)")
    add_tweak_flags(ap)
    a = ap.parse_args(argv)

    report_path = Path(a.report).expanduser().resolve()
    report = load(report_path)
    print(review(report)[0])
    heard = listen_beside(report_path)
    if heard is not None:
        print(listen_review(heard))
    join, join_one = join_args(a.join)
    changed = apply_tweaks(report, a.move, a.octave, a.drop, join, join_one, a.key, a.bpm)
    if not changed:
        return 0
    return write_result(report, report_path, a.output)


if __name__ == "__main__":
    sys.exit(main())
