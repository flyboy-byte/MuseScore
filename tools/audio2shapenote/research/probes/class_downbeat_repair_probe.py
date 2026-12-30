#!/usr/bin/env python3
"""Diagnose the 14 downbeat half-beat class misses and search a leap-dropping repair.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Downbeat class is the rounded pyin median on the first half of the beat.
Song pyin is loaded with rank3_cover_probe.load_pyin. Listen chroma lag
is not applied. Hymn decode, if scored, is rank3_cover_probe.decode_current.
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
GATE_BASS = 87
GATE_LEAPS = 14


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


def class_names(now):
    return " ".join(NAMES[c] for c in sorted(pcs(now)))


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


def bp_mean(note, times, t0, t1):
    i, j = np.searchsorted(times, [t0, t1])
    return note[i:max(j, i + 1)].mean(axis=0)


def bp_at(bp, midi_n):
    if midi_n is None:
        return 0.0
    k = int(midi_n) - 21
    if 0 <= k < len(bp):
        return float(bp[k])
    return 0.0


def bp_top_classes(bp, n=4):
    best = {}
    best_midi = {}
    for k, strength in enumerate(bp):
        midi_n = 21 + k
        pc = midi_n % 12
        val = float(strength)
        if pc not in best or val > best[pc]:
            best[pc] = val
            best_midi[pc] = midi_n
    ranked = sorted(best, key=lambda pc: best[pc], reverse=True)
    return [(NAMES[pc], best[pc], best_midi[pc]) for pc in ranked[:n]]


def bass_match(voices, midi, beats):
    bass = voices[3]
    heard = hit = 0
    for i in range(len(beats) - 1):
        sung = beat_median(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        written = next((m for su, du, m in bass if su <= i * 2 < su + du), None)
        if written is not None and abs(written - sung) <= 1.5:
            hit += 1
    return hit, heard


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
            rows.append((PARTS[p], dest[0], dest[0] / 2, midi_name(prev[2]), midi_name(dest[2]), prev[0]))
    return rows


def moved_parts(before_now, after_now):
    moved = []
    for part in range(4):
        if before_now[part] != after_now[part]:
            moved.append(part)
    return moved


def bp_keeps(bp, before_now, after_now):
    for part in moved_parts(before_now, after_now):
        if after_now[part] is None:
            continue
        if bp_at(bp, after_now[part]) + 1e-9 < bp_at(bp, before_now[part]):
            return False
    return True


def bass91_move(beat, before_now, after_now):
    return beat == 91 and after_now[3] is not None and int(after_now[3]) % 12 == 6 and before_now[3] != after_now[3]


def offbeat_pull(voices, beat, after):
    slot = beat * 2
    before_down = sounding(voices, slot)
    before_off = sounding(voices, slot + 1)
    after_down = sounding(after, slot)
    after_off = sounding(after, slot + 1)
    if before_down == before_off:
        return False
    return after_down == before_off and after_off == before_off


def changed_slots_ok(voices, after, parts_moved, slot, whole):
    for part in parts_moved:
        idx, note = note_at(voices[part], slot)
        if note is None:
            check = [slot]
        elif whole:
            check = range(note[0], note[0] + note[1])
        else:
            check = [slot]
        for s in check:
            if not slot_ok(sounding(after, s)):
                return False
    return True


def one_part_search(voices, beat, pc, midi, beats, bp, before_leaps, before_bass):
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
                after_now = sounding(after_voices, slot)
                if pc not in pcs(after_now):
                    continue
                if not changed_slots_ok(voices, after_voices, [part], slot, whole):
                    continue
                after_leaps = weak.real_leaps(after_voices)
                after_bass, _ = bass_match(after_voices, midi, beats)
                rows.append({
                    "parts": 1,
                    "whole": whole,
                    "desc": f"{PARTS[part]} {midi_name(now[part])}->{midi_name(cand)} {kind}",
                    "leaps": after_leaps,
                    "bass": after_bass,
                    "raises_leaps": after_leaps > before_leaps,
                    "drops_leaps": after_leaps < before_leaps,
                    "drops_bass": after_bass < before_bass,
                    "new_leap": new_leap_on_part(voices, after_voices, part),
                    "bp_keep": bp_keeps(bp, now, after_now),
                    "bass91": bass91_move(beat, now, after_now),
                    "pull": offbeat_pull(voices, beat, after_voices),
                    "recv_bp": bp_at(bp, cand),
                    "written_bp": bp_at(bp, now[part]),
                })
    return rows


def two_part_search(voices, beat, pc, midi, beats, bp, before_leaps, before_bass):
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
                after_now = sounding(after, slot)
                if pc not in pcs(after_now):
                    continue
                if not changed_slots_ok(voices, after, [a, b], slot, whole):
                    continue
                after_leaps = weak.real_leaps(after)
                after_bass, _ = bass_match(after, midi, beats)
                rows.append({
                    "parts": 2,
                    "whole": whole,
                    "desc": (
                        f"{PARTS[a]} {midi_name(now[a])}->{midi_name(ca)} {kinds[0]}; "
                        f"{PARTS[b]} {midi_name(now[b])}->{midi_name(cb)} {kinds[1]}"
                    ),
                    "leaps": after_leaps,
                    "bass": after_bass,
                    "raises_leaps": after_leaps > before_leaps,
                    "drops_leaps": after_leaps < before_leaps,
                    "drops_bass": after_bass < before_bass,
                    "new_leap": new_leap_on_part(voices, after, a) or new_leap_on_part(voices, after, b),
                    "bp_keep": bp_keeps(bp, now, after_now),
                    "bass91": bass91_move(beat, now, after_now),
                    "pull": offbeat_pull(voices, beat, after),
                    "recv_bp": max(bp_at(bp, ca), bp_at(bp, cb)),
                    "written_bp": None,
                })
    return rows


def usable(rows):
    return [
        x for x in rows
        if not x["new_leap"]
        and not x["raises_leaps"]
        and not x["drops_bass"]
        and not x["bass91"]
        and not x["pull"]
    ]


def uniq(rows):
    seen = set()
    out = []
    for x in rows:
        key = (x["desc"], x["whole"], x["leaps"], x["bass"])
        if key in seen:
            continue
        seen.add(key)
        out.append(x)
    return out


def miss_sets(voices, midi, beats):
    real = []
    heard = 0
    whole_hit = 0
    for beat in range(len(beats) - 1):
        sung = beat_median(midi, beats, beat)
        if sung is None:
            continue
        heard += 1
        whole_pc = int(round(sung)) % 12
        now = sounding(voices, beat * 2)
        if whole_pc in pcs(now):
            whole_hit += 1
        down = downbeat_median(midi, beats, beat)
        if down is None:
            continue
        down_pc = int(round(down)) % 12
        if down_pc not in pcs(now) and whole_pc not in pcs(now):
            real.append(beat)
    return heard, whole_hit, real


def note_spans(voices, beat):
    slot = beat * 2
    bits = []
    for p, notes in enumerate(voices):
        idx, note = note_at(notes, slot)
        if note is None:
            bits.append(f"{PARTS[p]} rest")
            continue
        su, du, midi_n = note
        bits.append(f"{PARTS[p]} {midi_name(midi_n)}@{su}+{du}")
    return bits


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
    bass_hit, heard_b = bass_match(voices, midi, beats)
    clash = weak.score_voices(voices, report)["clash"]
    finite = midi[np.isfinite(midi)]
    heard, whole_hit, real = miss_sets(voices, midi, beats)
    print(
        f"score notes {notes} class {whole_hit}/{heard} Bass {bass_hit}/{heard_b} "
        f"leaps {leaps} clash {clash} pickup {pickup} pyin_median {float(np.median(finite)):.2f} "
        f"key {report.get('key')} bpm {report.get('bpm')}",
        flush=True,
    )
    print(f"real_match {tuple(real) == REAL} real {' '.join(str(b) for b in real)}", flush=True)

    print("--- remaining leaps ---")
    leap_rows = remaining_leaps(voices)
    print(f"leap_count {len(leap_rows)}")
    for row in leap_rows:
        print(
            f"{row[0]:8} dest_slot {row[1]:3d} beat {row[2]:6.1f} {row[3]}->{row[4]} src_slot {row[5]}"
        )
    touch = []
    for beat in REAL:
        hits = leaps_touching_downbeat(voices, beat)
        if hits:
            touch.append((beat, hits))
    print(f"downbeat_notes_touch_leap {len(touch)}")
    for beat, hits in touch:
        print(f"  beat {beat} {'; '.join(hits)}")

    print("--- 14-beat table ---")
    any_one = 0
    any_two = 0
    any_one_bp = 0
    any_two_bp = 0
    leap_drop = []
    for beat in REAL:
        whole = beat_median(midi, beats, beat)
        down = downbeat_median(midi, beats, beat)
        now = sounding(voices, beat * 2)
        off_now = sounding(voices, beat * 2 + 1)
        pc = int(round(down)) % 12
        t0 = float(beats[beat])
        t1 = float(beats[beat + 1])
        mid = t0 + 0.5 * (t1 - t0)
        bp = bp_mean(cache["note"], cache["times"], t0, mid)
        tops = bp_top_classes(bp, 4)
        top_txt = " ".join(f"{name}:{val:.3f}@{midi_name(m)}" for name, val, m in tops)
        leaps_here = leaps_touching_downbeat(voices, beat)
        one = one_part_search(voices, beat, pc, midi, beats, bp, leaps, bass_hit)
        two = two_part_search(voices, beat, pc, midi, beats, bp, leaps, bass_hit)
        one_ok = uniq(usable(one))
        two_ok = uniq(usable(two))
        one_bp = [x for x in one_ok if x["bp_keep"]]
        two_bp = [x for x in two_ok if x["bp_keep"]]
        one_rm = [x for x in one_ok if x["drops_leaps"]]
        two_rm = [x for x in two_ok if x["drops_leaps"]]
        leap_drop.extend((beat, x) for x in one_rm + two_rm)
        if one_ok:
            any_one += 1
        if two_ok:
            any_two += 1
        if one_bp:
            any_one_bp += 1
        if two_bp:
            any_two_bp += 1
        print(
            f"{beat:3d} m{measure_of(beat, pickup):>6} "
            f"down {down:6.2f} {NAMES[pc]:2} whole {whole:6.2f} {NAMES[int(round(whole)) % 12]:2} "
            f"SATB[{fmt_satb(now)}] classes[{class_names(now)}] "
            f"off[{fmt_satb(off_now)}] off_has={int(pc in pcs(off_now))} "
            f"key={int(pc in scale)} BP[{top_txt}] "
            f"leaps={'; '.join(leaps_here) if leaps_here else '-'} "
            f"spans[{'; '.join(note_spans(voices, beat))}] "
            f"one {len(one_ok)} one_bp {len(one_bp)} one_rm {len(one_rm)} "
            f"two {len(two_ok)} two_bp {len(two_bp)} two_rm {len(two_rm)}",
            flush=True,
        )
        for x in one_ok[:8]:
            print(
                f"    one {x['desc']} whole={int(x['whole'])} leaps {leaps}->{x['leaps']} "
                f"bass {bass_hit}->{x['bass']} bp {x['written_bp']:.3f}->{x['recv_bp']:.3f} "
                f"keep={int(x['bp_keep'])}"
            )
        if len(one_ok) > 8:
            print(f"    one ... {len(one_ok) - 8} more")
        if one_bp:
            print(f"    one_bp_example {one_bp[0]['desc']} bp keep")
        elif one_ok:
            print("    one_bp none")
        if two_ok:
            print(
                f"    two_example {two_ok[0]['desc']} leaps {leaps}->{two_ok[0]['leaps']} "
                f"bass {bass_hit}->{two_ok[0]['bass']} keep={int(two_ok[0]['bp_keep'])}"
            )
        if two_bp:
            print(f"    two_bp_example {two_bp[0]['desc']}")
        elif two_ok:
            print("    two_bp none")
        if not one_ok and not two_ok:
            print("    NO legal rewrite")
        for x in one_rm + two_rm:
            print(f"    LEAP_DROP {x['desc']} leaps {leaps}->{x['leaps']}")

    print("--- summary ---")
    print(f"beats_with_one_part {any_one}/14 beats_with_two_part {any_two}/14")
    print(f"beats_with_one_bp {any_one_bp}/14 beats_with_two_bp {any_two_bp}/14")
    print(f"leap_dropping {len(leap_drop)}")
    for beat, x in leap_drop:
        print(f"  beat {beat} {x['desc']} leaps {leaps}->{x['leaps']}")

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
