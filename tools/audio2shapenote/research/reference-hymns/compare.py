"""Same musical measurements on real four-part gospel hymns (Open Hymnal ABC) and on engine MusicXML.

    python -I compare.py <openhymnal.parquet> <engine.musicxml> [...]
Notes are (onset, duration, midi) in quarter notes. Repeats are not expanded.
"""
import collections
import re
import sys
from fractions import Fraction as F

import pyarrow.parquet as pq
import xml.etree.ElementTree as ET

STEP = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
VOICES = ["S1V1", "S1V2", "S2V1", "S2V2"]
GOSPEL = re.compile(r"Showalter|Lowry|Doane|Kirkpatrick|Bliss|Sweney|Towner|Stebbins|C(?:harles|has\.)? ?H\.? Gabriel|Bradbury|Webster|"
                    r"Sankey|McGranahan|Excell|Fischer|Knapp|Stockton|Hudson|Ackley|Hoffman|Tillman|Unseld|Kieffer")
FIFTHS = dict(C=0, G=1, D=2, A=3, E=4, B=5, F=-1)
MODE = {"": 0, "maj": 0, "m": -3, "min": -3, "dor": -2, "mix": -1, "aeo": -3, "lyd": 1, "phr": -4}


def key_fifths(text):
    m = re.match(r"\s*([A-G])([#b]?)\s*([A-Za-z]*)", text)
    f = FIFTHS[m[1]] + {"#": 7, "b": -7, "": 0}[m[2]]
    return f + MODE[m[3][:3].lower()]


def signature(fifths):
    acc = {}
    for letter in "FCGDAEB"[:max(fifths, 0)]:
        acc[letter] = 1
    for letter in "BEADGCF"[:max(-fifths, 0)]:
        acc[letter] = -1
    return acc


TOKEN = re.compile(r'"[^"]*"|![^!]*!|\{[^}]*\}|\[[KMQL]:[^\]]*\]|\(\d|\|+\]?|:+\|*:*|\[\||\[\d|'
                   r'(?P<acc>\^\^|__|\^|_|=)?(?P<note>[A-Ga-gzx])(?P<oct>[,\']*)(?P<len>\d*(?:/+\d*)?)|'
                   r'(?P<chord>\[)|(?P<end>\](?P<clen>\d*(?:/+\d*)?))|(?P<tie>-)|(?P<broken>[<>]+)')


def duration(text):
    if not text:
        return F(1)
    m = re.match(r"(\d*)(/*)(\d*)", text)
    num = int(m[1] or 1)
    if not m[2]:
        return F(num)
    return F(num, int(m[3])) if m[3] else F(num, 2 ** len(m[2]))


def parse_abc(abc):
    unit = F(re.search(r"^L:\s*(\d+/\d+)", abc, re.M)[1]) * 4
    fifths = key_fifths(re.search(r"^K:\s*(.*)$", abc, re.M)[1])
    streams = collections.defaultdict(str)
    for line in abc.splitlines():
        m = re.match(r"\[V:\s*(\w+)\]\s*(.*)", line)
        if m:
            streams[m[1]] += " " + m[2].split("%")[0]
    if sorted(streams) != VOICES:
        return None
    parts = []
    for v in VOICES:
        t, notes, bar, tie, chord, broken, tuplet = F(0), [], {}, False, None, F(1), [0, F(1)]
        for m in TOKEN.finditer(streams[v]):
            s = m[0]
            if m["note"]:
                d = duration(m["len"]) * unit * broken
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
                    alter = bar.get((letter, octave), signature(fifths).get(letter, 0))
                    midi = 12 * (octave + 1) + STEP[letter] + alter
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
                    d *= duration(m["clen"])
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
            elif s.startswith("|") or s.startswith(":"):
                bar = {}
        parts.append((notes, t))
    if len({end for _, end in parts}) != 1:
        return None
    return [p for p, _ in parts], fifths


def parse_xml(path):
    root = ET.parse(path).getroot()
    fifths = int(root.findtext(".//key/fifths"))
    parts = []
    for part in root.findall("part"):
        div, t, notes, open_tie = 1, F(0), [], False
        prev_start = F(0)
        for measure in part.findall("measure"):
            for el in measure:
                if el.tag == "attributes" and el.findtext("divisions"):
                    div = int(el.findtext("divisions"))
                elif el.tag in ("backup", "forward"):
                    t += F(int(el.findtext("duration")), div) * (1 if el.tag == "forward" else -1)
                elif el.tag == "note":
                    d = F(int(el.findtext("duration") or 0), div)
                    start = prev_start if el.find("chord") is not None else t
                    p = el.find("pitch")
                    if p is not None:
                        midi = (12 * (int(p.findtext("octave")) + 1) + STEP[p.findtext("step")]
                                + int(float(p.findtext("alter") or 0)))
                        stop = any(x.get("type") == "stop" for x in el.findall("tie"))
                        if stop and notes and notes[-1][2] == midi:
                            notes[-1][1] += d
                        else:
                            notes.append([start, d, midi])
                    if el.find("chord") is None:
                        prev_start = t
                        t += d
        parts.append(notes)
    return parts, fifths


SHAPES = {"major or minor": [{0, 4, 7}, {0, 3, 7}], "dominant 7th": [{0, 4, 7, 10}],
          "other named chord": [{0, 3, 6}, {0, 4, 8}, {0, 3, 7, 10}, {0, 4, 7, 11}, {0, 3, 6, 10}, {0, 3, 6, 9}]}


def chord_kind(pcs):
    for name, shapes in SHAPES.items():
        if name != "major or minor" and len(pcs) < 3:
            continue
        if any(pcs <= {(x + r) % 12 for x in s} for s in shapes for r in range(12)):
            return name
    return "no chord (clash)"


def measure(pieces):
    c = collections.defaultdict(collections.Counter)
    ranges = collections.defaultdict(list)
    for parts, fifths in pieces:
        scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
        for i, notes in enumerate(parts):
            for a, b in zip(notes, notes[1:]):
                if b[0] - (a[0] + a[1]) > 2:
                    continue
                x = abs(b[2] - a[2])
                c[f"move{i}"]["same" if x == 0 else "step" if x <= 2 else "3rd" if x <= 4 else
                              "4th-5th" if x <= 7 else "6th+"] += 1
            for _, d, midi in notes:
                c["scale"]["outside" if midi % 12 not in scale else "inside"] += 1
                c["length"]["< eighth" if d < F(1, 2) else "eighth to < quarter" if d < 1 else
                            "quarter to half" if d <= 2 else "> half"] += 1
                ranges[i].append(midi)
        edges = sorted({e for notes in parts for t, d, _ in notes for e in (t, t + d)})
        active = [dict() for _ in parts]
        for i, notes in enumerate(parts):
            for t, d, midi in notes:
                for e in edges:
                    if t <= e < t + d:
                        active[i][e] = midi
        for a, b in zip(edges, edges[1:]):
            sounding = [p[a] for p in active if a in p]
            if sounding:
                c["voices"][len(sounding)] += float(b - a)
            if len(sounding) >= 3:
                c["chord"][chord_kind({m % 12 for m in sounding})] += float(b - a)
        onsets = collections.Counter(t for notes in parts for t, _, _ in notes)
        for t, n in onsets.items():
            c["together"][n] += n
    return c, ranges


def pct(counter, key):
    total = sum(counter.values())
    return 100 * counter[key] / total if total else 0


def main():
    rows = pq.read_table(sys.argv[1]).to_pylist()
    hymns, skipped, titles = [], 0, []
    for r in rows:
        music = " ".join(re.findall(r"^C:\s*(.*(?:Music|Setting).*)$", r["abc"], re.M))
        music = music[music.find("Music"):]
        if not GOSPEL.search(music):
            continue
        try:
            got = parse_abc(r["abc"])
        except (KeyError, ValueError, TypeError, ZeroDivisionError):
            got = None
        if got:
            hymns.append(got)
            titles.append(re.search(r"^T:\s*(.*)$", r["abc"], re.M)[1])
        else:
            skipped += 1
    print(f"hymns measured: {len(hymns)}, skipped (not 4 voices or voice lengths disagree): {skipped}")
    print("; ".join(titles))
    columns = [("real hymns", measure(hymns))]
    for path in sys.argv[2:]:
        columns.append((path.rsplit("/", 1)[-1], measure([parse_xml(path)])))

    def row(label, fn):
        print(f"{label:34}" + "".join(f"{fn(c, r):>16}" for _, (c, r) in columns))

    print(f"{'':34}" + "".join(f"{n[:15]:>16}" for n, _ in columns))
    row("notes", lambda c, r: sum(c["scale"].values()))
    row("outside the key %", lambda c, r: f"{pct(c['scale'], 'outside'):.1f}")
    for i, name in enumerate(["part 1 (top)", "part 2", "part 3", "part 4 (bass)"]):
        print(f"-- {name}: move to the next note")
        for k in ["same", "step", "3rd", "4th-5th", "6th+"]:
            row(f"   {k} %", lambda c, r: f"{pct(c[f'move{i}'], k):.0f}")
        row("   range, 2nd-98th pct (semitones)",
            lambda c, r: (lambda s: s[int(.98 * (len(s) - 1))] - s[int(.02 * (len(s) - 1))])(sorted(r[i]))
            if len(c) else 0)
    print("-- chords, share of time with 3+ parts sounding")
    for k in ["major or minor", "dominant 7th", "other named chord", "no chord (clash)"]:
        row(f"   {k} %", lambda c, r: f"{pct(c['chord'], k):.1f}")
    print("-- how many parts sound together (share of sounding time)")
    for k in (4, 3, 2, 1):
        row(f"   {k} %", lambda c, r: f"{pct(c['voices'], k):.0f}")
    print("-- note attacks shared by N parts")
    for k in (4, 3, 2, 1):
        row(f"   {k} %", lambda c, r: f"{pct(c['together'], k):.0f}")
    print("-- note lengths")
    for k in ["< eighth", "eighth to < quarter", "quarter to half", "> half"]:
        row(f"   {k} %", lambda c, r: f"{pct(c['length'], k):.0f}")


if __name__ == "__main__":
    main()
