#!/usr/bin/env python3
"""Diagnose class misses whose pyin median is far from every downbeat pitch.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Class is scored at beat-start slot i*2 against the rounded pyin median
class on that beat. Song pyin is loaded with rank3_cover_probe.load_pyin.
Listen chroma lag is not applied to vocal pitch.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("AUDIO2SHAPENOTE_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("MKL_NUM_THREADS", "4")
os.environ.setdefault(
    "TMPDIR",
    "<repo>/tools/audio2shapenote/lab/out/audio-import-run/.tmp",
)

import numpy as np

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import v2
import explain_chord_probe as chord
import rank3_cover_probe as rank3
import weak_leap_probe as weak

SONG = Path(__file__).resolve().parent
NAMES = "C C# D D# E F F# G G# A A# B".split()
PARTS = ("Tenor", "Lead", "Baritone", "Bass")
RANGES = ((55, 81), (50, 72), (43, 67), (36, 55))
FAR_BEATS = (7, 31, 39, 43, 55, 59, 79, 85, 91, 93, 104, 106, 107, 117, 125, 145, 146, 150, 169, 170)
SR, HOP = 22050, 512
FAR = 1.5


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def pcs(now):
    return {int(m) % 12 for m in now if m is not None}


def midi_name(midi):
    if midi is None:
        return "r"
    midi = int(midi)
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def fmt_satb(now):
    return " ".join(midi_name(m) for m in now)


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def measure_of(beat, pickup):
    pickup = int(round(float(pickup)))
    if beat < pickup:
        return "pickup"
    return str(1 + (beat - pickup) // 4)


def class_loudness(values, midi_of_bin):
    best = {}
    for i, value in enumerate(values):
        pc = midi_of_bin(i) % 12
        best[pc] = max(best.get(pc, 0.0), float(value))
    ranked = sorted(best, key=best.get, reverse=True)
    return ranked, best


def beat_median(midi, beats, beat):
    a = int(round(float(beats[beat]) * SR / HOP))
    b = int(round(float(beats[beat + 1]) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def leaps_touching_beat(voices, beat):
    slot0, slot1 = beat * 2, beat * 2 + 1
    hits = []
    for p, notes in enumerate(voices):
        for prev, dest in zip(notes, notes[1:]):
            gap = dest[0] - (prev[0] + prev[1])
            if gap > 4 or abs(int(dest[2]) - int(prev[2])) < 8:
                continue
            dest_on = dest[0] in (slot0, slot1) or slot0 <= dest[0] <= slot1
            src_on = prev[0] <= slot1 and (prev[0] + prev[1] - 1) >= slot0
            if dest_on or src_on:
                kind = []
                if dest_on:
                    kind.append("into")
                if src_on:
                    kind.append("out")
                hits.append(
                    f"{PARTS[p]} {midi_name(prev[2])}@{prev[0]}->{midi_name(dest[2])}@{dest[0]} ({'+'.join(kind)})"
                )
    return hits


def note_at(part_notes, slot):
    for i, (su, du, midi_n) in enumerate(part_notes):
        if su <= slot < su + du:
            return i, (su, du, int(midi_n))
    return None, None


def is_leap(prev, dest):
    gap = dest[0] - (prev[0] + prev[1])
    return gap <= 4 and abs(int(dest[2]) - int(prev[2])) >= 8


def rewrite_note(voices, part, idx, pitch):
    out = [list(notes) for notes in voices]
    su, du, _old = out[part][idx]
    out[part][idx] = (su, du, int(pitch))
    return out


def fill_silent(voices, slot, part, pitch):
    end = max((su + du for part_notes in voices for su, du, _ in part_notes), default=0)
    grid = [sounding(voices, s) for s in range(max(end, slot + 1))]
    grid[slot] = list(grid[slot])
    grid[slot][part] = pitch
    return chord.rebuild(voices, grid)


def slot_ok(now):
    heard = [m for m in now if m is not None]
    return len(heard) >= 2 and order_ok(now) and v2.is_chord({int(m) % 12 for m in heard})


def downbeat_rewrites(voices, beat, pc):
    """One-part downbeat rewrites that keep SATB order and a legal chord."""
    slot = beat * 2
    now = sounding(voices, slot)
    before = weak.real_leaps(voices)
    rows = []
    for part in range(4):
        lo, hi = RANGES[part]
        options = [m for m in range(lo, hi + 1) if m % 12 == pc]
        idx, note = note_at(voices[part], slot)
        for cand in options:
            trial = list(now)
            trial[part] = cand
            if not slot_ok(trial):
                continue
            if note is None:
                after_voices = fill_silent(voices, slot, part, cand)
                kind = "fill"
            elif note[1] == 1 or note[0] == slot:
                after_voices = rewrite_note(voices, part, idx, cand)
                kind = "note" if note[1] > 1 else "slot"
            else:
                # Note started before the downbeat; rewrite only the downbeat slot.
                after_voices = fill_silent(voices, slot, part, cand)
                kind = "split"
            after = weak.real_leaps(after_voices)
            whole_ok = True
            if note is not None:
                trial_voices = rewrite_note(voices, part, idx, cand)
                for s in range(note[0], note[0] + note[1]):
                    if not slot_ok(sounding(trial_voices, s)):
                        whole_ok = False
                        break
                notes = trial_voices[part]
                old = voices[part]
                prev = notes[idx - 1] if idx else None
                nxt = notes[idx + 1] if idx + 1 < len(notes) else None
                old_prev = old[idx - 1] if idx else None
                old_nxt = old[idx + 1] if idx + 1 < len(old) else None
                new_leap = False
                if prev and is_leap(prev, notes[idx]) and not (old_prev and is_leap(old_prev, old[idx])):
                    new_leap = True
                if nxt and is_leap(notes[idx], nxt) and not (old_nxt and is_leap(old[idx], old_nxt)):
                    new_leap = True
            else:
                prev = sounding(voices, slot - 1) if slot else [None] * 4
                nxt = sounding(voices, slot + 1)
                new_leap = False
                if prev[part] is not None and abs(cand - prev[part]) >= 8:
                    new_leap = True
                if nxt[part] is not None and abs(cand - nxt[part]) >= 8:
                    new_leap = True
            bass_now = now[3]
            bass_after = sounding(after_voices, slot)[3]
            rows.append({
                "part": PARTS[part],
                "from": midi_name(now[part]),
                "to": midi_name(cand),
                "kind": kind,
                "leaps_before": before,
                "leaps_after": after,
                "removes": after < before,
                "whole_ok": whole_ok,
                "new_leap": new_leap,
                "bass_from": bass_now,
                "bass_to": bass_after,
            })
    return rows


def nearest_written(sung, now):
    written = [m for m in now if m is not None]
    if not written:
        return None, None
    dist = min(abs(float(m) - sung) for m in written)
    nearest = min(written, key=lambda m: abs(float(m) - sung))
    return dist, nearest


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    note, ntimes = cache["note"], cache["times"]
    fifths = int(report["sharps"])
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    pickup = report.get("pickup_beats", 0)
    notes = sum(len(v) for v in voices)
    leaps = weak.real_leaps(voices)
    class_hit, heard = chord.class_cover(voices, report)
    bass_hit, _ = weak.bass_match(voices, report["beat_seconds"])
    clash = weak.score_voices(voices, report)["clash"]
    finite = midi[np.isfinite(midi)]
    print(
        f"score notes {notes} class {class_hit}/{heard} Bass {bass_hit}/{heard} "
        f"leaps {leaps} clash {clash} pickup {pickup} pyin_median {float(np.median(finite)):.2f}",
        flush=True,
    )

    misses = []
    for beat in range(len(beats) - 1):
        sung = beat_median(midi, beats, beat)
        if sung is None:
            continue
        pc = int(round(sung)) % 12
        slot = beat * 2
        now = sounding(voices, slot)
        if pc in pcs(now):
            continue
        dist, nearest = nearest_written(sung, now)
        off = sounding(voices, slot + 1)
        t0, t1 = float(beats[beat]), float(beats[beat + 1])
        i, j = np.searchsorted(ntimes, [t0, t1])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        bp_ranked, bp_best = class_loudness(bp, lambda k: 21 + k)
        in_key_ranked = [p for p in bp_ranked if p in scale]
        bp_rank_key = in_key_ranked.index(pc) + 1 if pc in in_key_ranked else None
        loudest_midi = None
        loudest_bp = 0.0
        for k, strength in enumerate(bp):
            if (21 + k) % 12 == pc and float(strength) > loudest_bp:
                loudest_bp = float(strength)
                loudest_midi = 21 + k
        moves = downbeat_rewrites(voices, beat, pc)
        leap_hits = leaps_touching_beat(voices, beat)
        misses.append({
            "beat": beat,
            "time": t0,
            "measure": measure_of(beat, pickup),
            "sung": sung,
            "pc": pc,
            "in_key": pc in scale,
            "satb": fmt_satb(now),
            "offbeat": fmt_satb(off),
            "off_has": pc in pcs(off),
            "bp": bp_best.get(pc, 0.0),
            "bp_rank_key": bp_rank_key,
            "bp_rank_all": bp_ranked.index(pc) + 1 if pc in bp_ranked else None,
            "bp_midi": loudest_midi,
            "dist": dist,
            "nearest": nearest,
            "far": dist is None or dist > FAR,
            "near_1": dist is not None and dist <= 1.0,
            "leaps": leap_hits,
            "moves": moves,
        })

    print(f"misses {len(misses)}")
    far = [r for r in misses if r["far"]]
    near = [r for r in misses if not r["far"]]
    print(f"far {len(far)} near {len(near)}")
    print("NEAR beats:", " ".join(str(r["beat"]) for r in near))
    print("FAR beats:", " ".join(str(r["beat"]) for r in far))
    expected = set(FAR_BEATS)
    got = {r["beat"] for r in far}
    print(f"far_match_expected {got == expected} extra {sorted(got - expected)} missing {sorted(expected - got)}")

    print("--- all misses ---")
    for r in misses:
        print(
            f"{r['beat']:3d} m{r['measure']:>6} sung {r['sung']:6.2f} {NAMES[r['pc']]:2} "
            f"dist {r['dist']:.2f} nearest {midi_name(r['nearest'])} far={int(r['far'])} "
            f"key={int(r['in_key'])} SATB[{r['satb']}] off[{r['offbeat']}] off_has={int(r['off_has'])} "
            f"bp={r['bp']:.3f} bp_rank_key={r['bp_rank_key']} bp_rank_all={r['bp_rank_all']} "
            f"bp_midi={midi_name(r['bp_midi'])}",
            flush=True,
        )

    print("--- far miss rewrites ---")
    for r in far:
        leap_txt = "; ".join(r["leaps"]) if r["leaps"] else "-"
        print(
            f"BEAT {r['beat']} m{r['measure']} t={r['time']:.3f} sung {r['sung']:.2f} "
            f"{NAMES[r['pc']]} key={int(r['in_key'])} bp={r['bp']:.3f} "
            f"rank_key={r['bp_rank_key']} rank_all={r['bp_rank_all']} "
            f"off_has={int(r['off_has'])} SATB[{r['satb']}] off[{r['offbeat']}] leaps={leap_txt}",
            flush=True,
        )
        if not r["moves"]:
            print("  no SATB+chord rewrite")
            continue
        for m in r["moves"]:
            print(
                f"  {m['part']} {m['from']}->{m['to']} kind={m['kind']} "
                f"whole_ok={int(m['whole_ok'])} new_leap={int(m['new_leap'])} "
                f"leaps {m['leaps_before']}->{m['leaps_after']} removes={int(m['removes'])} "
                f"bass {midi_name(m['bass_from'])}->{midi_name(m['bass_to'])}",
                flush=True,
            )

    print("--- far counts ---")
    n = len(far)
    print(f"in_key {sum(r['in_key'] for r in far)}/{n}")
    print(f"offbeat_has {sum(r['off_has'] for r in far)}/{n}")
    print(f"bp_ge_0.25 {sum(r['bp'] >= 0.25 for r in far)}/{n}")
    print(f"bp_ge_0.30 {sum(r['bp'] >= 0.30 for r in far)}/{n}")
    print(f"has_satb_chord_rewrite {sum(bool(r['moves']) for r in far)}/{n}")
    print(f"has_leap_removing {sum(any(m['removes'] for m in r['moves']) for r in far)}/{n}")
    print(f"has_leap_touch {sum(bool(r['leaps']) for r in far)}/{n}")
    print("--- leap-removing far rewrites ---")
    for r in far:
        rem = [m for m in r["moves"] if m["removes"]]
        if rem:
            print(
                f"beat {r['beat']} m{r['measure']} {NAMES[r['pc']]} "
                + "; ".join(
                    f"{m['part']} {m['from']}->{m['to']} {m['leaps_before']}->{m['leaps_after']} "
                    f"whole={int(m['whole_ok'])} new_leap={int(m['new_leap'])}"
                    for m in rem
                )
            )


if __name__ == "__main__":
    main()
