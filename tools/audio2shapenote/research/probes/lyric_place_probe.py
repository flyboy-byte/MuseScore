#!/usr/bin/env python3
"""Measure how Whisper words landed on the Lead.

Does not edit lyrics.py. Does not transcribe. Reads words.json,
passed-studio.json, passed-studio.musicxml, and passed-studio.lyrics.musicxml.

Replays three placement rules against the same music21 Lead notes:

* cursor: the apply_words() in lyrics.py as of this run (monotonic; a held
  note takes the first word; later words move forward)
* nearest: unused Lead note whose start is closest, within 1.0 beat
* span: word start must fall inside a Lead note; two words share a note only
  if that note is >= 1.0 beat; leftover notes after a word are melisma;
  unmatched words stay listed

    python3 lyric_place_probe.py
"""
from __future__ import annotations

import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
LONG_NOTE = 1.0


def beat_at(seconds, beat_seconds):
    """Same mapping as lyrics.py."""
    if seconds <= beat_seconds[0]:
        return 0.0
    for i in range(len(beat_seconds) - 1):
        if beat_seconds[i] <= seconds < beat_seconds[i + 1]:
            span = beat_seconds[i + 1] - beat_seconds[i]
            frac = 0 if span <= 0 else (seconds - beat_seconds[i]) / span
            return i + frac
    return float(len(beat_seconds) - 1)


def beat_to_seconds(beat, beat_seconds):
    if beat <= 0:
        return float(beat_seconds[0])
    last = len(beat_seconds) - 1
    if beat >= last:
        return float(beat_seconds[-1])
    i = int(math.floor(beat))
    frac = beat - i
    return float(beat_seconds[i] + frac * (beat_seconds[i + 1] - beat_seconds[i]))


def clean(text):
    return (text or "").strip().strip(".,;:!?\"'").lower()


def syllable_guess(word):
    w = clean(word)
    if not w:
        return 0
    vowels = "aeiouy"
    count = 0
    prev = False
    for ch in w:
        v = ch in vowels
        if v and not prev:
            count += 1
        prev = v
    if w.endswith("e") and count > 1:
        count -= 1
    if w.endswith("le") and len(w) > 2 and w[-3] not in vowels:
        count += 1
    return max(1, count)


def load():
    from music21 import converter

    words_doc = json.loads((HERE / "words.json").read_text())
    report = json.loads((HERE / "passed-studio.json").read_text())
    words = words_doc["words"]
    beats = [float(s) for s in report["beat_seconds"]]
    score = converter.parse(str(HERE / "passed-studio.musicxml"))
    part = next(p for p in score.parts if (p.partName or "") == "Lead")
    notes = [n for n in part.recurse().notes if n.isNote]
    lead = []
    for i, note in enumerate(notes):
        start = float(note.getOffsetInHierarchy(part))
        dur = float(note.quarterLength)
        lead.append({
            "index": i,
            "start": start,
            "end": start + dur,
            "dur": dur,
            "pitch": note.pitch.nameWithOctave,
            "tie": None if note.tie is None else note.tie.type,
            "measure": note.measureNumber,
        })
    lyric_score = converter.parse(str(HERE / "passed-studio.lyrics.musicxml"))
    lpart = next(p for p in lyric_score.parts if (p.partName or "") == "Lead")
    lnotes = [n for n in lpart.recurse().notes if n.isNote]
    file_placed = []
    for n in lnotes:
        if not n.lyric:
            continue
        start = float(n.getOffsetInHierarchy(lpart))
        file_placed.append({
            "text": n.lyric,
            "start": start,
            "dur": float(n.quarterLength),
            "pitch": n.pitch.nameWithOctave,
            "measure": n.measureNumber,
        })
    return words_doc, words, report, beats, lead, file_placed, lnotes


def rest_at(target, lead):
    if target < lead[0]["start"]:
        return True, "before first Lead note", lead[0]["start"] - target
    if target >= lead[-1]["end"]:
        return True, "after last Lead note", target - lead[-1]["end"]
    prev_end = lead[0]["start"]
    for note in lead:
        if prev_end <= target < note["start"]:
            return True, "Lead rest", note["start"] - target
        if note["start"] <= target < note["end"]:
            return False, None, None
        prev_end = max(prev_end, note["end"])
    return True, "Lead rest", None


def containing(target, lead):
    for note in lead:
        if note["start"] <= target < note["end"]:
            return note
    return None


def nearest_start(target, lead, used=None):
    best = None
    for note in lead:
        if used is not None and note["index"] in used:
            continue
        dist = abs(note["start"] - target)
        if best is None or dist < best[0]:
            best = (dist, note)
    return best


def cursor_rule(words, lead, beats):
    """Replay lyrics.py apply_words (monotonic cursor)."""
    placed = []
    skipped = []
    cursor = 0
    used = set()
    jumped = []
    for wi, word in enumerate(words):
        target = beat_at(float(word["start"]), beats)
        rest, why, gap = rest_at(target, lead)
        while cursor < len(lead) and lead[cursor]["end"] <= target + 1e-6:
            if lead[cursor]["index"] not in used:
                jumped.append(lead[cursor]["index"])
            cursor += 1
        if cursor >= len(lead):
            skipped.append({
                "word_index": wi, "text": word["text"], "start": word["start"],
                "end": word["end"], "target": target, "reason": "past last Lead note",
                "rest": rest, "rest_why": why, "rest_gap": gap,
            })
            continue
        note = lead[cursor]
        if note["start"] - target > 1.0 and target < note["start"]:
            skipped.append({
                "word_index": wi, "text": word["text"], "start": word["start"],
                "end": word["end"], "target": target,
                "reason": "next Lead note more than 1.0 beat ahead",
                "next_start": note["start"], "rest": True, "rest_why": why, "rest_gap": gap,
            })
            continue
        unconstrained = nearest_start(target, lead)
        inside = note["start"] <= target < note["end"]
        snap = (not inside) and target < note["start"]
        placed.append({
            "word_index": wi, "text": word["text"], "start": word["start"],
            "end": word["end"], "target": target, "note": note,
            "dist_start": abs(note["start"] - target),
            "inside": inside, "snap_forward": snap,
            "nearest_index": None if unconstrained is None else unconstrained[1]["index"],
            "nearest_dist": None if unconstrained is None else unconstrained[0],
            "is_nearest_start": unconstrained is not None and unconstrained[1]["index"] == note["index"],
            "rest": rest, "rest_why": why, "rest_gap": gap,
        })
        used.add(note["index"])
        cursor += 1
    return placed, skipped, used, jumped


def nearest_rule(words, lead, beats):
    used = set()
    placed = []
    skipped = []
    for wi, word in enumerate(words):
        target = beat_at(float(word["start"]), beats)
        best = nearest_start(target, lead, used)
        unconstrained = nearest_start(target, lead)
        if best is None or best[0] > 1.0:
            skipped.append({
                "word_index": wi, "text": word["text"], "start": word["start"],
                "end": word["end"], "target": target,
                "reason": "no unused note start within 1.0 beat",
                "nearest_dist": None if best is None else best[0],
            })
            continue
        dist, note = best
        placed.append({
            "word_index": wi, "text": word["text"], "start": word["start"],
            "end": word["end"], "target": target, "note": note, "dist_start": dist,
            "inside": note["start"] <= target < note["end"],
            "stole": unconstrained[1]["index"] != note["index"],
            "unconstrained_index": unconstrained[1]["index"],
        })
        used.add(note["index"])
    return placed, skipped, used


def span_rule(words, lead, beats, lag=0.0, long_note=LONG_NOTE):
    occupants = defaultdict(list)
    unmatched = []
    for wi, word in enumerate(words):
        target = beat_at(float(word["start"]) + lag, beats)
        rest, why, gap = rest_at(target, lead)
        note = containing(target, lead)
        rec = {
            "word_index": wi, "text": word["text"], "start": word["start"],
            "end": word["end"], "target": target, "rest": rest,
            "rest_why": why, "rest_gap": gap,
        }
        if note is None:
            rec["reason"] = why or "start not inside a Lead note"
            unmatched.append(rec)
            continue
        rec["note"] = note
        occupants[note["index"]].append(rec)

    placed = []
    collisions = []
    for index in sorted(occupants):
        group = occupants[index]
        note = lead[index]
        if len(group) == 1:
            rec = dict(group[0])
            rec["share"] = False
            placed.append(rec)
            continue
        if note["dur"] >= long_note:
            rec = dict(group[0])
            rec["text"] = " ".join(g["text"] for g in group)
            rec["share"] = True
            rec["shared_count"] = len(group)
            rec["shared_words"] = [g["text"] for g in group]
            placed.append(rec)
        else:
            rec = dict(group[0])
            rec["share"] = False
            rec["dropped_later"] = [g["text"] for g in group[1:]]
            placed.append(rec)
            for extra in group[1:]:
                extra = dict(extra)
                extra["reason"] = (
                    f"second word on short note {note['dur']:g} beat at {note['start']:.3f}"
                )
                extra["note"] = note
                collisions.append(extra)
                unmatched.append(extra)

    used = {p["note"]["index"] for p in placed}
    melisma = []
    for rec in placed:
        i = rec["note"]["index"] + 1
        while i < len(lead) and i not in used:
            if lead[i]["start"] > lead[i - 1]["end"] + 1e-9:
                break
            if lead[i]["tie"] in {"stop", "continue"}:
                # Tied continuation of the same syllable, not a new attack.
                melisma.append({"note": lead[i], "from_word": rec["text"], "kind": "tie"})
            else:
                melisma.append({"note": lead[i], "from_word": rec["text"], "kind": "extend"})
            i += 1
    return placed, unmatched, collisions, melisma, used


def chorus_runs(words):
    runs = []
    i = 0
    while i < len(words):
        if clean(words[i]["text"]) != "past":
            i += 1
            continue
        j = i
        chunk = []
        while j < len(words):
            t = clean(words[j]["text"])
            if t == "past" or t in {
                "all", "sorrow", "pain", "heart", "storms", "and", "rain",
                "this", "earth", "temptation", "great", "alarm",
            }:
                chunk.append(words[j]["text"])
                j += 1
                if t in {"rain", "earth", "alarm"} and j < len(words) and clean(words[j]["text"]) != "past":
                    break
                continue
            break
        if len(chunk) >= 3:
            runs.append({
                "start": words[i]["start"],
                "end": words[j - 1]["end"],
                "n": len(chunk),
                "text": " ".join(chunk),
            })
        i = max(j, i + 1)
    return runs


def median(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def fmt(x, digits=3):
    if x is None:
        return "—"
    if isinstance(x, float):
        return f"{x:.{digits}f}"
    return str(x)


def unused_inside(lead, used):
    if not used:
        return []
    lo, hi = min(used), max(used)
    return [n for n in lead if lo < n["index"] < hi and n["index"] not in used]


def main():
    words_doc, words, report, beats, lead, file_placed, lnotes = load()
    cursor, cursor_skip, cursor_used, jumped = cursor_rule(words, lead, beats)
    nearest, nearest_skip, nearest_used = nearest_rule(words, lead, beats)
    span, span_unmatched, span_collisions, span_melisma, span_used = span_rule(words, lead, beats)

    file_texts = [p["text"] for p in file_placed]
    cursor_texts = [p["text"] for p in cursor]
    file_match = file_texts == cursor_texts

    lags_assigned = [beat_to_seconds(p["note"]["start"], beats) - float(p["start"]) for p in cursor]
    lags_nearest = []
    contain_hits = 0
    rest_starts = []
    for word in words:
        target = beat_at(float(word["start"]), beats)
        best = nearest_start(target, lead)
        lags_nearest.append(beat_to_seconds(best[1]["start"], beats) - float(word["start"]))
        if containing(target, lead) is not None:
            contain_hits += 1
        rest, why, gap = rest_at(target, lead)
        if rest:
            rest_starts.append({
                "text": word["text"], "start": word["start"], "target": target,
                "why": why, "gap": gap,
            })

    snap = [p for p in cursor if p["snap_forward"]]
    not_nearest = [p for p in cursor if not p["is_nearest_start"]]
    not_inside = [p for p in cursor if not p["inside"]]
    poly = [p for p in cursor if syllable_guess(p["text"]) >= 2]
    poly_eighth = [p for p in poly if p["note"]["dur"] <= 0.5]
    zero_dur = [w for w in words if float(w["end"]) <= float(w["start"])]
    early = [w for w in words if float(w["start"]) < beats[0]]
    eighths = [n for n in lead if n["dur"] <= 0.5]
    ties = [n for n in lead if n["tie"]]
    cursor_bare = unused_inside(lead, cursor_used)
    nearest_bare = unused_inside(lead, nearest_used)
    nearest_stole = [p for p in nearest if p.get("stole")]

    lag_med = median(lags_nearest)
    shifted, shifted_unmatched, shifted_collisions, shifted_melisma, _ = span_rule(
        words, lead, beats, lag=lag_med or 0.0)

    rest_placed_cursor = [p for p in cursor if p["rest"]]
    rest_skipped = [s for s in cursor_skip if s.get("rest")]

    chorus = chorus_runs(words)

    print("=== files ===")
    print(f"words        {len(words)}  language={words_doc['language']}  model={words_doc['model']}")
    print(f"Lead notes   {len(lead)}  eighth-or-shorter={len(eighths)}  tied pieces={len(ties)}")
    print(f"json Lead    {sum(1 for n in report['notes'] if n['voice']=='Lead')}  "
          f"(ties merged; music21 splits barline ties)")
    print(f"beat_seconds {len(beats)}  first={beats[0]}  last={beats[-1]}")
    print(f"first_note_s {report.get('first_note_seconds')}  bpm={report.get('bpm')}  pickup={report.get('pickup_beats')}")
    print(f"lyrics file  {len(file_placed)} Lead lyric tags")
    print(f"file==cursor {file_match}")
    if not file_match:
        idx = next((i for i, (a, b) in enumerate(zip(file_texts, cursor_texts)) if a != b), None)
        print(f"  first text mismatch i={idx} file={file_texts[idx] if idx is not None else 'len'} "
              f"cursor={cursor_texts[idx] if idx is not None else 'len'}")
        print(f"  lengths file={len(file_texts)} cursor={len(cursor_texts)}")

    print("\n=== current cursor rule (lyrics.py now) ===")
    print(f"placed       {len(cursor)} of {len(words)}")
    print(f"unplaced     {len(cursor_skip)}")
    print(f"start inside assigned note   {sum(1 for p in cursor if p['inside'])} / {len(cursor)}")
    print(f"snapped forward from a rest  {len(snap)}")
    print(f"not the nearest note-start   {len(not_nearest)}")
    print(f"Lead unused inside range     {len(cursor_bare)}  (cursor jumped over {len(jumped)} ended notes)")
    print(f"rest-start words placed      {len(rest_placed_cursor)}  skipped {len(rest_skipped)}")

    print("\nunplaced (cursor):")
    for s in cursor_skip:
        print(f"  t={s['start']:7.2f}s  beat={s['target']:7.3f}  {s['text']!r:16}  {s['reason']}"
              + (f"  gap={fmt(s.get('rest_gap'))}" if s.get("rest_gap") is not None else ""))

    print("\n=== nearest-unused start within 1.0 beat (old rule) ===")
    print(f"placed       {len(nearest)} of {len(words)}")
    print(f"unplaced     {len(nearest_skip)}")
    print(f"stole        {len(nearest_stole)}  (nearest start already used)")
    print(f"start inside assigned note   {sum(1 for p in nearest if p['inside'])} / {len(nearest)}")
    print(f"Lead unused inside range     {len(nearest_bare)}")
    print("unplaced (nearest):")
    for s in nearest_skip:
        print(f"  t={s['start']:7.2f}s  beat={s['target']:7.3f}  {s['text']!r:16}  dist={fmt(s.get('nearest_dist'))}")

    print("\n=== proposed span rule ===")
    print(f"placed notes {len(span)}  words on those notes "
          f"{sum(p.get('shared_count', 1) for p in span)}")
    print(f"unmatched    {len(span_unmatched)}")
    print(f"collisions   {len(span_collisions)}  (later words on a short note, listed not forced)")
    print(f"shared long  {sum(1 for p in span if p.get('share'))}")
    print(f"melisma      {len(span_melisma)}  "
          f"tie={sum(1 for m in span_melisma if m['kind']=='tie')}  "
          f"extend={sum(1 for m in span_melisma if m['kind']=='extend')}")
    um_why = Counter(u.get("reason", "?") for u in span_unmatched)
    print("unmatched reasons:")
    for k, v in um_why.most_common():
        print(f"  {v:4d}  {k}")
    print("short-note extras dropped:")
    for c in span_collisions:
        print(f"  t={c['start']:7.2f}s  {c['text']!r:16}  on {c['note']['pitch']} "
              f"at {c['note']['start']:.3f} dur={c['note']['dur']:g}")

    print("\n=== span + median nearest-start lag ===")
    print(f"lag applied  {fmt(lag_med)} s")
    print(f"placed notes {len(shifted)}  unmatched {len(shifted_unmatched)}  "
          f"collisions {len(shifted_collisions)}  melisma {len(shifted_melisma)}")

    print("\n=== rest starts and lag ===")
    print(f"word starts in a Lead rest     {len(rest_starts)} / {len(words)}")
    print(f"word starts inside a Lead note {contain_hits} / {len(words)}")
    why_counts = Counter(r["why"] for r in rest_starts)
    for k, v in why_counts.most_common():
        print(f"  {k}: {v}")
    print("rest starts:")
    for r in rest_starts:
        print(f"  t={r['start']:7.2f}s  beat={r['target']:7.3f}  gap={fmt(r['gap'])}  {r['text']!r}  {r['why']}")
    print(f"lag vs cursor assigned start   median={fmt(median(lags_assigned))}  mean={fmt(mean(lags_assigned))}")
    print(f"lag vs nearest note start      median={fmt(lag_med)}  mean={fmt(mean(lags_nearest))}")
    print(f"  (positive = Whisper start earlier than the note)")
    print(f"words before beat_seconds[0]   {len(early)}  {words[0]['text']!r} at {words[0]['start']}s  "
          f"beat0={beats[0]}s  first_note={report.get('first_note_seconds')}s")
    print(f"zero-duration Whisper words    {len(zero_dur)}")
    for w in zero_dur:
        print(f"  t={w['start']:7.2f}s  {w['text']!r}")

    print("\n=== syllable vs note (cursor) ===")
    print(f"polysyllabic words placed      {len(poly)}")
    print(f"those on eighth-or-shorter     {len(poly_eighth)}")
    for p in poly_eighth[:12]:
        print(f"  t={p['start']:7.2f}s  {p['text']!r:16} syl~{syllable_guess(p['text'])}  "
              f"note {p['note']['dur']:g} at {p['note']['start']:.3f}  {p['note']['pitch']}")

    print("\n=== opening 14 cursor placements ===")
    for p in cursor[:14]:
        flag = "in" if p["inside"] else ("SNAP" if p["snap_forward"] else "OUT")
        near = "nearest" if p["is_nearest_start"] else f"near#{p['nearest_index']}"
        n = p["note"]
        print(f"  {p['text']!r:16} t={p['start']:6.2f}  beat={p['target']:6.3f}  "
              f"-> {n['start']:6.3f} {n['pitch']:4} d={p['dist_start']:.3f} {flag} {near}")

    print("\n=== chorus bursts (Whisper's own words) ===")
    print(f"'past' {sum(1 for w in words if clean(w['text'])=='past')}  "
          f"'sorrow' {sum(1 for w in words if 'sorrow' in clean(w['text']))}  "
          f"'heart' {sum(1 for w in words if clean(w['text'])=='heart')}  "
          f"runs {len(chorus)}")
    for r in chorus:
        print(f"  {r['start']:7.2f}–{r['end']:7.2f}s  n={r['n']:2d}  {r['text']}")

    print("\n=== skipped notes jumped by cursor (first 20) ===")
    for idx in jumped[:20]:
        n = lead[idx]
        print(f"  #{n['index']:3d} m{n['measure']}  {n['start']:7.3f}  {n['pitch']:4}  dur={n['dur']:g}  tie={n['tie']}")
    print(f"  ... total jumped {len(jumped)}")

    print("\n=== counts ===")
    print(json.dumps({
        "words": len(words),
        "lead_notes_music21": len(lead),
        "lead_eighths": len(eighths),
        "file_lyrics": len(file_placed),
        "file_matches_cursor": file_match,
        "cursor_placed": len(cursor),
        "cursor_unplaced": len(cursor_skip),
        "cursor_inside": sum(1 for p in cursor if p["inside"]),
        "cursor_snap_forward": len(snap),
        "cursor_not_nearest_start": len(not_nearest),
        "cursor_unused_inside": len(cursor_bare),
        "cursor_jumped": len(jumped),
        "nearest_placed": len(nearest),
        "nearest_unplaced": len(nearest_skip),
        "nearest_stole": len(nearest_stole),
        "nearest_inside": sum(1 for p in nearest if p["inside"]),
        "span_placed_notes": len(span),
        "span_words_on_notes": sum(p.get("shared_count", 1) for p in span),
        "span_unmatched": len(span_unmatched),
        "span_collisions": len(span_collisions),
        "span_shared_long": sum(1 for p in span if p.get("share")),
        "span_melisma": len(span_melisma),
        "shifted_placed_notes": len(shifted),
        "shifted_unmatched": len(shifted_unmatched),
        "rest_starts": len(rest_starts),
        "contain_hits": contain_hits,
        "lag_median_s": lag_med,
        "lag_mean_s": mean(lags_nearest),
        "poly_on_eighth": len(poly_eighth),
        "zero_dur_words": len(zero_dur),
        "early_words": len(early),
    }, indent=2, default=float))


if __name__ == "__main__":
    main()
