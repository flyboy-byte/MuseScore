#!/usr/bin/env python3
"""Prototype: rewrite each part onto shared attack times. Not engine code."""
import sys
from collections import Counter
from pathlib import Path

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab")]
import music
from audio2shapenote import ENSEMBLES, build_score

GRID = 2


def to_slots(parts):
    voices = []
    for part in parts:
        notes = []
        for t, d, m in part:
            su = int(round(float(t) * GRID))
            du = max(1, int(round(float(d) * GRID)))
            notes.append((su, du, int(m)))
        voices.append(notes)
    return voices


def pitch_at(notes, slot):
    sounding = None
    for su, du, midi in notes:
        if su <= slot < su + du:
            return midi
        if su <= slot:
            sounding = midi
        if su > slot:
            break
    return sounding


def share_rhythm(voices, min_parts=2):
    onsets = Counter(n[0] for v in voices for n in v)
    attacks = sorted(s for s, c in onsets.items() if c >= min_parts)
    if not attacks:
        return voices
    end = max((su + du for v in voices for su, du, _ in v), default=0)
    if attacks[-1] < end:
        attacks.append(end)

    out = []
    for notes in voices:
        rewritten = []
        for a, b in zip(attacks, attacks[1:]):
            # pitch that occupies this span: prefer the pitch at the attack, else first later pitch
            midi = pitch_at(notes, a)
            if midi is None:
                midi = pitch_at(notes, min(b - 1, a + 1))
            if midi is None:
                continue
            # Re-attack every sounding part on the shared grid so onsets line up.
            rewritten.append([a, b - a, midi])
        out.append([tuple(n) for n in rewritten if n[1] > 0])
    return out


def main():
    src = ROOT / "lab/out/listen/model.musicxml"
    parts, fifths = music.parse_xml(src)
    print("before", music.plausibility(parts, fifths))
    for min_parts in (2, 3, 4):
        voices = share_rhythm(to_slots(parts), min_parts=min_parts)
        score, _ = build_score(voices, ENSEMBLES["male"][4], 78, 4, 0, GRID, fifths, "aikin",
                               f"shared rhythm min{min_parts}")
        dest = Path(__file__).with_name(f"model-shared-{min_parts}.musicxml")
        score.write("musicxml", fp=str(dest))
        after_parts, after_fifths = music.parse_xml(dest)
        print(f"min_parts={min_parts}", music.plausibility(after_parts, after_fifths), "notes",
              sum(len(p) for p in after_parts))


if __name__ == "__main__":
    main()
