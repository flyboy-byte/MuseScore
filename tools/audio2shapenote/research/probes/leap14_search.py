#!/usr/bin/env python3
"""Search new leap-dropping rewrites on the 14-leap join-helper score.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Does not score hymns. Skips join-next, source-onto-destination, join-helper,
the rejected pyin hold, unheard-destination hold, sung-class hold, pair-hold,
octave fold, and far-class rewrite.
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


def find_note(voices, part, slot):
    for i, item in enumerate(voices[part]):
        if item[0] <= slot < item[0] + item[1]:
            return i, item
    return None, None


def order_ok(trial):
    heard = [m for m in trial if m is not None]
    return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))


def slot_ok(trial):
    heard = [m for m in trial if m is not None]
    return len(heard) >= 2 and order_ok(trial) and v2.is_chord({int(m) % 12 for m in heard})


def note_legal(voices, part, idx):
    su, du, _old = voices[part][idx]
    for slot in range(su, su + du):
        if not slot_ok(sounding(voices, slot)):
            return False
    return True


def rewrite_note(voices, part, idx, pitch):
    out = [list(notes) for notes in voices]
    su, du, _old = out[part][idx]
    out[part][idx] = (su, du, int(pitch))
    return out


def rewrite_many(voices, moves):
    out = voices
    for part, idx, pitch in moves:
        out = rewrite_note(out, part, idx, pitch)
    return out


def beat_window(beats, slot):
    beat_i = int(slot) // 2
    if beat_i >= len(beats) - 1:
        t0 = float(beats[min(beat_i, len(beats) - 1)])
        return t0, t0 + 0.5
    return float(beats[beat_i]), float(beats[beat_i + 1])


def pyin_median(midi, t0, t1):
    a = int(round(t0 * SR / HOP))
    b = int(round(t1 * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def bp_mean(note, times, t0, t1):
    i, j = np.searchsorted(times, [t0, t1])
    return note[i:max(j, i + 1)].mean(axis=0)


def bp_at(bp, midi_n):
    k = int(midi_n) - 21
    if 0 <= k < len(bp):
        return float(bp[k])
    return 0.0


def is_bass_octave(part, src, dst):
    return part == BASS and {int(src), int(dst)} == {40, 52}


def bass_pyin_match(part, written, sung):
    return part == BASS and sung is not None and abs(int(written) - sung) <= 1.5


def leaps_of(voices):
    rows = []
    for p, notes in enumerate(voices):
        for i, (src, dest) in enumerate(zip(notes, notes[1:])):
            gap = dest[0] - (src[0] + src[1])
            if gap > 4 or abs(int(dest[2]) - int(src[2])) < 8:
                continue
            rows.append((p, i, src, dest))
    return rows


def legal_moves(voices, moves):
    trial = rewrite_many(voices, moves)
    seen = set()
    for part, idx, _pitch in moves:
        if (part, idx) in seen:
            continue
        seen.add((part, idx))
        if not note_legal(trial, part, idx):
            return False, trial
    return True, trial


def bp_kept_moves(moves, bp_of):
    for part, idx, old, new, vec in bp_of:
        if bp_at(vec, new) + 1e-9 < bp_at(vec, old):
            return False
    return True


def main():
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    report = json.loads((SONG / "passed-studio.json").read_text())
    voices = chord.voices_from_json(report)
    beats = np.asarray(report["beat_seconds"], float)
    midi = rank3.load_pyin(SONG / "passed-studio.pyin.npz", SONG / "vocals.wav")
    cache = np.load(SONG / "v2-cache.npz")
    bp_note, bp_times = cache["note"], cache["times"]
    leaps = weak.real_leaps(voices)
    print(f"leaps {leaps} notes {sum(len(v) for v in voices)}")

    remaining = leaps_of(voices)

    def dest_sung(slot):
        t0, t1 = beat_window(beats, slot)
        return pyin_median(midi, t0, t1)

    def skip_bass(part, src, dest, slot, moving_bass_pitch, written):
        if is_bass_octave(part, src, dest):
            sung = dest_sung(slot)
            if sung is not None and abs(int(dest) - sung) <= 1.5:
                return True
        if moving_bass_pitch:
            sung = dest_sung(slot)
            if bass_pyin_match(BASS, written, sung):
                return True
        return False

    print("--- two-part source rewrite onto a neighbor, BP kept ---")
    src_two = []
    src_two_any = 0
    for p, i, src, dest in remaining:
        src_m, dst_m = int(src[2]), int(dest[2])
        lo, hi = RANGES[p]
        now = sounding(voices, src[0])
        t0, t1 = beat_window(beats, src[0])
        src_vec = bp_mean(bp_note, bp_times, t0, t1)
        src_bp = bp_at(src_vec, src_m)
        sung = dest_sung(src[0])
        hits = 0
        kept = 0
        for src_p in range(lo, hi + 1):
            if src_p == src_m:
                continue
            if abs(src_p - dst_m) >= 8:
                continue
            if p == BASS and bass_pyin_match(p, src_m, sung):
                continue
            if is_bass_octave(p, src_m, dst_m) and dest_sung(dest[0]) is not None and abs(dst_m - dest_sung(dest[0])) <= 1.5:
                continue
            src_only = rewrite_note(voices, p, i, src_p)
            src_only_ok = note_legal(src_only, p, i)
            src_only_after = weak.real_leaps(src_only) if src_only_ok else None
            if src_only_ok and src_only_after is not None and src_only_after < leaps:
                continue
            for helper in range(4):
                if helper == p or now[helper] is None:
                    continue
                h_idx, h_note = find_note(voices, helper, src[0])
                if h_idx is None:
                    continue
                written_h = int(h_note[2])
                if helper == BASS:
                    hs = dest_sung(h_note[0])
                    if bass_pyin_match(helper, written_h, hs):
                        continue
                hlo, hhi = RANGES[helper]
                written_h_bp = bp_at(src_vec, written_h)
                for hp in range(hlo, hhi + 1):
                    if hp == written_h:
                        continue
                    ok, trial = legal_moves(voices, [(p, i, src_p), (helper, h_idx, hp)])
                    if not ok:
                        continue
                    after = weak.real_leaps(trial)
                    if after >= leaps:
                        continue
                    hits += 1
                    src_two_any += 1
                    new_src_bp = bp_at(src_vec, src_p)
                    new_h_bp = bp_at(src_vec, hp)
                    if new_src_bp + 1e-9 >= src_bp and new_h_bp + 1e-9 >= written_h_bp:
                        kept += 1
                        src_two.append((
                            PARTS[p], dest[0] / 2, src_m, src_p, helper, written_h, hp,
                            after, src_bp, new_src_bp, written_h_bp, new_h_bp,
                        ))
        print(
            f"{PARTS[p]} dest {dest[0] / 2:g} {midi_name(src_m)}->{midi_name(dst_m)} "
            f"src_two_hits={hits} bp_kept={kept}"
        )
    print(f"two-part source hits {src_two_any} BP-kept {len(src_two)}")
    for row in src_two[:12]:
        part, beat, src_m, src_p, helper, written_h, hp, after, src_bp, new_src, h_old, h_new = row
        print(
            f"  {part} beat {beat:g} src {midi_name(src_m)}->{midi_name(src_p)} "
            f"helper {PARTS[helper]} {midi_name(written_h)}->{midi_name(hp)} "
            f"leaps {leaps}->{after} srcBP {src_bp:.3f}->{new_src:.3f} "
            f"helperBP {h_old:.3f}->{h_new:.3f}"
        )

    print("--- dest hold plus following same-part rewrite, BP kept ---")
    hold_chain = []
    hold_chain_any = 0
    for p, i, src, dest in remaining:
        if i + 2 >= len(voices[p]):
            continue
        nxt = voices[p][i + 2]
        src_m, dst_m, next_m = int(src[2]), int(dest[2]), int(nxt[2])
        if is_bass_octave(p, src_m, dst_m) and dest_sung(dest[0]) is not None and abs(dst_m - dest_sung(dest[0])) <= 1.5:
            print(f"{PARTS[p]} dest {dest[0] / 2:g} skip Bass octave pyin match")
            continue
        if p == BASS and bass_pyin_match(p, dst_m, dest_sung(dest[0])):
            print(f"{PARTS[p]} dest {dest[0] / 2:g} skip Bass dest pyin match")
            continue
        t0, t1 = beat_window(beats, dest[0])
        dest_vec = bp_mean(bp_note, bp_times, t0, t1)
        n0, n1 = beat_window(beats, nxt[0])
        next_vec = bp_mean(bp_note, bp_times, n0, n1)
        dest_bp = bp_at(dest_vec, dst_m)
        next_bp = bp_at(next_vec, next_m)
        src_on_dest = bp_at(dest_vec, src_m)
        lo, hi = RANGES[p]
        hits = 0
        kept = 0
        for next_p in range(lo, hi + 1):
            if next_p == next_m:
                continue
            ok, trial = legal_moves(voices, [(p, i + 1, src_m), (p, i + 2, next_p)])
            if not ok:
                continue
            after = weak.real_leaps(trial)
            if after >= leaps:
                continue
            hits += 1
            hold_chain_any += 1
            new_next_bp = bp_at(next_vec, next_p)
            if src_on_dest + 1e-9 >= dest_bp and new_next_bp + 1e-9 >= next_bp:
                kept += 1
                hold_chain.append((
                    PARTS[p], dest[0] / 2, dst_m, src_m, next_m, next_p, after,
                    dest_bp, src_on_dest, next_bp, new_next_bp,
                ))
        print(
            f"{PARTS[p]} dest {dest[0] / 2:g} hold+next hits={hits} bp_kept={kept} "
            f"srcOnDestBP {src_on_dest:.3f} destBP {dest_bp:.3f}"
        )
    print(f"hold+next hits {hold_chain_any} BP-kept {len(hold_chain)}")
    for row in hold_chain[:12]:
        part, beat, dst_m, src_m, next_m, next_p, after, dest_bp, src_bp, next_bp, new_next = row
        print(
            f"  {part} beat {beat:g} dest {midi_name(dst_m)}->{midi_name(src_m)} "
            f"next {midi_name(next_m)}->{midi_name(next_p)} leaps {leaps}->{after} "
            f"destBP {dest_bp:.3f}->{src_bp:.3f} nextBP {next_bp:.3f}->{new_next:.3f}"
        )

    print("--- three consecutive same-part notes, BP kept ---")
    triple = []
    triple_any = 0
    for p, i, src, dest in remaining:
        notes = voices[p]
        ids = []
        pitches = []
        if i > 0:
            ids.append(i - 1)
        ids.extend([i, i + 1])
        if i + 2 < len(notes):
            ids.append(i + 2)
        # Use source, dest, next when present; otherwise prev, source, dest.
        window = [i, i + 1]
        if i + 2 < len(notes):
            window.append(i + 2)
        elif i > 0:
            window = [i - 1, i, i + 1]
        if len(window) < 3:
            print(f"{PARTS[p]} dest {dest[0] / 2:g} no triple window")
            continue
        lo, hi = RANGES[p]
        written = [int(notes[j][2]) for j in window]
        vecs = []
        old_bps = []
        for j in window:
            t0, t1 = beat_window(beats, notes[j][0])
            vec = bp_mean(bp_note, bp_times, t0, t1)
            vecs.append(vec)
            old_bps.append(bp_at(vec, notes[j][2]))
        # Candidate pitches: written, and within a fifth of written or of the leap pair.
        cands = []
        for j, w in zip(window, written):
            opts = {w}
            for base in (w, int(src[2]), int(dest[2])):
                for d in range(-7, 8):
                    pitch = base + d
                    if lo <= pitch <= hi:
                        opts.add(pitch)
            cands.append(sorted(opts))
        hits = 0
        kept = 0
        src_m, dst_m = int(src[2]), int(dest[2])
        skip_octave = is_bass_octave(p, src_m, dst_m) and dest_sung(dest[0]) is not None and abs(dst_m - dest_sung(dest[0])) <= 1.5
        for a in cands[0]:
            for b in cands[1]:
                for c in cands[2]:
                    news = (a, b, c)
                    if news == tuple(written):
                        continue
                    moves = [(p, window[k], news[k]) for k in range(3) if news[k] != written[k]]
                    if not moves:
                        continue
                    if skip_octave:
                        continue
                    blocked = False
                    for k, j in enumerate(window):
                        if news[k] == written[k]:
                            continue
                        if p == BASS and bass_pyin_match(p, written[k], dest_sung(notes[j][0])):
                            blocked = True
                    if blocked:
                        continue
                    ok, trial = legal_moves(voices, moves)
                    if not ok:
                        continue
                    after = weak.real_leaps(trial)
                    if after >= leaps:
                        continue
                    hits += 1
                    triple_any += 1
                    keep = True
                    for k in range(3):
                        if bp_at(vecs[k], news[k]) + 1e-9 < old_bps[k]:
                            keep = False
                    if keep:
                        kept += 1
                        triple.append((PARTS[p], dest[0] / 2, written, news, after, old_bps))
        print(
            f"{PARTS[p]} dest {dest[0] / 2:g} triple_hits={hits} bp_kept={kept} "
            f"window={[midi_name(w) for w in written]}"
        )
        if kept:
            for row in triple[-kept:]:
                print("  KEEP", row)
    print(f"triple hits {triple_any} BP-kept {len(triple)}")

    print("--- dest rewrite plus two helpers, dest within a fifth of source, BP kept ---")
    two_help = []
    two_help_any = 0
    for p, i, src, dest in remaining:
        src_m, dst_m = int(src[2]), int(dest[2])
        if dest[1] != 1:
            print(f"{PARTS[p]} dest {dest[0] / 2:g} dest dur {dest[1]} skip two-helper")
            continue
        if is_bass_octave(p, src_m, dst_m) and dest_sung(dest[0]) is not None and abs(dst_m - dest_sung(dest[0])) <= 1.5:
            print(f"{PARTS[p]} dest {dest[0] / 2:g} skip Bass octave pyin match")
            continue
        if p == BASS and bass_pyin_match(p, dst_m, dest_sung(dest[0])):
            print(f"{PARTS[p]} dest {dest[0] / 2:g} skip Bass dest pyin match")
            continue
        lo, hi = RANGES[p]
        now = sounding(voices, dest[0])
        t0, t1 = beat_window(beats, dest[0])
        dest_vec = bp_mean(bp_note, bp_times, t0, t1)
        dest_bp = bp_at(dest_vec, dst_m)
        helpers = []
        for helper in range(4):
            if helper == p or now[helper] is None:
                continue
            h_idx, h_note = find_note(voices, helper, dest[0])
            if h_idx is None:
                continue
            written_h = int(h_note[2])
            if helper == BASS and bass_pyin_match(helper, written_h, dest_sung(h_note[0])):
                continue
            helpers.append((helper, h_idx, written_h, bp_at(dest_vec, written_h)))
        hits = 0
        kept = 0
        dest_cands = [pitch for pitch in range(lo, hi + 1) if pitch != dst_m and abs(pitch - src_m) < 8]
        # Keep helper search on in-range pitches whose dest-beat BP does not fall.
        helper_opts = []
        for helper, h_idx, written_h, written_h_bp in helpers:
            opts = [written_h]
            hlo, hhi = RANGES[helper]
            for hp in range(hlo, hhi + 1):
                if hp == written_h:
                    continue
                if bp_at(dest_vec, hp) + 1e-9 >= written_h_bp:
                    opts.append(hp)
            helper_opts.append((helper, h_idx, written_h, written_h_bp, opts))
        if len(helper_opts) < 2:
            print(f"{PARTS[p]} dest {dest[0] / 2:g} fewer than two movable helpers")
            continue
        for dest_p in dest_cands:
            if bp_at(dest_vec, dest_p) + 1e-9 < dest_bp:
                continue
            for i1 in range(len(helper_opts)):
                for i2 in range(i1 + 1, len(helper_opts)):
                    h1, idx1, w1, bp1, opts1 = helper_opts[i1]
                    h2, idx2, w2, bp2, opts2 = helper_opts[i2]
                    for p1 in opts1:
                        for p2 in opts2:
                            if p1 == w1 and p2 == w2:
                                continue
                            moves = [(p, i + 1, dest_p)]
                            if p1 != w1:
                                moves.append((h1, idx1, p1))
                            if p2 != w2:
                                moves.append((h2, idx2, p2))
                            if len(moves) < 2:
                                continue
                            ok, trial = legal_moves(voices, moves)
                            if not ok:
                                continue
                            after = weak.real_leaps(trial)
                            if after >= leaps:
                                continue
                            hits += 1
                            two_help_any += 1
                            kept += 1
                            two_help.append((
                                PARTS[p], dest[0] / 2, dst_m, dest_p, after,
                                [(PARTS[h1], w1, p1), (PARTS[h2], w2, p2)],
                            ))
        print(
            f"{PARTS[p]} dest {dest[0] / 2:g} two_helper_hits={hits} bp_kept={kept}"
        )
    print(f"two-helper hits {two_help_any} BP-kept {len(two_help)}")
    for row in two_help[:12]:
        print("  ", row)

    print("--- dest rewrite onto next, with helper, even when dest-only is legal ---")
    # join-helper requires dest-only illegal. This looks at dest-only legal joins
    # that still lose dest BP, and at helper BP-kept joins join-helper skipped.
    extra_join = []
    for p, i, src, dest in remaining:
        if dest[1] != 1 or i + 2 >= len(voices[p]):
            continue
        nxt = voices[p][i + 2]
        src_m, dst_m, next_m = int(src[2]), int(dest[2]), int(nxt[2])
        if abs(next_m - src_m) >= 8 or next_m == dst_m:
            continue
        t0, t1 = beat_window(beats, dest[0])
        dest_vec = bp_mean(bp_note, bp_times, t0, t1)
        dest_bp = bp_at(dest_vec, dst_m)
        next_bp = bp_at(dest_vec, next_m)
        dest_only = rewrite_note(voices, p, i + 1, next_m)
        dest_only_ok = note_legal(dest_only, p, i + 1)
        dest_only_after = weak.real_leaps(dest_only) if dest_only_ok else None
        print(
            f"{PARTS[p]} dest {dest[0] / 2:g} join {midi_name(dst_m)}->{midi_name(next_m)} "
            f"src_to_next {abs(next_m - src_m)} destBP {dest_bp:.3f} nextBP {next_bp:.3f} "
            f"dest_only_legal={dest_only_ok} after={dest_only_after}"
        )
        if next_bp + 1e-9 < dest_bp:
            continue
        now = sounding(voices, dest[0])
        for helper in range(4):
            if helper == p or now[helper] is None:
                continue
            h_idx, h_note = find_note(voices, helper, dest[0])
            if h_idx is None:
                continue
            written_h = int(h_note[2])
            hlo, hhi = RANGES[helper]
            written_h_bp = bp_at(dest_vec, written_h)
            for hp in range(hlo, hhi + 1):
                if hp == written_h:
                    continue
                if bp_at(dest_vec, hp) + 1e-9 < written_h_bp:
                    continue
                ok, trial = legal_moves(voices, [(p, i + 1, next_m), (helper, h_idx, hp)])
                if not ok:
                    continue
                after = weak.real_leaps(trial)
                if after >= leaps:
                    continue
                extra_join.append((
                    PARTS[p], dest[0] / 2, dst_m, next_m, PARTS[helper], written_h, hp, after,
                    dest_only_ok,
                ))
    print(f"BP-kept join-next helper fires, including dest-only legal {len(extra_join)}")
    for row in extra_join[:12]:
        print("  ", row)

    print("--- source rewrite onto dest, with helper, even when source-only is legal ---")
    extra_src = []
    for p, i, src, dest in remaining:
        if src[1] != 1:
            continue
        src_m, dst_m = int(src[2]), int(dest[2])
        t0, t1 = beat_window(beats, src[0])
        src_vec = bp_mean(bp_note, bp_times, t0, t1)
        src_bp = bp_at(src_vec, src_m)
        dest_on_src = bp_at(src_vec, dst_m)
        src_only = rewrite_note(voices, p, i, dst_m)
        src_only_ok = note_legal(src_only, p, i)
        src_only_after = weak.real_leaps(src_only) if src_only_ok else None
        print(
            f"{PARTS[p]} src {src[0] / 2:g} onto dest {midi_name(src_m)}->{midi_name(dst_m)} "
            f"srcBP {src_bp:.3f} destOnSrcBP {dest_on_src:.3f} "
            f"src_only_legal={src_only_ok} after={src_only_after}"
        )
        if dest_on_src + 1e-9 < src_bp:
            continue
        now = sounding(voices, src[0])
        for helper in range(4):
            if helper == p or now[helper] is None:
                continue
            h_idx, h_note = find_note(voices, helper, src[0])
            if h_idx is None:
                continue
            written_h = int(h_note[2])
            hlo, hhi = RANGES[helper]
            written_h_bp = bp_at(src_vec, written_h)
            for hp in range(hlo, hhi + 1):
                if hp == written_h:
                    continue
                if bp_at(src_vec, hp) + 1e-9 < written_h_bp:
                    continue
                ok, trial = legal_moves(voices, [(p, i, dst_m), (helper, h_idx, hp)])
                if not ok:
                    continue
                after = weak.real_leaps(trial)
                if after >= leaps:
                    continue
                extra_src.append((
                    PARTS[p], src[0] / 2, src_m, dst_m, PARTS[helper], written_h, hp, after,
                    src_only_ok,
                ))
    print(f"BP-kept source-onto-dest helper fires {len(extra_src)}")
    for row in extra_src[:12]:
        print("  ", row)

    print("--- any dest rewrite, dest-only illegal, one helper, dest BP kept ---")
    any_help = []
    for p, i, src, dest in remaining:
        src_m, dst_m = int(src[2]), int(dest[2])
        if is_bass_octave(p, src_m, dst_m) and dest_sung(dest[0]) is not None and abs(dst_m - dest_sung(dest[0])) <= 1.5:
            continue
        if p == BASS and bass_pyin_match(p, dst_m, dest_sung(dest[0])):
            continue
        lo, hi = RANGES[p]
        now = sounding(voices, dest[0])
        t0, t1 = beat_window(beats, dest[0])
        dest_vec = bp_mean(bp_note, bp_times, t0, t1)
        dest_bp = bp_at(dest_vec, dst_m)
        kept = 0
        hits = 0
        for dest_p in range(lo, hi + 1):
            if dest_p == dst_m:
                continue
            if bp_at(dest_vec, dest_p) + 1e-9 < dest_bp:
                continue
            dest_only = rewrite_note(voices, p, i + 1, dest_p)
            dest_only_ok = note_legal(dest_only, p, i + 1)
            dest_only_after = weak.real_leaps(dest_only) if dest_only_ok else None
            if dest_only_ok and dest_only_after is not None and dest_only_after < leaps:
                continue
            for helper in range(4):
                if helper == p or now[helper] is None:
                    continue
                h_idx, h_note = find_note(voices, helper, dest[0])
                if h_idx is None:
                    continue
                written_h = int(h_note[2])
                if helper == BASS and bass_pyin_match(helper, written_h, dest_sung(h_note[0])):
                    continue
                hlo, hhi = RANGES[helper]
                written_h_bp = bp_at(dest_vec, written_h)
                for hp in range(hlo, hhi + 1):
                    if hp == written_h:
                        continue
                    if bp_at(dest_vec, hp) + 1e-9 < written_h_bp:
                        continue
                    ok, trial = legal_moves(voices, [(p, i + 1, dest_p), (helper, h_idx, hp)])
                    if not ok:
                        continue
                    after = weak.real_leaps(trial)
                    if after >= leaps:
                        continue
                    hits += 1
                    kept += 1
                    any_help.append((
                        PARTS[p], dest[0] / 2, dst_m, dest_p, PARTS[helper], written_h, hp, after,
                    ))
        print(f"{PARTS[p]} dest {dest[0] / 2:g} any_helper_bp_kept={kept}")
    print(f"any dest+helper BP-kept {len(any_help)}")
    for row in any_help[:20]:
        print("  ", row)

    print("--- Baritone 142.5 dest-only hold, not unheard/sung-class ---")
    # dest class equals sung class, dest matches pyin, dest BP 0.440. Record only.
    for p, i, src, dest in remaining:
        if PARTS[p] == "Baritone" and dest[0] == 285:
            held = rewrite_note(voices, p, i + 1, int(src[2]))
            print(
                "hold B2->G#3 legal",
                note_legal(held, p, i + 1),
                "leaps",
                weak.real_leaps(held),
                "destBP",
                f"{bp_at(bp_mean(bp_note, bp_times, *beat_window(beats, dest[0])), dest[2]):.3f}",
                "srcOnDest",
                f"{bp_at(bp_mean(bp_note, bp_times, *beat_window(beats, dest[0])), src[2]):.3f}",
            )

    print(
        "search_counts",
        f"src_two_bp {len(src_two)}",
        f"hold_chain_bp {len(hold_chain)}",
        f"triple_bp {len(triple)}",
        f"two_help_bp {len(two_help)}",
        f"extra_join {len(extra_join)}",
        f"extra_src {len(extra_src)}",
        f"any_help {len(any_help)}",
    )


if __name__ == "__main__":
    main()
