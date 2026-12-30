#!/usr/bin/env python3
"""Print Basic Pitch of legal one-part downbeat class rewrites.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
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
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import class_downbeat_diag as diag

SONG = Path(__file__).resolve().parent
REAL = diag.REAL


def bp_at(note, times, t0, t1, midi_n):
    i, j = np.searchsorted(times, [t0, t1])
    bp = note[i:max(j, i + 1)].mean(axis=0)
    k = int(midi_n) - 21
    if 0 <= k < len(bp):
        return float(bp[k])
    return 0.0


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    fifths = int(report["sharps"])
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    leaps = diag.weak.real_leaps(voices)
    kept = 0
    for beat in REAL:
        down = diag.downbeat_median(midi, beats, beat)
        whole = diag.beat_median(midi, beats, beat)
        pc = int(round(down)) % 12
        whole_pc = int(round(whole)) % 12
        t0 = float(beats[beat])
        t1 = float(beats[beat + 1])
        now = diag.sounding(voices, beat * 2)
        print(
            f"beat {beat} down {diag.NAMES[pc]} whole {diag.NAMES[whole_pc]} "
            f"same={int(pc == whole_pc)} key={int(pc in scale)} SATB[{diag.fmt_satb(now)}]",
            flush=True,
        )
        rows = diag.one_part_search(voices, beat, pc, leaps)
        seen = set()
        for row in rows:
            if row["new_leap"] or row["bass91"] or not row["whole"]:
                continue
            if row["desc"] in seen:
                continue
            seen.add(row["desc"])
            # parse part and pitches from the rewrite by replaying the search
        for part in range(4):
            written = now[part]
            if written is None:
                continue
            written_bp = bp_at(cache["note"], cache["times"], t0, t1, written)
            for cand in diag.class_pitches(part):
                if cand % 12 != pc or cand == written:
                    continue
                trial_now = list(now)
                trial_now[part] = cand
                if not diag.slot_ok(trial_now):
                    continue
                idx, note = diag.note_at(voices[part], beat * 2)
                if note is None:
                    continue
                if not diag.note_legal(voices, part, idx, cand):
                    continue
                after, kind = diag.apply_part(voices, part, beat * 2, cand, True)
                if diag.new_leap_on_part(voices, after, part):
                    continue
                cand_bp = bp_at(cache["note"], cache["times"], t0, t1, cand)
                keep = cand_bp + 1e-9 >= written_bp
                if keep:
                    kept += 1
                bass_leave = False
                if part == 3 and abs(written - whole) <= 1.5:
                    bass_leave = True
                print(
                    f"  {diag.PARTS[part]} {diag.midi_name(written)}->{diag.midi_name(cand)} "
                    f"{kind} BP {written_bp:.3f}->{cand_bp:.3f} keep={int(keep)} "
                    f"bass_leave={int(bass_leave)} leaps {leaps}->{diag.weak.real_leaps(after)}",
                    flush=True,
                )
    print(f"bp_kept_candidates {kept}")


if __name__ == "__main__":
    main()
