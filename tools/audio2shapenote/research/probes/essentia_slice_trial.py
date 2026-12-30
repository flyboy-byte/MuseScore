#!/usr/bin/env python3
"""Lab-only Essentia multi-pitch trial on the 10-20 s vocal slice.

Does not edit the engine. Does not reconvert the MP3. AGPL Essentia stays
in the throwaway .pitch-venv and is not imported by the shipped engine.

Stop rule, stated before the run: if MultiPitchMelodia returns one melody
plus octave ghosts, stop. Do not retune past that.

Essentia returns one pitch list per frame, not one contour per singer.
"""
import json
import os
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")

import numpy as np
import essentia.standard as es

HERE = Path(__file__).resolve().parent
SLICE = HERE / "slice-10s.wav"
REPORT = HERE / "passed-studio.json"
CACHE = HERE / "v2-cache.npz"
PYIN = HERE / "passed-studio.pyin.npz"
OUT = HERE / "essentia-slice.npz"
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
WINDOW = (10.0, 20.0)
SR = 44100
HOP = 128
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz_to_midi(hz):
    return 69.0 + 12.0 * np.log2(hz / 440.0)


def midi_name(m):
    m = int(round(m))
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def pitch_name_to_midi(name):
    letter, rest, alter = name[0], name[1:], 0
    while rest[:1] in "-#":
        alter += -1 if rest[0] == "-" else 1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + STEP[letter] + alter


def frame_midis(frames):
    out = []
    for frame in frames:
        heard = [float(hz_to_midi(h)) for h in frame if h and np.isfinite(h) and h > 0]
        out.append(heard)
    return out


def stats(sets):
    simul = np.array([len(s) for s in sets], int)
    voiced = int((simul > 0).sum())
    octave = 0
    unique = set()
    for heard in sets:
        rounded = [int(round(m)) for m in heard]
        unique.update(rounded)
        for i, a in enumerate(rounded):
            for b in rounded[i + 1:]:
                if abs(a - b) % 12 == 0 and abs(a - b) >= 12:
                    octave += 1
                    break
            else:
                continue
            break
    n = len(sets)
    return {
        "frames": n,
        "voiced_frames": voiced,
        "mean_simul": float(simul.mean()) if n else 0.0,
        "median_simul": float(np.median(simul)) if n else 0.0,
        "max_simul": int(simul.max()) if n else 0,
        "frames_0": int((simul == 0).sum()),
        "frames_1": int((simul == 1).sum()),
        "frames_2": int((simul == 2).sum()),
        "frames_3": int((simul == 3).sum()),
        "frames_ge4": int((simul >= 4).sum()),
        "octave_pair_frames": octave,
        "unique_midi": sorted(unique),
    }


def beat_to_sec(beats, beat):
    if beat <= 0:
        return float(beats[0])
    i = int(np.floor(beat))
    frac = beat - i
    if i >= len(beats) - 1:
        return float(beats[-1])
    return float(beats[i] + frac * (beats[i + 1] - beats[i]))


def written_notes(report):
    beats = np.asarray(report["beat_seconds"], float)
    t0, t1 = WINDOW
    notes = []
    for note in report["notes"]:
        start = beat_to_sec(beats, note["beat"])
        end = beat_to_sec(beats, note["beat"] + note["beats"])
        if end <= t0 or start >= t1:
            continue
        notes.append((note["voice"], pitch_name_to_midi(note["pitch"]), start, end))
    return notes


def coverage(sets, notes):
    hop_s = HOP / SR
    t0 = WINDOW[0]
    hit = 0
    class_hit = 0
    for _voice, midi, start, end in notes:
        a = max(0, int((max(start, t0) - t0) / hop_s))
        b = min(len(sets), max(a + 1, int((min(end, t0 + 10.0) - t0) / hop_s)))
        found = False
        found_class = False
        for i in range(a, b):
            if any(abs(h - midi) <= 1.0 for h in sets[i]):
                found = True
            if any(int(round(h)) % 12 == midi % 12 for h in sets[i]):
                found_class = True
            if found and found_class:
                break
        hit += int(found)
        class_hit += int(found_class)
    n = len(notes)
    return hit, class_hit, n


def bp_sets(cache):
    note = cache["note"]
    times = cache["times"]
    sets = []
    t = WINDOW[0]
    hop_s = HOP / SR
    while t < WINDOW[1]:
        i = int(np.argmin(np.abs(times - t)))
        row = note[i]
        top = np.argsort(row)[::-1][:8]
        sets.append([21 + int(k) for k in top if row[k] >= 0.25])
        t += hop_s
    return sets


def pyin_sets():
    midi = np.load(PYIN)["midi"]
    # pyin cache is 22050 / 512
    sets = []
    t = WINDOW[0]
    hop_s = HOP / SR
    while t < WINDOW[1]:
        i = int(round(t * 22050 / 512))
        if 0 <= i < len(midi) and np.isfinite(midi[i]):
            sets.append([float(midi[i])])
        else:
            sets.append([])
        t += hop_s
    return sets


def match_pyin(sets, pyin):
    n = min(len(sets), len(pyin))
    heard = hit = 0
    for i in range(n):
        if not pyin[i]:
            continue
        heard += 1
        sung = pyin[i][0]
        if any(abs(h - sung) <= 1.0 for h in sets[i]):
            hit += 1
    return hit, heard


def sample(sets, offsets=(1.0, 5.0, 9.0)):
    hop_s = HOP / SR
    lines = []
    for off in offsets:
        i = int(off / hop_s)
        names = [midi_name(m) for m in sorted(sets[i])] if 0 <= i < len(sets) else []
        lines.append(f"t={WINDOW[0] + off:.1f}s {names}")
    return lines


def main():
    report = json.loads(REPORT.read_text())
    cache = np.load(CACHE)
    audio = np.asarray(es.MonoLoader(filename=str(SLICE), sampleRate=SR)(), dtype=np.float32)
    print(f"slice {len(audio)/SR:.2f}s", flush=True)

    print("running MultiPitchMelodia defaults", flush=True)
    mel = es.MultiPitchMelodia(sampleRate=SR)(audio)
    print("running MultiPitchKlapuri defaults", flush=True)
    kla = es.MultiPitchKlapuri(sampleRate=SR)(audio)

    msets = frame_midis(mel)
    ksets = frame_midis(kla)
    mstat = stats(msets)
    kstat = stats(ksets)
    print("MELODIA", {k: v for k, v in mstat.items() if k != "unique_midi"}, flush=True)
    print("MELODIA unique", [midi_name(m) for m in mstat["unique_midi"]], flush=True)
    print("KLAPURI", {k: v for k, v in kstat.items() if k != "unique_midi"}, flush=True)
    print("KLAPURI unique", [midi_name(m) for m in kstat["unique_midi"]], flush=True)

    notes = written_notes(report)
    print(f"written notes in window {len(notes)}", flush=True)
    for label, sets in (("Melodia", msets), ("Klapuri", ksets), ("BP", bp_sets(cache)), ("pyin", pyin_sets())):
        hit, cls, n = coverage(sets, notes)
        print(f"coverage {label}: pitch {hit}/{n} class {cls}/{n}", flush=True)

    pyin = pyin_sets()
    for label, sets in (("Melodia", msets), ("Klapuri", ksets)):
        hit, heard = match_pyin(sets, pyin)
        print(f"pyin match {label}: {hit}/{heard}", flush=True)

    print("MELODIA samples", sample(msets), flush=True)
    print("KLAPURI samples", sample(ksets), flush=True)
    print("BP samples", sample(bp_sets(cache)), flush=True)
    print("pyin samples", sample(pyin), flush=True)

    one_melody = mstat["median_simul"] <= 1.0
    extra_octaves = (
        mstat["frames_2"] + mstat["frames_3"] + mstat["frames_ge4"] > 0
        and mstat["octave_pair_frames"] >= 0.5 * max(1, mstat["frames_2"] + mstat["frames_3"] + mstat["frames_ge4"])
    )
    # One melody plus octave ghosts: median simultaneous pitch is 1, and the
    # extra pitches that do appear are mostly octaves of another pitch.
    stop = bool(one_melody and (mstat["max_simul"] <= 1 or extra_octaves or mstat["frames_ge4"] == 0))
    print(
        f"STOP_RULE median_simul={mstat['median_simul']} max={mstat['max_simul']} "
        f"octave_pair_frames={mstat['octave_pair_frames']} extra_octaves={extra_octaves} STOP={stop}",
        flush=True,
    )

    np.savez_compressed(
        OUT,
        melodia_hz=np.array([np.asarray(f, float) for f in mel], dtype=object),
        klapuri_hz=np.array([np.asarray(f, float) for f in kla], dtype=object),
    )
    print(f"wrote {OUT}", flush=True)


if __name__ == "__main__":
    main()
