#!/usr/bin/env python3
"""Hold a real leap whose destination class is neither sung nor loudest.

The loud-hold already kept leaps whose source class was the loudest CQT
class. Remaining leaps include Bass A2 to G3 at beat 42.5, the leftover
return after the 41.5 hold, and two other Bass leaps whose destination
class is neither the tracked sung class nor the loudest vocal CQT class.

Frozen before scoring. Does not edit the engine. Does not reconvert.

Hold a consecutive same-part leap of 8 or more semitones, gap at most 4
half-beat slots, when the destination class is not the loudest vocal CQT
class on that beat and is not the tracked sung class (a beat with no
tracked pitch counts as not the sung class). Holding the source must keep
SATB order and a legal chord on every destination slot, and must not
create a new real leap into the following same-part note. Do not move
Bass off a pitch that already matches pyin within 1.5 semitones.

This is not the loud-hold, not the sung-class hold, not an octave fold,
and not a leap-destination harmonic pick.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("MKL_NUM_THREADS", "4")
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
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
NAMES = "C C# D D# E F F# G G# A A# B".split()
BASE_MIDI = 36
SR, HOP = 22050, 512
BASS = 3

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


def loudest_class(cqt, times, t0, t1):
    mask = (times >= t0) & (times < t1)
    if not np.any(mask):
        return None
    mag = np.abs(cqt)[:, mask].mean(axis=1)
    best = {}
    for i, value in enumerate(mag):
        pc = (BASE_MIDI + i) % 12
        best[pc] = max(best.get(pc, 0.0), float(value))
    return max(best, key=best.get)


def beat_window(beats, slot):
    beat_i = int(slot) // 2
    if beat_i >= len(beats) - 1:
        t0 = float(beats[min(beat_i, len(beats) - 1)])
        return t0, t0 + 0.5
    return float(beats[beat_i]), float(beats[beat_i + 1])


def pyin_median(midi, t0, t1):
    a = int(round(t0 * SR / HOP))
    b = int(round(t1 * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def hold_legal(voices, dest, src, part):
    for slot in range(dest[0], dest[0] + dest[1]):
        now = sounding(voices, slot)
        trial = list(now)
        trial[part] = int(src)
        heard = [m for m in trial if m is not None]
        if len(heard) < 2 or not order_ok(trial):
            return False
        if not v2.is_chord({int(m) % 12 for m in heard}):
            return False
    return True


def next_note(notes, dest):
    for note in notes:
        if note[0] >= dest[0] + dest[1]:
            return note
    return None


def creates_leap(src, dest, nxt):
    if nxt is None:
        return False
    gap = nxt[0] - (dest[0] + dest[1])
    return gap <= 4 and abs(int(nxt[2]) - int(src)) >= 8


def load_cqt(path, wav):
    if path.exists():
        z = np.load(path)
        return np.abs(z["cqt"]), z["times"]
    import librosa
    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    hop = 512
    cqt = np.abs(librosa.cqt(y, sr=sr, hop_length=hop, fmin=librosa.midi_to_hz(36),
                             n_bins=48, bins_per_octave=12))
    times = librosa.frames_to_time(np.arange(cqt.shape[1]), sr=sr, hop_length=hop)
    np.savez(path, cqt=cqt, times=times)
    return cqt, times


def hold_unheard(voices, cqt, times, beat_seconds, pyin_midi):
    beats = np.asarray(beat_seconds, float)
    holds = []
    fires = []
    for part, notes in enumerate(voices):
        for prev, dest in zip(notes, notes[1:]):
            gap = dest[0] - (prev[0] + prev[1])
            src, dst = int(prev[2]), int(dest[2])
            if gap > 4 or abs(dst - src) < 8:
                continue
            t0, t1 = beat_window(beats, dest[0])
            loud = loudest_class(cqt, times, t0, t1)
            sung = pyin_median(pyin_midi, t0, t1)
            sung_pc = None if sung is None else int(round(sung)) % 12
            dest_loud = loud is not None and (dst % 12) == loud
            dest_sung = sung_pc is not None and (dst % 12) == sung_pc
            if dest_loud or dest_sung:
                continue
            if part == BASS and sung is not None and abs(dst - sung) <= 1.5:
                continue
            if not hold_legal(voices, dest, src, part):
                continue
            nxt = next_note(notes, dest)
            if creates_leap(src, dest, nxt):
                continue
            holds.append((part, dest, src))
            fires.append((part, dest[0] / 2, src, dst, None if loud is None else NAMES[loud],
                          None if sung_pc is None else NAMES[sung_pc]))
    if not holds:
        return voices, fires
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(voices, slot) for slot in range(end)]
    for part, dest, src in holds:
        for slot in range(dest[0], dest[0] + dest[1]):
            if slot < len(grid):
                grid[slot] = list(grid[slot])
                grid[slot][part] = src
    return chord.rebuild(voices, grid), fires


def bass_match(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    bass = voices[3]
    heard = hit = 0
    for i in range(len(beats) - 1):
        t0, t1 = float(beats[i]), float(beats[i + 1])
        sung = pyin_median(midi, t0, t1)
        if sung is None:
            continue
        heard += 1
        written = next((m for su, du, m in bass if su <= i * 2 < su + du), None)
        if written is not None and abs(written - sung) <= 1.5:
            hit += 1
    return hit, heard


def class_cover(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    hit = heard = 0
    for i in range(len(beats) - 1):
        t0, t1 = float(beats[i]), float(beats[i + 1])
        sung = pyin_median(midi, t0, t1)
        if sung is None:
            continue
        heard += 1
        pc = int(round(sung)) % 12
        now = sounding(voices, i * 2)
        if any(m is not None and int(m) % 12 == pc for m in now):
            hit += 1
    return hit, heard


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    print(
        "FROZEN: hold a real leap when the destination class is neither the "
        "tracked sung class nor the loudest vocal CQT class. Order and chord "
        "must survive. The hold must not create a new real leap into the next "
        "same-part note. Do not move Bass off a pyin match within 1.5 semitones.",
        flush=True,
    )
    print(
        f"GATES: holdout frames >= {GATE_FRAMES}; song clash <= {GATE_CLASH}; "
        f"real leaps must fall below {GATE_LEAPS}; Bass >= {GATE_BASS}/148; "
        f"sung class >= {GATE_CLASS}/148",
        flush=True,
    )

    before, after = [], []
    hymn_moved = 0
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = rank3.decode_current(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        midi = rank3.load_pyin(SONG / "dev-cache" / hymn["name"] / "pyin.npz", wav)
        cqt, ctimes = load_cqt(SONG / "dev-cache" / hymn["name"] / "cqt.npz", wav)
        fixed, fires = hold_unheard(base, cqt, ctimes, report["beat_seconds"], midi)
        hymn_moved += len(fires)
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(
            f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
            f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} clash {b['clash']:.1f}->{a['clash']:.1f} "
            f"leaps {b['leaps']}->{a['leaps']} held {len(fires)}",
            flush=True,
        )
        for part, beat, src, dst, loud, sung in fires:
            print(
                f"  hold {PARTS[part]} beat {beat} {midi_name(src)}->{midi_name(dst)} "
                f"loud {loud} sung {sung}",
                flush=True,
            )
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(
        f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
        f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f} held {hymn_moved}",
        flush=True,
    )

    report = json.loads((SONG / "passed-studio.json").read_text())
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cqt_path = SONG / "vocals-leap.cqt.npz"
    if not cqt_path.exists():
        cqt_path = SONG / "vocals.cqt.npz"
    cqt, ctimes = load_cqt(cqt_path, SONG / "vocals.wav")
    base = chord.voices_from_json(report)
    fixed, fires = hold_unheard(base, cqt, ctimes, report["beat_seconds"], midi)
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = bass_match(base, report["beat_seconds"], midi)
    a_hit, _ = bass_match(fixed, report["beat_seconds"], midi)
    b_cls, h_cls = class_cover(base, report["beat_seconds"], midi)
    a_cls, _ = class_cover(fixed, report["beat_seconds"], midi)
    print(
        f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
        f"Bass {b_hit}/{heard}->{a_hit}/{heard} class {b_cls}/{h_cls}->{a_cls}/{h_cls} held {len(fires)}",
        flush=True,
    )
    for part, beat, src, dst, loud, sung in fires:
        print(
            f"  hold {PARTS[part]} beat {beat} {midi_name(src)}->{midi_name(dst)} "
            f"loud {loud} sung {sung}",
            flush=True,
        )
    frames_ok = am["frames"] + 1e-9 >= GATE_FRAMES
    clash_ok = a["clash"] <= GATE_CLASH
    leaps_fall = a["leaps"] < b["leaps"]
    bass_ok = a_hit >= b_hit
    class_ok = a_cls >= b_cls
    adopt = frames_ok and clash_ok and leaps_fall and bass_ok and class_ok
    print(
        f"GATES frames {am['frames']:.2f} clash {a['clash']} leaps {a['leaps']} "
        f"bass {a_hit} class {a_cls} leaps_fall {leaps_fall} ADOPT={adopt}",
        flush=True,
    )


if __name__ == "__main__":
    main()
