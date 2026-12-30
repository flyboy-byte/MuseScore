#!/usr/bin/env python3
"""Move Bass onto the tracked vocal line when that pitch is actually present.

pyin follows the strongest low line on the song. The written Bass matches it
on only 84 of 148 heard beats. This probe moves Bass only when the tracked
pitch is in the Basic Pitch activations, the chord and the part order survive,
and the move does not add a leap. Does not edit the engine.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import dev_leap_check as dev
import weak_leap_probe as weak

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
FLOOR = 0.35


def decode_current(wav, note, onset, times, fifths, beat_seconds):
    # Use the engine path, including the unison repair just adopted.
    return v2.decode_voices(wav, fifths, beat_seconds, 2, 2)[0]


def pyin_of(wav, cache):
    if cache.exists():
        return np.load(cache)["midi"]
    import librosa
    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    midi, _, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=512)
    np.savez(cache, midi=midi)
    return midi


def repair(voices, note, times, beat_seconds, fifths, pyin):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)
    sr, hop = 22050, 512

    def sounding(slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]

    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(slot) for slot in range(end)]
    moved = 0
    for slot, now in enumerate(grid):
        if any(m is None for m in now):
            continue
        t0 = at[slot]
        t1 = at[min(slot + 1, len(at) - 1)]
        a = int(round(t0 * sr / hop))
        b = int(round(t1 * sr / hop))
        window = pyin[max(0, a):max(0, b)]
        window = window[np.isfinite(window)]
        if len(window) < 2:
            continue
        sung = int(round(float(np.median(window))))
        if abs(sung - now[3]) <= 1.5:
            continue
        if (sung % 12) not in scale or not (36 <= sung <= 60):
            continue
        i, j = np.searchsorted(times, [t0, t1])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        if not (21 <= sung <= 108) or bp[sung - 21] < FLOOR:
            continue
        if bp[sung - 21] <= bp[now[3] - 21]:
            continue
        trial = list(now)
        trial[3] = sung
        if len(set(trial)) < 3:
            continue
        if not (trial[0] >= trial[1] >= trial[2] >= trial[3]):
            continue
        if not v2.is_chord({int(m) % 12 for m in trial}):
            continue
        if slot and grid[slot - 1][3] is not None:
            prev = grid[slot - 1][3]
            if abs(sung - prev) >= 8 and abs(now[3] - prev) < 8:
                continue
        if slot + 1 < len(grid) and grid[slot + 1][3] is not None:
            nxt = grid[slot + 1][3]
            if abs(sung - nxt) >= 8 and abs(now[3] - nxt) < 8:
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
        base = decode_current(wav, note, onset, times, report["sharps"], report["beat_seconds"])
        track = pyin_of(wav, SONG / "dev-cache" / hymn["name"] / "pyin.npz")
        fixed, moved = repair(base, note, times, report["beat_seconds"], report["sharps"], track)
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

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    # Song decode from the cached stem, same as the other probes.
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
    base = v2.give_missing_unison(voices, note, times, report["beat_seconds"], report["sharps"])
    track = np.load(SONG / "passed-studio.pyin.npz")["midi"]
    fixed, moved = repair(base, note, times, report["beat_seconds"], report["sharps"], track)
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    bb, bh = weak.bass_match(base, report["beat_seconds"])
    ab, ah = weak.bass_match(fixed, report["beat_seconds"])
    print(f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"bass {bb}/{bh}->{ab}/{ah} moved {moved}")


if __name__ == "__main__":
    main()
