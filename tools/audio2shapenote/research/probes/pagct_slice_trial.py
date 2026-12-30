#!/usr/bin/env python3
"""Lab-only PagCT trial on 44-50 s, which contains class-miss beat 59.

Published pagct thresholds. Does not edit the engine or retune thresholds.
Stop rule is in PAGCT-trial.md.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("MKL_NUM_THREADS", "4")

import numpy as np
import librosa
import soundfile as sf
import torch
from omegaconf import OmegaConf

HERE = Path(__file__).resolve().parent
CODE = HERE / ".pawct" / "Paw_Choral_AMT" / "src"
CKPT = HERE / ".pawct" / "ckpt"
sys.path.insert(0, str(CODE))
from inference import ChoralAMTTranscriber

VOCALS = HERE / "vocals.wav"
SLICE = HERE / "slice-44-50.wav"
REPORT = HERE / "passed-studio.json"
CACHE = HERE / "v2-cache.npz"
OUT = HERE / "pagct-slice.json"
WINDOW = (44.0, 50.0)
BEAT = 59
NAMES = "C C# D D# E F F# G G# A A# B".split()
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def pitch_name_to_midi(name):
    letter, rest, alter = name[0], name[1:], 0
    while rest[:1] in "-#":
        alter += -1 if rest[0] == "-" else 1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + STEP[letter] + alter


def beat_to_sec(beats, beat):
    if beat <= 0:
        return float(beats[0])
    i = int(np.floor(beat))
    frac = beat - i
    if i >= len(beats) - 1:
        return float(beats[-1])
    return float(beats[i] + frac * (beats[i + 1] - beats[i]))


def ensure_slice():
    audio, sr = sf.read(str(VOCALS), always_2d=True)
    mono = audio.mean(axis=1)
    a = int(round(WINDOW[0] * sr))
    b = int(round(WINDOW[1] * sr))
    sf.write(str(SLICE), mono[a:b], sr, subtype="PCM_16")


def main():
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    ensure_slice()
    settings = json.loads((CKPT / "pagct.json").read_text())
    cfg = OmegaConf.merge(OmegaConf.load(CODE / "config.yaml"), settings["public_code_overrides"])
    cfg.exp.cuda = False
    cfg.exp.batch_size = 1
    audio, _ = librosa.load(str(SLICE), sr=cfg.feature.sample_rate, mono=True)
    transcriber = ChoralAMTTranscriber(cfg, str(CKPT / "pagct.pth"))
    events = transcriber.transcribe(audio)["est_note_events"]
    notes = []
    for event in events:
        onset = float(event["onset_time"]) + WINDOW[0]
        offset = float(event["offset_time"]) + WINDOW[0]
        midi = int(event["midi_note"])
        notes.append((onset, offset, midi))
    print(f"PagCT notes {len(notes)}", flush=True)
    for onset, offset, midi in notes:
        print(f"  {NAMES[midi % 12]}{midi // 12 - 1} {onset:.2f}-{offset:.2f}", flush=True)

    report = json.loads(REPORT.read_text())
    beats = np.asarray(report["beat_seconds"], float)
    t0, t1 = float(beats[BEAT]), float(beats[BEAT + 1])
    mid = (t0 + t1) / 2
    sounding = [midi for onset, offset, midi in notes if onset <= mid < offset]
    has_b = any(midi % 12 == 11 for midi in sounding)
    print(
        f"beat {BEAT} {t0:.2f}-{t1:.2f} mid {mid:.2f} sounding "
        f"{[NAMES[m % 12] + str(m // 12 - 1) for m in sounding]} class B {has_b}",
        flush=True,
    )

    spans = []
    for note in report["notes"]:
        start = beat_to_sec(beats, note["beat"])
        end = beat_to_sec(beats, note["beat"] + note["beats"])
        if end <= WINDOW[0] or start >= WINDOW[1]:
            continue
        a = max(start, WINDOW[0])
        b = min(end, WINDOW[1])
        spans.append((a, b, pitch_name_to_midi(note["pitch"]), max(0.0, b - a)))

    def cover(pred):
        hit = total = 0.0
        hit_n = 0
        for start, end, midi, weight in spans:
            total += weight
            covered = 0.0
            for a, b, m in pred:
                if m == midi:
                    covered += max(0.0, min(end, b) - max(start, a))
            if covered >= 0.5 * max(end - start, 1e-6):
                hit += weight
                hit_n += 1
        return (hit / total if total else 0.0), hit_n, len(spans)

    cache = np.load(CACHE)
    bp_hit = bp_total = 0.0
    bp_n = 0
    for start, end, midi, weight in spans:
        bp_total += weight
        i, j = np.searchsorted(cache["times"], [start, end])
        mean = float(cache["note"][i:max(j, i + 1), midi - 21].mean()) if 21 <= midi <= 108 else 0.0
        if mean >= 0.25:
            bp_hit += weight
            bp_n += 1
    bp_cover = bp_hit / bp_total if bp_total else 0.0
    pagct_cover, pagct_n, n_notes = cover(notes)
    print(
        f"written-note cover PagCT {100 * pagct_cover:.1f}% {pagct_n}/{n_notes}  "
        f"Basic Pitch {100 * bp_cover:.1f}% {bp_n}/{n_notes}",
        flush=True,
    )
    cover_beats = pagct_cover > bp_cover
    stop = (not has_b) or (not cover_beats)
    verdict = "STOP" if stop else "CONTINUE"
    print(f"STOP_RULE has_b={has_b} cover_beats_bp={cover_beats} VERDICT={verdict}", flush=True)
    OUT.write_text(json.dumps({
        "notes": notes,
        "beat59_sounding": sounding,
        "has_b": has_b,
        "pagct_cover": pagct_cover,
        "bp_cover": bp_cover,
        "verdict": verdict,
    }, indent=2) + "\n")
    print(f"wrote {OUT}", flush=True)


if __name__ == "__main__":
    main()
