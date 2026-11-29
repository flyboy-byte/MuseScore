# SPDX-License-Identifier: GPL-3.0-only
"""Score reading and measurements for the shape-note lab.

A part is a list of [onset, length, midi] in quarter notes. Standard library only.
"""
import collections
import re
import xml.etree.ElementTree as ET
from fractions import Fraction as F

STEP = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
VOICES = ["S1V1", "S1V2", "S2V1", "S2V2"]
FIFTHS = dict(C=0, G=1, D=2, A=3, E=4, B=5, F=-1)
MODE = {"": 0, "maj": 0, "m": -3, "min": -3, "dor": -2, "mix": -1, "aeo": -3, "lyd": 1, "phr": -4}

# ------------------------------------------------------------------ ABC (Open Hymnal subset)

TOKEN = re.compile(r'"[^"]*"|![^!]*!|\{[^}]*\}|\[[KMQL]:[^\]]*\]|\(\d|\|+\]?|:+\|*:*|\[\||\[\d|'
                   r'(?P<acc>\^\^|__|\^|_|=)?(?P<note>[A-Ga-gzx])(?P<oct>[,\']*)(?P<len>\d*(?:/+\d*)?)|'
                   r'(?P<chord>\[)|(?P<end>\](?P<clen>\d*(?:/+\d*)?))|(?P<tie>-)|(?P<broken>[<>]+)')


def key_fifths(text):
    m = re.match(r"\s*([A-G])([#b]?)\s*([A-Za-z]*)", text)
    return FIFTHS[m[1]] + {"#": 7, "b": -7, "": 0}[m[2]] + MODE[m[3][:3].lower()]


def signature(fifths):
    acc = {letter: 1 for letter in "FCGDAEB"[:max(fifths, 0)]}
    acc.update({letter: -1 for letter in "BEADGCF"[:max(-fifths, 0)]})
    return acc


def _duration(text):
    if not text:
        return F(1)
    m = re.match(r"(\d*)(/*)(\d*)", text)
    num = int(m[1] or 1)
    if not m[2]:
        return F(num)
    return F(num, int(m[3])) if m[3] else F(num, 2 ** len(m[2]))


def parse_abc(abc):
    """-> dict(parts, fifths, meter, bpm, bars) or None if it is not a clean four-voice score."""
    unit = F(re.search(r"^L:\s*(\d+/\d+)", abc, re.M)[1]) * 4
    fifths = key_fifths(re.search(r"^K:\s*(.*)$", abc, re.M)[1])
    meter = re.search(r"^M:\s*([\dC|]+(?:/\d+)?)", abc, re.M)[1]
    meter = {"C": "4/4", "C|": "2/2"}.get(meter, meter)
    tempo = re.search(r"Q:\s*(\d+)/(\d+)\s*=\s*(\d+)", abc)
    bpm = float(F(int(tempo[1]), int(tempo[2])) * 4 * int(tempo[3])) if tempo else 84.0
    streams = collections.defaultdict(str)
    for line in abc.splitlines():
        m = re.match(r"\[V:\s*(\w+)\]\s*(.*)", line)
        if m:
            streams[m[1]] += " " + m[2].split("%")[0]
    if sorted(streams) != VOICES:
        return None
    parts, ends, bars = [], set(), []
    for vi, v in enumerate(VOICES):
        t, notes, bar, tie, chord, broken, tuplet = F(0), [], {}, False, None, F(1), [0, F(1)]
        for m in TOKEN.finditer(streams[v]):
            s = m[0]
            if m["note"]:
                d = _duration(m["len"]) * unit * broken
                broken = F(1)
                if tuplet[0]:
                    d *= tuplet[1]
                    tuplet[0] -= 1
                midi = None
                if m["note"] not in "zx":
                    letter = m["note"].upper()
                    octave = (5 if m["note"].islower() else 4) + m["oct"].count("'") - m["oct"].count(",")
                    if m["acc"]:
                        bar[(letter, octave)] = {"^^": 2, "^": 1, "=": 0, "_": -1, "__": -2}[m["acc"]]
                    midi = 12 * (octave + 1) + STEP[letter] + bar.get((letter, octave), signature(fifths).get(letter, 0))
                if chord is not None:
                    chord.append((midi, d))
                    continue
                if tie and notes and notes[-1][2] == midi and notes[-1][0] + notes[-1][1] == t:
                    notes[-1][1] += d
                elif midi is not None:
                    notes.append([t, d, midi])
                tie = False
                t += d
            elif m["chord"]:
                chord = []
            elif m["end"] and chord is not None:
                if chord:
                    midi, d = max(chord)
                    d *= _duration(m["clen"])
                    notes.append([t, d, midi])
                    t += d
                chord = None
            elif m["tie"]:
                tie = True
            elif m["broken"]:
                n = len(m["broken"])
                long, short = 2 - F(1, 2 ** n), F(1, 2 ** n)
                a, b = (long, short) if m["broken"][0] == ">" else (short, long)
                if notes:
                    old = notes[-1][1]
                    notes[-1][1] = old * a
                    t += old * a - old
                broken = b
            elif s.startswith("(") and s[1:].isdigit():
                n = int(s[1:])
                tuplet = [n, F(2, 3) if n == 3 else F(3, n)]
            elif s.startswith(("|", ":")):
                bar = {}
                if vi == 0 and t and (not bars or bars[-1] != t):
                    bars.append(t)
        parts.append(notes)
        ends.add(t)
    if len(ends) != 1:
        return None
    end = ends.pop()
    if not bars or bars[-1] != end:
        bars.append(end)
    return {"parts": parts, "fifths": fifths, "meter": meter, "bpm": bpm, "bars": [F(0)] + bars}


# ------------------------------------------------------------------ MusicXML (one line per part)

def parse_xml(path):
    root = ET.parse(path).getroot()
    fifths = int(root.findtext(".//key/fifths") or 0)
    parts = []
    for part in root.findall("part"):
        div, t, prev, notes = 1, F(0), F(0), []
        for el in (x for measure in part.findall("measure") for x in measure):
            if el.tag == "attributes" and el.findtext("divisions"):
                div = int(el.findtext("divisions"))
            elif el.tag in ("backup", "forward"):
                t += F(int(el.findtext("duration")), div) * (1 if el.tag == "forward" else -1)
            elif el.tag == "note":
                d = F(int(el.findtext("duration") or 0), div)
                start = prev if el.find("chord") is not None else t
                p = el.find("pitch")
                if p is not None:
                    midi = (12 * (int(p.findtext("octave")) + 1) + STEP[p.findtext("step")]
                            + int(float(p.findtext("alter") or 0)))
                    tied = any(x.get("type") == "stop" for x in el.findall("tie"))
                    if tied and notes and notes[-1][2] == midi:
                        notes[-1][1] += d
                    else:
                        notes.append([start, d, midi])
                if el.find("chord") is None:
                    prev, t = t, t + d
        parts.append(notes)
    return parts, fifths


# ------------------------------------------------------------------ "does it look like a hymn"

CHORDS = [{0, 4, 7}, {0, 3, 7}, {0, 4, 7, 10}]
RARE = [{0, 3, 6}, {0, 4, 8}, {0, 3, 7, 10}, {0, 4, 7, 11}, {0, 3, 6, 10}, {0, 3, 6, 9}]


def is_chord(pcs):
    shapes = CHORDS + RARE if len(pcs) >= 3 else CHORDS[:2]
    return any(pcs <= {(x + r) % 12 for x in s} for s in shapes for r in range(12))


def plausibility(parts, fifths):
    """Percentages describing the writing itself. Says nothing about matching the recording."""
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    notes = [n for p in parts for n in p]
    moves = [abs(b[2] - a[2]) for p in parts for a, b in zip(p, p[1:]) if b[0] - a[0] - a[1] <= 2]
    onsets = collections.Counter(t for p in parts for t, _, _ in p)
    edges = sorted({e for p in parts for t, d, _ in p for e in (t, t + d)})
    sounding = clash = full = total = 0.0
    index = [0] * len(parts)
    for a, b in zip(edges, edges[1:]):
        now = []
        for i, p in enumerate(parts):
            while index[i] < len(p) and p[index[i]][0] + p[index[i]][1] <= a:
                index[i] += 1
            if index[i] < len(p) and p[index[i]][0] <= a:
                now.append(p[index[i]][2])
        length = float(b - a)
        total += length if now else 0
        full += length if len(now) == len(parts) else 0
        if len(now) >= 3:
            sounding += length
            clash += 0 if is_chord({m % 12 for m in now}) else length

    def pct(x, y):
        return round(100 * x / y, 1) if y else 0.0

    return {
        "clash": pct(clash, sounding),
        "off_key": pct(sum(n[2] % 12 not in scale for n in notes), len(notes)),
        "big_leap": pct(sum(m >= 8 for m in moves), len(moves)),
        "all_parts": pct(full, total),
        "together": pct(sum(c for c in onsets.values() if c == len(parts)), sum(onsets.values())),
    }


# ------------------------------------------------------------------ accuracy against known truth

def _matches(truth, got, tolerance, same_part):
    used, hit = set(), 0
    for part, t, _, midi in truth:
        best = None
        for j, (p2, t2, _, m2) in enumerate(got):
            if j in used or m2 != midi or abs(t2 - t) > tolerance or (same_part and p2 != part):
                continue
            if best is None or abs(t2 - t) < abs(got[best][1] - t):
                best = j
        if best is not None:
            used.add(best)
            hit += 1
    return hit


def accuracy(truth, got, tolerance=0.2, step=0.05):
    """truth and got: [(part index, start s, end s, midi)]."""
    out = {}
    for name, same in (("pitch_f1", False), ("part_f1", True)):
        hit = _matches(truth, got, tolerance, same)
        out[name] = round(200 * hit / (len(truth) + len(got)), 1) if truth or got else 0.0
    index = collections.defaultdict(set)
    for part, s, e, midi in got:
        for k in range(int(s / step + 0.5), int(e / step + 0.5)):
            index[part, k].add(midi)
    frames = right = 0
    for part, s, e, midi in truth:
        for k in range(int(s / step + 0.5), int(e / step + 0.5)):
            frames += 1
            right += midi in index.get((part, k), ())
    out["frames"] = round(100 * right / frames, 1) if frames else 0.0
    return out
