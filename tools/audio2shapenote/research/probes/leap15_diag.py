#!/usr/bin/env python3
"""List every remaining real leap on the 15-leap source-rewrite score.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Does not score hymns. Score is passed-studio.json after rewrite_leap_source.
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


def midi_name(midi):
    if midi is None:
        return "-"
    midi = int(midi)
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def sounding(voices, slot):
    return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]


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


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def slot_legal(voices, part, slot, pitch):
    now = sounding(voices, slot)
    trial = list(now)
    trial[part] = int(pitch)
    heard = [m for m in trial if m is not None]
    pcs = {int(m) % 12 for m in heard}
    chord_ok = len(heard) >= 2 and v2.is_chord(pcs)
    return chord_ok and order_ok(trial)


def hold_legal(voices, part, start, dur, pitch):
    return all(slot_legal(voices, part, slot, pitch) for slot in range(start, start + dur))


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


def rewrite_two(voices, part, idx_a, pitch_a, idx_b, pitch_b):
    out = rewrite_note(voices, part, idx_a, pitch_a)
    return rewrite_note(out, part, idx_b, pitch_b)


def note_legal(voices, part, idx, pitch):
    su, du, _old = voices[part][idx]
    trial = rewrite_note(voices, part, idx, pitch)
    for slot in range(su, su + du):
        now = sounding(trial, slot)
        heard = [m for m in now if m is not None]
        if len(heard) < 2 or not order_ok(now) or not v2.is_chord({int(m) % 12 for m in heard}):
            return False
    return True


def two_legal(voices, part, idx_a, pitch_a, idx_b, pitch_b):
    trial = rewrite_two(voices, part, idx_a, pitch_a, idx_b, pitch_b)
    for idx in (idx_a, idx_b):
        su, du, _old = trial[part][idx]
        for slot in range(su, su + du):
            now = sounding(trial, slot)
            heard = [m for m in now if m is not None]
            if len(heard) < 2 or not order_ok(now) or not v2.is_chord({int(m) % 12 for m in heard}):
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
        f"Bass {b_hit}/{heard} class {b_cls}/{h_cls}"
    )

    rows = []
    for p, part_notes in enumerate(voices):
        for i, (src_note, dest) in enumerate(zip(part_notes, part_notes[1:])):
            gap = dest[0] - (src_note[0] + src_note[1])
            if gap > 4 or abs(int(dest[2]) - int(src_note[2])) < 8:
                continue
            dest_slot = dest[0]
            dest_beat = dest_slot // 2
            src_beat = src_note[0] // 2
            sung = beat_median(midi, beats, dest_beat)
            src_sung = beat_median(midi, beats, src_beat)
            sung_pc = None if sung is None else int(round(sung)) % 12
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
                "sung_pc": sung_pc,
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
        "| Part | Slot | Beat | From | To | Dest dur | Next | Pyin | Dest class | Sung class | Hold legal | Hold creates following leap | Src BP | Dest BP |"
    )
    print("|---|---:|---:|---|---|---:|---|---:|---|---|---|---|---:|---:|")
    for r in rows:
        nxt = r["next"]
        next_s = "-" if nxt is None else midi_name(nxt[2])
        sung = "-" if r["sung"] is None else f"{r['sung']:.2f}"
        print(
            f"| {r['part']} | {r['slot']} | {r['beat']:.1f} | "
            f"{midi_name(r['src'])} ({r['src']}) | {midi_name(r['dst'])} ({r['dst']}) | "
            f"{r['dur']} | {next_s} | {sung} | {class_name(int(r['dst']) % 12)} | "
            f"{class_name(r['sung_pc'])} | {yn(r['legal'])} | "
            f"{yn(r['hold_creates_next_leap'])} | {r['src_bp']:.3f} | {r['dest_bp']:.3f} |"
        )
    print(
        "part slot beat from to dest_dur next pyin dest_class sung_class "
        "hold creates srcBP destBP"
    )
    for r in rows:
        nxt = r["next"]
        next_s = "-" if nxt is None else midi_name(nxt[2])
        sung = "-" if r["sung"] is None else f"{r['sung']:.2f}"
        print(
            f"{r['part']:8} {r['slot']:3} {r['beat']:6.1f} "
            f"{midi_name(r['src']):4}->{midi_name(r['dst']):4} "
            f"dur={r['dur']} next={next_s} pyin={sung} "
            f"dest_class={class_name(int(r['dst']) % 12)} "
            f"sung_class={class_name(r['sung_pc'])} "
            f"dest_sung={yn(r['dest_sung'])} hold={yn(r['legal'])} "
            f"creates={yn(r['hold_creates_next_leap'])} "
            f"srcBP={r['src_bp']:.3f} destBP={r['dest_bp']:.3f} "
            f"src_dur={r['src_dur']} src_slot={r['src_slot']} "
            f"pyin15={yn(r['pyin15'])} src_pyin15={yn(r['src_pyin15'])} "
            f"src_beat_pyin15={yn(r['src_beat_pyin15'])} "
            f"src_on_destBP={r['src_on_dest_bp']:.3f} "
            f"dest_on_srcBP={r['dest_on_src_bp']:.3f} "
            f"nextBP={'-' if r['next_bp'] is None else f'{r['next_bp']:.3f}'} "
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

    print("--- remaining one-slot dest/source rewrites that drop leaps ---")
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
                for after, pitch, bp in dest_alts[:8]
            )
            print(f"  dest alts: {shown}")
        else:
            print("  dest alts: none")
        if src_alts:
            shown = ", ".join(
                f"{midi_name(pitch)} leaps {after} BP {bp:.3f}"
                for after, pitch, bp in src_alts[:8]
            )
            print(f"  source alts: {shown}")
        else:
            print("  source alts: none")

    print("--- chain rewrite: dest and following same-part note together ---")
    chain_hits = []
    for r in rows:
        if r["next"] is None:
            continue
        p = r["part_i"]
        lo, hi = RANGES[p]
        nxt = r["next"]
        nxt_idx = r["idx"] + 1
        hits = []
        # Keep the search small: dest within a fifth of source or dest,
        # next within a fifth of dest-new or current next.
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
                if not two_legal(voices, p, r["idx"], dest_p, nxt_idx, next_p):
                    continue
                trial = rewrite_two(voices, p, r["idx"], dest_p, nxt_idx, next_p)
                after = weak.real_leaps(trial)
                if after >= leaps:
                    continue
                if is_bass_octave(p, r["src"], r["dst"]) and r["pyin15"]:
                    continue
                if bass_off_pyin(p, r["dst"], r["sung"]) and dest_p != r["dst"]:
                    continue
                hits.append((
                    after,
                    dest_p,
                    next_p,
                    bp_at(r["dest_bp_vec"], dest_p),
                    bp_at(r["dest_bp_vec"], next_p),
                ))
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
            chain_hits.append((r, dest_p, next_p, after, dest_bp, next_bp))

    print("--- two-slot source+dest rewrite ---")
    pair_hits = []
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
                if not two_legal(voices, p, r["src_idx"], src_p, r["idx"], dest_p):
                    continue
                trial = rewrite_two(voices, p, r["src_idx"], src_p, r["idx"], dest_p)
                after = weak.real_leaps(trial)
                if after >= leaps:
                    continue
                if is_bass_octave(p, r["src"], r["dst"]) and r["pyin15"]:
                    continue
                if bass_off_pyin(p, r["dst"], r["sung"]) and dest_p != r["dst"]:
                    continue
                if bass_off_pyin(p, r["src"], r["src_sung"]) and src_p != r["src"]:
                    continue
                hits.append((
                    after,
                    src_p,
                    dest_p,
                    bp_at(r["src_bp_vec"], src_p),
                    bp_at(r["dest_bp_vec"], dest_p),
                ))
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
            pair_hits.append((r, src_p, dest_p, after, src_bp, dest_bp))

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
            neigh_hits.append((r, pitch, after, bp))

    print("--- multi-slot dest or source rewrite onto the other pitch ---")
    for r in rows:
        p = r["part_i"]
        dest_ok = r["dur"] > 1 and note_legal(voices, p, r["idx"], r["src"])
        src_ok = r["src_dur"] > 1 and note_legal(voices, p, r["src_idx"], r["dst"])
        dest_after = (
            weak.real_leaps(rewrite_note(voices, p, r["idx"], r["src"])) if dest_ok else None
        )
        src_after = (
            weak.real_leaps(rewrite_note(voices, p, r["src_idx"], r["dst"])) if src_ok else None
        )
        print(
            f"{r['part']} slot {r['slot']} src_dur={r['src_dur']} dest_dur={r['dur']} "
            f"multi_dest_hold legal={yn(dest_ok)} leaps={dest_after} "
            f"multi_src_onto_dest legal={yn(src_ok)} leaps={src_after} "
            f"destBP_on_srcbeat {r['dest_on_src_bp']:.3f} srcBP {r['src_bp']:.3f}"
        )

    print(
        "search_counts",
        f"chain {len(chain_hits)}",
        f"pair {len(pair_hits)}",
        f"neighbor {len(neigh_hits)}",
    )


if __name__ == "__main__":
    main()
