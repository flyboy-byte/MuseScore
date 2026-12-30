#!/usr/bin/env python3
"""Hold a real leap when the destination class is not the loudest vocal CQT class.

Diagnosis table: LEAP-24.md. The repair is frozen before hymn or song scoring.
Does not edit the engine. Does not reconvert the MP3. Does not rerun the model
search.

Frozen repair: hold a consecutive same-part leap of 8 or more semitones,
gap at most 4 half-beat slots, when the destination pitch class is not the
loudest class in the destination beat's vocal CQT and the source pitch
class is. Holding the source pitch must keep SATB order and a legal chord
on every slot of the destination note. Do not move Bass off a pitch that
already matches pyin within 1.5 semitones.

Hymn path: rank3_cover_probe.decode_current.
Song path: explain_chord_probe.voices_from_json of passed-studio.json.

This is not an octave fold, not a weak-leap sure floor, not a Bass contour
hold, not a louder-fundamental Bass leap hold, and not a leap-destination
harmonic pick.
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
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
NAMES = "C C# D D# E F F# G G# A A# B".split()
BASE_MIDI = 36
SR, HOP = 22050, 512
BASS = 3

# Gates frozen before scoring.
GATE_FRAMES_HOLD = 94.03
GATE_CLASH = 4.5
GATE_LEAPS = 24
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
        return t0, t0 + 0.5, beat_i
    return float(beats[beat_i]), float(beats[beat_i + 1]), beat_i


def pyin_median(midi, t0, t1):
    a = int(round(t0 * SR / HOP))
    b = int(round(t1 * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def real_leap_rows(voices):
    rows = []
    for part, notes in enumerate(voices):
        for prev, dest in zip(notes, notes[1:]):
            gap = dest[0] - (prev[0] + prev[1])
            if gap > 4:
                continue
            if abs(int(dest[2]) - int(prev[2])) < 8:
                continue
            rows.append((part, prev, dest, gap))
    return rows


def hold_legal(voices, dest, src_midi, part):
    for slot in range(dest[0], dest[0] + dest[1]):
        now = sounding(voices, slot)
        trial = list(now)
        trial[part] = int(src_midi)
        heard = [m for m in trial if m is not None]
        if len(heard) < 2 or not order_ok(trial):
            return False
        if not v2.is_chord({int(m) % 12 for m in heard}):
            return False
    return True


def diagnose(voices, cqt, times, beat_seconds, pyin_midi):
    beats = np.asarray(beat_seconds, float)
    rows = []
    for part, prev, dest, gap in real_leap_rows(voices):
        t0, t1, _ = beat_window(beats, dest[0])
        loud = loudest_class(cqt, times, t0, t1)
        src, dst = int(prev[2]), int(dest[2])
        sung = pyin_median(pyin_midi, t0, t1)
        sung_pc = None if sung is None else int(round(sung)) % 12
        bass_pyin = (
            part == BASS
            and sung is not None
            and abs(dst - sung) <= 1.5
        )
        satb_chord = hold_legal(voices, dest, src, part)
        dest_loud = loud is not None and (dst % 12) == loud
        src_loud = loud is not None and (src % 12) == loud
        dest_sung = sung_pc is not None and (dst % 12) == sung_pc
        pyin_hit = sung is not None and abs(dst - sung) <= 1.5
        fire = (
            (not dest_loud)
            and src_loud
            and satb_chord
            and not bass_pyin
        )
        rows.append({
            "part": PARTS[part],
            "part_i": part,
            "slot": dest[0],
            "beat": dest[0] / 2.0,
            "src": src,
            "dst": dst,
            "semis": abs(dst - src),
            "gap": gap,
            "dur": dest[1],
            "loud": loud,
            "dest_loud": dest_loud,
            "src_loud": src_loud,
            "dest_sung": dest_sung,
            "satb_chord": satb_chord,
            "bass_pyin": bass_pyin,
            "pyin_hit": pyin_hit,
            "sung": sung,
            "fire": fire,
            "dest": dest,
        })
    return rows


def hold_loud(voices, cqt, times, beat_seconds, pyin_midi):
    rows = diagnose(voices, cqt, times, beat_seconds, pyin_midi)
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(voices, slot) for slot in range(end)]
    fires = []
    for row in rows:
        if not row["fire"]:
            continue
        dest = row["dest"]
        part = row["part_i"]
        src = row["src"]
        for slot in range(dest[0], dest[0] + dest[1]):
            if slot < len(grid):
                grid[slot] = list(grid[slot])
                grid[slot][part] = src
        fires.append(row)
    return chord.rebuild(voices, grid), fires, rows


def load_cqt(path):
    z = np.load(path)
    return np.abs(z["cqt"]), z["times"]


def load_song_pyin():
    return np.load(SONG / "passed-studio.pyin.npz")["midi"]


def print_table(rows):
    print(
        "part slot src dst semis dur dest_sung dest_loud src_loud "
        "hold pyin_hit bass_pyin fire",
        flush=True,
    )
    for row in rows:
        print(
            f"{row['part']:8} {row['slot']:3d} {midi_name(row['src']):4} "
            f"{midi_name(row['dst']):4} {row['semis']:2d} {row['dur']} "
            f"dest_sung={int(row['dest_sung'])} destL={int(row['dest_loud'])} "
            f"srcL={int(row['src_loud'])} hold={int(row['satb_chord'])} "
            f"pyin_hit={int(row['pyin_hit'])} bass_pyin={int(row['bass_pyin'])} "
            f"fire={int(row['fire'])}",
            flush=True,
        )


def verdict_of(frames, clash, leaps, bass, sung_class):
    frames_ok = frames + 1e-9 >= GATE_FRAMES_HOLD
    clash_ok = clash <= GATE_CLASH
    leaps_ok = leaps < GATE_LEAPS
    bass_ok = bass >= GATE_BASS
    class_ok = sung_class >= GATE_CLASS
    if frames_ok and clash_ok and leaps_ok and bass_ok and class_ok:
        return "KEEP", []
    failed = []
    if not frames_ok:
        failed.append(f"held-out frames {frames:.2f} < {GATE_FRAMES_HOLD}")
    if not clash_ok:
        failed.append(f"song clash {clash} > {GATE_CLASH}")
    if not leaps_ok:
        failed.append(f"real leaps {leaps} did not fall below {GATE_LEAPS}")
    if not bass_ok:
        failed.append(f"Bass {bass}/148 < {GATE_BASS}/148")
    if not class_ok:
        failed.append(f"sung class {sung_class}/148 < {GATE_CLASS}/148")
    if leaps_ok and (not frames_ok or not bass_ok):
        return "REJECT", failed
    if not leaps_ok:
        return "NOT ADOPTED", failed
    return "REJECT", failed


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    print("DIAGNOSIS first, then freeze, then score. Engine not edited.", flush=True)
    report = json.loads((SONG / "passed-studio.json").read_text())
    base = chord.voices_from_json(report)
    pyin_midi = load_song_pyin()
    cqt, ctimes = load_cqt(SONG / "vocals.cqt.npz")
    b = weak.score_voices(base, report)
    b_hit, heard = weak.bass_match(base, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(base, report)
    print(
        f"SONG before clash {b['clash']} leaps {b['leaps']} "
        f"Bass {b_hit}/{heard} class {b_cls}/{h_cls} notes {b['notes']}",
        flush=True,
    )
    rows = diagnose(base, cqt, ctimes, report["beat_seconds"], pyin_midi)
    print(f"LEAPS {len(rows)}", flush=True)
    print_table(rows)
    dest_loud = sum(1 for r in rows if r["dest_loud"])
    dest_sung = sum(1 for r in rows if r["dest_sung"])
    hold_ok = sum(1 for r in rows if r["satb_chord"])
    pyin_hit = sum(1 for r in rows if r["pyin_hit"])
    bass_pyin = sum(1 for r in rows if r["bass_pyin"])
    src_and_not = sum(1 for r in rows if (not r["dest_loud"]) and r["src_loud"])
    fires = [r for r in rows if r["fire"]]
    print(
        f"SUMMARY dest_sung {dest_sung}/{len(rows)} dest_loudest {dest_loud}/{len(rows)} "
        f"hold {hold_ok}/{len(rows)} pyin_hit {pyin_hit}/{len(rows)} "
        f"bass_pyin {bass_pyin} dest_not_and_src_loudest {src_and_not} "
        f"candidate_fires {len(fires)}",
        flush=True,
    )
    for row in fires:
        print(
            f"  candidate {row['part']} slot {row['slot']} "
            f"{midi_name(row['src'])}->{midi_name(row['dst'])}",
            flush=True,
        )

    print(
        "FROZEN repair: hold a real leap when dest class is not the loudest "
        "vocal CQT class on that beat and source class is; holding source "
        "keeps SATB order and a legal chord; do not move Bass off a pyin "
        "match within 1.5 semitones.",
        flush=True,
    )
    print(
        f"GATES frozen: holdout frames >= {GATE_FRAMES_HOLD}; "
        f"song clash <= {GATE_CLASH}; real leaps must fall below {GATE_LEAPS}; "
        f"Bass >= {GATE_BASS}/148; sung class >= {GATE_CLASS}/148",
        flush=True,
    )
    if "--diagnose-only" in sys.argv:
        return

    before, after = [], []
    hymn_moved = 0
    hymn_fires = []
    for hymn in HOLD:
        wav, hreport = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        decoded = rank3.decode_current(
            note, onset, times, hreport["sharps"], hreport["beat_seconds"], wav
        )
        midi = rank3.load_pyin(SONG / "dev-cache" / hymn["name"] / "pyin.npz", wav)
        hcqt, htimes = load_cqt(SONG / "dev-cache" / hymn["name"] / "cqt.npz")
        fixed, hfires, _ = hold_loud(
            decoded, hcqt, htimes, hreport["beat_seconds"], midi
        )
        hymn_moved += len(hfires)
        for row in hfires:
            hymn_fires.append((hymn["name"], row))
        hb = weak.score_voices(decoded, hreport, truth)
        ha = weak.score_voices(fixed, hreport, truth)
        before.append(hb)
        after.append(ha)
        print(
            f"{hymn['name']}: frames {hb['frames']:.2f}->{ha['frames']:.2f} "
            f"part {hb['part_f1']:.2f}->{ha['part_f1']:.2f} "
            f"clash {hb['clash']:.1f}->{ha['clash']:.1f} "
            f"leaps {hb['leaps']}->{ha['leaps']} held {len(hfires)}",
            flush=True,
        )
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(
        f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} "
        f"part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
        f"clash {bm['clash']:.2f}->{am['clash']:.2f} "
        f"leaps {bm['leaps']:.2f}->{am['leaps']:.2f} held {hymn_moved}",
        flush=True,
    )
    for name, row in hymn_fires:
        print(
            f"  hymn hold {name} {row['part']} slot {row['slot']} "
            f"{midi_name(row['src'])}->{midi_name(row['dst'])}",
            flush=True,
        )

    fixed, song_fires, _ = hold_loud(
        base, cqt, ctimes, report["beat_seconds"], pyin_midi
    )
    a = weak.score_voices(fixed, report)
    a_hit, _ = weak.bass_match(fixed, report["beat_seconds"])
    a_cls, _ = chord.class_cover(fixed, report)
    print(
        f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
        f"Bass {b_hit}/{heard}->{a_hit}/{heard} class {b_cls}/{h_cls}->{a_cls}/{h_cls} "
        f"held {len(song_fires)} notes {b['notes']}->{a['notes']}",
        flush=True,
    )
    for row in song_fires:
        print(
            f"  hold {row['part']} slot {row['slot']} "
            f"{midi_name(row['src'])}->{midi_name(row['dst'])} held as {midi_name(row['src'])}",
            flush=True,
        )

    verdict, failed = verdict_of(am["frames"], a["clash"], a["leaps"], a_hit, a_cls)
    print(
        f"GATES holdout_frames {am['frames']:.2f}>={GATE_FRAMES_HOLD} "
        f"{am['frames'] + 1e-9 >= GATE_FRAMES_HOLD} "
        f"clash {a['clash']}<={GATE_CLASH} {a['clash'] <= GATE_CLASH} "
        f"leaps {a['leaps']}<{GATE_LEAPS} {a['leaps'] < GATE_LEAPS} "
        f"bass {a_hit}/{heard}>={GATE_BASS} {a_hit >= GATE_BASS} "
        f"class {a_cls}/{h_cls}>={GATE_CLASS} {a_cls >= GATE_CLASS}",
        flush=True,
    )
    print("VERDICT", verdict, ("gate " + ", ".join(failed)) if failed else "")


if __name__ == "__main__":
    main()
