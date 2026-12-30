#!/usr/bin/env python3
"""List remaining real leaps on the 14-leap join-helper score and search.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Does not score hymns. Score is passed-studio.json after join_leap_helper.
Voices come from explain_chord_probe.voices_from_json. Pyin is loaded with
rank3_cover_probe.load_pyin and sampled on JSON beat_seconds. Listen chroma
lag is not applied. Song pyin is already MIDI and is not converted.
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
SR, HOP = 22050, 512
BASS = 3
SCALE = {4, 6, 8, 9, 11, 1, 3}  # E major


def midi_name(midi):
    if midi is None:
        return "-"
    midi = int(midi)
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


def find_note(voices, part, slot):
    for i, item in enumerate(voices[part]):
        if item[0] <= slot < item[0] + item[1]:
            return i, item
    return None, None


def beat_median(midi, beats, beat):
    if beat < 0 or beat >= len(beats) - 1:
        return None
    a = int(round(float(beats[beat]) * SR / HOP))
    b = int(round(float(beats[beat + 1]) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def half_median(midi, beats, slot):
    beat_i = int(slot) // 2
    if beat_i < 0 or beat_i >= len(beats) - 1:
        return None
    t0 = float(beats[beat_i])
    t1 = float(beats[beat_i + 1])
    mid = 0.5 * (t0 + t1)
    if int(slot) % 2 == 0:
        a_t, b_t = t0, mid
    else:
        a_t, b_t = mid, t1
    a = int(round(a_t * SR / HOP))
    b = int(round(b_t * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def slot_legal_trial(trial):
    heard = [m for m in trial if m is not None]
    if len(heard) < 2:
        return False
    return order_ok(trial) and v2.is_chord({int(m) % 12 for m in heard})


def hold_legal(voices, part, start, dur, pitch):
    for slot in range(start, start + dur):
        now = sounding(voices, slot)
        trial = list(now)
        trial[part] = int(pitch)
        if not slot_legal_trial(trial):
            return False
    return True


def yn(flag):
    return "yes" if flag else "no"


def bp_mean(note, times, t0, t1):
    i, j = np.searchsorted(times, [t0, t1])
    return note[i:max(j, i + 1)].mean(axis=0)


def bp_at(bp, midi_n):
    k = int(midi_n) - 21
    if 0 <= k < len(bp):
        return float(bp[k])
    return 0.0


def beat_window(beats, slot):
    beat_i = int(slot) // 2
    if beat_i >= len(beats) - 1:
        t0 = float(beats[min(beat_i, len(beats) - 1)])
        return t0, t0 + 0.5
    return float(beats[beat_i]), float(beats[beat_i + 1])


def rewrite_note(voices, part, idx, pitch):
    out = [list(notes) for notes in voices]
    su, du, _old = out[part][idx]
    out[part][idx] = (su, du, int(pitch))
    return out


def rewrite_two(voices, p1, i1, m1, p2, i2, m2):
    return rewrite_note(rewrite_note(voices, p1, i1, m1), p2, i2, m2)


def note_legal(voices, part, idx, pitch=None):
    su, du, old = voices[part][idx]
    trial = voices if pitch is None else rewrite_note(voices, part, idx, pitch)
    for slot in range(su, su + du):
        now = sounding(trial, slot)
        if not slot_legal_trial(now):
            return False
    return True


def is_bass_octave(part, src, dst):
    return part == BASS and {int(src), int(dst)} == {40, 52}


def bass_off_pyin(part, written, sung):
    return part == BASS and sung is not None and abs(int(written) - sung) <= 1.5


def neighbor_line(notes, idx, radius=3):
    bits = []
    for j in range(max(0, idx - radius), min(len(notes), idx + radius + 1)):
        su, du, m = notes[j]
        mark = "*" if j == idx else ""
        bits.append(f"{mark}{midi_name(m)}@{su / 2:g}/{du}")
    return " ".join(bits)


def chord_str(now):
    return " ".join("-" if m is None else midi_name(m) for m in now)


def class_name(pc):
    return "-" if pc is None else NAMES[int(pc)]


def in_key(midi_n):
    return int(midi_n) % 12 in SCALE


def collect_leaps(voices):
    rows = []
    for p, part_notes in enumerate(voices):
        for i, (src_note, dest) in enumerate(zip(part_notes, part_notes[1:])):
            gap = dest[0] - (src_note[0] + src_note[1])
            if gap > 4 or abs(int(dest[2]) - int(src_note[2])) < 8:
                continue
            rows.append((p, i, src_note, dest, gap))
    return rows


def bp_kept(old_bp, new_bp):
    return new_bp + 1e-9 >= old_bp


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    finite = midi[np.isfinite(midi)]
    print(
        f"pyin median {float(np.median(finite)):.2f} "
        f"(already MIDI; load_pyin converts only median>80)"
    )
    cache = np.load(SONG / "v2-cache.npz")
    bp_note, bp_times = cache["note"], cache["times"]
    notes = sum(len(v) for v in voices)
    leaps = weak.real_leaps(voices)
    b_hit, heard = weak.bass_match(voices, report["beat_seconds"])
    b_cls, h_cls = chord.class_cover(voices, report)
    look = weak.score_voices(voices, report)
    print(
        f"score notes {notes} leaps {leaps} clash {look['clash']} "
        f"Bass {b_hit}/{heard} class {b_cls}/{h_cls} "
        f"key {report.get('key')} bpm {report.get('bpm')} "
        f"meter {report.get('meter')} pickup {report.get('pickup')}"
    )

    rows = []
    for p, i, src_note, dest, gap in collect_leaps(voices):
        part_notes = voices[p]
        dest_slot = dest[0]
        dest_beat = dest_slot // 2
        src_beat = src_note[0] // 2
        sung = beat_median(midi, beats, dest_beat)
        src_sung = beat_median(midi, beats, src_beat)
        half = half_median(midi, beats, dest_slot)
        sung_pc = None if sung is None else int(round(sung)) % 12
        half_pc = None if half is None else int(round(half)) % 12
        t0, t1 = beat_window(beats, dest_slot)
        s0, s1 = beat_window(beats, src_note[0])
        nxt = part_notes[i + 2] if i + 2 < len(part_notes) else None
        prev = part_notes[i - 1] if i > 0 else None
        nxt2 = part_notes[i + 3] if i + 3 < len(part_notes) else None
        next_leap_if_hold = False
        next_gap = None
        if nxt is not None:
            next_gap = nxt[0] - (dest[0] + dest[1])
            next_leap_if_hold = next_gap <= 4 and abs(int(nxt[2]) - int(src_note[2])) >= 8
        legal = hold_legal(voices, p, dest[0], dest[1], int(src_note[2]))
        now = sounding(voices, dest_slot)
        dest_bp_vec = bp_mean(bp_note, bp_times, t0, t1)
        src_bp_vec = bp_mean(bp_note, bp_times, s0, s1)
        dest_bp = bp_at(dest_bp_vec, dest[2])
        src_on_dest_bp = bp_at(dest_bp_vec, src_note[2])
        src_bp = bp_at(src_bp_vec, src_note[2])
        dest_on_src_bp = bp_at(src_bp_vec, dest[2])
        next_bp = None if nxt is None else bp_at(dest_bp_vec, nxt[2])
        src_to_next = None if nxt is None else abs(int(nxt[2]) - int(src_note[2]))
        hold_leaps = None
        if legal:
            hold_leaps = weak.real_leaps(rewrite_note(voices, p, i + 1, int(src_note[2])))
        rows.append({
            "part": PARTS[p],
            "part_i": p,
            "src_idx": i,
            "idx": i + 1,
            "slot": dest_slot,
            "beat": dest_slot / 2,
            "src": int(src_note[2]),
            "dst": int(dest[2]),
            "iv": abs(int(dest[2]) - int(src_note[2])),
            "dur": dest[1],
            "src_dur": src_note[1],
            "gap": gap,
            "src_slot": src_note[0],
            "sung": sung,
            "src_sung": src_sung,
            "half": half,
            "sung_pc": sung_pc,
            "half_pc": half_pc,
            "dest_sung": sung_pc is not None and (int(dest[2]) % 12) == sung_pc,
            "src_sung_class": sung_pc is not None and (int(src_note[2]) % 12) == sung_pc,
            "legal": legal,
            "pyin15": sung is not None and abs(int(dest[2]) - sung) <= 1.5,
            "src_pyin15": sung is not None and abs(int(src_note[2]) - sung) <= 1.5,
            "src_beat_pyin15": src_sung is not None and abs(int(src_note[2]) - src_sung) <= 1.5,
            "next": nxt,
            "prev": prev,
            "nxt2": nxt2,
            "next_gap": next_gap,
            "hold_creates_next_leap": next_leap_if_hold,
            "now": now,
            "dest_bp": dest_bp,
            "src_bp": src_bp,
            "src_on_dest_bp": src_on_dest_bp,
            "dest_on_src_bp": dest_on_src_bp,
            "next_bp": next_bp,
            "src_to_next": src_to_next,
            "hold_leaps": hold_leaps,
            "line": neighbor_line(part_notes, i + 1),
            "src_line": neighbor_line(part_notes, i),
            "dest_bp_vec": dest_bp_vec,
            "src_bp_vec": src_bp_vec,
        })

    print(f"real leaps {len(rows)}")
    print(
        "| Part | Slot | Beat | From | To | Next | Pyin | Dest BP | Src BP | "
        "Hold legal | Hold creates following leap |"
    )
    print("|---|---:|---:|---|---|---|---:|---:|---:|---|---|")
    for r in rows:
        nxt = r["next"]
        next_s = "-" if nxt is None else midi_name(nxt[2])
        sung = "-" if r["sung"] is None else f"{r['sung']:.2f}"
        print(
            f"| {r['part']} | {r['slot']} | {r['beat']:.1f} | "
            f"{midi_name(r['src'])} ({r['src']}) | {midi_name(r['dst'])} ({r['dst']}) | "
            f"{next_s} | {sung} | {r['dest_bp']:.3f} | {r['src_bp']:.3f} | "
            f"{yn(r['legal'])} | {yn(r['hold_creates_next_leap'])} |"
        )

    print(
        "part slot beat from to dest_dur next pyin dest_class sung_class "
        "half_class hold creates srcBP destBP"
    )
    for r in rows:
        nxt = r["next"]
        next_s = "-" if nxt is None else midi_name(nxt[2])
        sung = "-" if r["sung"] is None else f"{r['sung']:.2f}"
        half = "-" if r["half"] is None else f"{r['half']:.2f}"
        print(
            f"{r['part']:8} {r['slot']:3} {r['beat']:6.1f} "
            f"{midi_name(r['src']):4}->{midi_name(r['dst']):4} "
            f"dur={r['dur']} next={next_s} pyin={sung} half={half} "
            f"dest_class={class_name(int(r['dst']) % 12)} "
            f"sung_class={class_name(r['sung_pc'])} "
            f"half_class={class_name(r['half_pc'])} "
            f"dest_sung={yn(r['dest_sung'])} hold={yn(r['legal'])} "
            f"creates={yn(r['hold_creates_next_leap'])} "
            f"srcBP={r['src_bp']:.3f} destBP={r['dest_bp']:.3f} "
            f"src_dur={r['src_dur']} src_slot={r['src_slot']} "
            f"pyin15={yn(r['pyin15'])} src_pyin15={yn(r['src_pyin15'])} "
            f"src_beat_pyin15={yn(r['src_beat_pyin15'])} "
            f"src_on_destBP={r['src_on_dest_bp']:.3f} "
            f"dest_on_srcBP={r['dest_on_src_bp']:.3f} "
            f"nextBP={'-' if r['next_bp'] is None else f'{r['next_bp']:.3f}'} "
            f"src_to_next={r['src_to_next']} "
            f"hold_leaps={r['hold_leaps']} chord={chord_str(r['now'])} "
            f"line={r['line']}"
        )

    n = len(rows)
    parts = {name: sum(r["part"] == name for r in rows) for name in PARTS}
    print(
        "counts",
        f"tenor {parts['Tenor']}",
        f"lead {parts['Lead']}",
        f"baritone {parts['Baritone']}",
        f"bass {parts['Bass']}",
        f"dest_sung {sum(r['dest_sung'] for r in rows)}/{n}",
        f"hold {sum(r['legal'] for r in rows)}/{n}",
        f"pyin15 {sum(r['pyin15'] for r in rows)}/{n}",
        f"creates_next {sum(r['hold_creates_next_leap'] for r in rows)}/{n}",
        f"legal_no_create {sum(r['legal'] and not r['hold_creates_next_leap'] for r in rows)}/{n}",
    )

    expected = [
        ("Tenor", 118.0),
        ("Baritone", 60.5),
        ("Baritone", 142.5),
        ("Baritone", 146.0),
        ("Baritone", 170.0),
        ("Bass", 42.5),
        ("Bass", 72.0),
        ("Bass", 77.5),
        ("Bass", 134.0),
        ("Bass", 135.0),
        ("Bass", 158.0),
        ("Bass", 159.0),
        ("Bass", 185.5),
        ("Bass", 192.0),
    ]
    got = [(r["part"], r["beat"]) for r in rows]
    print("expected_minus_bass89", expected)
    print("got", got)
    print("list_matches_previous_minus_bass89", got == expected)
    print("bass89_present", any(r["part"] == "Bass" and r["beat"] == 89.0 for r in rows))

    print("--- remaining join-next / source-onto-dest / join-helper ---")
    for r in rows:
        p = r["part_i"]
        nxt = r["next"]
        join_next = False
        if (
            r["dur"] == 1
            and nxt is not None
            and r["src_to_next"] is not None
            and r["src_to_next"] < 8
            and int(nxt[2]) != r["dst"]
            and r["next_bp"] is not None
            and r["next_bp"] > r["dest_bp"]
            and not is_bass_octave(p, r["src"], r["dst"])
            and not (p == BASS and r["pyin15"])
        ):
            dest_only_legal = note_legal(voices, p, r["idx"], int(nxt[2]))
            after = (
                weak.real_leaps(rewrite_note(voices, p, r["idx"], int(nxt[2])))
                if dest_only_legal
                else None
            )
            join_next = dest_only_legal and after is not None and after < leaps
            print(
                f"  join-next cand {r['part']} {r['beat']:g} "
                f"dest_only_legal={yn(dest_only_legal)} after={after} "
                f"nextBP {r['next_bp']:.3f} destBP {r['dest_bp']:.3f}"
            )
        src_onto = False
        if (
            r["src_dur"] == 1
            and r["dest_on_src_bp"] > r["src_bp"]
            and not is_bass_octave(p, r["src"], r["dst"])
            and not (p == BASS and r["src_beat_pyin15"])
        ):
            legal_src = note_legal(voices, p, r["src_idx"], r["dst"])
            after = (
                weak.real_leaps(rewrite_note(voices, p, r["src_idx"], r["dst"]))
                if legal_src
                else None
            )
            src_onto = legal_src and after is not None and after < leaps
            print(
                f"  source-onto cand {r['part']} {r['beat']:g} "
                f"legal={yn(legal_src)} after={after} "
                f"dest_on_srcBP {r['dest_on_src_bp']:.3f} srcBP {r['src_bp']:.3f}"
            )
        if join_next or src_onto:
            print(f"  STILL FIRES {r['part']} {r['beat']:g} join_next={join_next} src_onto={src_onto}")

    print("--- remaining one-slot dest/source rewrites that drop leaps ---")
    dest_bp_keep = []
    src_bp_keep = []
    for r in rows:
        p = r["part_i"]
        lo, hi = RANGES[p]
        dest_alts = []
        src_alts = []
        for pitch in range(lo, hi + 1):
            if pitch != r["dst"] and note_legal(voices, p, r["idx"], pitch):
                after = weak.real_leaps(rewrite_note(voices, p, r["idx"], pitch))
                if after < leaps:
                    dest_alts.append((after, pitch, bp_at(r["dest_bp_vec"], pitch)))
            if pitch != r["src"] and note_legal(voices, p, r["src_idx"], pitch):
                after = weak.real_leaps(rewrite_note(voices, p, r["src_idx"], pitch))
                if after < leaps:
                    src_alts.append((after, pitch, bp_at(r["src_bp_vec"], pitch)))
        dest_alts.sort()
        src_alts.sort()
        print(
            f"{r['part']} slot {r['slot']} {midi_name(r['src'])}->{midi_name(r['dst'])} "
            f"src_dur={r['src_dur']} dest_dur={r['dur']}"
        )
        if dest_alts:
            shown = ", ".join(
                f"{midi_name(pitch)} leaps {after} BP {bp:.3f}"
                + (" KEEP" if bp + 1e-9 >= r["dest_bp"] else "")
                for after, pitch, bp in dest_alts[:10]
            )
            print(f"  dest alts: {shown}")
            for after, pitch, bp in dest_alts:
                if bp + 1e-9 >= r["dest_bp"]:
                    dest_bp_keep.append((r, pitch, after, bp))
        else:
            print("  dest alts: none")
        if src_alts:
            shown = ", ".join(
                f"{midi_name(pitch)} leaps {after} BP {bp:.3f}"
                + (" KEEP" if bp + 1e-9 >= r["src_bp"] else "")
                for after, pitch, bp in src_alts[:10]
            )
            print(f"  source alts: {shown}")
            for after, pitch, bp in src_alts:
                if bp + 1e-9 >= r["src_bp"]:
                    src_bp_keep.append((r, pitch, after, bp))
        else:
            print("  source alts: none")
    print(f"dest rewrites that drop leaps and keep BP {len(dest_bp_keep)}")
    print(f"source rewrites that drop leaps and keep BP {len(src_bp_keep)}")

    print("--- next-note rewrite that drops leaps ---")
    next_hits = []
    next_bp_keep = []
    for r in rows:
        if r["next"] is None:
            continue
        p = r["part_i"]
        lo, hi = RANGES[p]
        nxt = r["next"]
        nxt_idx = r["idx"] + 1
        t0, t1 = beat_window(beats, nxt[0])
        next_vec = bp_mean(bp_note, bp_times, t0, t1)
        written_bp = bp_at(next_vec, nxt[2])
        hits = []
        for pitch in range(lo, hi + 1):
            if pitch == int(nxt[2]):
                continue
            if not note_legal(voices, p, nxt_idx, pitch):
                continue
            after = weak.real_leaps(rewrite_note(voices, p, nxt_idx, pitch))
            if after >= leaps:
                continue
            alt_bp = bp_at(next_vec, pitch)
            hits.append((after, pitch, alt_bp, written_bp))
            next_hits.append((r, pitch, after, alt_bp, written_bp))
            if alt_bp + 1e-9 >= written_bp:
                next_bp_keep.append((r, pitch, after, alt_bp, written_bp))
        hits.sort()
        print(
            f"{r['part']} slot {r['slot']} next {midi_name(nxt[2])} "
            f"next_alts={len(hits)} writtenBP {written_bp:.3f}"
        )
        for after, pitch, alt_bp, wbp in hits[:6]:
            print(
                f"  next {midi_name(nxt[2])}->{midi_name(pitch)} "
                f"leaps {leaps}->{after} BP {alt_bp:.3f} written {wbp:.3f}"
            )
    print(f"next rewrites that drop leaps {len(next_hits)}")
    print(f"next rewrites that drop leaps and keep BP {len(next_bp_keep)}")

    print("--- prev-note rewrite that drops leaps ---")
    prev_hits = []
    prev_bp_keep = []
    for r in rows:
        if r["prev"] is None:
            continue
        p = r["part_i"]
        lo, hi = RANGES[p]
        prev = r["prev"]
        prev_idx = r["src_idx"] - 1
        t0, t1 = beat_window(beats, prev[0])
        prev_vec = bp_mean(bp_note, bp_times, t0, t1)
        written_bp = bp_at(prev_vec, prev[2])
        hits = []
        for pitch in range(lo, hi + 1):
            if pitch == int(prev[2]):
                continue
            if not note_legal(voices, p, prev_idx, pitch):
                continue
            after = weak.real_leaps(rewrite_note(voices, p, prev_idx, pitch))
            if after >= leaps:
                continue
            alt_bp = bp_at(prev_vec, pitch)
            hits.append((after, pitch, alt_bp, written_bp))
            prev_hits.append((r, pitch, after, alt_bp, written_bp))
            if alt_bp + 1e-9 >= written_bp:
                prev_bp_keep.append((r, pitch, after, alt_bp, written_bp))
        hits.sort()
        print(
            f"{r['part']} slot {r['slot']} prev {midi_name(prev[2])} "
            f"prev_alts={len(hits)} writtenBP {written_bp:.3f}"
        )
        for after, pitch, alt_bp, wbp in hits[:6]:
            print(
                f"  prev {midi_name(prev[2])}->{midi_name(pitch)} "
                f"leaps {leaps}->{after} BP {alt_bp:.3f} written {wbp:.3f}"
            )
    print(f"prev rewrites that drop leaps {len(prev_hits)}")
    print(f"prev rewrites that drop leaps and keep BP {len(prev_bp_keep)}")

    print("--- chain rewrite: dest and following same-part note together ---")
    chain_hits = []
    chain_bp = []
    for r in rows:
        if r["next"] is None:
            continue
        p = r["part_i"]
        lo, hi = RANGES[p]
        nxt = r["next"]
        nxt_idx = r["idx"] + 1
        t0, t1 = beat_window(beats, nxt[0])
        next_vec = bp_mean(bp_note, bp_times, t0, t1)
        hits = []
        dest_cands = set()
        next_cands = set()
        for base in (r["src"], r["dst"], int(nxt[2])):
            for d in range(-7, 8):
                pitch = base + d
                if lo <= pitch <= hi:
                    dest_cands.add(pitch)
                    next_cands.add(pitch)
        dest_cands.discard(r["dst"])
        for dest_p in sorted(dest_cands):
            for next_p in sorted(next_cands | {int(nxt[2])}):
                if dest_p == r["dst"] and next_p == int(nxt[2]):
                    continue
                trial = rewrite_two(voices, p, r["idx"], dest_p, p, nxt_idx, next_p)
                if not note_legal(trial, p, r["idx"]):
                    continue
                if not note_legal(trial, p, nxt_idx):
                    continue
                after = weak.real_leaps(trial)
                if after >= leaps:
                    continue
                if is_bass_octave(p, r["src"], r["dst"]) and r["pyin15"]:
                    continue
                if bass_off_pyin(p, r["dst"], r["sung"]) and dest_p != r["dst"]:
                    continue
                dest_bp = bp_at(r["dest_bp_vec"], dest_p)
                next_bp = bp_at(next_vec, next_p)
                hits.append((after, dest_p, next_p, dest_bp, next_bp))
                chain_hits.append((r, dest_p, next_p, after, dest_bp, next_bp))
                if dest_bp + 1e-9 >= r["dest_bp"] and next_bp + 1e-9 >= bp_at(next_vec, nxt[2]):
                    chain_bp.append((r, dest_p, next_p, after, dest_bp, next_bp))
        hits.sort()
        print(
            f"{r['part']} slot {r['slot']} {midi_name(r['src'])}->{midi_name(r['dst'])} "
            f"next {midi_name(nxt[2])} hold_creates={yn(r['hold_creates_next_leap'])} "
            f"chain_hits={len(hits)}"
        )
        for after, dest_p, next_p, dest_bp, next_bp in hits[:6]:
            print(
                f"  dest {midi_name(r['dst'])}->{midi_name(dest_p)} "
                f"next {midi_name(nxt[2])}->{midi_name(next_p)} "
                f"leaps {leaps}->{after} destBP {dest_bp:.3f} nextBP {next_bp:.3f}"
            )
    print(f"chain hits {len(chain_hits)} chain BP-kept {len(chain_bp)}")

    print("--- two-slot source+dest rewrite ---")
    pair_hits = []
    pair_bp = []
    for r in rows:
        p = r["part_i"]
        lo, hi = RANGES[p]
        hits = []
        src_cands = {r["src"]}
        dest_cands = {r["dst"]}
        for base in (r["src"], r["dst"]):
            for d in range(-7, 8):
                pitch = base + d
                if lo <= pitch <= hi:
                    src_cands.add(pitch)
                    dest_cands.add(pitch)
        if r["next"] is not None:
            for d in range(-5, 6):
                pitch = int(r["next"][2]) + d
                if lo <= pitch <= hi:
                    src_cands.add(pitch)
                    dest_cands.add(pitch)
        for src_p in sorted(src_cands):
            for dest_p in sorted(dest_cands):
                if src_p == r["src"] and dest_p == r["dst"]:
                    continue
                if abs(dest_p - src_p) >= 8:
                    continue
                trial = rewrite_two(voices, p, r["src_idx"], src_p, p, r["idx"], dest_p)
                if not note_legal(trial, p, r["src_idx"]):
                    continue
                if not note_legal(trial, p, r["idx"]):
                    continue
                after = weak.real_leaps(trial)
                if after >= leaps:
                    continue
                if is_bass_octave(p, r["src"], r["dst"]) and r["pyin15"]:
                    continue
                if bass_off_pyin(p, r["dst"], r["sung"]) and dest_p != r["dst"]:
                    continue
                if bass_off_pyin(p, r["src"], r["src_sung"]) and src_p != r["src"]:
                    continue
                src_bp = bp_at(r["src_bp_vec"], src_p)
                dest_bp = bp_at(r["dest_bp_vec"], dest_p)
                hits.append((after, src_p, dest_p, src_bp, dest_bp))
                pair_hits.append((r, src_p, dest_p, after, src_bp, dest_bp))
                if src_bp + 1e-9 >= r["src_bp"] and dest_bp + 1e-9 >= r["dest_bp"]:
                    pair_bp.append((r, src_p, dest_p, after, src_bp, dest_bp))
        hits.sort()
        print(
            f"{r['part']} slot {r['slot']} {midi_name(r['src'])}->{midi_name(r['dst'])} "
            f"pair_hits={len(hits)}"
        )
        for after, src_p, dest_p, src_bp, dest_bp in hits[:6]:
            print(
                f"  src {midi_name(r['src'])}->{midi_name(src_p)} "
                f"dest {midi_name(r['dst'])}->{midi_name(dest_p)} "
                f"leaps {leaps}->{after} srcBP {src_bp:.3f} destBP {dest_bp:.3f}"
            )
    print(f"pair hits {len(pair_hits)} pair BP-kept {len(pair_bp)}")

    print("--- neighbor dest rewrite, not source/dest/next, Basic Pitch gated ---")
    neigh_hits = []
    for r in rows:
        p = r["part_i"]
        lo, hi = RANGES[p]
        banned = {r["src"], r["dst"]}
        if r["next"] is not None:
            banned.add(int(r["next"][2]))
        hits = []
        for pitch in range(lo, hi + 1):
            if pitch in banned:
                continue
            if abs(pitch - r["dst"]) > 7 and abs(pitch - r["src"]) > 7:
                continue
            bp = bp_at(r["dest_bp_vec"], pitch)
            if bp < r["dest_bp"]:
                continue
            if not note_legal(voices, p, r["idx"], pitch):
                continue
            after = weak.real_leaps(rewrite_note(voices, p, r["idx"], pitch))
            if after >= leaps:
                continue
            if is_bass_octave(p, r["src"], r["dst"]) and r["pyin15"]:
                continue
            if bass_off_pyin(p, r["dst"], r["sung"]):
                continue
            hits.append((after, pitch, bp))
            neigh_hits.append((r, pitch, after, bp))
        hits.sort()
        print(
            f"{r['part']} slot {r['slot']} {midi_name(r['src'])}->{midi_name(r['dst'])} "
            f"neigh_hits={len(hits)}"
        )
        for after, pitch, bp in hits[:6]:
            print(
                f"  dest {midi_name(r['dst'])}->{midi_name(pitch)} "
                f"leaps {leaps}->{after} BP {bp:.3f} destBP {r['dest_bp']:.3f}"
            )
    print(f"neighbor hits {len(neigh_hits)}")

    print("--- voice exchange: swap dest with another sounding part ---")
    swap_hits = []
    swap_bp = []
    for r in rows:
        p = r["part_i"]
        now = sounding(voices, r["slot"])
        hits = []
        for other in range(4):
            if other == p or now[other] is None:
                continue
            o_idx, o_note = find_note(voices, other, r["slot"])
            if o_idx is None:
                continue
            dest_p = int(o_note[2])
            other_p = r["dst"]
            lo, hi = RANGES[other]
            if not (lo <= other_p <= hi and RANGES[p][0] <= dest_p <= RANGES[p][1]):
                continue
            trial = rewrite_two(voices, p, r["idx"], dest_p, other, o_idx, other_p)
            if not note_legal(trial, p, r["idx"]):
                continue
            if not note_legal(trial, other, o_idx):
                continue
            after = weak.real_leaps(trial)
            if after >= leaps:
                continue
            dest_bp = bp_at(r["dest_bp_vec"], dest_p)
            o_t0, o_t1 = beat_window(beats, o_note[0])
            o_vec = bp_mean(bp_note, bp_times, o_t0, o_t1)
            other_old_bp = bp_at(o_vec, o_note[2])
            other_new_bp = bp_at(o_vec, other_p)
            hits.append((after, other, dest_p, other_p, dest_bp, other_old_bp, other_new_bp))
            swap_hits.append((r, other, dest_p, other_p, after, dest_bp, other_old_bp, other_new_bp))
            if dest_bp + 1e-9 >= r["dest_bp"] and other_new_bp + 1e-9 >= other_old_bp:
                swap_bp.append((r, other, dest_p, other_p, after, dest_bp, other_old_bp, other_new_bp))
        print(
            f"{r['part']} slot {r['slot']} swap_hits={len(hits)} chord={chord_str(now)}"
        )
        for after, other, dest_p, other_p, dest_bp, o_old, o_new in hits[:6]:
            print(
                f"  swap {r['part']} {midi_name(r['dst'])}->{midi_name(dest_p)} "
                f"{PARTS[other]} {midi_name(other_p)} leaps {leaps}->{after} "
                f"destBP {dest_bp:.3f} otherBP {o_old:.3f}->{o_new:.3f}"
            )
    print(f"swap hits {len(swap_hits)} swap BP-kept {len(swap_bp)}")

    print("--- dest onto another sounding pitch (unison), dest-only ---")
    unison_hits = []
    for r in rows:
        p = r["part_i"]
        now = sounding(voices, r["slot"])
        hits = []
        for other in range(4):
            if other == p or now[other] is None:
                continue
            pitch = int(now[other])
            if pitch == r["dst"]:
                continue
            if not (RANGES[p][0] <= pitch <= RANGES[p][1]):
                continue
            if not note_legal(voices, p, r["idx"], pitch):
                continue
            after = weak.real_leaps(rewrite_note(voices, p, r["idx"], pitch))
            if after >= leaps:
                continue
            bp = bp_at(r["dest_bp_vec"], pitch)
            hits.append((after, other, pitch, bp))
            unison_hits.append((r, other, pitch, after, bp))
        print(f"{r['part']} slot {r['slot']} unison_hits={len(hits)}")
        for after, other, pitch, bp in hits[:6]:
            print(
                f"  dest {midi_name(r['dst'])}->{midi_name(pitch)} "
                f"unison {PARTS[other]} leaps {leaps}->{after} BP {bp:.3f}"
            )
    print(f"unison dest hits {len(unison_hits)}")

    print("--- helper-assisted dest rewrite onto source (hold), dest-only illegal or creates leap ---")
    helper_hold = []
    helper_hold_bp = []
    for r in rows:
        p = r["part_i"]
        if r["legal"] and not r["hold_creates_next_leap"]:
            # dest-only hold already legal; that is unheard-destination / sung-class / pair territory
            print(
                f"{r['part']} slot {r['slot']} dest-only hold already legal "
                f"creates={yn(r['hold_creates_next_leap'])} skip helper-hold"
            )
            continue
        now = sounding(voices, r["slot"])
        hits = []
        for helper in range(4):
            if helper == p or now[helper] is None:
                continue
            h_idx, h_note = find_note(voices, helper, r["slot"])
            if h_idx is None:
                continue
            written_h = int(h_note[2])
            lo, hi = RANGES[helper]
            written_h_bp = bp_at(r["dest_bp_vec"], written_h)
            for pitch in range(lo, hi + 1):
                if pitch == written_h:
                    continue
                trial = rewrite_two(voices, p, r["idx"], r["src"], helper, h_idx, pitch)
                if not note_legal(trial, p, r["idx"]):
                    continue
                if not note_legal(trial, helper, h_idx):
                    continue
                after = weak.real_leaps(trial)
                if after >= leaps:
                    continue
                helper_bp = bp_at(r["dest_bp_vec"], pitch)
                src_on_dest = r["src_on_dest_bp"]
                hits.append((after, helper, pitch, src_on_dest, written_h_bp, helper_bp))
                helper_hold.append((r, helper, pitch, after, src_on_dest, written_h_bp, helper_bp))
                if src_on_dest + 1e-9 >= r["dest_bp"] and helper_bp + 1e-9 >= written_h_bp:
                    helper_hold_bp.append(
                        (r, helper, pitch, after, src_on_dest, written_h_bp, helper_bp)
                    )
        hits.sort()
        print(
            f"{r['part']} slot {r['slot']} helper_hold_hits={len(hits)} "
            f"dest_only_legal={yn(r['legal'])} creates={yn(r['hold_creates_next_leap'])}"
        )
        for after, helper, pitch, src_bp, h_old, h_new in hits[:6]:
            print(
                f"  hold {midi_name(r['dst'])}->{midi_name(r['src'])} "
                f"helper {PARTS[helper]} {midi_name(pitch)} leaps {leaps}->{after} "
                f"srcOnDestBP {src_bp:.3f} destBP {r['dest_bp']:.3f} "
                f"helperBP {h_old:.3f}->{h_new:.3f}"
            )
    print(f"helper-hold hits {len(helper_hold)} helper-hold BP-kept {len(helper_hold_bp)}")

    print("--- helper-assisted source-onto-destination ---")
    helper_src = []
    helper_src_bp = []
    for r in rows:
        p = r["part_i"]
        src_only = note_legal(voices, p, r["src_idx"], r["dst"])
        src_after = (
            weak.real_leaps(rewrite_note(voices, p, r["src_idx"], r["dst"])) if src_only else None
        )
        now = sounding(voices, r["src_slot"])
        hits = []
        for helper in range(4):
            if helper == p or now[helper] is None:
                continue
            h_idx, h_note = find_note(voices, helper, r["src_slot"])
            if h_idx is None:
                continue
            written_h = int(h_note[2])
            lo, hi = RANGES[helper]
            written_h_bp = bp_at(r["src_bp_vec"], written_h)
            for pitch in range(lo, hi + 1):
                if pitch == written_h:
                    continue
                trial = rewrite_two(voices, p, r["src_idx"], r["dst"], helper, h_idx, pitch)
                if not note_legal(trial, p, r["src_idx"]):
                    continue
                if not note_legal(trial, helper, h_idx):
                    continue
                after = weak.real_leaps(trial)
                if after >= leaps:
                    continue
                helper_bp = bp_at(r["src_bp_vec"], pitch)
                hits.append((after, helper, pitch, written_h_bp, helper_bp))
                helper_src.append((r, helper, pitch, after, written_h_bp, helper_bp, src_only, src_after))
                if (
                    r["dest_on_src_bp"] + 1e-9 >= r["src_bp"]
                    and helper_bp + 1e-9 >= written_h_bp
                ):
                    helper_src_bp.append((r, helper, pitch, after, written_h_bp, helper_bp))
        print(
            f"{r['part']} slot {r['slot']} src_only_legal={yn(src_only)} "
            f"src_only_after={src_after} helper_src_hits={len(hits)}"
        )
        for after, helper, pitch, h_old, h_new in hits[:5]:
            print(
                f"  src {midi_name(r['src'])}->{midi_name(r['dst'])} "
                f"helper {PARTS[helper]} {midi_name(pitch)} leaps {leaps}->{after} "
                f"helperBP {h_old:.3f}->{h_new:.3f} dest_on_srcBP {r['dest_on_src_bp']:.3f} "
                f"srcBP {r['src_bp']:.3f}"
            )
    print(f"helper-src hits {len(helper_src)} helper-src BP-kept {len(helper_src_bp)}")

    print("--- helper-assisted dest rewrite onto next, dest-only already legal skipped ---")
    helper_next = []
    helper_next_bp = []
    for r in rows:
        p = r["part_i"]
        nxt = r["next"]
        if nxt is None or r["dur"] != 1:
            continue
        next_m = int(nxt[2])
        dest_only = note_legal(voices, p, r["idx"], next_m)
        dest_after = (
            weak.real_leaps(rewrite_note(voices, p, r["idx"], next_m)) if dest_only else None
        )
        now = sounding(voices, r["slot"])
        hits = []
        for helper in range(4):
            if helper == p or now[helper] is None:
                continue
            h_idx, h_note = find_note(voices, helper, r["slot"])
            if h_idx is None:
                continue
            written_h = int(h_note[2])
            lo, hi = RANGES[helper]
            written_h_bp = bp_at(r["dest_bp_vec"], written_h)
            for pitch in range(lo, hi + 1):
                if pitch == written_h:
                    continue
                trial = rewrite_two(voices, p, r["idx"], next_m, helper, h_idx, pitch)
                if not note_legal(trial, p, r["idx"]):
                    continue
                if not note_legal(trial, helper, h_idx):
                    continue
                after = weak.real_leaps(trial)
                if after >= leaps:
                    continue
                helper_bp = bp_at(r["dest_bp_vec"], pitch)
                hits.append((after, helper, pitch, written_h_bp, helper_bp, dest_only, dest_after))
                helper_next.append((r, helper, pitch, after, written_h_bp, helper_bp, dest_only))
                if (
                    r["next_bp"] is not None
                    and r["next_bp"] + 1e-9 >= r["dest_bp"]
                    and helper_bp + 1e-9 >= written_h_bp
                ):
                    helper_next_bp.append((r, helper, pitch, after, written_h_bp, helper_bp, dest_only))
        print(
            f"{r['part']} slot {r['slot']} dest_only_next legal={yn(dest_only)} "
            f"after={dest_after} helper_next_hits={len(hits)} "
            f"src_to_next={r['src_to_next']} nextBP={r['next_bp']} destBP={r['dest_bp']:.3f}"
        )
        shown = 0
        for after, helper, pitch, h_old, h_new, d_only, d_after in sorted(hits)[:8]:
            print(
                f"  dest {midi_name(r['dst'])}->{midi_name(next_m)} "
                f"helper {PARTS[helper]} {midi_name(pitch)} leaps {leaps}->{after} "
                f"helperBP {h_old:.3f}->{h_new:.3f} dest_only={yn(d_only)}"
            )
            shown += 1
    print(f"helper-next hits {len(helper_next)} helper-next BP-kept {len(helper_next_bp)}")

    print("--- two-part dest rewrite onto a neighbor pitch, not source/next ---")
    two_neigh = []
    two_neigh_bp = []
    for r in rows:
        p = r["part_i"]
        lo, hi = RANGES[p]
        banned = {r["dst"]}
        now = sounding(voices, r["slot"])
        dest_cands = []
        for pitch in range(lo, hi + 1):
            if pitch in banned:
                continue
            if abs(pitch - r["src"]) >= 8:
                continue
            dest_cands.append(pitch)
        hits = []
        for dest_p in dest_cands:
            dest_only = note_legal(voices, p, r["idx"], dest_p)
            dest_after = (
                weak.real_leaps(rewrite_note(voices, p, r["idx"], dest_p)) if dest_only else None
            )
            if dest_only and dest_after is not None and dest_after < leaps:
                # dest-only already counted above
                continue
            for helper in range(4):
                if helper == p or now[helper] is None:
                    continue
                h_idx, h_note = find_note(voices, helper, r["slot"])
                if h_idx is None:
                    continue
                written_h = int(h_note[2])
                hlo, hhi = RANGES[helper]
                written_h_bp = bp_at(r["dest_bp_vec"], written_h)
                for hp in range(hlo, hhi + 1):
                    if hp == written_h:
                        continue
                    trial = rewrite_two(voices, p, r["idx"], dest_p, helper, h_idx, hp)
                    if not note_legal(trial, p, r["idx"]):
                        continue
                    if not note_legal(trial, helper, h_idx):
                        continue
                    after = weak.real_leaps(trial)
                    if after >= leaps:
                        continue
                    dest_bp = bp_at(r["dest_bp_vec"], dest_p)
                    helper_bp = bp_at(r["dest_bp_vec"], hp)
                    hits.append((after, dest_p, helper, hp, dest_bp, written_h_bp, helper_bp, dest_only))
                    two_neigh.append((r, dest_p, helper, hp, after, dest_bp, written_h_bp, helper_bp))
                    if dest_bp + 1e-9 >= r["dest_bp"] and helper_bp + 1e-9 >= written_h_bp:
                        two_neigh_bp.append(
                            (r, dest_p, helper, hp, after, dest_bp, written_h_bp, helper_bp)
                        )
        hits.sort()
        print(
            f"{r['part']} slot {r['slot']} two_neigh_hits={len(hits)} "
            f"bp_kept={sum(1 for h in hits if h[4] + 1e-9 >= r['dest_bp'] and h[6] + 1e-9 >= h[5])}"
        )
        for after, dest_p, helper, hp, dest_bp, h_old, h_new, dest_only in hits[:6]:
            print(
                f"  dest {midi_name(r['dst'])}->{midi_name(dest_p)} "
                f"helper {PARTS[helper]} {midi_name(hp)} leaps {leaps}->{after} "
                f"destBP {dest_bp:.3f}/{r['dest_bp']:.3f} helperBP {h_old:.3f}->{h_new:.3f} "
                f"dest_only={yn(dest_only)}"
            )
    print(f"two-neigh hits {len(two_neigh)} two-neigh BP-kept {len(two_neigh_bp)}")

    print("--- dest rewrite onto pyin-rounded pitch ---")
    for r in rows:
        if r["sung"] is None:
            print(f"{r['part']} slot {r['slot']} pyin silent")
            continue
        target = int(round(r["sung"]))
        p = r["part_i"]
        in_range = RANGES[p][0] <= target <= RANGES[p][1]
        legal = in_range and note_legal(voices, p, r["idx"], target)
        after = weak.real_leaps(rewrite_note(voices, p, r["idx"], target)) if legal else None
        bp = bp_at(r["dest_bp_vec"], target)
        print(
            f"{r['part']} slot {r['slot']} pyin {r['sung']:.2f} target {midi_name(target)} "
            f"in_range={yn(in_range)} legal={yn(legal)} after={after} "
            f"BP {bp:.3f} destBP {r['dest_bp']:.3f} dest {midi_name(r['dst'])}"
        )

    print("--- Tenor 118 recheck ---")
    tenor = [r for r in rows if r["part"] == "Tenor" and r["beat"] == 118.0]
    if tenor:
        r = tenor[0]
        for pitch in (59, 61, 62, 63):  # B3 C#4 D4 D#4
            legal = note_legal(voices, 0, r["idx"], pitch)
            after = weak.real_leaps(rewrite_note(voices, 0, r["idx"], pitch)) if legal else None
            print(
                f"  dest B4->{midi_name(pitch)} legal={yn(legal)} after={after} "
                f"BP {bp_at(r['dest_bp_vec'], pitch):.3f} destBP {r['dest_bp']:.3f}"
            )

    print("--- Bass 185.5 recheck ---")
    bass185 = [r for r in rows if r["part"] == "Bass" and r["beat"] == 185.5]
    if bass185:
        r = bass185[0]
        hold = rewrite_note(voices, 3, r["idx"], 40)
        print("  hold E3->E2 legal", yn(r["legal"]), "leaps", weak.real_leaps(hold) if r["legal"] else None)
        if r["next"] is not None:
            nxt_idx = r["idx"] + 1
            for pitch in range(36, 56):
                if pitch == int(r["next"][2]):
                    continue
                trial = rewrite_two(hold, 3, nxt_idx, pitch, 3, nxt_idx, pitch)
                # rewrite next on held voices
                trial = rewrite_note(hold, 3, nxt_idx, pitch)
                if not note_legal(trial, 3, nxt_idx):
                    continue
                after = weak.real_leaps(trial)
                if after < leaps:
                    print(
                        f"  chain next {midi_name(r['next'][2])}->{midi_name(pitch)} "
                        f"leaps {after} nextBP {bp_at(bp_mean(bp_note, bp_times, *beat_window(beats, r['next'][0])), pitch):.3f}"
                    )

    print(
        "search_counts",
        f"dest_bp_keep {len(dest_bp_keep)}",
        f"src_bp_keep {len(src_bp_keep)}",
        f"next_bp_keep {len(next_bp_keep)}",
        f"prev_bp_keep {len(prev_bp_keep)}",
        f"chain_bp {len(chain_bp)}",
        f"pair_bp {len(pair_bp)}",
        f"neighbor {len(neigh_hits)}",
        f"swap_bp {len(swap_bp)}",
        f"unison {len(unison_hits)}",
        f"helper_hold_bp {len(helper_hold_bp)}",
        f"helper_src_bp {len(helper_src_bp)}",
        f"helper_next_bp {len(helper_next_bp)}",
        f"two_neigh_bp {len(two_neigh_bp)}",
    )


if __name__ == "__main__":
    main()
