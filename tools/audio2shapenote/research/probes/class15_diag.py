#!/usr/bin/env python3
"""Recount class misses and search a leap-dropping class repair on the 15-leap score.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Class is scored at beat-start slot i*2 against the rounded pyin median
class. Song pyin is loaded with rank3_cover_probe.load_pyin. Listen chroma
lag is not applied.
"""
import json
import os
import sys
from itertools import combinations, product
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
SR, HOP = 22050, 512
FAR = 1.5
OLD_FAR = (7, 31, 39, 43, 55, 59, 79, 85, 91, 93, 104, 106, 107, 117, 125, 145, 146, 150, 169, 170)
OLD_ILLEGAL = (54, 73, 79, 105, 109, 121, 126, 129, 180, 185, 245, 275, 277, 293, 301, 341, 346, 356, 357)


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


def slot_ok(now):
    heard = [m for m in now if m is not None]
    return len(heard) >= 2 and order_ok(now) and v2.is_chord({int(m) % 12 for m in heard})


def measure_of(beat, pickup):
    pickup = int(round(float(pickup)))
    if beat < pickup:
        return "pickup"
    return str(1 + (beat - pickup) // 4)


def beat_median(midi, beats, beat):
    a = int(round(float(beats[beat]) * SR / HOP))
    b = int(round(float(beats[beat + 1]) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def note_at(part_notes, slot):
    for i, (su, du, midi_n) in enumerate(part_notes):
        if su <= slot < su + du:
            return i, (su, du, int(midi_n))
    return None, None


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


def apply_part(voices, part, slot, pitch, whole):
    idx, note = note_at(voices[part], slot)
    if note is None:
        return fill_silent(voices, slot, part, pitch), "fill"
    if whole or note[1] == 1 or note[0] == slot:
        kind = "note" if note[1] > 1 else "slot"
        return rewrite_note(voices, part, idx, pitch), kind
    return fill_silent(voices, slot, part, pitch), "split"


def note_legal(voices, part, idx, pitch):
    trial = rewrite_note(voices, part, idx, pitch)
    su, du, _old = trial[part][idx]
    for slot in range(su, su + du):
        if not slot_ok(sounding(trial, slot)):
            return False
    return True


def nearest_written(sung, now):
    written = [m for m in now if m is not None]
    if not written:
        return None, None
    dist = min(abs(float(m) - sung) for m in written)
    nearest = min(written, key=lambda m: abs(float(m) - sung))
    return dist, nearest


def miss_beats(voices, midi, beats):
    misses = []
    heard = 0
    hit = 0
    for beat in range(len(beats) - 1):
        sung = beat_median(midi, beats, beat)
        if sung is None:
            continue
        heard += 1
        pc = int(round(sung)) % 12
        now = sounding(voices, beat * 2)
        if pc in pcs(now):
            hit += 1
            continue
        dist, nearest = nearest_written(sung, now)
        misses.append({
            "beat": beat,
            "sung": sung,
            "pc": pc,
            "satb": fmt_satb(now),
            "off": fmt_satb(sounding(voices, beat * 2 + 1)),
            "dist": dist,
            "nearest": nearest,
            "far": dist is None or dist > FAR,
        })
    return hit, heard, misses


def illegal_slots(voices):
    end = max(su + du for part in voices for su, du, _ in part)
    out = []
    for slot in range(end):
        now = sounding(voices, slot)
        heard = [m for m in now if m is not None]
        if len(heard) >= 2 and not v2.is_chord({int(m) % 12 for m in heard}):
            out.append((slot, fmt_satb(now), sorted(pcs(now))))
    return out


def remaining_leaps(voices):
    rows = []
    for p, notes in enumerate(voices):
        for prev, dest in zip(notes, notes[1:]):
            gap = dest[0] - (prev[0] + prev[1])
            if gap > 4 or abs(int(dest[2]) - int(prev[2])) < 8:
                continue
            rows.append((PARTS[p], dest[0], dest[0] / 2, midi_name(prev[2]), midi_name(dest[2]), prev[0], dest[0]))
    return rows


def class_pitches(part):
    lo, hi = RANGES[part]
    return list(range(lo, hi + 1))


def one_part_search(voices, beat, pc, before):
    slot = beat * 2
    now = sounding(voices, slot)
    rows = []
    for whole in (True, False):
        for part in range(4):
            idx, note = note_at(voices[part], slot)
            options = [m for m in class_pitches(part) if m % 12 == pc]
            for cand in options:
                trial_now = list(now)
                trial_now[part] = cand
                if not slot_ok(trial_now):
                    continue
                after_voices, kind = apply_part(voices, part, slot, cand, whole)
                if whole and note is not None and not note_legal(voices, part, idx, cand):
                    whole_ok = False
                else:
                    whole_ok = True
                if whole and not whole_ok:
                    continue
                after = weak.real_leaps(after_voices)
                rows.append({
                    "parts": 1,
                    "whole": whole,
                    "desc": f"{PARTS[part]} {midi_name(now[part])}->{midi_name(cand)} {kind}",
                    "leaps": after,
                    "removes": after < before,
                    "class_in": pc in pcs(sounding(after_voices, slot)),
                    "bass91": beat == 91 and part == 3 and cand % 12 == 6,
                    "g_bad": beat in (40, 126) and pc == 7,
                })
    return rows


def two_part_search(voices, beat, pc, before):
    slot = beat * 2
    now = sounding(voices, slot)
    rows = []
    sounding_parts = [p for p in range(4) if now[p] is not None]
    silent_parts = [p for p in range(4) if now[p] is None]
    pairs = list(combinations(range(4), 2))
    for whole in (True, False):
        for a, b in pairs:
            opts_a = class_pitches(a)
            opts_b = class_pitches(b)
            # At least one moved pitch must be the sung class, unless a fill
            # of a silent part is the class and the other part moves.
            for ca, cb in product(opts_a, opts_b):
                if ca == now[a] and cb == now[b]:
                    continue
                if ca % 12 != pc and cb % 12 != pc:
                    continue
                if now[a] is not None and ca == now[a] and now[b] is not None and cb == now[b]:
                    continue
                trial_now = list(now)
                trial_now[a] = ca
                trial_now[b] = cb
                if not slot_ok(trial_now):
                    continue
                after = voices
                kinds = []
                legal = True
                for part, cand in ((a, ca), (b, cb)):
                    idx, note = note_at(after[part], slot)
                    if whole and note is not None:
                        if not note_legal(after, part, idx, cand):
                            legal = False
                            break
                    after, kind = apply_part(after, part, slot, cand, whole)
                    kinds.append(kind)
                if not legal:
                    continue
                if pc not in pcs(sounding(after, slot)):
                    continue
                # Keep SATB/chord on every changed slot of rewritten notes.
                ok_all = True
                for part, cand in ((a, ca), (b, cb)):
                    idx, note = note_at(voices[part], slot)
                    if note is None:
                        check_slots = [slot]
                    elif whole:
                        check_slots = range(note[0], note[0] + note[1])
                    else:
                        check_slots = [slot]
                    for s in check_slots:
                        if not slot_ok(sounding(after, s)):
                            ok_all = False
                            break
                    if not ok_all:
                        break
                if not ok_all:
                    continue
                leaps = weak.real_leaps(after)
                rows.append({
                    "parts": 2,
                    "whole": whole,
                    "desc": (
                        f"{PARTS[a]} {midi_name(now[a])}->{midi_name(ca)} {kinds[0]}; "
                        f"{PARTS[b]} {midi_name(now[b])}->{midi_name(cb)} {kinds[1]}"
                    ),
                    "leaps": leaps,
                    "removes": leaps < before,
                    "class_in": True,
                    "bass91": beat == 91 and (
                        (a == 3 and ca % 12 == 6) or (b == 3 and cb % 12 == 6)
                    ),
                    "g_bad": beat in (40, 126),
                })
    return rows, sounding_parts, silent_parts


def leaps_touching_downbeat(voices, beat):
    slot = beat * 2
    hits = []
    for p, notes in enumerate(voices):
        idx, note = note_at(notes, slot)
        if note is None:
            continue
        su, du, midi_n = note
        prev = notes[idx - 1] if idx else None
        nxt = notes[idx + 1] if idx + 1 < len(notes) else None
        if prev is not None:
            gap = su - (prev[0] + prev[1])
            if gap <= 4 and abs(int(midi_n) - int(prev[2])) >= 8:
                hits.append(f"{PARTS[p]} {midi_name(prev[2])}@{prev[0]}->{midi_name(midi_n)}@{su} into")
        if nxt is not None:
            gap = nxt[0] - (su + du)
            if gap <= 4 and abs(int(nxt[2]) - int(midi_n)) >= 8:
                hits.append(f"{PARTS[p]} {midi_name(midi_n)}@{su}->{midi_name(nxt[2])}@{nxt[0]} out")
    return hits


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    pickup = report.get("pickup_beats", 0)
    fifths = int(report["sharps"])
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    notes = sum(len(v) for v in voices)
    leaps = weak.real_leaps(voices)
    class_hit, heard, misses = miss_beats(voices, midi, beats)
    bass_hit, _ = weak.bass_match(voices, report["beat_seconds"])
    clash = weak.score_voices(voices, report)["clash"]
    finite = midi[np.isfinite(midi)]
    print(
        f"score notes {notes} class {class_hit}/{heard} Bass {bass_hit}/{heard} "
        f"leaps {leaps} clash {clash} pickup {pickup} pyin_median {float(np.median(finite)):.2f}",
        flush=True,
    )
    far = [r for r in misses if r["far"]]
    near = [r for r in misses if not r["far"]]
    print(f"misses {len(misses)} far {len(far)} near {len(near)}")
    print("MISS beats:", " ".join(str(r["beat"]) for r in misses))
    print("FAR beats:", " ".join(str(r["beat"]) for r in far))
    print("NEAR beats:", " ".join(str(r["beat"]) for r in near))
    print(f"far_match_16leap { {r['beat'] for r in far} == set(OLD_FAR) }")

    print("--- beat 185 ---")
    sung185 = beat_median(midi, beats, 185)
    now185 = sounding(voices, 370)
    off185 = sounding(voices, 371)
    print(
        f"beat 185 sung {None if sung185 is None else f'{sung185:.2f}'} "
        f"class {None if sung185 is None else NAMES[int(round(sung185)) % 12]} "
        f"down[{fmt_satb(now185)}] off[{fmt_satb(off185)}] "
        f"heard={int(sung185 is not None)} "
        f"class_in={int(sung185 is not None and int(round(sung185)) % 12 in pcs(now185))}"
    )
    print("Tenor notes around 185:")
    for su, du, m in voices[0]:
        if 360 <= su <= 380:
            print(f"  Tenor slot {su} dur {du} {midi_name(m)}")

    join_path = SONG / "passed-join.json"
    if join_path.exists():
        join = json.loads(join_path.read_text())
        join_voices = chord.voices_from_json(join)
        j_hit, j_heard, j_misses = miss_beats(join_voices, midi, np.asarray(join["beat_seconds"], float))
        j_set = {r["beat"] for r in j_misses}
        n_set = {r["beat"] for r in misses}
        print(
            f"join16 class {j_hit}/{j_heard} misses {len(j_misses)} leaps {weak.real_leaps(join_voices)}"
        )
        print(f"miss_beats_changed extra {sorted(n_set - j_set)} missing {sorted(j_set - n_set)}")
        diffs = []
        for p in range(4):
            a = {(su, du, m) for su, du, m in join_voices[p]}
            b = {(su, du, m) for su, du, m in voices[p]}
            for item in sorted(a - b):
                diffs.append(f"{PARTS[p]} join {item}")
            for item in sorted(b - a):
                diffs.append(f"{PARTS[p]} studio {item}")
        print("note diffs vs join:")
        for line in diffs:
            print(" ", line)

    print("--- remaining leaps ---")
    for row in remaining_leaps(voices):
        print(
            f"{row[0]:8} dest_slot {row[1]:3d} beat {row[2]:6.1f} {row[3]}->{row[4]} "
            f"src_slot {row[5]} dest_slot {row[6]}"
        )

    illegal = illegal_slots(voices)
    print(f"illegal {len(illegal)}")
    got_ill = {slot for slot, _satb, _pcs in illegal}
    print(f"illegal_match_16leap {got_ill == set(OLD_ILLEGAL)} extra {sorted(got_ill - set(OLD_ILLEGAL))} missing {sorted(set(OLD_ILLEGAL) - got_ill)}")
    for slot, satb, classes in illegal:
        names = " ".join(NAMES[c] for c in classes)
        print(f"  slot {slot} beat {slot/2} [{satb}] {names}")
    slot605 = sounding(voices, 121)
    heard605 = [m for m in slot605 if m is not None]
    print(
        f"beat 60.5 SATB[{fmt_satb(slot605)}] is_chord={v2.is_chord({int(m) % 12 for m in heard605})}"
    )

    print("--- miss table ---")
    for r in misses:
        leaps_here = leaps_touching_downbeat(voices, r["beat"])
        print(
            f"{r['beat']:3d} m{measure_of(r['beat'], pickup):>6} sung {r['sung']:6.2f} {NAMES[r['pc']]:2} "
            f"dist {r['dist']:.2f} nearest {midi_name(r['nearest'])} far={int(r['far'])} "
            f"key={int(r['pc'] in scale)} SATB[{r['satb']}] off[{r['off']}] "
            f"leaps={'; '.join(leaps_here) if leaps_here else '-'}",
            flush=True,
        )

    print("--- one-part leap-removing class rewrites ---")
    one_rm = []
    one_legal = 0
    one_whole_legal = 0
    for r in misses:
        rows = one_part_search(voices, r["beat"], r["pc"], leaps)
        one_legal += sum(1 for x in rows if not x["whole"])
        one_whole_legal += sum(1 for x in rows if x["whole"])
        rem = [x for x in rows if x["removes"] and x["class_in"] and not x["bass91"] and not x["g_bad"]]
        if rem:
            one_rm.extend((r["beat"], x) for x in rem)
            for x in rem:
                print(f"  beat {r['beat']} {x['desc']} whole={int(x['whole'])} leaps {leaps}->{x['leaps']}")
    print(f"one_part_slot_legal {one_legal} one_part_whole_legal {one_whole_legal} leap_removing {len(one_rm)}")

    print("--- two-part leap-removing class rewrites ---")
    two_rm = []
    two_legal = 0
    for r in misses:
        rows, _sp, _si = two_part_search(voices, r["beat"], r["pc"], leaps)
        two_legal += len(rows)
        rem = [x for x in rows if x["removes"] and not x["bass91"] and not x["g_bad"]]
        # Dedup by desc+whole
        seen = set()
        for x in rem:
            key = (x["desc"], x["whole"], x["leaps"])
            if key in seen:
                continue
            seen.add(key)
            two_rm.append((r["beat"], x))
            print(
                f"  beat {r['beat']} {x['desc']} whole={int(x['whole'])} leaps {leaps}->{x['leaps']}",
                flush=True,
            )
    print(f"two_part_legal {two_legal} leap_removing {len(two_rm)}")

    print("--- forbidden checks ---")
    for beat in (40, 91, 104, 126, 185):
        sung = beat_median(midi, beats, beat)
        now = sounding(voices, beat * 2)
        print(
            f"beat {beat} sung {None if sung is None else f'{sung:.2f}'} "
            f"SATB[{fmt_satb(now)}] miss={int(sung is not None and int(round(sung)) % 12 not in pcs(now))}"
        )


if __name__ == "__main__":
    main()
