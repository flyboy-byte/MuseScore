#!/usr/bin/env python3
"""Sung-class leap hold, then pair-hold the following note when the dest hold
would create a new real leap.

Diagnosis: LEAP-22.md. Pair-hold at song beats 146 and 170 is not legal:
holding G#3 on the following A2 eighth writes E F# G# B. The repair is
still frozen with the legality guard, then scored. Does not edit the engine.
Does not reconvert the MP3.

Frozen repair: after the current decoder, hold a real leap when the source
class is the tracked sung class on the destination beat and the destination
class is not, if order and chord survive. When that hold would create a new
real leap from the held pitch into the immediately following same-part note,
also hold that following note at the same source pitch if order and chord
survive on every slot of both notes. Do not move Bass off a pyin match
within 1.5 semitones.

Hymn path: rank3_cover_probe.decode_current, then this hold.
Song path: explain_chord_probe.voices_from_json of passed-studio.json.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("MKL_NUM_THREADS", "4")
os.environ.setdefault("NUMBA_NUM_THREADS", "4")
os.environ.setdefault(
    "TMPDIR",
    "<repo>/tools/audio2shapenote/lab/out/audio-import-run/.tmp",
)

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import dev_leap_check as dev
import weak_leap_probe as weak
import explain_chord_probe as chord
import rank3_cover_probe as rank3

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
SR, HOP = 22050, 512
BASS = 3
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
NAMES = "C C# D D# E F F# G G# A A# B".split()

GATE_FRAMES = 94.05
GATE_CLASH = 4.5
GATE_LEAPS = 22
GATE_BASS = 87
GATE_CLASS = 116


def midi_name(midi):
    midi = int(midi)
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def sung_pc(midi, beats, beat):
    if beat < 0 or beat >= len(beats) - 1:
        return None, None
    a = int(round(float(beats[beat]) * SR / HOP))
    b = int(round(float(beats[beat + 1]) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None, None
    sung = float(np.median(window))
    return int(round(sung)) % 12, sung


def note_legal(voices, part, start, dur, pitch):
    for slot in range(start, start + dur):
        now = sounding(voices, slot)
        trial = list(now)
        trial[part] = int(pitch)
        heard = [m for m in trial if m is not None]
        if len(heard) < 2 or not order_ok(trial) or not v2.is_chord({int(m) % 12 for m in heard}):
            return False
    return True


def bass_blocked(part, dest_midi, sung):
    return part == BASS and sung is not None and abs(int(dest_midi) - sung) <= 1.5


def hold_pair(voices, midi, beat_seconds):
    beats = np.asarray(beat_seconds, float)
    planned = []
    for part, notes in enumerate(voices):
        for i, (prev, dest) in enumerate(zip(notes, notes[1:])):
            gap = dest[0] - (prev[0] + prev[1])
            src, dst = int(prev[2]), int(dest[2])
            if gap > 4 or abs(dst - src) < 8:
                continue
            pc, sung = sung_pc(midi, beats, dest[0] // 2)
            if pc is None or (src % 12) != pc or (dst % 12) == pc:
                continue
            if bass_blocked(part, dst, sung):
                continue
            if not note_legal(voices, part, dest[0], dest[1], src):
                continue
            nxt = notes[i + 2] if i + 2 < len(notes) else None
            pair = False
            if nxt is not None:
                ngap = nxt[0] - (dest[0] + dest[1])
                creates = ngap <= 4 and abs(int(nxt[2]) - src) >= 8
                if creates:
                    _npc, nsung = sung_pc(midi, beats, nxt[0] // 2)
                    next_blocked = bass_blocked(part, nxt[2], nsung)
                    pair = (
                        (not next_blocked)
                        and note_legal(voices, part, dest[0], dest[1], src)
                        and note_legal(voices, part, nxt[0], nxt[1], src)
                    )
            planned.append((part, dest, src, nxt if pair else None, pair))
    if not planned:
        return voices, []
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(voices, slot) for slot in range(end)]
    fires = []
    for part, dest, src, nxt, pair in planned:
        for slot in range(dest[0], dest[0] + dest[1]):
            if slot < len(grid):
                grid[slot] = list(grid[slot])
                grid[slot][part] = src
        if pair and nxt is not None:
            for slot in range(nxt[0], nxt[0] + nxt[1]):
                if slot < len(grid):
                    grid[slot] = list(grid[slot])
                    grid[slot][part] = src
        fires.append((part, dest[0] / 2, src, int(dest[2]), pair, None if nxt is None else nxt[0] / 2))
    return chord.rebuild(voices, grid), fires


def bass_match(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    bass = voices[3]
    heard = hit = 0
    for i in range(len(beats) - 1):
        _pc, sung = sung_pc(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        slot = i * 2
        written = next((m for su, du, m in bass if su <= slot < su + du), None)
        if written is not None and abs(written - sung) <= 1.5:
            hit += 1
    return hit, heard


def class_cover(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    hit = heard = 0
    for i in range(len(beats) - 1):
        pc, _sung = sung_pc(midi, beats, i)
        if pc is None:
            continue
        heard += 1
        now = sounding(voices, i * 2)
        if any(m is not None and int(m) % 12 == pc for m in now):
            hit += 1
    return hit, heard


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    print(
        "FROZEN: after the current decoder, apply the sung-class leap hold. "
        "When that hold would create a new real leap into the immediately "
        "following same-part note, also hold that following note at the same "
        "source pitch if order and chord survive on every slot of both notes. "
        "Do not move Bass off a pyin match within 1.5 semitones.",
        flush=True,
    )
    print(
        f"GATES frozen: holdout frames >= {GATE_FRAMES}; song clash <= {GATE_CLASH}; "
        f"real leaps must fall below {GATE_LEAPS}; Bass >= {GATE_BASS}/148; "
        f"sung class >= {GATE_CLASS}/148. A class gain that leaves leaps unchanged "
        "is not adopted.",
        flush=True,
    )

    before, after = [], []
    hymn_moved = 0
    hymn_pair = 0
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = rank3.decode_current(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        midi = rank3.load_pyin(SONG / "dev-cache" / hymn["name"] / "pyin.npz", wav)
        fixed, fires = hold_pair(base, midi, report["beat_seconds"])
        hymn_moved += len(fires)
        hymn_pair += sum(1 for f in fires if f[4])
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(
            f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
            f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} clash {b['clash']:.1f}->{a['clash']:.1f} "
            f"leaps {b['leaps']}->{a['leaps']} held {len(fires)} pair {sum(1 for f in fires if f[4])}",
            flush=True,
        )
        for part, beat, src, dst, pair, nxt_beat in fires:
            print(
                f"  hymn hold {hymn['name']} {PARTS[part]} beat {beat} "
                f"{midi_name(src)}->{midi_name(dst)} pair={pair} next_beat={nxt_beat}",
                flush=True,
            )
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(
        f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
        f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f} "
        f"held {hymn_moved} pair {hymn_pair}",
        flush=True,
    )

    report = json.loads((SONG / "passed-studio.json").read_text())
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    base = chord.voices_from_json(report)
    fixed, fires = hold_pair(base, midi, report["beat_seconds"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = bass_match(base, report["beat_seconds"], midi)
    a_hit, _ = bass_match(fixed, report["beat_seconds"], midi)
    b_cls, h_cls = class_cover(base, report["beat_seconds"], midi)
    a_cls, _ = class_cover(fixed, report["beat_seconds"], midi)
    print(
        f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
        f"Bass {b_hit}/{heard}->{a_hit}/{heard} class {b_cls}/{h_cls}->{a_cls}/{h_cls} "
        f"held {len(fires)} pair {sum(1 for f in fires if f[4])} notes {b['notes']}->{a['notes']}",
        flush=True,
    )
    for part, beat, src, dst, pair, nxt_beat in fires:
        print(
            f"  hold {PARTS[part]} beat {beat} {midi_name(src)}->{midi_name(dst)} "
            f"pair={pair} next_beat={nxt_beat}",
            flush=True,
        )

    frames_ok = am["frames"] + 1e-9 >= GATE_FRAMES
    clash_ok = a["clash"] <= GATE_CLASH
    leaps_fall = a["leaps"] < GATE_LEAPS
    bass_ok = a_hit >= GATE_BASS
    class_ok = a_cls >= GATE_CLASS
    adopt = frames_ok and clash_ok and leaps_fall and bass_ok and class_ok
    print(
        f"GATES frames {am['frames']:.2f} clash {a['clash']} leaps {a['leaps']} "
        f"bass {a_hit} class {a_cls} leaps_fall {leaps_fall} "
        f"ADOPT={adopt}",
        flush=True,
    )


if __name__ == "__main__":
    main()
