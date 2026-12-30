#!/usr/bin/env python3
"""Class-ok Bass misses: octave vs other, and downbeat Bass destination moves.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Does not change passed-studio.json or passed-octave.json.
Song pyin is already MIDI. Listen chroma lag is not applied.
Basic Pitch MIDI of bin k is 21+k. Vocal CQT bin 0 is MIDI 36.

Frozen before scoring:
- Heard beat: whole-beat pyin median is finite.
- Class hit: rounded whole-beat class is in the chord sounding at slot beat*2.
- Bass match: written Bass at slot beat*2 is within 1.5 semitones of the
  whole-beat pyin median. This is the existing 90/148 gate.
- Class-ok Bass miss: class hit and Bass match fails.
- Octave miss: Bass is sounding and Bass pitch class equals the sung class,
  but the distance is over 1.5.
- Other miss: Bass is sounding and its class differs from the sung class.
- Silent miss: Bass is not sounding.
- Destination: the Bass-range pitch, 36 through 55, of the sung class
  closest to the whole-beat median. Ties take the lower MIDI.
- A candidate move rewrites Bass on the downbeat slot only, onto that
  destination, and must keep v2.is_chord and high-to-low order.
- Score each legal candidate alone: class at least 122, Bass at least 90,
  leaps at most 14, clash at most 4.5.
- A survivor must raise Bass match above 90, and Basic Pitch and CQT must
  not prefer the old pitch over the destination.
- KEEP only if a survivor also writes the pitch heard at the downbeat and
  both engines prefer it. Otherwise NO RULE.
- Downbeat heard pitch: Bass-range pitch of the rounded downbeat-half class
  closest to the downbeat-half median. A silent downbeat half writes no
  heard downbeat pitch.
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
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import class_downbeat_diag as diag
import class_remain_824_diag as rem
import offbeat_agree_probe as agree
import chord_block_survey as block

SONG = Path(__file__).resolve().parent
NAMES = agree.NAMES
BASS_LO, BASS_HI = 36, 55
GATE_CLASS = 122
GATE_BASS = 90
GATE_LEAPS = 14
GATE_CLASH = 4.5


def bass_at(voices, beat):
    return next((m for su, du, m in voices[3] if su <= beat * 2 < su + du), None)


def target_octave(sung, pc):
    choices = [m for m in range(BASS_LO, BASS_HI + 1) if m % 12 == pc]
    if not choices:
        return None
    return min(choices, key=lambda m: (abs(m - sung), m))


def bp_at(curve, midi_n):
    if midi_n is None:
        return 0.0
    k = int(midi_n) - 21
    if 0 <= k < len(curve):
        return float(curve[k])
    return 0.0


def cqt_at(curve, midi_n):
    if midi_n is None:
        return 0.0
    k = int(midi_n) - 36
    if 0 <= k < len(curve):
        return float(curve[k])
    return 0.0


def main():
    studio = SONG / "passed-studio.json"
    octave = SONG / "passed-octave.json"
    same = studio.read_bytes() == octave.read_bytes()
    print(f"identical passed-studio.json passed-octave.json {same}", flush=True)
    if not same:
        raise SystemExit("score files differ")

    report = json.loads(studio.read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    pyin_med = float(np.nanmedian(midi))
    base = rem.metrics(voices, beats, midi, report)
    print(
        f"BASE notes {base['notes']} class {base['class']}/{base['heard']} "
        f"bass {base['bass']} leaps {base['leaps']} clash {base['clash']} "
        f"pyin {pyin_med:.2f}",
        flush=True,
    )
    if (
        base["notes"] != 1199
        or base["class"] != 122
        or base["heard"] != 148
        or base["bass"] != 90
        or base["leaps"] != 14
        or abs(base["clash"] - 4.5) > 1e-9
    ):
        raise SystemExit("base score moved")

    heard = class_hit = bass_hit = 0
    class_ok_bass_miss = 0
    octave = other = silent_bass = 0
    rows = []
    for beat in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, beat)
        if sung is None:
            continue
        heard += 1
        pc = int(round(float(sung))) % 12
        now = diag.sounding(voices, beat * 2)
        written = {m % 12 for m in now if m is not None}
        bass = bass_at(voices, beat)
        class_ok = pc in written
        bass_ok = bass is not None and abs(bass - sung) <= 1.5
        if class_ok:
            class_hit += 1
        if bass_ok:
            bass_hit += 1
        if not class_ok or bass_ok:
            continue
        class_ok_bass_miss += 1
        if bass is None:
            silent_bass += 1
            kind = "silent"
        elif bass % 12 == pc:
            octave += 1
            kind = "octave"
        else:
            other += 1
            kind = "other"
        dest = target_octave(sung, pc)
        t0, t1 = block.half_window(beats, beat, 0)
        bp = agree.bp_mean(cache["note"], cache["times"], t0, t1)
        curve = agree.cqt_mean(cqt_z["cqt"], cqt_z["times"], t0, t1)
        bp_old = bp_at(bp, bass)
        bp_new = bp_at(bp, dest)
        cq_old = cqt_at(curve, bass)
        cq_new = cqt_at(curve, dest)
        down = diag.downbeat_median(midi, beats, beat)
        down_dest = None
        if down is not None:
            down_dest = target_octave(down, int(round(float(down))) % 12)
        legal = False
        met = None
        after = None
        why = "no dest"
        if dest is not None and dest != bass:
            trial = agree.rewrite_slot(voices, 3, beat * 2, dest)
            if trial is None and bass is None:
                trial = rem.slot_rewrite(voices, 3, beat * 2, dest)
            if trial is None:
                why = "rewrite failed"
            else:
                chord_now = diag.sounding(trial, beat * 2)
                pcs = {m % 12 for m in chord_now if m is not None}
                order = agree.order_ok(chord_now)
                chord_ok = v2.is_chord(pcs)
                legal = chord_ok and order
                if not chord_ok:
                    why = "not a chord"
                elif not order:
                    why = "order"
                else:
                    why = "legal"
                    met = rem.metrics(trial, beats, midi, report)
                    after = chord_now
        elif dest == bass:
            why = "dest already written"
        row = {
            "beat": beat,
            "kind": kind,
            "sung": float(sung),
            "pc": pc,
            "bass": bass,
            "dest": dest,
            "chord": now,
            "bp_old": bp_old,
            "bp_new": bp_new,
            "cq_old": cq_old,
            "cq_new": cq_new,
            "legal": legal,
            "why": why,
            "met": met,
            "after": after,
            "down": None if down is None else float(down),
            "down_dest": down_dest,
        }
        rows.append(row)
        after_txt = ""
        if met is not None:
            after_txt = (
                f" after class {met['class']} bass {met['bass']} "
                f"leaps {met['leaps']} clash {met['clash']}"
            )
        down_txt = "silent" if down is None else f"{down:.2f} dest {agree.name(down_dest)}"
        print(
            f"{beat:3d} {kind:6} sung {sung:.2f} {NAMES[pc]} bass {agree.name(bass)} "
            f"dest {agree.name(dest)} chord {' '.join(agree.name(m) for m in now)} "
            f"BP {bp_old:.3f}->{bp_new:.3f} CQT {cq_old:.3f}->{cq_new:.3f} "
            f"down {down_txt} legal {legal} {why}{after_txt}",
            flush=True,
        )

    print(
        f"heard {heard} class {class_hit} bass {bass_hit} "
        f"class-ok bass-miss {class_ok_bass_miss} octave {octave} "
        f"other {other} silent {silent_bass}",
        flush=True,
    )

    gate_ok = []
    survivors = []
    for row in rows:
        met = row["met"]
        if not row["legal"] or met is None:
            continue
        gates = (
            met["class"] >= GATE_CLASS
            and met["bass"] >= GATE_BASS
            and met["leaps"] <= GATE_LEAPS
            and met["clash"] <= GATE_CLASH
        )
        if not gates:
            continue
        gate_ok.append(row)
        engines_ok = row["bp_new"] >= row["bp_old"] and row["cq_new"] >= row["cq_old"]
        if met["bass"] > GATE_BASS and engines_ok:
            survivors.append(row)

    print(f"legal gate-ok {len(gate_ok)}", flush=True)
    for row in gate_ok:
        met = row["met"]
        print(
            f"  gate beat {row['beat']} {agree.name(row['bass'])}->{agree.name(row['dest'])} "
            f"class {met['class']} bass {met['bass']} leaps {met['leaps']} clash {met['clash']} "
            f"BP {row['bp_old']:.3f}->{row['bp_new']:.3f} "
            f"CQT {row['cq_old']:.3f}->{row['cq_new']:.3f}",
            flush=True,
        )

    print(f"survivors {len(survivors)}", flush=True)
    keep_rows = []
    for row in survivors:
        writes_down = row["down_dest"] is not None and row["dest"] == row["down_dest"]
        engines_prefer = row["bp_new"] > row["bp_old"] and row["cq_new"] > row["cq_old"]
        print(
            f"  survivor beat {row['beat']} {agree.name(row['bass'])}->{agree.name(row['dest'])} "
            f"bass {row['met']['bass']} writes_down {writes_down} "
            f"engines_prefer {engines_prefer}",
            flush=True,
        )
        if writes_down and engines_prefer:
            keep_rows.append(row)

    verdict = "KEEP" if keep_rows else "NO RULE"
    print(f"verdict {verdict}", flush=True)


if __name__ == "__main__":
    main()
