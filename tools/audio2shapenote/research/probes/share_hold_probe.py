#!/usr/bin/env python3
"""Hold each part across a shared attack grid. Re-strike only when that part already started."""
import sys
from collections import Counter
from pathlib import Path

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(Path(__file__).resolve().parent)]
import music
import dev_leap_check as dev


def share(voices, min_parts=2):
    starts = Counter(su for v in voices for su, _, _ in v)
    attacks = sorted(s for s, c in starts.items() if c >= min_parts)
    end = max((su + du for v in voices for su, du, _ in v), default=0)
    if not attacks:
        return voices
    if attacks[0] != 0 and any(su < attacks[0] for v in voices for su, _, _ in v):
        attacks.insert(0, min(su for v in voices for su, _, _ in v))
    if attacks[-1] < end:
        attacks.append(end)

    def pitch_and_start(notes, a, b):
        covering = [(su, du, m) for su, du, m in notes if su < b and su + du > a]
        if not covering:
            return None, False
        # longest pitch inside the span
        weight = Counter()
        started = False
        for su, du, m in covering:
            weight[m] += min(su + du, b) - max(su, a)
            if a <= su < b:
                started = True
        midi = weight.most_common(1)[0][0]
        return midi, started

    out = []
    for notes in voices:
        written = []
        for a, b in zip(attacks, attacks[1:]):
            midi, started = pitch_and_start(notes, a, b)
            if midi is None:
                continue
            if written and written[-1][2] == midi and written[-1][0] + written[-1][1] == a and not started:
                written[-1][1] += b - a
            else:
                written.append([a, b - a, midi])
        out.append([tuple(n) for n in written])
    return out


def hymn_frames(name, min_parts):
    hymn = next(h for h in dev.HYMNS if h["name"] == name)
    wav, report = dev.classic_report(name)
    note, onset, times = dev.activations(name, wav)
    truth, _ = dev.truth_notes(hymn)
    voices = dev.decode(note, onset, times, report, 3.2, 0.0)
    before = music.accuracy(truth, dev.grid_seconds(voices, report["beat_seconds"]))
    after_voices = share(voices, min_parts)
    after = music.accuracy(truth, dev.grid_seconds(after_voices, report["beat_seconds"]))
    parts = [[[su / 2, du / 2, m] for su, du, m in v] for v in after_voices]
    look = music.plausibility(parts, report["sharps"])
    return before, after, look, sum(len(v) for v in after_voices)


def main():
    print("tuning hymn the-comforter-has-come")
    for m in (2, 3):
        before, after, look, n = hymn_frames("the-comforter-has-come", m)
        print(f"  min={m} frames {before['frames']} -> {after['frames']} part {before['part_f1']} -> {after['part_f1']} "
              f"notes {n} clash {look['clash']} leap {look['big_leap']} together {look['together']}")

    parts, fifths = music.parse_xml(ROOT / "lab/out/audio-import-run/passed-v2b.musicxml")
    voices = []
    for part in parts:
        voices.append([(int(round(float(t) * 2)), max(1, int(round(float(d) * 2))), int(m)) for t, d, m in part])
    print("real song before", music.plausibility(parts, fifths), "notes", sum(len(p) for p in parts))
    for m in (2, 3):
        shared = share(voices, m)
        sp = [[[su / 2, du / 2, midi] for su, du, midi in v] for v in shared]
        print(f"real song min={m}", music.plausibility(sp, fifths), "notes", sum(len(v) for v in shared))


if __name__ == "__main__":
    main()
