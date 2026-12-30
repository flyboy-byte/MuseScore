#!/usr/bin/env python3
"""Why the written chord drops a class Basic Pitch already hears.

Does not edit the engine. Does not reconvert the MP3.
"""
import json
import os
import sys
from collections import Counter
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import explain_chord_probe as chord

SONG = Path(__file__).resolve().parent
SR, HOP = 22050, 512
NAMES = ("Tenor", "Lead", "Baritone", "Bass")
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def bp_window(note, times, t0, t1):
    i, j = np.searchsorted(times, [t0, t1])
    return note[i:max(j, i + 1)].mean(axis=0)


def class_rank(bp, pc):
    best = {}
    for k, strength in enumerate(bp):
        midi = 21 + k
        p = midi % 12
        if p not in best or strength > best[p][0]:
            best[p] = (float(strength), midi)
    ranked = sorted(best.items(), key=lambda kv: -kv[1][0])
    for rank, (p, (strength, midi)) in enumerate(ranked, 1):
        if p == pc:
            return rank, strength, midi
    return None, 0.0, None


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    cache = np.load(SONG / "v2-cache.npz")
    note, onset, times = cache["note"], cache["onset"], cache["times"]
    pyin = np.load(SONG / "passed-studio.pyin.npz")["midi"]
    fifths = report["sharps"]
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(report["beat_seconds"], float)

    edges = list(np.arange(0, times[-1], v2.SLOT))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), fifths)
    net, threshold, smooth = v2.load_net(v2.find_model())
    prob = v2.predict(net, x).reshape(-1, v2.TOP, 4)
    path = v2.viterbi(prob, cands, fifths, {**v2.WEIGHTS, "move": smooth})
    sure = np.array([[prob[k, list(cands[k]).index(path[k, i]), i] for i in range(4)]
                     for k in range(len(path))])
    path_bt, sure_bt = v2.break_triples(path, sure, cands, prob, fifths)

    heard = class_hit = 0
    misses = []
    for i, t in enumerate(beats[:-1]):
        a = int(round(t * SR / HOP))
        b = int(round(beats[i + 1] * SR / HOP))
        window = pyin[max(0, a):max(0, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            continue
        sung = float(np.median(window))
        pc = int(round(sung)) % 12
        half = i * 2
        now = sounding(voices, half)
        pcs = {int(m) % 12 for m in now if m is not None}
        heard += 1
        if pc in pcs:
            class_hit += 1
            continue
        t0, t1 = float(t), float(beats[i + 1])
        bp = bp_window(note, times, t0, t1)
        rank, strength, midi = class_rank(bp, pc)
        slot_k = int(np.argmin(np.abs(np.asarray(edges[:-1]) - (t0 + t1) / 2)))
        cand_pcs = {int(m) % 12 for m in cands[slot_k]}
        viterbi_pcs = {int(m) % 12 for m in path[slot_k]}
        after_pcs = {int(m) % 12 for m in path_bt[slot_k]}
        silent = [NAMES[p] for p, m in enumerate(now) if m is None]
        weak = [NAMES[p] for p in range(4) if sure_bt[slot_k, p] < threshold]
        bp_top4 = []
        best = {}
        for k, s in enumerate(bp):
            p = (21 + k) % 12
            if p not in best or s > best[p]:
                best[p] = float(s)
        bp_top4 = [p for p, _ in sorted(best.items(), key=lambda kv: -kv[1])[:4]]
        written_in_bp_top4 = sum(1 for p in pcs if p in bp_top4)
        # Can any part take the tracked class?
        place = []
        for part in range(4):
            if now[part] is None:
                continue
            lo, hi = RANGES[part]
            options = [m for m in range(lo, hi + 1) if m % 12 == pc]
            if not options:
                place.append((NAMES[part], "range"))
                continue
            cand = min(options, key=lambda m: abs(m - now[part]))
            trial = list(now)
            # fill None as current for order check
            if any(m is None for m in trial):
                place.append((NAMES[part], "silent-chord"))
                continue
            trial[part] = cand
            reasons = []
            if not chord.satb(trial):
                reasons.append("order")
            if not v2.is_chord({int(m) % 12 for m in trial}):
                reasons.append("chord")
            prev = sounding(voices, half - 1) if half else None
            nxt = sounding(voices, half + 1)
            if prev and prev[part] is not None and abs(cand - prev[part]) >= 8 and abs(now[part] - prev[part]) < 8:
                reasons.append("leap-prev")
            if nxt and nxt[part] is not None and abs(cand - nxt[part]) >= 8 and abs(now[part] - nxt[part]) < 8:
                reasons.append("leap-next")
            place.append((NAMES[part], "ok" if not reasons else "+".join(reasons), cand, float(bp[cand - 21]) if 21 <= cand <= 108 else 0))
        misses.append({
            "beat": i,
            "sung": sung,
            "pc": pc,
            "now": now,
            "pcs": pcs,
            "rank": rank,
            "bp": strength,
            "midi": midi,
            "in_cands": pc in cand_pcs,
            "in_viterbi": pc in viterbi_pcs,
            "in_break": pc in after_pcs,
            "silent": silent,
            "weak": weak,
            "n_pcs": len(pcs),
            "written_in_bp_top4": written_in_bp_top4,
            "bp_top4": bp_top4,
            "place": place,
            "in_key": pc in scale,
        })

    print(f"heard {heard} class_in_chord {class_hit}/{heard} misses {len(misses)}")
    print("rank of tracked class:", Counter(m["rank"] for m in misses))
    print(f"in Viterbi top-12 cands: {sum(m['in_cands'] for m in misses)}/{len(misses)}")
    print(f"in Viterbi path: {sum(m['in_viterbi'] for m in misses)}/{len(misses)}")
    print(f"in path after break_triples: {sum(m['in_break'] for m in misses)}/{len(misses)}")
    print(f"some part silent: {sum(bool(m['silent']) for m in misses)}/{len(misses)}")
    print(f"some head below threshold: {sum(bool(m['weak']) for m in misses)}/{len(misses)}")
    print(f"tracked class in key: {sum(m['in_key'] for m in misses)}/{len(misses)}")
    print(f"thin written chord <=2 pcs: {sum(m['n_pcs'] <= 2 for m in misses)}/{len(misses)}")
    print("written pcs that are also BP top-4:", Counter(m["written_in_bp_top4"] for m in misses))
    print("n written pcs:", Counter(m["n_pcs"] for m in misses))

    any_ok = 0
    block = Counter()
    for m in misses:
        oks = [p for p in m["place"] if len(p) > 1 and p[1] == "ok"]
        if oks:
            any_ok += 1
        else:
            for p in m["place"]:
                if len(p) > 1:
                    block[p[1]] += 1
    print(f"at least one part can take tracked class under guards: {any_ok}/{len(misses)}")
    print("blocked part-reasons (when no part is ok):", block)

    print("\nMISS ROWS")
    for m in misses:
        now = " ".join("-" if x is None else str(int(x)) for x in m["now"])
        oks = [p[0] for p in m["place"] if len(p) > 1 and p[1] == "ok"]
        print(f"  beat {m['beat']:3d} sung {m['sung']:5.1f} pc {m['pc']:2d} rank {m['rank']} "
              f"bp {m['bp']:.2f} cands {int(m['in_cands'])} vit {int(m['in_viterbi'])} "
              f"grid [{now}] pcs {sorted(m['pcs'])} silent {m['silent'] or '-'} "
              f"place {oks or 'none'} bp4 {m['bp_top4']}")


if __name__ == "__main__":
    main()
