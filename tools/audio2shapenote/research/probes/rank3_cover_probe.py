#!/usr/bin/env python3
"""Cover a missing in-key sung class when it is Basic Pitch rank 2 or 3.

Rank-1 cover is already in the engine. On the 19:40 score the remaining
class misses are never rank 1. This probe adds rank 2 and 3 at floor 0.30,
with the same SATB, chord, and leap guards. Frozen before scoring.

Does not edit the engine. Does not reconvert the MP3.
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

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import dev_leap_check as dev
import weak_leap_probe as weak
import explain_chord_probe as chord

HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
RANK_MAX = 3
FLOOR = 0.30


def decode_current(note, onset, times, fifths, beat_seconds, wav):
    beats = np.asarray(beat_seconds, float)
    edges = list(np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), fifths)
    net, threshold, smooth = v2.load_net(v2.find_model())
    got = v2.decode_slots(v2.predict(net, x), cands, edges, fifths, smooth, threshold)
    voices = v2.notes_to_grid(got, onset, times, beat_seconds, 2, 2)
    voices = v2.share_rhythm(voices, onset, times, beat_seconds, 2)
    voices = v2.hold_wide_baritone(voices)
    voices = v2.give_missing_unison(voices, note, times, beat_seconds, fifths)
    voices = v2.follow_louder_bass(voices, wav, note, times, beat_seconds, fifths)
    voices = v2.cover_tracked_class(voices, wav, note, times, beat_seconds, fifths)
    voices = v2.reassign_explained_bass(voices, wav, note, times, beat_seconds, fifths)
    voices = v2.hold_loud_leap(voices, wav, beat_seconds)
    voices = v2.rewrite_leaping_class(voices, wav, beat_seconds, fifths)
    voices = v2.join_leap_next(voices, wav, note, times, beat_seconds)
    voices = v2.rewrite_leap_source(voices, wav, note, times, beat_seconds)
    voices = v2.join_leap_helper(voices, wav, note, times, beat_seconds)
    voices = v2.cover_downbeat_class(voices, wav, note, times, beat_seconds, fifths)
    voices = v2.lift_other_unison(voices, wav, note, times, beat_seconds, fifths)
    voices = v2.follow_downbeat_bass(voices, wav, note, times, beat_seconds)
    voices = v2.follow_heard_bass_class(voices, wav, note, times, beat_seconds)
    return voices


def load_pyin(path, wav):
    if path.exists():
        midi = np.load(path)["midi"]
        finite = midi[np.isfinite(midi)]
        # Hymn caches under dev-cache/ were saved as pyin Hz in the midi field.
        # Song caches are already MIDI. Vocal pyin fmin is 70 Hz, above any MIDI
        # this tracker writes, so a median above 80 means the cache is Hz.
        if len(finite) and float(np.median(finite)) > 80:
            import librosa
            out = np.full(len(midi), np.nan)
            ok = np.isfinite(midi)
            out[ok] = librosa.hz_to_midi(midi[ok])
            return out
        return midi
    import librosa
    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=512)
    midi = np.full(len(f0), np.nan)
    ok = voiced & np.isfinite(f0)
    midi[ok] = librosa.hz_to_midi(f0[ok])
    np.savez(path, midi=midi)
    return midi


def cover_rank(voices, midi, note, times, beat_seconds, fifths, rank_max=RANK_MAX, floor=FLOOR):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    ranges = ((55, 81), (50, 72), (43, 67), (36, 55))
    beats = np.asarray(beat_seconds, float)
    hop = 512
    sr = 22050
    moved = 0

    def sounding(slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]

    def beat_pc(slot):
        beat = slot // 2
        if beat >= len(beats) - 1:
            return None
        a = int(round(beats[beat] * sr / hop))
        b = int(round(beats[beat + 1] * sr / hop))
        window = midi[max(0, a):max(0, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            return None
        return int(round(float(np.median(window)))) % 12

    def order_ok(trial):
        heard = [m for m in trial if m is not None]
        return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))

    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(slot) for slot in range(end)]
    for slot, now in enumerate(grid):
        pc = beat_pc(slot)
        if pc is None or pc not in scale:
            continue
        if any(m is not None and int(m) % 12 == pc for m in now):
            continue
        beat = slot // 2
        if beat >= len(beats) - 1:
            continue
        i, j = np.searchsorted(times, [beats[beat], beats[beat + 1]])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        best = {}
        for k, strength in enumerate(bp):
            p = (21 + k) % 12
            best[p] = max(best.get(p, 0.0), float(strength))
        ranked = [p for p, _ in sorted(best.items(), key=lambda kv: -kv[1])]
        if pc not in ranked:
            continue
        rank = ranked.index(pc) + 1
        if rank < 2 or rank > rank_max or best.get(pc, 0.0) < floor:
            continue
        silent = [p for p in range(4) if now[p] is None]
        sounding_parts = [p for p in range(4) if now[p] is not None]
        sounding_parts.sort(key=lambda p: float(bp[int(now[p]) - 21]) if 21 <= int(now[p]) <= 108 else 0.0)
        placed = False
        for part in silent + sounding_parts:
            lo, hi = ranges[part]
            options = [m for m in range(lo, hi + 1) if m % 12 == pc]
            if not options:
                continue
            anchor = now[part] if now[part] is not None else (lo + hi) // 2
            cand = min(options, key=lambda m: abs(m - anchor))
            trial = list(now)
            trial[part] = cand
            heard = [m for m in trial if m is not None]
            if len(heard) < 2 or not order_ok(trial) or not v2.is_chord({int(m) % 12 for m in heard}):
                continue
            prev = grid[slot - 1] if slot else None
            nxt = grid[slot + 1] if slot + 1 < len(grid) else None
            if now[part] is not None:
                if prev and prev[part] is not None and abs(cand - prev[part]) >= 8 and abs(now[part] - prev[part]) < 8:
                    continue
                if nxt and nxt[part] is not None and abs(cand - nxt[part]) >= 8 and abs(now[part] - nxt[part]) < 8:
                    continue
            else:
                if prev and prev[part] is not None and abs(cand - prev[part]) >= 8:
                    continue
                if nxt and nxt[part] is not None and abs(cand - nxt[part]) >= 8:
                    continue
            grid[slot] = trial
            placed = True
            break
        if placed:
            moved += 1

    out = []
    for part in range(4):
        notes = []
        for su, du, midi_n in voices[part]:
            start, cur = su, int(midi_n)
            for slot in range(su, su + du):
                want = int(grid[slot][part]) if slot < len(grid) and grid[slot][part] is not None else cur
                if want != cur:
                    if slot > start:
                        notes.append((start, slot - start, cur))
                    start, cur = slot, want
            notes.append((start, su + du - start, cur))
        covered = set()
        for su, du, _m in notes:
            covered.update(range(su, su + du))
        slot = 0
        while slot < len(grid):
            midi_n = grid[slot][part]
            if midi_n is None or slot in covered:
                slot += 1
                continue
            start = slot
            while slot < len(grid) and grid[slot][part] == midi_n and slot not in covered:
                slot += 1
            notes.append((start, slot - start, int(midi_n)))
        out.append(sorted(notes, key=lambda n: n[0]))
    return out, moved


def main():
    before, after = [], []
    hymn_moved = 0
    for hymn in HOLD:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        base = decode_current(note, onset, times, report["sharps"], report["beat_seconds"], wav)
        midi = load_pyin(SONG / "dev-cache" / hymn["name"] / "pyin.npz", wav)
        fixed, moved = cover_rank(base, midi, note, times, report["beat_seconds"], report["sharps"])
        hymn_moved += moved
        b = weak.score_voices(base, report, truth)
        a = weak.score_voices(fixed, report, truth)
        before.append(b)
        after.append(a)
        print(f"{hymn['name']}: frames {b['frames']:.2f}->{a['frames']:.2f} "
              f"part {b['part_f1']:.2f}->{a['part_f1']:.2f} clash {b['clash']:.1f}->{a['clash']:.1f} "
              f"leaps {b['leaps']}->{a['leaps']} moved {moved}", flush=True)
    keys = ("frames", "part_f1", "clash", "leaps")
    bm = {k: float(np.mean([r[k] for r in before])) for k in keys}
    am = {k: float(np.mean([r[k] for r in after])) for k in keys}
    print(f"HOLDOUT frames {bm['frames']:.2f}->{am['frames']:.2f} part {bm['part_f1']:.2f}->{am['part_f1']:.2f} "
          f"clash {bm['clash']:.2f}->{am['clash']:.2f} leaps {bm['leaps']:.2f}->{am['leaps']:.2f} moved {hymn_moved}")

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    base = chord.voices_from_json(report)
    midi = load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    fixed, moved = cover_rank(base, midi, cache["note"], cache["times"], report["beat_seconds"], report["sharps"])
    b = weak.score_voices(base, report)
    a = weak.score_voices(fixed, report)
    b_hit, heard = weak.bass_match(base, report["beat_seconds"])
    a_hit, _ = weak.bass_match(fixed, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(base, report)
    a_cls, _ = chord.class_cover(fixed, report)
    print(f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"Bass {b_hit}/{heard}->{a_hit}/{heard} class {b_cls}/{h_cls}->{a_cls}/{h_cls} moved {moved}")

    frames_ok = am["frames"] >= 93.0 and am["frames"] + 1e-9 >= bm["frames"] - 0.05
    # Baseline frames are 94.03. A drop below that baseline fails the keep bar used this cycle.
    frames_hold = am["frames"] + 1e-9 >= 94.03 - 0.02
    clash_ok = a["clash"] <= 4.5
    leaps_ok = a["leaps"] <= b["leaps"]
    bass_ok = a_hit >= b_hit
    class_ok = a_cls > b_cls
    keep = frames_ok and frames_hold and clash_ok and leaps_ok and bass_ok and class_ok
    print(f"GATES frames {am['frames']:.2f} clash {a['clash']} leaps {a['leaps']} "
          f"bass {a_hit} class {a_cls} KEEP={keep}")


if __name__ == "__main__":
    main()
