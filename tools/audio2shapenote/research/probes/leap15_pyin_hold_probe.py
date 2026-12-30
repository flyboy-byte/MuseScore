#!/usr/bin/env python3
"""Hold a Bass leap whose destination half-beat pyin stayed on the source.

Frozen from LEAP-15.md before scoring. Does not edit the engine. Does not
reconvert the MP3.

Fire only when destination half-beat pyin is within 1.5 semitones of the
source and more than 1.5 from the destination. Rewrite the destination onto
the source when SATB and chord survive. If real leaps do not fall, rewrite
the following Bass note onto an in-range pitch within 7 semitones of the
held pitch, keeping SATB and chord, preferring the rewrite that drops the
most leaps and then the pitch closest to the held pitch. Undo if leaps
still do not fall.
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
SR, HOP = 22050, 512
BASS = 3
BASS_RANGE = (36, 55)

GATE_FRAMES = 94.05
GATE_CLASH = 4.5
GATE_LEAPS = 15
GATE_BASS = 87
GATE_CLASS = 117


def midi_name(midi):
    midi = int(midi)
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def rewrite_note(voices, part, idx, pitch):
    out = [list(notes) for notes in voices]
    su, du, _old = out[part][idx]
    out[part][idx] = (su, du, int(pitch))
    return out


def note_legal(voices, part, idx, pitch):
    su, du, _old = voices[part][idx]
    trial = rewrite_note(voices, part, idx, pitch)
    for slot in range(su, su + du):
        now = sounding(trial, slot)
        heard = [m for m in now if m is not None]
        if len(heard) < 2 or not order_ok(now) or not v2.is_chord({int(m) % 12 for m in heard}):
            return False
    return True


def slot_times(beats, slot):
    beats = np.asarray(beats, float)
    beat = slot / 2.0
    i = int(np.floor(beat))
    frac = beat - i
    if i >= len(beats) - 1:
        t0 = float(beats[-1])
    else:
        t0 = float(beats[i]) + frac * (float(beats[i + 1]) - float(beats[i]))
    beat2 = (slot + 1) / 2.0
    j = int(np.floor(beat2))
    frac2 = beat2 - j
    if j >= len(beats) - 1:
        t1 = float(beats[-1])
    else:
        t1 = float(beats[j]) + frac2 * (float(beats[j + 1]) - float(beats[j]))
    if t1 <= t0:
        t1 = t0 + 0.2
    return t0, t1


def pyin_median(midi, t0, t1):
    a = int(round(t0 * SR / HOP))
    b = int(round(t1 * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def repair(voices, beat_seconds, pyin_midi):
    beats = np.asarray(beat_seconds, float)
    fires = []
    changed = True
    while changed:
        changed = False
        before = weak.real_leaps(voices)
        best = None
        notes = voices[BASS]
        for i, (src, dest) in enumerate(zip(notes, notes[1:])):
            gap = dest[0] - (src[0] + src[1])
            src_m, dst_m = int(src[2]), int(dest[2])
            if gap > 4 or abs(dst_m - src_m) < 8:
                continue
            t0, t1 = slot_times(beats, dest[0])
            sung = pyin_median(pyin_midi, t0, t1)
            if sung is None:
                continue
            if abs(src_m - sung) > 1.5 or abs(dst_m - sung) <= 1.5:
                continue
            if not note_legal(voices, BASS, i + 1, src_m):
                continue
            held = rewrite_note(voices, BASS, i + 1, src_m)
            after = weak.real_leaps(held)
            chosen = held
            next_pitch = None
            if after >= before:
                if i + 2 >= len(notes):
                    continue
                nxt = notes[i + 2]
                lo, hi = BASS_RANGE
                cands = []
                for pitch in range(lo, hi + 1):
                    if pitch == int(nxt[2]):
                        continue
                    if abs(pitch - src_m) > 7:
                        continue
                    if not note_legal(held, BASS, i + 2, pitch):
                        continue
                    trial = rewrite_note(held, BASS, i + 2, pitch)
                    trial_leaps = weak.real_leaps(trial)
                    if trial_leaps >= before:
                        continue
                    cands.append((before - trial_leaps, -abs(pitch - src_m), -pitch, pitch, trial, trial_leaps))
                if not cands:
                    continue
                cands.sort(reverse=True)
                _drop, _dist, _neg, next_pitch, chosen, after = cands[0]
            key = (before - after, -dest[0])
            if best is None or key > best[0]:
                best = (key, chosen, (dest[0] / 2, src_m, dst_m, sung, next_pitch, before, after))
        if best is not None:
            voices = best[1]
            fires.append(best[2])
            changed = True
    return voices, fires


def bass_match(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    bass = voices[3]
    heard = hit = 0
    for i in range(len(beats) - 1):
        sung = pyin_median(midi, float(beats[i]), float(beats[i + 1]))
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
        sung = pyin_median(midi, float(beats[i]), float(beats[i + 1]))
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
        "FROZEN: hold a Bass leap destination on the source pitch when "
        "destination half-beat pyin matches the source and not the "
        "destination. If leaps do not fall, step the following Bass note "
        "onto a pitch within a fifth of the held pitch. Undo if leaps still "
        "do not fall.",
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
        fixed, fires = repair(base, report["beat_seconds"], midi)
        hymn_moved += len(fires)
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(
            f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
            f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} clash {b['clash']:.1f}->{a['clash']:.1f} "
            f"leaps {b['leaps']}->{a['leaps']} moved {len(fires)}",
            flush=True,
        )
        for beat, src, dst, sung, nxt, lb, la in fires:
            extra = "" if nxt is None else f" next->{midi_name(nxt)}"
            print(
                f"  bass beat {beat} {midi_name(src)}->{midi_name(dst)} "
                f"pyin {sung:.2f}{extra} leaps {lb}->{la}",
                flush=True,
            )
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(
        f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
        f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f} moved {hymn_moved}",
        flush=True,
    )

    report = json.loads((SONG / "passed-studio.json").read_text())
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    base = chord.voices_from_json(report)
    fixed, fires = repair(base, report["beat_seconds"], midi)
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = bass_match(base, report["beat_seconds"], midi)
    a_hit, _ = bass_match(fixed, report["beat_seconds"], midi)
    b_cls, h_cls = class_cover(base, report["beat_seconds"], midi)
    a_cls, _ = class_cover(fixed, report["beat_seconds"], midi)
    print(
        f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
        f"Bass {b_hit}/{heard}->{a_hit}/{heard} class {b_cls}/{h_cls}->{a_cls}/{h_cls} "
        f"moved {len(fires)} notes {b['notes']}->{a['notes']}",
        flush=True,
    )
    for beat, src, dst, sung, nxt, lb, la in fires:
        extra = "" if nxt is None else f" next->{midi_name(nxt)}"
        print(
            f"  bass beat {beat} {midi_name(src)}->{midi_name(dst)} "
            f"pyin {sung:.2f}{extra} leaps {lb}->{la}",
            flush=True,
        )
    frames_ok = am["frames"] + 1e-9 >= GATE_FRAMES
    clash_ok = a["clash"] <= GATE_CLASH
    leaps_fall = a["leaps"] < GATE_LEAPS and a["leaps"] < b["leaps"]
    bass_ok = a_hit >= GATE_BASS
    class_ok = a_cls >= GATE_CLASS
    adopt = frames_ok and clash_ok and leaps_fall and bass_ok and class_ok
    print(
        f"GATES frames {am['frames']:.2f} clash {a['clash']} leaps {a['leaps']} "
        f"bass {a_hit} class {a_cls} leaps_fall {leaps_fall} ADOPT={adopt}",
        flush=True,
    )


if __name__ == "__main__":
    main()
