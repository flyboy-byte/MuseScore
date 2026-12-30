#!/usr/bin/env python3
"""Enumerate every two-part leap-dropping class rewrite and greedy song fires."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault(
    "TMPDIR",
    "<repo>/tools/audio2shapenote/lab/out/audio-import-run/.tmp",
)

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import weak_leap_probe as weak
import class15_diag as d

SONG = Path(__file__).resolve().parent


def song_metrics(voices, report, midi, beats):
    hit, heard, misses = d.miss_beats(voices, midi, beats)
    bass, _ = weak.bass_match(voices, report["beat_seconds"])
    clash = weak.score_voices(voices, report)["clash"]
    return {
        "class": hit,
        "heard": heard,
        "bass": bass,
        "clash": clash,
        "leaps": weak.real_leaps(voices),
        "notes": sum(len(v) for v in voices),
        "misses": [r["beat"] for r in misses],
    }


def movement(voices, after):
    total = 0
    n = 0
    for p in range(4):
        a = {(su, du): m for su, du, m in voices[p]}
        b = {(su, du): m for su, du, m in after[p]}
        # notes may split; compare sounding slots
    end = max(su + du for part in voices for su, du, _ in part)
    for s in range(end):
        now = d.sounding(voices, s)
        nxt = d.sounding(after, s)
        for p in range(4):
            if now[p] != nxt[p] and now[p] is not None and nxt[p] is not None:
                total += abs(int(nxt[p]) - int(now[p]))
                n += 1
            elif now[p] != nxt[p]:
                n += 1
                total += 12
    return total, n


def unique_two_part(voices, midi, beats, leaps):
    found = []
    seen = set()
    _hit, _heard, misses = d.miss_beats(voices, midi, beats)
    for r in misses:
        rows, _, _ = d.two_part_search(voices, r["beat"], r["pc"], leaps)
        for x in rows:
            if not x["removes"] or x["bass91"] or x["g_bad"]:
                continue
            key = (r["beat"], x["desc"], x["whole"])
            if key in seen:
                continue
            seen.add(key)
            found.append((r["beat"], r["pc"], x))
    return found


def apply_found(voices, beat, desc, whole):
    # desc like "Tenor G#3->E4 note; Lead E3->B3 note"
    after = voices
    slot = beat * 2
    for chunk in desc.split("; "):
        part_name, rest = chunk.split(" ", 1)
        _frm, to_kind = rest.split("->", 1)
        to_name, _kind = to_kind.split(" ", 1)
        part = d.PARTS.index(part_name)
        # parse midi name
        pitch = None
        for m in range(d.RANGES[part][0], d.RANGES[part][1] + 1):
            if d.midi_name(m) == to_name:
                pitch = m
                break
        after, _k = d.apply_part(after, part, slot, pitch, whole)
    return after


def main():
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    fifths = int(report["sharps"])
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    leaps = weak.real_leaps(voices)
    found = unique_two_part(voices, midi, beats, leaps)
    print(f"unique leap-removing two-part rewrites {len(found)}")
    by_beat = {}
    for beat, pc, x in found:
        by_beat.setdefault(beat, []).append(x)
        after = apply_found(voices, beat, x["desc"], x["whole"])
        met = song_metrics(after, report, midi, beats)
        mv, n = movement(voices, after)
        print(
            f"beat {beat} {d.NAMES[pc]} key={int(pc in scale)} whole={int(x['whole'])} "
            f"{x['desc']} class {met['class']} Bass {met['bass']} clash {met['clash']} "
            f"leaps {met['leaps']} move {mv} slots {n} newmiss {sorted(set(met['misses']) - set(song_metrics(voices, report, midi, beats)['misses']))}",
            flush=True,
        )

    print("\n--- greedy in-key whole-note, most leaps dropped, then smallest move ---")
    cur = voices
    fires = []
    for _step in range(6):
        leaps_now = weak.real_leaps(cur)
        cands = []
        _h, _hd, misses = d.miss_beats(cur, midi, beats)
        base_miss = {r["beat"] for r in misses}
        for r in misses:
            if r["pc"] not in scale:
                continue
            rows, _, _ = d.two_part_search(cur, r["beat"], r["pc"], leaps_now)
            for x in rows:
                if not x["whole"] or not x["removes"] or x["bass91"] or x["g_bad"]:
                    continue
                after = apply_found(cur, r["beat"], x["desc"], True)
                met = song_metrics(after, report, midi, beats)
                if met["class"] <= song_metrics(cur, report, midi, beats)["class"]:
                    continue
                if met["clash"] > 4.5 or met["bass"] < 87:
                    continue
                mv, n = movement(cur, after)
                drop = leaps_now - met["leaps"]
                cands.append((drop, -mv, -r["beat"], r["beat"], x, after, met, mv))
        if not cands:
            break
        cands.sort(reverse=True)
        drop, _nmv, _nb, beat, x, after, met, mv = cands[0]
        fires.append((beat, x["desc"], met, mv))
        print(
            f"FIRE beat {beat} {x['desc']} drop {drop} move {mv} "
            f"class {met['class']} Bass {met['bass']} clash {met['clash']} leaps {met['leaps']}",
            flush=True,
        )
        cur = after
    print("fires", len(fires), "final", song_metrics(cur, report, midi, beats))

    print("\n--- beat 117 one-part whole class rewrites ---")
    rows = d.one_part_search(voices, 117, 11, leaps)
    for x in rows:
        if x["whole"]:
            print(x)


if __name__ == "__main__":
    main()
