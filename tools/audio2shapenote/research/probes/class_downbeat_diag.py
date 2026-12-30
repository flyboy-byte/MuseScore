#!/usr/bin/env python3
"""Diagnose the 14 real downbeat half-beat class misses.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Downbeat class is the rounded pyin median on the first half of the beat.
Song pyin is loaded with rank3_cover_probe.load_pyin. Listen chroma lag
is not applied.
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
REAL = (7, 39, 43, 68, 79, 85, 91, 93, 104, 107, 125, 150, 154, 178)
ALREADY = (117, 146, 170)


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


def window_median(midi, t0, t1):
    a = int(round(float(t0) * SR / HOP))
    b = int(round(float(t1) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def beat_median(midi, beats, beat):
    return window_median(midi, beats[beat], beats[beat + 1])


def downbeat_median(midi, beats, beat):
    t0 = float(beats[beat])
    t1 = float(beats[beat + 1])
    mid = t0 + 0.5 * (t1 - t0)
    return window_median(midi, t0, mid)


def offbeat_median(midi, beats, beat):
    t0 = float(beats[beat])
    t1 = float(beats[beat + 1])
    mid = t0 + 0.5 * (t1 - t0)
    return window_median(midi, mid, t1)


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


def is_leap(prev, dest):
    gap = dest[0] - (prev[0] + prev[1])
    return gap <= 4 and abs(int(dest[2]) - int(prev[2])) >= 8


def new_leap_on_part(voices, after, part):
    old = voices[part]
    new = after[part]
    old_leaps = set()
    for i in range(1, len(old)):
        if is_leap(old[i - 1], old[i]):
            old_leaps.add((old[i - 1][0], old[i][0]))
    for i in range(1, len(new)):
        if is_leap(new[i - 1], new[i]) and (new[i - 1][0], new[i][0]) not in old_leaps:
            return True
    return False


def class_pitches(part):
    lo, hi = RANGES[part]
    return list(range(lo, hi + 1))


def bp_class(note, times, t0, t1, pc):
    i, j = np.searchsorted(times, [t0, t1])
    bp = note[i:max(j, i + 1)].mean(axis=0)
    best = 0.0
    best_midi = None
    for k, strength in enumerate(bp):
        midi_n = 21 + k
        if midi_n % 12 == pc and float(strength) > best:
            best = float(strength)
            best_midi = midi_n
    return best, best_midi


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
        if prev is not None and is_leap(prev, note):
            hits.append(f"{PARTS[p]} {midi_name(prev[2])}@{prev[0]}->{midi_name(midi_n)}@{su} into")
        if nxt is not None and is_leap(note, nxt):
            hits.append(f"{PARTS[p]} {midi_name(midi_n)}@{su}->{midi_name(nxt[2])}@{nxt[0]} out")
    return hits


def remaining_leaps(voices):
    rows = []
    for p, notes in enumerate(voices):
        for prev, dest in zip(notes, notes[1:]):
            if not is_leap(prev, dest):
                continue
            rows.append((PARTS[p], dest[0], dest[0] / 2, midi_name(prev[2]), midi_name(dest[2])))
    return rows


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
                if whole and note is not None and not note_legal(voices, part, idx, cand):
                    continue
                after_voices, kind = apply_part(voices, part, slot, cand, whole)
                if pc not in pcs(sounding(after_voices, slot)):
                    continue
                after = weak.real_leaps(after_voices)
                rows.append({
                    "parts": 1,
                    "whole": whole,
                    "desc": f"{PARTS[part]} {midi_name(now[part])}->{midi_name(cand)} {kind}",
                    "leaps": after,
                    "removes": after < before,
                    "new_leap": new_leap_on_part(voices, after_voices, part),
                    "class_in": True,
                    "bass91": beat == 91 and part == 3 and cand % 12 == 6,
                    "offbeat_pull": False,
                })
    return rows


def two_part_search(voices, beat, pc, before):
    slot = beat * 2
    now = sounding(voices, slot)
    rows = []
    pairs = list(combinations(range(4), 2))
    for whole in (True, False):
        for a, b in pairs:
            opts_a = class_pitches(a)
            opts_b = class_pitches(b)
            for ca, cb in product(opts_a, opts_b):
                if ca == now[a] and cb == now[b]:
                    continue
                if ca % 12 != pc and cb % 12 != pc:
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
                    "new_leap": new_leap_on_part(voices, after, a) or new_leap_on_part(voices, after, b),
                    "class_in": True,
                    "bass91": beat == 91 and (
                        (a == 3 and ca % 12 == 6) or (b == 3 and cb % 12 == 6)
                    ),
                    "offbeat_pull": False,
                })
    return rows


def miss_sets(voices, midi, beats):
    whole_miss = []
    down_miss = []
    real = []
    already = []
    heard = 0
    whole_hit = 0
    down_hit = 0
    for beat in range(len(beats) - 1):
        sung = beat_median(midi, beats, beat)
        if sung is None:
            continue
        heard += 1
        whole_pc = int(round(sung)) % 12
        now = sounding(voices, beat * 2)
        down = downbeat_median(midi, beats, beat)
        if whole_pc in pcs(now):
            whole_hit += 1
        else:
            whole_miss.append(beat)
        if down is None:
            continue
        down_pc = int(round(down)) % 12
        if down_pc in pcs(now):
            down_hit += 1
        else:
            down_miss.append(beat)
            if whole_pc not in pcs(now):
                real.append(beat)
        if whole_pc not in pcs(now) and down_pc in pcs(now):
            already.append(beat)
    return {
        "heard": heard,
        "whole_hit": whole_hit,
        "whole_miss": whole_miss,
        "down_hit": down_hit,
        "down_miss": down_miss,
        "real": real,
        "already": already,
    }


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    pickup = report.get("pickup_beats", 0)
    fifths = int(report["sharps"])
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    notes = sum(len(v) for v in voices)
    leaps = weak.real_leaps(voices)
    bass_hit, heard_b = weak.bass_match(voices, report["beat_seconds"])
    clash = weak.score_voices(voices, report)["clash"]
    finite = midi[np.isfinite(midi)]
    sets = miss_sets(voices, midi, beats)
    print(
        f"score notes {notes} class {sets['whole_hit']}/{sets['heard']} Bass {bass_hit}/{heard_b} "
        f"leaps {leaps} clash {clash} pickup {pickup} pyin_median {float(np.median(finite)):.2f} "
        f"key {report.get('key')} bpm {report.get('bpm')} meter {report.get('meter')}",
        flush=True,
    )
    print(
        f"whole_miss {len(sets['whole_miss'])} down_miss {len(sets['down_miss'])} "
        f"real {len(sets['real'])} already {len(sets['already'])}",
        flush=True,
    )
    print("REAL beats:", " ".join(str(b) for b in sets["real"]))
    print("ALREADY beats:", " ".join(str(b) for b in sets["already"]))
    print(f"real_match {tuple(sets['real']) == REAL}")
    print(f"already_has_117_146_170 {set(ALREADY) <= set(sets['already'])}")

    print("--- check beats 117 146 170 ---")
    for beat in ALREADY:
        whole = beat_median(midi, beats, beat)
        down = downbeat_median(midi, beats, beat)
        now = sounding(voices, beat * 2)
        print(
            f"beat {beat} whole {whole:.2f} {NAMES[int(round(whole)) % 12]} "
            f"down {down:.2f} {NAMES[int(round(down)) % 12]} SATB[{fmt_satb(now)}] "
            f"down_in={int(int(round(down)) % 12 in pcs(now))} "
            f"whole_in={int(int(round(whole)) % 12 in pcs(now))}",
            flush=True,
        )

    print("--- remaining leaps ---")
    for row in remaining_leaps(voices):
        print(f"{row[0]:8} dest_slot {row[1]:3d} beat {row[2]:6.1f} {row[3]}->{row[4]}")

    print("--- 14-beat table ---")
    leap_removing = []
    for beat in REAL:
        whole = beat_median(midi, beats, beat)
        down = downbeat_median(midi, beats, beat)
        off = offbeat_median(midi, beats, beat)
        now = sounding(voices, beat * 2)
        off_now = sounding(voices, beat * 2 + 1)
        pc = int(round(down)) % 12
        t0 = float(beats[beat])
        t1 = float(beats[beat + 1])
        mid = t0 + 0.5 * (t1 - t0)
        bp_beat, bp_midi = bp_class(cache["note"], cache["times"], t0, t1, pc)
        bp_half, bp_half_midi = bp_class(cache["note"], cache["times"], t0, mid, pc)
        leaps_here = leaps_touching_downbeat(voices, beat)
        one = one_part_search(voices, beat, pc, leaps)
        two = two_part_search(voices, beat, pc, leaps)
        one_legal = [x for x in one if not x["new_leap"] and not x["bass91"]]
        two_legal = [x for x in two if not x["new_leap"] and not x["bass91"]]
        one_any = [x for x in one if not x["bass91"]]
        two_any = [x for x in two if not x["bass91"]]
        one_rm = [x for x in one_legal if x["removes"]]
        two_rm = [x for x in two_legal if x["removes"]]
        # unique descriptions
        def uniq(rows):
            seen = set()
            out = []
            for x in rows:
                key = (x["desc"], x["whole"], x["leaps"])
                if key in seen:
                    continue
                seen.add(key)
                out.append(x)
            return out

        one_legal = uniq(one_legal)
        two_legal = uniq(two_legal)
        one_rm = uniq(one_rm)
        two_rm = uniq(two_rm)
        leap_removing.extend((beat, x) for x in one_rm + two_rm)
        print(
            f"{beat:3d} m{measure_of(beat, pickup):>6} "
            f"down {down:6.2f} {NAMES[pc]:2} whole {whole:6.2f} {NAMES[int(round(whole)) % 12]:2} "
            f"offpyin {('-' if off is None else f'{off:6.2f} {NAMES[int(round(off)) % 12]}')} "
            f"key={int(pc in scale)} BP {bp_beat:.3f}@{midi_name(bp_midi) if bp_midi else '-'} "
            f"BPhalf {bp_half:.3f} SATB[{fmt_satb(now)}] off[{fmt_satb(off_now)}] "
            f"off_has={int(pc in pcs(off_now))} "
            f"leaps={'; '.join(leaps_here) if leaps_here else '-'} "
            f"one_satb {len(uniq(one_any))} one_legal {len(one_legal)} one_rm {len(one_rm)} "
            f"two_satb {len(uniq(two_any))} two_legal {len(two_legal)} two_rm {len(two_rm)}",
            flush=True,
        )
        for x in one_legal[:12]:
            print(f"    one {x['desc']} whole={int(x['whole'])} leaps {leaps}->{x['leaps']}")
        if len(one_legal) > 12:
            print(f"    one ... {len(one_legal) - 12} more")
        for x in one_rm:
            print(f"    ONE_RM {x['desc']} whole={int(x['whole'])} leaps {leaps}->{x['leaps']}")
        for x in two_rm:
            print(f"    TWO_RM {x['desc']} whole={int(x['whole'])} leaps {leaps}->{x['leaps']}")
        if two_legal and not two_rm:
            print(f"    two_legal_example {two_legal[0]['desc']} leaps {leaps}->{two_legal[0]['leaps']}")
        if not one_legal and not two_legal:
            print("    NO legal rewrite")
        # forbidden Bass F#2 listing
        bass91 = [x for x in one + two if x["bass91"]]
        if bass91:
            print(f"    bass91_candidates {len(bass91)} (not used)")

    print("--- leap-removing downbeat rewrites ---")
    print(f"count {len(leap_removing)}")
    for beat, x in leap_removing:
        print(f"  beat {beat} parts {x['parts']} {x['desc']} leaps {leaps}->{x['leaps']}")

    print("--- forbidden checks ---")
    for beat in (40, 91, 104, 126, 117, 146, 170):
        whole = beat_median(midi, beats, beat)
        down = downbeat_median(midi, beats, beat)
        now = sounding(voices, beat * 2)
        print(
            f"beat {beat} whole {None if whole is None else f'{whole:.2f}'} "
            f"down {None if down is None else f'{down:.2f}'} SATB[{fmt_satb(now)}] "
            f"down_miss={int(down is not None and int(round(down)) % 12 not in pcs(now))}"
        )


if __name__ == "__main__":
    main()
