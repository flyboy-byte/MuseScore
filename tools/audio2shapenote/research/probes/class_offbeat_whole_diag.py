#!/usr/bin/env python3
"""Recount whole-beat class misses and test offbeat-only rewrites.

Diagnosis only. Does not edit the engine. Does not reconvert the MP3.
Song pyin is rank3_cover_probe.load_pyin. Listen chroma lag is not applied.
Downbeat slot is never rewritten. Beats 40 and 126 stay out unless the
downbeat half-beat stops hearing F#.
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
import class_downbeat_diag as diag

SONG = Path(__file__).resolve().parent
NAMES = diag.NAMES
PARTS = diag.PARTS
RANGES = diag.RANGES
FORBIDDEN = {40, 126}


def bass_match(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    heard = hit = 0
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        written = next((m for su, du, m in voices[3] if su <= i * 2 < su + du), None)
        if written is not None and abs(written - sung) <= 1.5:
            hit += 1
    return hit, heard


def class_cover(voices, beat_seconds, midi):
    beats = np.asarray(beat_seconds, float)
    hit = heard = 0
    for i in range(len(beats) - 1):
        sung = diag.beat_median(midi, beats, i)
        if sung is None:
            continue
        heard += 1
        if int(round(sung)) % 12 in diag.pcs(diag.sounding(voices, i * 2)):
            hit += 1
    return hit, heard


def offbeat_rewrite(voices, part, slot, pitch):
    idx, note = diag.note_at(voices[part], slot)
    if note is None:
        return diag.fill_silent(voices, slot, part, pitch), "fill"
    if note[1] == 1 and note[0] == slot:
        return diag.rewrite_note(voices, part, idx, pitch), "slot"
    if note[0] == slot:
        return diag.rewrite_note(voices, part, idx, pitch), "note"
    return diag.fill_silent(voices, slot, part, pitch), "split"


def offbeat_legal(voices, part, slot, pitch, before_leaps, before_bass, beats, midi):
    after, kind = offbeat_rewrite(voices, part, slot, pitch)
    down_slot = slot - 1
    if diag.sounding(after, down_slot) != diag.sounding(voices, down_slot):
        return False, after, kind, "moved_downbeat"
    if not diag.slot_ok(diag.sounding(after, slot)):
        return False, after, kind, "slot"
    idx, note = diag.note_at(voices[part], slot)
    if note is not None and note[0] == slot and note[1] > 1:
        for s in range(note[0], note[0] + note[1]):
            if s == down_slot:
                return False, after, kind, "note_covers_downbeat"
            now = diag.sounding(after, s)
            heard = [m for m in now if m is not None]
            if len(heard) >= 2 and not diag.slot_ok(now):
                return False, after, kind, "note_span"
    if diag.new_leap_on_part(voices, after, part):
        return False, after, kind, "new_leap"
    if weak.real_leaps(after) > before_leaps:
        return False, after, kind, "leaps_up"
    after_bass, _ = bass_match(after, beats, midi)
    if after_bass < before_bass:
        return False, after, kind, "bass_drop"
    return True, after, kind, "ok"


def two_offbeat_legal(voices, a, b, slot, ca, cb, before_leaps, before_bass, beats, midi):
    after = voices
    kinds = []
    for part, cand in ((a, ca), (b, cb)):
        after, kind = offbeat_rewrite(after, part, slot, cand)
        kinds.append(kind)
    down_slot = slot - 1
    if diag.sounding(after, down_slot) != diag.sounding(voices, down_slot):
        return False, after, kinds, "moved_downbeat"
    if not diag.slot_ok(diag.sounding(after, slot)):
        return False, after, kinds, "slot"
    for part in (a, b):
        idx, note = diag.note_at(voices[part], slot)
        if note is not None and note[0] == slot and note[1] > 1:
            for s in range(note[0], note[0] + note[1]):
                if s == down_slot:
                    return False, after, kinds, "note_covers_downbeat"
                now = diag.sounding(after, s)
                heard = [m for m in now if m is not None]
                if len(heard) >= 2 and not diag.slot_ok(now):
                    return False, after, kinds, "note_span"
        if diag.new_leap_on_part(voices, after, part):
            return False, after, kinds, "new_leap"
    if weak.real_leaps(after) > before_leaps:
        return False, after, kinds, "leaps_up"
    after_bass, _ = bass_match(after, beats, midi)
    if after_bass < before_bass:
        return False, after, kinds, "bass_drop"
    return True, after, kinds, "ok"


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
    bass_hit, heard_b = bass_match(voices, beats, midi)
    class_hit, heard_c = class_cover(voices, beats, midi)
    clash = weak.score_voices(voices, report)["clash"]
    finite = midi[np.isfinite(midi)]
    print(
        f"score notes {notes} class {class_hit}/{heard_c} Bass {bass_hit}/{heard_b} "
        f"leaps {leaps} clash {clash} pickup {pickup} pyin_median {float(np.median(finite)):.2f} "
        f"key {report.get('key')} bpm {report.get('bpm')}",
        flush=True,
    )

    whole_miss = []
    already_whole = []
    different_heard = []
    missing_down = []
    already_attack = []
    rows = []
    for beat in range(len(beats) - 1):
        whole = diag.beat_median(midi, beats, beat)
        if whole is None:
            continue
        down = diag.downbeat_median(midi, beats, beat)
        off = diag.offbeat_median(midi, beats, beat)
        now = diag.sounding(voices, beat * 2)
        off_now = diag.sounding(voices, beat * 2 + 1)
        whole_pc = int(round(whole)) % 12
        down_pc = None if down is None else int(round(down)) % 12
        off_pc = None if off is None else int(round(off)) % 12
        if whole_pc in diag.pcs(now):
            continue
        whole_miss.append(beat)
        down_in = down_pc is not None and down_pc in diag.pcs(now)
        whole_on_down = whole_pc in diag.pcs(now)
        if whole_on_down:
            already_whole.append(beat)
        if down_pc is not None and down_pc != whole_pc:
            different_heard.append(beat)
        if down_pc is None or down_pc not in diag.pcs(now):
            missing_down.append(beat)
        if down_in:
            already_attack.append(beat)
        rows.append({
            "beat": beat,
            "whole": whole,
            "down": down,
            "off": off,
            "whole_pc": whole_pc,
            "down_pc": down_pc,
            "off_pc": off_pc,
            "now": now,
            "off_now": off_now,
            "down_in": down_in,
            "whole_on_off": whole_pc in diag.pcs(off_now),
            "off_hears_whole": off_pc == whole_pc,
            "down_eq_whole": down_pc == whole_pc,
        })

    print(f"heard {heard_c} whole_miss {len(whole_miss)}")
    print("WHOLE_MISS", " ".join(str(b) for b in whole_miss))
    print(f"split_already_whole_class {len(already_whole)}", " ".join(str(b) for b in already_whole))
    print(f"split_different_heard {len(different_heard)}", " ".join(str(b) for b in different_heard))
    print(f"split_missing_downbeat_class {len(missing_down)}", " ".join(str(b) for b in missing_down))
    print(f"already_attack_written {len(already_attack)}", " ".join(str(b) for b in already_attack))
    same_and_missing = [r["beat"] for r in rows if r["down_eq_whole"] and not r["down_in"]]
    diff_and_written = [r["beat"] for r in rows if (not r["down_eq_whole"]) and r["down_in"]]
    diff_and_missing = [r["beat"] for r in rows if (not r["down_eq_whole"]) and (not r["down_in"])]
    print(f"down_hears_whole_and_missing {len(same_and_missing)}", " ".join(str(b) for b in same_and_missing))
    print(f"down_hears_other_and_written {len(diff_and_written)}", " ".join(str(b) for b in diff_and_written))
    print(f"down_hears_other_and_missing {len(diff_and_missing)}", " ".join(str(b) for b in diff_and_missing))

    print("--- miss table ---")
    for r in rows:
        beat = r["beat"]
        print(
            f"{beat:3d} m{diag.measure_of(beat, pickup):>6} "
            f"whole {r['whole']:6.2f} {NAMES[r['whole_pc']]:2} "
            f"down {('-' if r['down'] is None else f'{r['down']:6.2f} {NAMES[r['down_pc']]}')} "
            f"off {('-' if r['off'] is None else f'{r['off']:6.2f} {NAMES[r['off_pc']]}')} "
            f"SATB[{diag.fmt_satb(r['now'])}] offSATB[{diag.fmt_satb(r['off_now'])}] "
            f"down_in={int(r['down_in'])} down_eq_whole={int(r['down_eq_whole'])} "
            f"off_hears_whole={int(r['off_hears_whole'])} whole_on_off={int(r['whole_on_off'])} "
            f"key={int(r['whole_pc'] in scale)}",
            flush=True,
        )

    print("--- beats 40 and 126 ---")
    for beat in (40, 126):
        whole = diag.beat_median(midi, beats, beat)
        down = diag.downbeat_median(midi, beats, beat)
        off = diag.offbeat_median(midi, beats, beat)
        now = diag.sounding(voices, beat * 2)
        off_now = diag.sounding(voices, beat * 2 + 1)
        bass = now[3]
        print(
            f"beat {beat} whole {whole:.2f} {NAMES[int(round(whole)) % 12]} "
            f"down {down:.2f} {NAMES[int(round(down)) % 12]} "
            f"off {('-' if off is None else f'{off:.2f} {NAMES[int(round(off)) % 12]}')} "
            f"SATB[{diag.fmt_satb(now)}] offSATB[{diag.fmt_satb(off_now)}] "
            f"bass {diag.midi_name(bass)} dist {abs(bass - whole):.2f} "
            f"down_is_F#={int(int(round(down)) % 12 == 6)} "
            f"F#_written={int(6 in diag.pcs(now))}",
            flush=True,
        )

    print("--- ALREADY offbeat search ---")
    before_leaps = leaps
    before_bass = bass_hit
    any_off_hears = []
    any_legal = []
    for r in rows:
        if not r["down_in"]:
            continue
        beat = r["beat"]
        slot = beat * 2 + 1
        whole_pc = r["whole_pc"]
        off_now = r["off_now"]
        print(
            f"beat {beat} forbidden={int(beat in FORBIDDEN)} "
            f"off_hears_whole={int(r['off_hears_whole'])} "
            f"whole_on_off={int(r['whole_on_off'])} "
            f"off_pc={('-' if r['off_pc'] is None else NAMES[r['off_pc']])} "
            f"whole={NAMES[whole_pc]}",
            flush=True,
        )
        if beat in FORBIDDEN:
            print("    skip rewrite: beats 40/126 stay out while downbeat hears F#")
            continue
        if not r["off_hears_whole"]:
            print("    offbeat half-beat does not hear the whole-beat class; no offbeat rewrite")
            continue
        any_off_hears.append(beat)
        if r["whole_on_off"]:
            print("    offbeat already writes the whole-beat class")
            continue
        one_ok = []
        one_fail = []
        for part in range(4):
            written = off_now[part]
            for cand in range(RANGES[part][0], RANGES[part][1] + 1):
                if cand % 12 != whole_pc:
                    continue
                if written is not None and cand == written:
                    continue
                trial_now = list(off_now)
                trial_now[part] = cand
                if not diag.slot_ok(trial_now):
                    one_fail.append(f"{PARTS[part]} {diag.midi_name(written)}->{diag.midi_name(cand)} slot")
                    continue
                ok, after, kind, why = offbeat_legal(
                    voices, part, slot, cand, before_leaps, before_bass, beats, midi
                )
                desc = f"{PARTS[part]} {diag.midi_name(written)}->{diag.midi_name(cand)} {kind}"
                if ok and whole_pc in diag.pcs(diag.sounding(after, slot)):
                    one_ok.append(desc)
                else:
                    one_fail.append(f"{desc} {why}")
        two_ok = []
        if not one_ok:
            for a, b in combinations(range(4), 2):
                opts_a = [m for m in range(RANGES[a][0], RANGES[a][1] + 1)]
                opts_b = [m for m in range(RANGES[b][0], RANGES[b][1] + 1)]
                for ca, cb in product(opts_a, opts_b):
                    if ca == off_now[a] and cb == off_now[b]:
                        continue
                    if ca % 12 != whole_pc and cb % 12 != whole_pc:
                        continue
                    trial_now = list(off_now)
                    trial_now[a] = ca
                    trial_now[b] = cb
                    if not diag.slot_ok(trial_now):
                        continue
                    ok, after, kinds, why = two_offbeat_legal(
                        voices, a, b, slot, ca, cb, before_leaps, before_bass, beats, midi
                    )
                    if ok and whole_pc in diag.pcs(diag.sounding(after, slot)):
                        two_ok.append(
                            f"{PARTS[a]} {diag.midi_name(off_now[a])}->{diag.midi_name(ca)} {kinds[0]}; "
                            f"{PARTS[b]} {diag.midi_name(off_now[b])}->{diag.midi_name(cb)} {kinds[1]}"
                        )
                        if len(two_ok) >= 8:
                            break
                if len(two_ok) >= 8:
                    break
        print(f"    one_legal {len(one_ok)} two_legal_shown {len(two_ok)}")
        for desc in one_ok[:12]:
            print(f"    one {desc}")
        if not one_ok:
            for desc in one_fail[:8]:
                print(f"    fail {desc}")
        for desc in two_ok[:6]:
            print(f"    two {desc}")
        if one_ok or two_ok:
            any_legal.append(beat)

    print("--- summary ---")
    print("offbeat_hears_whole", " ".join(str(b) for b in any_off_hears) or "-")
    print("legal_offbeat_rewrite", " ".join(str(b) for b in any_legal) or "-")


if __name__ == "__main__":
    main()
