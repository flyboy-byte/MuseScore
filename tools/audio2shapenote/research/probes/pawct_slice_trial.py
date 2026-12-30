#!/usr/bin/env python3
"""Lab-only PawCT trial on the 10-20 s vocal slice.

Uses the published pawct-base checkpoint and thresholds. Does not edit the
engine, reconvert the MP3, or retune thresholds. Stop rule is in PAWCT-trial.md.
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
import torch
from omegaconf import OmegaConf

HERE = Path(__file__).resolve().parent
CODE = HERE / ".pawct" / "Paw_Choral_AMT" / "src"
CKPT = HERE / ".pawct" / "ckpt"
sys.path.insert(0, str(CODE))

from inference import ChoralAMTTranscriber

SLICE = HERE / "slice-10s.wav"
REPORT = HERE / "passed-studio.json"
PYIN = HERE / "passed-studio.pyin.npz"
CACHE = HERE / "v2-cache.npz"
OUT = HERE / "pawct-slice.json"
WINDOW = (10.0, 20.0)
NAMES = "C C# D D# E F F# G G# A A# B".split()
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
VOICES = ("S", "A", "T", "B")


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


def event_fields(event):
    if isinstance(event, dict):
        onset = event.get("onset_time", event.get("onset"))
        offset = event.get("offset_time", event.get("offset"))
        midi = event.get("midi_note", event.get("midi"))
        return float(onset), float(offset), int(midi)
    if isinstance(event, (list, tuple)) and len(event) >= 3:
        return float(event[0]), float(event[1]), int(event[2])
    raise TypeError(f"unknown note event: {event!r}")


def sounding_midis(notes, t):
    return [m for a, b, m in notes if a <= t < b]


def duration_cover(notes, spans):
    hit = 0.0
    total = 0.0
    hit_n = 0
    for start, end, midi, weight in spans:
        total += weight
        covered = 0.0
        for a, b, m in notes:
            if m != midi:
                continue
            covered += max(0.0, min(end, b) - max(start, a))
        if covered >= 0.5 * max(end - start, 1e-6):
            hit += weight
            hit_n += 1
    return (hit / total if total else 0.0), hit_n, len(spans)


def bp_cover(spans):
    cache = np.load(CACHE)
    note, times = cache["note"], cache["times"]
    hit = 0.0
    total = 0.0
    hit_n = 0
    for start, end, midi, weight in spans:
        total += weight
        i, j = np.searchsorted(times, [start, end])
        mean = float(note[i:max(j, i + 1), midi - 21].mean()) if 21 <= midi <= 108 else 0.0
        if mean >= 0.25:
            hit += weight
            hit_n += 1
    return (hit / total if total else 0.0), hit_n, len(spans)


def main():
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    settings = json.loads((CKPT / "pawct-base.json").read_text())
    cfg = OmegaConf.merge(
        OmegaConf.load(CODE / "config.yaml"),
        settings["public_code_overrides"],
    )
    cfg.exp.cuda = False
    cfg.exp.batch_size = 1
    audio, _ = librosa.load(str(SLICE), sr=cfg.feature.sample_rate, mono=True)
    transcriber = ChoralAMTTranscriber(cfg, str(CKPT / "pawct-base.pth"))
    probabilities = transcriber.transcribe(audio)["output_dict"]
    print("output keys", sorted(probabilities), flush=True)

    tracks = {}
    for index, voice in enumerate(cfg.choral.voice_names):
        rolls = {
            f"{key}_output": probabilities[f"voice_{key}_output"][:, index, :].copy()
            for key in ("frame", "onset", "offset")
        }
        events, _ = transcriber.post_processor.output_dict_to_midi_events(rolls)
        parsed = []
        for event in events:
            onset, offset, midi = event_fields(event)
            # Slice times are relative to 10 s. Store recording times.
            parsed.append((onset + WINDOW[0], offset + WINDOW[0], midi))
        tracks[voice] = parsed
        print(f"{voice}: {len(parsed)} notes", flush=True)
        for onset, offset, midi in parsed[:8]:
            print(f"  {NAMES[midi % 12]}{midi // 12 - 1} {onset:.2f}-{offset:.2f}", flush=True)

    report = json.loads(REPORT.read_text())
    beats = np.asarray(report["beat_seconds"], float)
    spans = []
    for note in report["notes"]:
        start = beat_to_sec(beats, note["beat"])
        end = beat_to_sec(beats, note["beat"] + note["beats"])
        if end <= WINDOW[0] or start >= WINDOW[1]:
            continue
        a = max(start, WINDOW[0])
        b = min(end, WINDOW[1])
        spans.append((a, b, pitch_name_to_midi(note["pitch"]), max(0.0, b - a)))

    pawct_notes = [item for voice in VOICES for item in tracks[voice]]
    pawct_cover, pawct_hit, n_notes = duration_cover(pawct_notes, spans)
    bp_c, bp_hit, _ = bp_cover(spans)
    print(
        f"written-note cover PawCT {100 * pawct_cover:.1f}% {pawct_hit}/{n_notes}  "
        f"Basic Pitch floor 0.25 {100 * bp_c:.1f}% {bp_hit}/{n_notes}",
        flush=True,
    )

    # Parts sounding: sample every 50 ms.
    samples = np.arange(WINDOW[0], WINDOW[1], 0.05)
    part_counts = []
    for t in samples:
        n = sum(1 for voice in VOICES if sounding_midis(tracks[voice], t))
        part_counts.append(n)
    part_counts = np.asarray(part_counts)
    sounding = part_counts[part_counts > 0]
    median_parts = float(np.median(sounding)) if len(sounding) else 0.0
    share_two = float(np.mean(sounding >= 2)) if len(sounding) else 0.0
    print(
        f"sounding frames {len(sounding)}/{len(part_counts)}  "
        f"median parts {median_parts:.1f}  share with >=2 parts {share_two:.3f}  "
        f"max parts {int(part_counts.max()) if len(part_counts) else 0}",
        flush=True,
    )

    pyin = np.load(PYIN)["midi"]
    heard = []
    for i, t0 in enumerate(beats[:-1]):
        t1 = float(beats[i + 1])
        if t1 <= WINDOW[0] or t0 >= WINDOW[1]:
            continue
        a = int(round(float(t0) * 22050 / 512))
        b = int(round(t1 * 22050 / 512))
        window = pyin[max(0, a):max(0, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        pc = int(round(float(np.median(window)))) % 12
        # Current score class at first half-beat of this beat, from JSON notes.
        mid = float(t0)
        written = set()
        for note in report["notes"]:
            start = beat_to_sec(beats, note["beat"])
            end = beat_to_sec(beats, note["beat"] + note["beats"])
            if start <= mid < end:
                written.add(pitch_name_to_midi(note["pitch"]) % 12)
        pawct_pcs = set()
        for voice in VOICES:
            for midi in sounding_midis(tracks[voice], (float(t0) + t1) / 2):
                pawct_pcs.add(midi % 12)
        heard.append({
            "beat": i,
            "t0": float(t0),
            "pc": pc,
            "score": pc in written,
            "pawct": pc in pawct_pcs,
            "score_pcs": sorted(written),
            "pawct_pcs": sorted(pawct_pcs),
        })
        print(
            f"  b{i} t={t0:.2f} hear {NAMES[pc]} score {pc in written} "
            f"pawct {pc in pawct_pcs} score_pcs {[NAMES[p] for p in sorted(written)]} "
            f"pawct_pcs {[NAMES[p] for p in sorted(pawct_pcs)]}",
            flush=True,
        )
    score_hits = sum(1 for row in heard if row["score"])
    pawct_hits = sum(1 for row in heard if row["pawct"])
    print(f"sung class cover score {score_hits}/{len(heard)}  PawCT {pawct_hits}/{len(heard)}", flush=True)

    written_midis = {midi for _a, _b, midi, _w in spans}
    extra = []
    ghosts = []
    for onset, offset, midi in pawct_notes:
        if midi in written_midis:
            continue
        extra.append(midi)
        if any(midi % 12 == other % 12 and abs(midi - other) >= 12 for other in written_midis):
            ghosts.append(midi)
    ghost_rate = (len(ghosts) / len(extra)) if extra else 1.0
    print(
        f"extra PawCT notes {len(extra)}  octave ghosts {len(ghosts)}  rate {ghost_rate:.3f}",
        flush=True,
    )

    two_parts = share_two >= 0.5 and median_parts >= 2
    cover_beats_bp = pawct_cover > bp_c
    class_higher = pawct_hits > score_hits
    mostly_octaves = (len(extra) == 0) or (ghost_rate >= 0.5)
    stop = (not two_parts) or (not cover_beats_bp) or (not class_higher) or mostly_octaves
    verdict = "STOP" if stop else "CONTINUE"
    print(
        f"STOP_RULE two_parts={two_parts} cover_beats_bp={cover_beats_bp} "
        f"class_higher={class_higher} mostly_octaves={mostly_octaves} VERDICT={verdict}",
        flush=True,
    )
    OUT.write_text(json.dumps({
        "tracks": {voice: tracks[voice] for voice in VOICES},
        "pawct_cover": pawct_cover,
        "bp_cover": bp_c,
        "median_parts": median_parts,
        "share_two": share_two,
        "score_class": [score_hits, len(heard)],
        "pawct_class": [pawct_hits, len(heard)],
        "ghost_rate": ghost_rate,
        "verdict": verdict,
        "heard": heard,
    }, indent=2) + "\n")
    print(f"wrote {OUT}", flush=True)


if __name__ == "__main__":
    main()
