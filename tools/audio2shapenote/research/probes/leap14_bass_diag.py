#!/usr/bin/env python3
"""List remaining real leaps on the downbeat-Bass score and search a new repair.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Does not score hymns. Score is passed-studio.json after follow_downbeat_bass.
Voices come from explain_chord_probe.voices_from_json. Pyin is loaded with
rank3_cover_probe.load_pyin and sampled on JSON beat_seconds. Listen chroma
lag is not applied. Song pyin is already MIDI. Basic Pitch is v2-cache.npz,
MIDI of bin k is 21+k. Vocal CQT is vocals.cqt.npz, bin 0 = MIDI 36.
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
BASE_MIDI = 36
SCALE = {4, 6, 8, 9, 11, 1, 3}  # E major
GATE_CLASH = 4.5
GATE_BASS = 89
GATE_CLASS = 121
LEAP14 = [
    ("Tenor", 118.0, 56, 71),
    ("Baritone", 60.5, 56, 45),
    ("Baritone", 142.5, 56, 47),
    ("Baritone", 146.0, 56, 47),
    ("Baritone", 170.0, 56, 47),
    ("Bass", 42.5, 45, 55),
    ("Bass", 72.0, 40, 52),
    ("Bass", 77.5, 52, 40),
    ("Bass", 134.0, 40, 52),
    ("Bass", 135.0, 52, 40),
    ("Bass", 158.0, 40, 52),
    ("Bass", 159.0, 52, 40),
    ("Bass", 185.5, 40, 52),
    ("Bass", 192.0, 52, 40),
]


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


def half_window(beats, slot):
    beat_i = int(slot) // 2
    if beat_i >= len(beats) - 1:
        t0 = float(beats[min(beat_i, len(beats) - 1)])
        return t0, t0 + 0.25
    t0 = float(beats[beat_i])
    t1 = float(beats[beat_i + 1])
    mid = 0.5 * (t0 + t1)
    if int(slot) % 2 == 0:
        return t0, mid
    return mid, t1


def pyin_median(midi, t0, t1):
    a = int(round(float(t0) * SR / HOP))
    b = int(round(float(t1) * SR / HOP))
    window = midi[max(0, a):max(a + 1, b)]
    window = window[np.isfinite(window)]
    if len(window) == 0:
        return None
    return float(np.median(window))


def beat_median(midi, beats, beat):
    if beat < 0 or beat >= len(beats) - 1:
        return None
    return pyin_median(midi, float(beats[beat]), float(beats[beat + 1]))


def half_median(midi, beats, slot):
    return pyin_median(midi, *half_window(beats, slot))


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


def note_legal(voices, part, idx):
    su, du, _old = voices[part][idx]
    for slot in range(su, su + du):
        if not slot_legal_trial(sounding(voices, slot)):
            return False
    return True


def notes_legal(voices, pairs):
    seen = set()
    for part, idx in pairs:
        if (part, idx) in seen:
            continue
        seen.add((part, idx))
        if not note_legal(voices, part, idx):
            return False
    return True


def is_bass_octave(part, src, dst):
    return part == BASS and {int(src), int(dst)} == {40, 52}


def bass_match(voices, beats, midi):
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


def class_cover(voices, beats, midi):
    hit = heard = 0
    for i in range(len(beats) - 1):
        sung = beat_median(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        pc = int(round(sung)) % 12
        now = sounding(voices, i * 2)
        if any(m is not None and int(m) % 12 == pc for m in now):
            hit += 1
    return hit, heard


def score_trial(voices, report, midi, beats):
    look = weak.score_voices(voices, report)
    b_hit, heard = bass_match(voices, beats, midi)
    b_cls, h_cls = class_cover(voices, beats, midi)
    return {
        "clash": look["clash"],
        "leaps": weak.real_leaps(voices),
        "bass": b_hit,
        "heard": heard,
        "cls": b_cls,
        "hcls": h_cls,
        "notes": sum(len(v) for v in voices),
    }


def song_ok(after, before_leaps):
    return (
        after["leaps"] < before_leaps
        and after["clash"] <= GATE_CLASH
        and after["bass"] >= GATE_BASS
        and after["cls"] >= GATE_CLASS
    )


def dest_away_from_heard(old, new, half):
    if half is None or int(old) == int(new):
        return False
    return abs(int(old) - half) <= 1.5 and abs(int(new) - half) > 1.5


def dest_moved_away(old, new, half):
    """A destination rewrite that moves a written pitch away from the heard half-beat."""
    if half is None or int(old) == int(new):
        return False
    return abs(int(new) - half) > abs(int(old) - half) + 1e-9


def hold_heard_dest(old, new, sung, half):
    """Holding a leap whose destination already matches pyin within 1.5."""
    if int(old) == int(new):
        return False
    if sung is not None and abs(int(old) - sung) <= 1.5:
        return True
    if half is not None and abs(int(old) - half) <= 1.5:
        return True
    return False


def bass_off_match(part, written, sung, new):
    return (
        part == BASS
        and sung is not None
        and abs(int(written) - sung) <= 1.5
        and int(new) != int(written)
    )


def cqt_loudest_midi(cqt, times, t0, t1, lo, hi):
    mask = (times >= t0) & (times < t1)
    if not np.any(mask):
        return None, 0.0
    mag = np.abs(cqt)[:, mask].mean(axis=1)
    best_m, best_v = None, -1.0
    for midi_n in range(lo, hi + 1):
        k = midi_n - BASE_MIDI
        if 0 <= k < len(mag) and float(mag[k]) > best_v:
            best_m, best_v = midi_n, float(mag[k])
    return best_m, best_v


def cqt_at(cqt, times, t0, t1, midi_n):
    mask = (times >= t0) & (times < t1)
    k = int(midi_n) - BASE_MIDI
    if not np.any(mask) or k < 0 or k >= cqt.shape[0]:
        return 0.0
    return float(np.abs(cqt)[k, mask].mean())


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


def closest_pitch(half, lo, hi):
    if half is None:
        return None
    best = None
    for midi_n in range(lo, hi + 1):
        dist = abs(midi_n - half)
        if dist <= 1.5 and (
            best is None
            or dist < abs(best - half) - 1e-12
            or (abs(dist - abs(best - half)) < 1e-12 and midi_n < best)
        ):
            best = midi_n
    return best


def collect_leaps(voices):
    rows = []
    for p, part_notes in enumerate(voices):
        for i, (src_note, dest) in enumerate(zip(part_notes, part_notes[1:])):
            gap = dest[0] - (src_note[0] + src_note[1])
            if gap > 4 or abs(int(dest[2]) - int(src_note[2])) < 8:
                continue
            rows.append((p, i, src_note, dest, gap))
    return rows


def fmt_sung(value):
    return "-" if value is None else f"{value:.2f}"


def consider(cands, kind, trial, moves, report, midi, beats, leaps, extra):
    if not notes_legal(trial, [(p, i) for p, i, _ in moves]):
        return
    after = score_trial(trial, report, midi, beats)
    if not song_ok(after, leaps):
        extra = dict(extra)
        extra["song_fail"] = after
        cands.append((kind, moves, after, extra, False))
        return
    cands.append((kind, moves, after, extra, True))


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
    bp_note, bp_times, onset = cache["note"], cache["times"], cache["onset"]
    cqt_z = np.load(SONG / "vocals.cqt.npz")
    cqt, cqt_times = np.abs(cqt_z["cqt"]), cqt_z["times"]
    notes = sum(len(v) for v in voices)
    leaps = weak.real_leaps(voices)
    before = score_trial(voices, report, midi, beats)
    print(
        f"score notes {notes} leaps {leaps} clash {before['clash']} "
        f"Bass {before['bass']}/{before['heard']} class {before['cls']}/{before['hcls']} "
        f"key {report.get('key')} bpm {report.get('bpm')} "
        f"meter {report.get('time_signature')} pickup {report.get('pickup_beats')}"
    )
    for part, beat, expect in ((2, 79.0, 57), (3, 125.0, 38), (3, 149.0, 38)):
        slot = int(round(beat * 2))
        written = next((m for su, du, m in voices[part] if su <= slot < su + du), None)
        print(
            f"promo {PARTS[part]} beat {beat:g} written "
            f"{midi_name(written)} expect {midi_name(expect)}"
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
        src_half = half_median(midi, beats, src_note[0])
        t0, t1 = beat_window(beats, dest_slot)
        s0, s1 = beat_window(beats, src_note[0])
        dest_bp_vec = bp_mean(bp_note, bp_times, t0, t1)
        src_bp_vec = bp_mean(bp_note, bp_times, s0, s1)
        dest_on_vec = bp_mean(onset, bp_times, t0, t1)
        src_on_vec = bp_mean(onset, bp_times, s0, s1)
        nxt = part_notes[i + 2] if i + 2 < len(part_notes) else None
        prev = part_notes[i - 1] if i > 0 else None
        next_leap_if_hold = False
        next_gap = None
        if nxt is not None:
            next_gap = nxt[0] - (dest[0] + dest[1])
            next_leap_if_hold = next_gap <= 4 and abs(int(nxt[2]) - int(src_note[2])) >= 8
        legal = hold_legal(voices, p, dest[0], dest[1], int(src_note[2]))
        now = sounding(voices, dest_slot)
        dest_cqt_m, dest_cqt_v = cqt_loudest_midi(cqt, cqt_times, t0, t1, *RANGES[p])
        src_cqt_m, src_cqt_v = cqt_loudest_midi(cqt, cqt_times, s0, s1, *RANGES[p])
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
            "src_half": src_half,
            "sung_pc": None if sung is None else int(round(sung)) % 12,
            "half_pc": None if half is None else int(round(half)) % 12,
            "legal": legal,
            "pyin15": sung is not None and abs(int(dest[2]) - sung) <= 1.5,
            "half15": half is not None and abs(int(dest[2]) - half) <= 1.5,
            "src_half15": src_half is not None and abs(int(src_note[2]) - src_half) <= 1.5,
            "next": nxt,
            "prev": prev,
            "next_gap": next_gap,
            "hold_creates_next_leap": next_leap_if_hold,
            "now": now,
            "dest_bp": bp_at(dest_bp_vec, dest[2]),
            "src_bp": bp_at(src_bp_vec, src_note[2]),
            "src_on_dest_bp": bp_at(dest_bp_vec, src_note[2]),
            "dest_on_src_bp": bp_at(src_bp_vec, dest[2]),
            "dest_onset": bp_at(dest_on_vec, dest[2]),
            "src_onset": bp_at(src_on_vec, src_note[2]),
            "src_on_dest_onset": bp_at(dest_on_vec, src_note[2]),
            "dest_on_src_onset": bp_at(src_on_vec, dest[2]),
            "dest_cqt_m": dest_cqt_m,
            "dest_cqt_v": dest_cqt_v,
            "src_cqt_m": src_cqt_m,
            "src_cqt_v": src_cqt_v,
            "dest_cqt": cqt_at(cqt, cqt_times, t0, t1, dest[2]),
            "src_cqt": cqt_at(cqt, cqt_times, s0, s1, src_note[2]),
            "line": neighbor_line(part_notes, i + 1),
            "src_line": neighbor_line(part_notes, i),
            "dest_bp_vec": dest_bp_vec,
            "src_bp_vec": src_bp_vec,
            "dest_on_vec": dest_on_vec,
            "src_on_vec": src_on_vec,
        })

    print(f"real leaps {len(rows)}")
    print(
        "| Part | Slot | Beat | From | To | Pyin dest | Dest half | Dest BP | "
        "Src-on-dest BP | Src BP | Dest-on-src BP |"
    )
    print("|---|---:|---:|---|---|---:|---:|---:|---:|---:|---:|")
    for r in rows:
        print(
            f"| {r['part']} | {r['slot']} | {r['beat']:.1f} | "
            f"{midi_name(r['src'])} ({r['src']}) | {midi_name(r['dst'])} ({r['dst']}) | "
            f"{fmt_sung(r['sung'])} | {fmt_sung(r['half'])} | {r['dest_bp']:.3f} | "
            f"{r['src_on_dest_bp']:.3f} | {r['src_bp']:.3f} | {r['dest_on_src_bp']:.3f} |"
        )

    print(
        "part slot beat from to dest_dur next pyin dest_half src_half "
        "dest_class sung_class half_class hold creates srcBP destBP"
    )
    for r in rows:
        nxt = r["next"]
        next_s = "-" if nxt is None else midi_name(nxt[2])
        print(
            f"{r['part']:8} {r['slot']:3} {r['beat']:6.1f} "
            f"{midi_name(r['src']):4}->{midi_name(r['dst']):4} "
            f"dur={r['dur']} next={next_s} pyin={fmt_sung(r['sung'])} "
            f"half={fmt_sung(r['half'])} src_half={fmt_sung(r['src_half'])} "
            f"dest_class={class_name(int(r['dst']) % 12)} "
            f"sung_class={class_name(r['sung_pc'])} "
            f"half_class={class_name(r['half_pc'])} "
            f"hold={yn(r['legal'])} creates={yn(r['hold_creates_next_leap'])} "
            f"srcBP={r['src_bp']:.3f} destBP={r['dest_bp']:.3f} "
            f"src_dur={r['src_dur']} src_slot={r['src_slot']} "
            f"pyin15={yn(r['pyin15'])} half15={yn(r['half15'])} "
            f"src_half15={yn(r['src_half15'])} "
            f"src_on_destBP={r['src_on_dest_bp']:.3f} "
            f"dest_on_srcBP={r['dest_on_src_bp']:.3f} "
            f"destOnset={r['dest_onset']:.3f} srcOnset={r['src_onset']:.3f} "
            f"src_on_destOnset={r['src_on_dest_onset']:.3f} "
            f"dest_on_srcOnset={r['dest_on_src_onset']:.3f} "
            f"destCQT={midi_name(r['dest_cqt_m'])}:{r['dest_cqt_v']:.4f} "
            f"writtenCQT={r['dest_cqt']:.4f} "
            f"srcCQT={midi_name(r['src_cqt_m'])}:{r['src_cqt_v']:.4f} "
            f"chord={chord_str(r['now'])} line={r['line']}"
        )

    got = [(r["part"], r["beat"], r["src"], r["dst"]) for r in rows]
    print("LEAP14", LEAP14)
    print("GOT", got)
    print("unchanged", got == LEAP14)
    print("added", [g for g in got if g not in LEAP14])
    print("removed", [o for o in LEAP14 if o not in got])

    n = len(rows)
    parts = {name: sum(r["part"] == name for r in rows) for name in PARTS}
    print(
        "counts",
        f"tenor {parts['Tenor']}",
        f"lead {parts['Lead']}",
        f"baritone {parts['Baritone']}",
        f"bass {parts['Bass']}",
        f"half15 {sum(r['half15'] for r in rows)}/{n}",
        f"pyin15 {sum(r['pyin15'] for r in rows)}/{n}",
        f"hold {sum(r['legal'] for r in rows)}/{n}",
        f"creates_next {sum(r['hold_creates_next_leap'] for r in rows)}/{n}",
    )

    keepers = []
    rejected_song = []

    def record(kind, moves, extra, trial=None):
        trial = rewrite_many(voices, moves) if trial is None else trial
        if not notes_legal(trial, [(p, i) for p, i, _n in moves]):
            return
        after = score_trial(trial, report, midi, beats)
        item = (kind, moves, after, extra)
        if song_ok(after, leaps):
            keepers.append(item)
            print(
                f"  KEEP-SONG {kind} moves={[(PARTS[p], i, midi_name(n)) for p, i, n in moves]} "
                f"leaps {leaps}->{after['leaps']} clash {after['clash']} "
                f"Bass {after['bass']}/{after['heard']} class {after['cls']}/{after['hcls']} "
                f"{extra}"
            )
        elif after["leaps"] < leaps:
            rejected_song.append(item)

    print("--- dest rewrite toward dest-half heard pitch ---")
    dest_toward = 0
    dest_toward_keepbp = 0
    for r in rows:
        if r["half"] is None:
            print(f"{r['part']} slot {r['slot']} dest-half silent")
            continue
        p = r["part_i"]
        lo, hi = RANGES[p]
        hits = []
        for pitch in range(lo, hi + 1):
            if pitch == r["dst"]:
                continue
            if dest_moved_away(r["dst"], pitch, r["half"]):
                continue
            if dest_away_from_heard(r["dst"], pitch, r["half"]):
                continue
            if hold_heard_dest(r["dst"], pitch, r["sung"], r["half"]) and pitch == r["src"]:
                continue
            if is_bass_octave(p, r["src"], r["dst"]) and r["half15"]:
                continue
            if bass_off_match(p, r["dst"], r["sung"], pitch):
                continue
            trial = rewrite_note(voices, p, r["idx"], pitch)
            if not note_legal(trial, p, r["idx"]):
                continue
            after_leaps = weak.real_leaps(trial)
            if after_leaps >= leaps:
                continue
            bp = bp_at(r["dest_bp_vec"], pitch)
            hits.append((after_leaps, pitch, bp))
            dest_toward += 1
            if bp + 1e-9 >= r["dest_bp"]:
                dest_toward_keepbp += 1
            record(
                "dest-toward-half",
                [(p, r["idx"], pitch)],
                {
                    "part": r["part"],
                    "beat": r["beat"],
                    "from": r["dst"],
                    "to": pitch,
                    "half": r["half"],
                    "bp": bp,
                    "oldbp": r["dest_bp"],
                },
                trial,
            )
        hits.sort()
        print(
            f"{r['part']} slot {r['slot']} dest {midi_name(r['dst'])} "
            f"half {fmt_sung(r['half'])} half15={yn(r['half15'])} toward_hits={len(hits)}"
        )
        for after_leaps, pitch, bp in hits[:8]:
            print(
                f"  dest {midi_name(r['dst'])}->{midi_name(pitch)} "
                f"leaps {leaps}->{after_leaps} BP {bp:.3f}/{r['dest_bp']:.3f} "
                f"dist {abs(r['dst'] - r['half']):.2f}->{abs(pitch - r['half']):.2f}"
            )
    print(f"dest_toward_hits {dest_toward} dest_toward_keepbp {dest_toward_keepbp}")

    print("--- source rewrite toward source-half heard pitch ---")
    src_toward = 0
    src_toward_keepbp = 0
    for r in rows:
        if r["src_half"] is None:
            print(f"{r['part']} slot {r['slot']} src-half silent")
            continue
        p = r["part_i"]
        lo, hi = RANGES[p]
        hits = []
        for pitch in range(lo, hi + 1):
            if pitch == r["src"]:
                continue
            if abs(pitch - r["src_half"]) > abs(r["src"] - r["src_half"]) + 1e-9:
                continue
            if bass_off_match(p, r["src"], r["src_sung"], pitch):
                continue
            if is_bass_octave(p, r["src"], r["dst"]) and r["half15"]:
                continue
            trial = rewrite_note(voices, p, r["src_idx"], pitch)
            if not note_legal(trial, p, r["src_idx"]):
                continue
            after_leaps = weak.real_leaps(trial)
            if after_leaps >= leaps:
                continue
            bp = bp_at(r["src_bp_vec"], pitch)
            hits.append((after_leaps, pitch, bp))
            src_toward += 1
            if bp + 1e-9 >= r["src_bp"]:
                src_toward_keepbp += 1
            record(
                "src-toward-half",
                [(p, r["src_idx"], pitch)],
                {
                    "part": r["part"],
                    "beat": r["beat"],
                    "from": r["src"],
                    "to": pitch,
                    "src_half": r["src_half"],
                    "bp": bp,
                    "oldbp": r["src_bp"],
                },
                trial,
            )
        hits.sort()
        print(
            f"{r['part']} slot {r['slot']} src {midi_name(r['src'])} "
            f"src_half {fmt_sung(r['src_half'])} toward_hits={len(hits)}"
        )
        for after_leaps, pitch, bp in hits[:8]:
            print(
                f"  src {midi_name(r['src'])}->{midi_name(pitch)} "
                f"leaps {leaps}->{after_leaps} BP {bp:.3f}/{r['src_bp']:.3f}"
            )
    print(f"src_toward_hits {src_toward} src_toward_keepbp {src_toward_keepbp}")

    print("--- dest rewrite onto dest-half CQT loudest in-range pitch ---")
    cqt_dest = 0
    for r in rows:
        p = r["part_i"]
        target = r["dest_cqt_m"]
        if target is None or target == r["dst"]:
            print(
                f"{r['part']} slot {r['slot']} destCQT {midi_name(target)} "
                f"already written or silent"
            )
            continue
        if r["half"] is not None and dest_moved_away(r["dst"], target, r["half"]):
            print(
                f"{r['part']} slot {r['slot']} destCQT {midi_name(target)} "
                f"moves dest away from half {fmt_sung(r['half'])}"
            )
            continue
        if hold_heard_dest(r["dst"], target, r["sung"], r["half"]) and target == r["src"]:
            print(f"{r['part']} slot {r['slot']} destCQT hold of heard dest skipped")
            continue
        if is_bass_octave(p, r["src"], r["dst"]) and r["half15"]:
            continue
        if bass_off_match(p, r["dst"], r["sung"], target):
            continue
        trial = rewrite_note(voices, p, r["idx"], target)
        legal = note_legal(trial, p, r["idx"])
        after_leaps = weak.real_leaps(trial) if legal else None
        bp = bp_at(r["dest_bp_vec"], target)
        print(
            f"{r['part']} slot {r['slot']} dest {midi_name(r['dst'])}->"
            f"{midi_name(target)} legal={yn(legal)} after={after_leaps} "
            f"BP {bp:.3f}/{r['dest_bp']:.3f}"
        )
        if legal and after_leaps is not None and after_leaps < leaps:
            cqt_dest += 1
            record(
                "dest-cqt-loudest",
                [(p, r["idx"], target)],
                {"part": r["part"], "beat": r["beat"], "to": target, "bp": bp},
                trial,
            )
    print(f"cqt_dest_leap_drops {cqt_dest}")

    print("--- source rewrite onto source-beat CQT loudest in-range pitch ---")
    cqt_src = 0
    for r in rows:
        p = r["part_i"]
        target = r["src_cqt_m"]
        if target is None or target == r["src"]:
            print(
                f"{r['part']} slot {r['slot']} srcCQT {midi_name(target)} "
                f"already written or silent"
            )
            continue
        if r["src_half"] is not None and abs(target - r["src_half"]) > abs(r["src"] - r["src_half"]) + 1e-9:
            print(
                f"{r['part']} slot {r['slot']} srcCQT {midi_name(target)} "
                f"moves src away from src_half {fmt_sung(r['src_half'])}"
            )
            continue
        if bass_off_match(p, r["src"], r["src_sung"], target):
            continue
        trial = rewrite_note(voices, p, r["src_idx"], target)
        legal = note_legal(trial, p, r["src_idx"])
        after_leaps = weak.real_leaps(trial) if legal else None
        bp = bp_at(r["src_bp_vec"], target)
        print(
            f"{r['part']} slot {r['slot']} src {midi_name(r['src'])}->"
            f"{midi_name(target)} legal={yn(legal)} after={after_leaps} "
            f"BP {bp:.3f}/{r['src_bp']:.3f}"
        )
        if legal and after_leaps is not None and after_leaps < leaps:
            cqt_src += 1
            record(
                "src-cqt-loudest",
                [(p, r["src_idx"], target)],
                {"part": r["part"], "beat": r["beat"], "to": target, "bp": bp},
                trial,
            )
    print(f"cqt_src_leap_drops {cqt_src}")

    print("--- dest rewrite gated on dest-beat onset not falling ---")
    onset_dest = 0
    onset_dest_keep = 0
    for r in rows:
        p = r["part_i"]
        lo, hi = RANGES[p]
        hits = []
        for pitch in range(lo, hi + 1):
            if pitch == r["dst"]:
                continue
            if r["half"] is not None and dest_moved_away(r["dst"], pitch, r["half"]):
                continue
            if hold_heard_dest(r["dst"], pitch, r["sung"], r["half"]) and pitch == r["src"]:
                continue
            on = bp_at(r["dest_on_vec"], pitch)
            if on + 1e-9 < r["dest_onset"]:
                continue
            trial = rewrite_note(voices, p, r["idx"], pitch)
            if not note_legal(trial, p, r["idx"]):
                continue
            after_leaps = weak.real_leaps(trial)
            if after_leaps >= leaps:
                continue
            hits.append((after_leaps, pitch, on, bp_at(r["dest_bp_vec"], pitch)))
            onset_dest += 1
            if bp_at(r["dest_bp_vec"], pitch) + 1e-9 >= r["dest_bp"]:
                onset_dest_keep += 1
            record(
                "dest-onset",
                [(p, r["idx"], pitch)],
                {"part": r["part"], "beat": r["beat"], "to": pitch, "onset": on},
                trial,
            )
        print(
            f"{r['part']} slot {r['slot']} onset_dest_hits={len(hits)} "
            f"writtenOnset {r['dest_onset']:.3f}"
        )
        for after_leaps, pitch, on, bp in hits[:6]:
            print(
                f"  dest {midi_name(r['dst'])}->{midi_name(pitch)} "
                f"leaps {leaps}->{after_leaps} onset {on:.3f} BP {bp:.3f}"
            )
    print(f"onset_dest_hits {onset_dest} onset_dest_keepbp {onset_dest_keep}")

    print("--- source rewrite gated on source-beat onset not falling ---")
    onset_src = 0
    for r in rows:
        p = r["part_i"]
        lo, hi = RANGES[p]
        hits = []
        for pitch in range(lo, hi + 1):
            if pitch == r["src"]:
                continue
            on = bp_at(r["src_on_vec"], pitch)
            if on + 1e-9 < r["src_onset"]:
                continue
            trial = rewrite_note(voices, p, r["src_idx"], pitch)
            if not note_legal(trial, p, r["src_idx"]):
                continue
            after_leaps = weak.real_leaps(trial)
            if after_leaps >= leaps:
                continue
            hits.append((after_leaps, pitch, on, bp_at(r["src_bp_vec"], pitch)))
            onset_src += 1
            record(
                "src-onset",
                [(p, r["src_idx"], pitch)],
                {"part": r["part"], "beat": r["beat"], "to": pitch, "onset": on},
                trial,
            )
        print(
            f"{r['part']} slot {r['slot']} onset_src_hits={len(hits)} "
            f"writtenOnset {r['src_onset']:.3f}"
        )
        for after_leaps, pitch, on, bp in hits[:6]:
            print(
                f"  src {midi_name(r['src'])}->{midi_name(pitch)} "
                f"leaps {leaps}->{after_leaps} onset {on:.3f} BP {bp:.3f}"
            )
    print(f"onset_src_hits {onset_src}")

    print("--- helper dest rewrite that moves dest toward dest-half ---")
    helper_toward = 0
    helper_toward_bp = 0
    for r in rows:
        if r["half"] is None:
            continue
        p = r["part_i"]
        lo, hi = RANGES[p]
        now = sounding(voices, r["slot"])
        hits = []
        for dest_p in range(lo, hi + 1):
            if dest_p == r["dst"]:
                continue
            if dest_moved_away(r["dst"], dest_p, r["half"]):
                continue
            if hold_heard_dest(r["dst"], dest_p, r["sung"], r["half"]) and dest_p == r["src"]:
                continue
            dest_only = rewrite_note(voices, p, r["idx"], dest_p)
            dest_only_ok = note_legal(dest_only, p, r["idx"])
            dest_only_after = weak.real_leaps(dest_only) if dest_only_ok else None
            if dest_only_ok and dest_only_after is not None and dest_only_after < leaps:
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
                    trial = rewrite_many(
                        voices, [(p, r["idx"], dest_p), (helper, h_idx, hp)]
                    )
                    if not notes_legal(trial, [(p, r["idx"]), (helper, h_idx)]):
                        continue
                    after_leaps = weak.real_leaps(trial)
                    if after_leaps >= leaps:
                        continue
                    dest_bp = bp_at(r["dest_bp_vec"], dest_p)
                    helper_bp = bp_at(r["dest_bp_vec"], hp)
                    hits.append((after_leaps, dest_p, helper, hp, dest_bp, helper_bp, written_h_bp))
                    helper_toward += 1
                    if dest_bp + 1e-9 >= r["dest_bp"] and helper_bp + 1e-9 >= written_h_bp:
                        helper_toward_bp += 1
                    record(
                        "helper-dest-toward-half",
                        [(p, r["idx"], dest_p), (helper, h_idx, hp)],
                        {
                            "part": r["part"],
                            "beat": r["beat"],
                            "dest_to": dest_p,
                            "helper": PARTS[helper],
                            "helper_to": hp,
                            "dest_bp": dest_bp,
                            "helper_bp": helper_bp,
                        },
                        trial,
                    )
        hits.sort()
        print(f"{r['part']} slot {r['slot']} helper_toward_hits={len(hits)}")
        for after_leaps, dest_p, helper, hp, dest_bp, helper_bp, written_h_bp in hits[:6]:
            print(
                f"  dest {midi_name(r['dst'])}->{midi_name(dest_p)} "
                f"helper {PARTS[helper]}->{midi_name(hp)} leaps {leaps}->{after_leaps} "
                f"destBP {dest_bp:.3f}/{r['dest_bp']:.3f} helperBP {written_h_bp:.3f}->{helper_bp:.3f}"
            )
    print(f"helper_toward_hits {helper_toward} helper_toward_bp {helper_toward_bp}")

    print("--- prev+source rewrite, dest half already matches dest ---")
    prev_src = 0
    prev_src_bp = 0
    for r in rows:
        if r["prev"] is None:
            continue
        if r["half"] is None or abs(r["dst"] - r["half"]) > 1.5:
            print(
                f"{r['part']} slot {r['slot']} dest does not match dest-half; skip prev+source"
            )
            continue
        p = r["part_i"]
        lo, hi = RANGES[p]
        prev = r["prev"]
        prev_idx = r["src_idx"] - 1
        t_prev = beat_window(beats, prev[0])
        prev_vec = bp_mean(bp_note, bp_times, *t_prev)
        prev_bp0 = bp_at(prev_vec, prev[2])
        hits = []
        for prev_p in range(lo, hi + 1):
            for src_p in range(lo, hi + 1):
                if prev_p == int(prev[2]) and src_p == r["src"]:
                    continue
                if abs(src_p - r["dst"]) >= 8:
                    continue
                if prev_p != int(prev[2]) and abs(prev_p - src_p) >= 8:
                    continue
                trial = rewrite_many(
                    voices, [(p, prev_idx, prev_p), (p, r["src_idx"], src_p)]
                )
                if not notes_legal(trial, [(p, prev_idx), (p, r["src_idx"])]):
                    continue
                after_leaps = weak.real_leaps(trial)
                if after_leaps >= leaps:
                    continue
                prev_bp1 = bp_at(prev_vec, prev_p)
                src_bp1 = bp_at(r["src_bp_vec"], src_p)
                hits.append((after_leaps, prev_p, src_p, prev_bp1, src_bp1))
                prev_src += 1
                if prev_bp1 + 1e-9 >= prev_bp0 and src_bp1 + 1e-9 >= r["src_bp"]:
                    prev_src_bp += 1
                    record(
                        "prev-source",
                        [(p, prev_idx, prev_p), (p, r["src_idx"], src_p)],
                        {
                            "part": r["part"],
                            "beat": r["beat"],
                            "prev": int(prev[2]),
                            "prev_to": prev_p,
                            "src": r["src"],
                            "src_to": src_p,
                            "prev_bp": (prev_bp0, prev_bp1),
                            "src_bp": (r["src_bp"], src_bp1),
                            "half": r["half"],
                        },
                        trial,
                    )
        hits.sort()
        print(
            f"{r['part']} slot {r['slot']} prev+src hits={len(hits)} "
            f"bp_kept={sum(1 for h in hits if h[3] + 1e-9 >= prev_bp0 and h[4] + 1e-9 >= r['src_bp'])}"
        )
        kept = [h for h in hits if h[3] + 1e-9 >= prev_bp0 and h[4] + 1e-9 >= r["src_bp"]]
        show = kept[:6] if kept else hits[:4]
        for after_leaps, prev_p, src_p, prev_bp1, src_bp1 in show:
            print(
                f"  prev {midi_name(prev[2])}->{midi_name(prev_p)} "
                f"src {midi_name(r['src'])}->{midi_name(src_p)} "
                f"leaps {leaps}->{after_leaps} prevBP {prev_bp0:.3f}->{prev_bp1:.3f} "
                f"srcBP {r['src_bp']:.3f}->{src_bp1:.3f}"
            )
    print(f"prev_src_hits {prev_src} prev_src_bp {prev_src_bp}")

    print("--- dest+next chain, dest moves toward dest-half ---")
    chain_toward = 0
    chain_toward_bp = 0
    for r in rows:
        if r["next"] is None or r["half"] is None:
            continue
        p = r["part_i"]
        lo, hi = RANGES[p]
        nxt = r["next"]
        nxt_idx = r["idx"] + 1
        next_vec = bp_mean(bp_note, bp_times, *beat_window(beats, nxt[0]))
        next_bp0 = bp_at(next_vec, nxt[2])
        hits = []
        dest_cands = []
        for pitch in range(lo, hi + 1):
            if pitch == r["dst"]:
                continue
            if dest_moved_away(r["dst"], pitch, r["half"]):
                continue
            dest_cands.append(pitch)
        next_cands = set(range(max(lo, int(nxt[2]) - 7), min(hi, int(nxt[2]) + 7) + 1))
        next_cands.add(int(nxt[2]))
        for dest_p in dest_cands:
            dest_only = rewrite_note(voices, p, r["idx"], dest_p)
            dest_only_ok = note_legal(dest_only, p, r["idx"])
            dest_only_after = weak.real_leaps(dest_only) if dest_only_ok else None
            if dest_only_ok and dest_only_after is not None and dest_only_after < leaps:
                continue
            for next_p in sorted(next_cands):
                trial = rewrite_many(
                    voices, [(p, r["idx"], dest_p), (p, nxt_idx, next_p)]
                )
                if not notes_legal(trial, [(p, r["idx"]), (p, nxt_idx)]):
                    continue
                after_leaps = weak.real_leaps(trial)
                if after_leaps >= leaps:
                    continue
                dest_bp = bp_at(r["dest_bp_vec"], dest_p)
                next_bp = bp_at(next_vec, next_p)
                hits.append((after_leaps, dest_p, next_p, dest_bp, next_bp))
                chain_toward += 1
                if dest_bp + 1e-9 >= r["dest_bp"] and next_bp + 1e-9 >= next_bp0:
                    chain_toward_bp += 1
                    record(
                        "chain-toward-half",
                        [(p, r["idx"], dest_p), (p, nxt_idx, next_p)],
                        {
                            "part": r["part"],
                            "beat": r["beat"],
                            "dest_to": dest_p,
                            "next_to": next_p,
                        },
                        trial,
                    )
        print(f"{r['part']} slot {r['slot']} chain_toward_hits={len(hits)}")
        hits.sort()
        for after_leaps, dest_p, next_p, dest_bp, next_bp in hits[:5]:
            print(
                f"  dest {midi_name(r['dst'])}->{midi_name(dest_p)} "
                f"next {midi_name(nxt[2])}->{midi_name(next_p)} "
                f"leaps {leaps}->{after_leaps} destBP {dest_bp:.3f} nextBP {next_bp:.3f}"
            )
    print(f"chain_toward_hits {chain_toward} chain_toward_bp {chain_toward_bp}")

    print("--- remaining one-slot dest/source BP-kept rewrites that drop leaps ---")
    dest_bp_keep = []
    src_bp_keep = []
    dest_any = 0
    src_any = 0
    for r in rows:
        p = r["part_i"]
        lo, hi = RANGES[p]
        dest_alts = []
        src_alts = []
        for pitch in range(lo, hi + 1):
            if pitch != r["dst"]:
                trial = rewrite_note(voices, p, r["idx"], pitch)
                if note_legal(trial, p, r["idx"]):
                    after_leaps = weak.real_leaps(trial)
                    if after_leaps < leaps:
                        dest_any += 1
                        dest_alts.append((after_leaps, pitch, bp_at(r["dest_bp_vec"], pitch)))
                        if bp_at(r["dest_bp_vec"], pitch) + 1e-9 >= r["dest_bp"]:
                            dest_bp_keep.append((r, pitch, after_leaps))
            if pitch != r["src"]:
                trial = rewrite_note(voices, p, r["src_idx"], pitch)
                if note_legal(trial, p, r["src_idx"]):
                    after_leaps = weak.real_leaps(trial)
                    if after_leaps < leaps:
                        src_any += 1
                        src_alts.append((after_leaps, pitch, bp_at(r["src_bp_vec"], pitch)))
                        if bp_at(r["src_bp_vec"], pitch) + 1e-9 >= r["src_bp"]:
                            src_bp_keep.append((r, pitch, after_leaps))
        dest_alts.sort()
        src_alts.sort()
        print(
            f"{r['part']} slot {r['slot']} {midi_name(r['src'])}->{midi_name(r['dst'])} "
            f"dest_alts={len(dest_alts)} src_alts={len(src_alts)}"
        )
        if dest_alts:
            print(
                "  dest "
                + ", ".join(
                    f"{midi_name(pitch)} leaps {after} BP {bp:.3f}"
                    + (" KEEPBP" if bp + 1e-9 >= r["dest_bp"] else "")
                    + (
                        " AWAY"
                        if r["half"] is not None and dest_moved_away(r["dst"], pitch, r["half"])
                        else ""
                    )
                    for after, pitch, bp in dest_alts[:8]
                )
            )
        if src_alts:
            print(
                "  src "
                + ", ".join(
                    f"{midi_name(pitch)} leaps {after} BP {bp:.3f}"
                    + (" KEEPBP" if bp + 1e-9 >= r["src_bp"] else "")
                    for after, pitch, bp in src_alts[:8]
                )
            )
    print(f"one-slot dest drops {dest_any} dest BP-kept {len(dest_bp_keep)}")
    print(f"one-slot src drops {src_any} src BP-kept {len(src_bp_keep)}")

    print("--- source half already matches destination; rewrite source, and previous onto its half ---")
    trial_voices = voices
    fires = []
    changed = True
    while changed:
        changed = False
        before_leaps = weak.real_leaps(trial_voices)
        best = None
        for p, notes in enumerate(trial_voices):
            lo, hi = RANGES[p]
            for i, (src, dest) in enumerate(zip(notes, notes[1:])):
                gap = dest[0] - (src[0] + src[1])
                src_m, dst_m = int(src[2]), int(dest[2])
                if gap > 4 or abs(dst_m - src_m) < 8:
                    continue
                src_half = half_median(midi, beats, src[0])
                dest_half = half_median(midi, beats, dest[0])
                if src_half is None or abs(dst_m - src_half) > 1.5:
                    continue
                if dest_half is None or abs(dst_m - dest_half) > 1.5:
                    continue
                trial = rewrite_note(trial_voices, p, i, dst_m)
                moves = [(p, i, src_m, dst_m)]
                prev_half = None
                prev_p = None
                if i > 0:
                    prev = notes[i - 1]
                    prev_gap = src[0] - (prev[0] + prev[1])
                    if prev_gap <= 4 and abs(dst_m - int(prev[2])) >= 8:
                        prev_half = half_median(midi, beats, prev[0])
                        prev_p = closest_pitch(prev_half, lo, hi)
                        print(
                            f"  cand {PARTS[p]} dest {dest[0] / 2:g} "
                            f"src_half {src_half:.2f} dest_half {dest_half:.2f} "
                            f"prev {midi_name(prev[2])} prev_half {fmt_sung(prev_half)} "
                            f"prev_target {midi_name(prev_p)}"
                        )
                        if prev_p is None or prev_p == int(prev[2]):
                            print("    skip: previous half has no rewrite target")
                            continue
                        if abs(dst_m - prev_p) >= 8:
                            print("    skip: previous target still leaps into destination")
                            continue
                        trial = rewrite_note(trial, p, i - 1, prev_p)
                        moves.append((p, i - 1, int(prev[2]), prev_p))
                ok = all(note_legal(trial, part, idx) for part, idx, _old, _new in moves)
                after = score_trial(trial, report, midi, beats) if ok else None
                print(
                    f"    legal={yn(ok)} leaps {before_leaps}->"
                    f"{None if after is None else after['leaps']} "
                    f"moves {[(PARTS[part], midi_name(old) + '->' + midi_name(new)) for part, _idx, old, new in moves]}"
                )
                if not ok or after is None or after["leaps"] >= before_leaps:
                    continue
                if not song_ok(after, before_leaps):
                    print("    skip song gates")
                    continue
                key = (before_leaps - after["leaps"], -dest[0], -p)
                if best is None or key > best[0]:
                    best = (key, trial, moves, dest[0] / 2, PARTS[p], after, src_half, dest_half, prev_half)
        if best is not None:
            trial_voices = best[1]
            fires.append(best)
            changed = True
            print(
                f"FIRE {best[4]} {best[3]:g} "
                f"{[(PARTS[part], midi_name(old) + '->' + midi_name(new)) for part, _idx, old, new in best[2]]} "
                f"leaps {best[5]['leaps']} clash {best[5]['clash']} "
                f"Bass {best[5]['bass']}/{best[5]['heard']} class {best[5]['cls']}/{best[5]['hcls']}"
            )
    after_rule = score_trial(trial_voices, report, midi, beats)
    print(
        f"heard-source fires {len(fires)} after leaps {after_rule['leaps']} "
        f"clash {after_rule['clash']} Bass {after_rule['bass']}/{after_rule['heard']} "
        f"class {after_rule['cls']}/{after_rule['hcls']}"
    )

    print("--- song keepers ---")
    print(f"keepers {len(keepers)}")
    kinds = {}
    for kind, moves, after, extra in keepers:
        kinds[kind] = kinds.get(kind, 0) + 1
        print(
            f"KEEPER {kind} leaps {after['leaps']} clash {after['clash']} "
            f"Bass {after['bass']} class {after['cls']} extra={extra}"
        )
    print("keeper_kinds", kinds)
    print(f"leap_drop_song_fail {len(rejected_song)}")
    fail_kinds = {}
    for kind, moves, after, extra in rejected_song:
        fail_kinds[kind] = fail_kinds.get(kind, 0) + 1
    print("fail_kinds", fail_kinds)
    print(
        "search_counts",
        f"dest_toward {dest_toward}",
        f"src_toward {src_toward}",
        f"cqt_dest {cqt_dest}",
        f"cqt_src {cqt_src}",
        f"onset_dest {onset_dest}",
        f"onset_src {onset_src}",
        f"helper_toward {helper_toward}",
        f"prev_src_bp {prev_src_bp}",
        f"chain_toward_bp {chain_toward_bp}",
        f"dest_bp_keep {len(dest_bp_keep)}",
        f"src_bp_keep {len(src_bp_keep)}",
        f"keepers {len(keepers)}",
        f"heard_source_fires {len(fires)}",
        f"heard_source_leaps {after_rule['leaps']}",
    )


if __name__ == "__main__":
    main()
