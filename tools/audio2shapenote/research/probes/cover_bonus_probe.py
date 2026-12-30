#!/usr/bin/env python3
"""Viterbi bonus for covering the strongest in-key Basic Pitch classes.

The decoder sees the sung class in its top-12 candidates on 30 of 34 class
misses, and writes it on only 9. This probe adds a coverage bonus so a
four-part state that includes more of the slot's strongest in-key classes
scores higher. The bonus is chosen on the tuning hymns only.

Does not edit the engine. Does not reconvert the MP3.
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
import explain_chord_probe as chord

DEV = [h for h in dev.HYMNS if h["split"] == "dev"][:4]
HOLD = [h for h in dev.HYMNS if h["split"] == "holdout"]
SONG = Path(__file__).resolve().parent
TOP_CLASS = 4
# Chosen below on tuning hymns only. Holdout is scored once after that.
BONUSES = (0.15, 0.35, 0.6)


def viterbi_cover(prob, cands, obs, fifths, w, bonus, beam=120):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    states, scores, backs = [], [], []
    for k in range(len(prob)):
        lp = np.log(prob[k] + 1e-5)
        best = [np.argsort(lp[:, i])[::-1][:5] for i in range(4)]
        grid = np.stack(np.meshgrid(*best, indexing="ij"), axis=-1).reshape(-1, 4)
        combos = cands[k][grid]
        em = sum(lp[grid[:, i], i] for i in range(4))
        mask = np.bitwise_or.reduce(1 << (combos % 12), axis=1)
        em = em - w["clash"] * ~v2.CHORD[mask] - w["offkey"] * np.isin(combos % 12, list(scale), invert=True).sum(1)
        class_strength = {}
        for midi_i, strength in enumerate(obs[k]):
            pc = (midi_i + 21) % 12
            if pc in scale:
                class_strength[pc] = max(class_strength.get(pc, 0.0), float(strength))
        strong = [pc for pc, _ in sorted(class_strength.items(), key=lambda kv: -kv[1])[:TOP_CLASS]]
        cover = np.array([sum(pc in set(int(m) % 12 for m in row) for pc in strong) for row in combos])
        em = em + bonus * cover
        keep = np.argsort(em)[::-1][:beam]
        combos, em = combos[keep], em[keep]
        if k:
            delta = np.abs(combos[:, None, :] - states[-1][None, :, :])
            cost = (w["move"] * np.minimum(delta, 12).sum(2)
                    + w["leap"] * (delta >= 8).sum(2))
            total = scores[-1][None, :] - cost
            b = total.argmax(1)
            em = em + total[np.arange(len(combos)), b]
            backs.append(b)
        states.append(combos)
        scores.append(em)
    path = [int(scores[-1].argmax())]
    for k in range(len(prob) - 1, 0, -1):
        path.append(int(backs[k - 1][path[-1]]))
    return np.array([states[k][i] for k, i in enumerate(path[::-1])])


def decode_bonus(note, onset, times, fifths, beat_seconds, wav, bonus):
    edges = list(np.arange(0, times[-1], v2.SLOT))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), fifths)
    net, threshold, smooth = v2.load_net(v2.find_model())
    prob = v2.predict(net, x).reshape(-1, v2.TOP, 4)
    weights = {**v2.WEIGHTS, "move": smooth, "leap": v2.WEIGHTS["leap"]}
    path = viterbi_cover(prob, cands, obs, fifths, weights, bonus)
    sure = np.array([[prob[k, list(cands[k]).index(path[k, i]), i] for i in range(4)]
                     for k in range(len(path))])
    path, sure = v2.break_triples(path, sure, cands, prob, fifths)
    notes = [(p, edges[k], edges[k + 1], int(path[k, p])) for k in range(len(path)) for p in range(4)]
    got = [n for n, q in zip(notes, sure.reshape(-1)) if q >= threshold]
    voices = v2.notes_to_grid(got, onset, times, beat_seconds, 2, 2)
    voices = v2.share_rhythm(voices, onset, times, beat_seconds, 2)
    voices = v2.hold_wide_baritone(voices)
    voices = v2.give_missing_unison(voices, note, times, beat_seconds, fifths)
    return v2.follow_louder_bass(voices, wav, note, times, beat_seconds, fifths)


def score_set(hymns, bonus):
    rows = []
    for hymn in hymns:
        wav, report = dev.classic_report(hymn["name"])
        note, onset, times = dev.activations(hymn["name"], wav)
        truth, _ = dev.truth_notes(hymn)
        voices = decode_bonus(note, onset, times, report["sharps"], report["beat_seconds"], wav, bonus)
        row = weak.score_voices(voices, report, truth)
        rows.append(row)
        print(f"  {hymn['name']}: frames {row['frames']:.2f} part {row['part_f1']:.2f} "
              f"clash {row['clash']:.1f} leaps {row['leaps']}", flush=True)
    keys = ("frames", "part_f1", "clash", "leaps")
    mean = {k: float(np.mean([r[k] for r in rows])) for k in keys}
    print(f"MEAN bonus {bonus}: frames {mean['frames']:.2f} part {mean['part_f1']:.2f} "
          f"clash {mean['clash']:.2f} leaps {mean['leaps']:.2f}")
    return mean


def main():
    print("DEV baseline bonus 0", flush=True)
    base = score_set(DEV, 0.0)
    chosen = 0.0
    best = base["frames"]
    for bonus in BONUSES:
        print(f"DEV bonus {bonus}", flush=True)
        mean = score_set(DEV, bonus)
        if mean["frames"] > best + 0.05 and mean["clash"] <= base["clash"] + 0.2:
            chosen, best = bonus, mean["frames"]
    print(f"CHOSEN bonus {chosen} from tuning hymns")
    if chosen == 0.0:
        print("VERDICT REJECT no tuning-hymn gain")
        return
    if "--dev-only" in sys.argv:
        return

    print("HOLDOUT", flush=True)
    hold_base = score_set(HOLD, 0.0)
    hold_new = score_set(HOLD, chosen)

    report = json.loads((SONG / "passed-studio.json").read_text())
    cache = np.load(SONG / "v2-cache.npz")
    wav = SONG / "vocals.wav"
    song = decode_bonus(cache["note"], cache["onset"], cache["times"], report["sharps"],
                        report["beat_seconds"], wav, chosen)
    b = weak.score_voices(chord.voices_from_json(report), report)
    a = weak.score_voices(song, report)
    b_hit, heard = weak.bass_match(chord.voices_from_json(report), report["beat_seconds"])
    a_hit, _ = weak.bass_match(song, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(chord.voices_from_json(report), report)
    a_cls, _ = chord.class_cover(song, report)
    print(f"SONG clash {b['clash']}->{a['clash']} leaps {b['leaps']}->{a['leaps']} "
          f"class {b_cls}/{h_cls}->{a_cls}/{h_cls} bass {b_hit}/{heard}->{a_hit}/{heard}")
    frames_ok = hold_new["frames"] + 1e-9 >= hold_base["frames"] and hold_new["frames"] >= 93.0
    keep = frames_ok and a["clash"] <= 4.5 and a["leaps"] < b["leaps"] and a_hit >= b_hit
    print("VERDICT", "KEEP" if keep else "REJECT",
          f"holdout {hold_base['frames']:.2f}->{hold_new['frames']:.2f}")


if __name__ == "__main__":
    main()
