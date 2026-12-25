#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Compare a recording with a rendered score, so a session can hear where they differ.

    python3 listen.py recording.mp3 score.mp3 --report score.json --vocals vocals.wav

The report says whether the sung pitches are in the score, which written part
carries the tune, and the measures where the recording and the score disagree.
It does not replace listening. It says what a listener would be checking.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def midi_of(name):
    letter = name[0]
    rest = name[1:]
    alter = 0
    while rest[:1] in "-#":
        alter += -1 if rest[0] == "-" else 1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + STEP[letter] + alter


def load(path, sr=22050):
    import librosa
    y, sr = librosa.load(str(path), sr=sr, mono=True)
    return y, sr


def key_of(chroma):
    profile = chroma.mean(axis=1)
    profile = profile / (np.linalg.norm(profile) + 1e-9)
    best = None
    for mode, template in (("major", MAJOR), ("minor", MINOR)):
        for tonic in range(12):
            rolled = np.roll(template, tonic)
            rolled = rolled / np.linalg.norm(rolled)
            score = float(profile @ rolled)
            if best is None or score > best[0]:
                best = (score, NAMES[tonic], mode, tonic)
    return {"tonic": best[1], "mode": best[2], "score": round(best[0], 3), "pc": best[3]}


def chroma(y, sr):
    import librosa
    return librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=512)


def align(a, b):
    """Lag, in chroma frames, that best lines score chroma b up with recording chroma a."""
    n = min(a.shape[1], b.shape[1])
    a = a[:, :n]
    b = b[:, :n]
    best = (None, 0)
    for lag in range(-200, 201):
        if lag < 0:
            aa, bb = a[:, -lag:], b[:, :n + lag]
        elif lag > 0:
            aa, bb = a[:, :n - lag], b[:, lag:]
        else:
            aa, bb = a, b
        if aa.shape[1] < 20:
            continue
        num = np.sum(aa * bb, axis=0)
        den = np.linalg.norm(aa, axis=0) * np.linalg.norm(bb, axis=0) + 1e-9
        score = float(np.mean(num / den))
        if best[0] is None or score > best[0]:
            best = (score, lag)
    return best[1], best[0]


def frame_time(index, sr, hop=512):
    return index * hop / sr


def vocal_f0(y, sr):
    import librosa
    f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=512)
    midi = np.full_like(f0, np.nan, dtype=float)
    ok = voiced & np.isfinite(f0)
    midi[ok] = librosa.hz_to_midi(f0[ok])
    return midi


def sounding(notes, beat):
    now = []
    for n in notes:
        if n["beat"] <= beat < n["beat"] + n["beats"] - 1e-6:
            now.append(n)
    return now


def part_at(notes, voice, beat):
    for n in notes:
        if n["voice"] == voice and n["beat"] <= beat < n["beat"] + n["beats"] - 1e-6:
            return midi_of(n["pitch"])
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description="Compare a recording with a rendered score")
    ap.add_argument("recording")
    ap.add_argument("score_audio")
    ap.add_argument("--report", required=True, help="engine report.json with notes and beat_seconds")
    ap.add_argument("--vocals", help="isolated vocal wav, if already made")
    ap.add_argument("--out", help="write the listen report here")
    a = ap.parse_args(argv)

    report = json.loads(Path(a.report).read_text())
    notes = report["notes"]
    beats = report["beat_seconds"]
    voices = report["voices"]

    rec, sr = load(a.vocals or a.recording)
    score, _ = load(a.score_audio, sr)
    rec_chroma = chroma(rec, sr)
    score_chroma = chroma(score, sr)
    lag, aligned = align(rec_chroma, score_chroma)
    rec_key = key_of(rec_chroma)
    score_key = key_of(score_chroma)

    f0 = vocal_f0(rec, sr)
    hop = 512

    # Which written part is closest to the sung pitch, allowing octave errors.
    hits = {v: 0 for v in voices}
    within = {v: 0 for v in voices}
    heard = 0
    in_chord = 0
    sung_pcs = []
    rows = []
    for i, t in enumerate(beats[:-1]):
        # beat_seconds are recording times. Chroma lag lines the score audio up
        # with the recording lead-in; it must not shift the vocal pitch sample.
        frame = int(round(t * sr / hop))
        # One pitch tracker follows the strongest line, often the bass. Use the
        # beat window, and match the written pitch itself, not its octave.
        end = beats[i + 1] if i + 1 < len(beats) else t + 0.4
        f0_a = int(round(t * sr / hop))
        f0_b = int(round(end * sr / hop))
        window = f0[max(0, f0_a):max(0, f0_b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        sung = float(np.median(window))
        heard += 1
        pc = int(round(sung)) % 12
        sung_pcs.append(pc)
        now = sounding(notes, float(i))
        pcs = {midi_of(n["pitch"]) % 12 for n in now}
        if pc in pcs:
            in_chord += 1
        best_voice, best_dist = None, 99
        for voice in voices:
            midi = part_at(notes, voice, float(i))
            if midi is None:
                continue
            dist = abs(midi - sung)
            if dist <= 1.5:
                within[voice] += 1
            if dist < best_dist:
                best_voice, best_dist = voice, dist
        if best_voice and best_dist <= 1.5:
            hits[best_voice] += 1
        score_frame = frame + lag
        if 0 <= score_frame < score_chroma.shape[1] and 0 <= frame < rec_chroma.shape[1]:
            aa = rec_chroma[:, frame]
            bb = score_chroma[:, score_frame]
            sim = float(aa @ bb / ((np.linalg.norm(aa) * np.linalg.norm(bb)) + 1e-9))
        else:
            sim = 0.0
        # Beat-start chroma smears across the attack. The harmony check is the
        # mean chroma over the beat window. Lag lines the score audio up with
        # the recording, so both windows cover the same overlapping frames.
        rec_a = max(0, f0_a)
        rec_b = min(rec_chroma.shape[1], max(rec_a + 1, f0_b))
        score_a = rec_a + lag
        score_b = rec_b + lag
        if score_a < 0:
            rec_a -= score_a
            score_a = 0
        if score_b > score_chroma.shape[1]:
            rec_b -= score_b - score_chroma.shape[1]
            score_b = score_chroma.shape[1]
        if rec_a < 0:
            score_a -= rec_a
            rec_a = 0
        if rec_b > rec_chroma.shape[1]:
            score_b -= rec_b - rec_chroma.shape[1]
            rec_b = rec_chroma.shape[1]
        rec_win = rec_chroma[:, rec_a:rec_b] if rec_b > rec_a else rec_chroma[:, 0:0]
        score_win = score_chroma[:, score_a:score_b] if score_b > score_a else score_chroma[:, 0:0]
        if rec_win.size and score_win.size:
            aa = rec_win.mean(axis=1)
            bb = score_win.mean(axis=1)
            win_sim = float(aa @ bb / ((np.linalg.norm(aa) * np.linalg.norm(bb)) + 1e-9))
        else:
            win_sim = 0.0
        rows.append({
            "beat": i,
            "seconds": round(t, 2),
            "sung": NAMES[pc],
            "sung_midi": round(sung, 1),
            "in_score": pc in pcs,
            "chroma": round(win_sim, 3),
            "chroma_start": round(sim, 3),
            "score": sorted({n["pitch"] for n in now}),
        })

    # Measures: pickup is beat 0 if pickup_beats, then 4/4. Use the report meter.
    meter = int(str(report["time_signature"]).split("/")[0])
    pickup = float(report.get("pickup_beats") or 0)
    measures = {}
    for row in rows:
        beat = row["beat"]
        if pickup and beat < pickup:
            measure = 0
        else:
            measure = int((beat - pickup) // meter) + 1
        measures.setdefault(measure, []).append(row)

    weak = []
    for measure, group in measures.items():
        miss = sum(not r["in_score"] for r in group) / len(group)
        chroma_mean = float(np.mean([r["chroma"] for r in group]))
        if miss >= 0.35 or chroma_mean < 0.55:
            weak.append({
                "measure": measure,
                "seconds": group[0]["seconds"],
                "sung_missing": round(100 * miss, 1),
                "chroma": round(chroma_mean, 3),
                "heard": " ".join(r["sung"] for r in group[:8]),
                "written": " | ".join(",".join(r["score"]) for r in group[:4]),
            })
    weak.sort(key=lambda m: (-m["sung_missing"], m["chroma"]))

    lead = max(hits, key=hits.get) if heard else None
    summary = {
        "recording_key": f"{rec_key['tonic']} {rec_key['mode']}",
        "score_audio_key": f"{score_key['tonic']} {score_key['mode']}",
        "written_key": report.get("key"),
        "align_frames": lag,
        "align_chroma": None if aligned is None else round(aligned, 3),
        "beats_heard": heard,
        "sung_pitch_in_score": round(100 * in_chord / heard, 1) if heard else 0,
        "melody_part": lead,
        "melody_hits": {v: round(100 * hits[v] / heard, 1) if heard else 0 for v in voices},
        "part_within": {v: round(100 * within[v] / heard, 1) if heard else 0 for v in voices},
        "weak_measures": weak[:12],
    }

    lines = [
        f"recording key   {summary['recording_key']}",
        f"score audio key {summary['score_audio_key']}",
        f"written key     {summary['written_key']}",
        f"alignment       lag {lag} frames, chroma {summary['align_chroma']}",
        f"sung pitch in the written chord  {summary['sung_pitch_in_score']}% of {heard} heard beats",
        "closest part within 1.5 semitones of the tracked pitch:",
    ]
    for voice in voices:
        lines.append(f"  {voice:10s} {summary['melody_hits'][voice]}%")
    lines.append("written part within 1.5 semitones, even if another part is closer:")
    for voice in voices:
        lines.append(f"  {voice:10s} {summary['part_within'][voice]}%")
    sung_midis = [r["sung_midi"] for r in rows]
    if sung_midis:
        lines.append(
            f"tracked pitch     median MIDI {np.median(sung_midis):.1f} "
            f"(one line, usually the strongest voice)"
        )
    lines.append(f"tune is closest to {lead}")
    lines.append("measures where the recording and the score disagree:")
    lines.append("  chroma is the mean over each beat window, aligned to the score audio")
    if not weak:
        lines.append("  none over the thresholds")
    for m in weak[:12]:
        lines.append(
            f"  m.{m['measure']:<3} {m['seconds']:6.1f}s  sung pitch missing {m['sung_missing']:4.1f}%  "
            f"chroma {m['chroma']:.2f}  heard {m['heard']}"
        )
    text = "\n".join(lines)
    print(text)
    if a.out:
        Path(a.out).write_text(json.dumps(summary, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
