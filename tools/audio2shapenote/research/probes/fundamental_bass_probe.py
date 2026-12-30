#!/usr/bin/env python3
"""Move Bass when another bass-range fundamental is clearly louder in the vocal stem.

pyin and Basic Pitch disagree on many missed beats. This asks the waveform
which low fundamental is actually louder, then moves Bass only if that pitch
is in key, still chords, stays under Baritone, and does not add a leap.
Does not edit the engine.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import dev_leap_check as dev
import weak_leap_probe as weak

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
RATIO = 1.4
LOW, HIGH = 40, 55  # E2 .. G3


def cqt_of(wav, cache):
    if cache.exists():
        z = np.load(cache)
        return z["cqt"], z["times"]
    import librosa
    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    hop = 512
    cqt = np.abs(librosa.cqt(y, sr=sr, hop_length=hop, fmin=librosa.note_to_hz("C2"),
                             n_bins=48, bins_per_octave=12))
    times = librosa.frames_to_time(np.arange(cqt.shape[1]), sr=sr, hop_length=hop)
    np.savez(cache, cqt=cqt, times=times)
    return cqt, times


def decode_song():
    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    note, onset, times = cache["note"], cache["onset"], cache["times"]
    edges = list(np.arange(0, times[-1], v2.SLOT))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), report["sharps"])
    net, threshold, smooth = v2.load_net(v2.find_model())
    got = v2.decode_slots(v2.predict(net, x), cands, edges, report["sharps"], smooth, threshold)
    voices = v2.notes_to_grid(got, onset, times, report["beat_seconds"], 2, 2)
    voices = v2.share_rhythm(voices, onset, times, report["beat_seconds"], 2)
    voices = v2.hold_wide_baritone(voices)
    voices = v2.give_missing_unison(voices, note, times, report["beat_seconds"], report["sharps"])
    return voices, note, times, report


def repair(voices, note, bp_times, beat_seconds, fifths, cqt, cqt_times):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)

    def sounding(slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]

    def energy(midi, t0, t1):
        a, b = np.searchsorted(cqt_times, [t0, t1])
        idx = int(midi) - 36
        if not (0 <= idx < cqt.shape[0]) or b <= a:
            return 0.0
        return float(cqt[idx, a:b].mean())

    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(slot) for slot in range(end)]
    moved = 0
    for slot, now in enumerate(grid):
        if any(m is None for m in now):
            continue
        t0, t1 = at[slot], at[min(slot + 1, len(at) - 1)]
        written_e = energy(now[3], t0, t1)
        best, best_e = None, written_e * RATIO
        for midi in range(LOW, HIGH + 1):
            if (midi % 12) not in scale or midi == now[3]:
                continue
            e = energy(midi, t0, t1)
            if e > best_e:
                best, best_e = midi, e
        if best is None:
            continue
        i, j = np.searchsorted(bp_times, [t0, t1])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        if bp[best - 21] < 0.30:
            continue
        trial = list(now)
        trial[3] = best
        if not (trial[0] >= trial[1] >= trial[2] >= trial[3]):
            continue
        if not v2.is_chord({int(m) % 12 for m in trial}):
            continue
        if slot and grid[slot - 1][3] is not None:
            prev = grid[slot - 1][3]
            if abs(best - prev) >= 8 and abs(now[3] - prev) < 8:
                continue
        if slot + 1 < len(grid) and grid[slot + 1][3] is not None:
            nxt = grid[slot + 1][3]
            if abs(best - nxt) >= 8 and abs(now[3] - nxt) < 8:
                continue
        grid[slot] = trial
        moved += 1

    out = []
    for part in range(4):
        notes = []
        for su, du, midi in voices[part]:
            start, cur = su, int(midi)
            for slot in range(su, su + du):
                want = int(grid[slot][part]) if slot < len(grid) and grid[slot][part] is not None else cur
                if want != cur:
                    if slot > start:
                        notes.append((start, slot - start, cur))
                    start, cur = slot, want
            notes.append((start, su + du - start, cur))
        out.append(notes)
    return out, moved


def main():
    before, after = [], []
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = v2.decode_voices(wav, report["sharps"], report["beat_seconds"], 2, 2)[0]
        cqt, ctimes = cqt_of(wav, SONG / "dev-cache" / hymn["name"] / "cqt.npz")
        fixed, moved = repair(base, note, times, report["beat_seconds"], report["sharps"], cqt, ctimes)
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.1f}->{a['frames']:.1f} "
              f"part {b['part_f1']:.1f}->{a['part_f1']:.1f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"leaps {b['leaps']}->{a['leaps']} moved {moved}", flush=True)
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(f"HOLDOUT frames {bm['frames']:.1f}->{am['frames']:.1f} part {bm['part_f1']:.1f}->{am['part_f1']:.1f} "
          f"clash {bm['clash']:.1f}->{am['clash']:.1f} leaps {bm['leaps']:.1f}->{am['leaps']:.1f}")

    base, note, times, report = decode_song()
    cqt, ctimes = cqt_of(SONG / "vocals.wav", SONG / "vocals.cqt.npz")
    fixed, moved = repair(base, note, times, report["beat_seconds"], report["sharps"], cqt, ctimes)
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    bb, bh = weak.bass_match(base, report["beat_seconds"])
    ab, ah = weak.bass_match(fixed, report["beat_seconds"])
    print(f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"bass {bb}/{bh}->{ab}/{ah} moved {moved}")


if __name__ == "__main__":
    main()
