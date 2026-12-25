#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Checks that a conversion report can be reviewed and rewritten. No audio model."""
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import adjust

FIXTURE = HERE / "lab" / "out" / "audio-import-run" / "passed-studio.json"


def midi_rows(report):
    return [(n["voice"], float(n["beat"]), adjust.midi_of(n["pitch"]), float(n["beats"]))
            for n in report["notes"]]


def rewrite_to(report_path, dest, extra):
    code = adjust.main(["rewrite", str(report_path), "-o", str(dest), *extra])
    if code != 0:
        raise SystemExit(f"rewrite failed: {extra}")
    return adjust.load(dest.with_suffix(".json"))


def main():
    if not FIXTURE.is_file():
        raise SystemExit(f"missing fixture {FIXTURE}")
    original = adjust.load(FIXTURE)
    assert len(original["notes"]) > 0
    assert original["sharps"] == 4
    assert float(original["bpm"]) == 78.0
    heard = adjust.listen_beside(FIXTURE)
    assert heard is not None
    shown = adjust.listen_review(heard)
    assert "82.4%" in shown
    assert "m.11" in shown and "m.43" in shown

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        identity = rewrite_to(FIXTURE, tmp / "identity.musicxml", [])
        assert len(identity["notes"]) == len(original["notes"])
        assert midi_rows(identity) == midi_rows(original)
        assert identity["sharps"] == 4
        assert float(identity["bpm"]) == 78.0
        assert identity.get("beat_seconds") == original.get("beat_seconds")
        again = rewrite_to(tmp / "identity.json", tmp / "identity2.musicxml", [])
        assert midi_rows(again) == midi_rows(identity)

        keyed = rewrite_to(FIXTURE, tmp / "keyed.musicxml", ["--key", "3"])
        assert keyed["sharps"] == 3
        assert [row[2] for row in midi_rows(keyed)] == [row[2] for row in midi_rows(original)]
        assert any(a["pitch"] != b["pitch"] or a.get("shape") != b.get("shape")
                   for a, b in zip(original["notes"], keyed["notes"]))

        timed = rewrite_to(FIXTURE, tmp / "timed.musicxml", ["--bpm", "72"])
        assert float(timed["bpm"]) == 72.0
        assert midi_rows(timed) == midi_rows(original)
        assert timed.get("beat_seconds") == original.get("beat_seconds")

        dropped = rewrite_to(FIXTURE, tmp / "dropped.musicxml", ["--drop", "Bass", "19.0"])
        assert len(dropped["notes"]) == len(original["notes"]) - 1
        assert not any(n["voice"] == "Bass" and abs(n["beat"] - 19.0) < 1e-6 for n in dropped["notes"])
        kept = {(n["voice"], n["beat"], adjust.midi_of(n["pitch"])) for n in dropped["notes"]}
        for note in original["notes"]:
            if note["voice"] == "Bass" and abs(note["beat"] - 19.0) < 1e-6:
                continue
            assert (note["voice"], note["beat"], adjust.midi_of(note["pitch"])) in kept

        moved = rewrite_to(FIXTURE, tmp / "moved.musicxml", ["--move", "Lead", "12.0", "-1"])
        lead = next(n for n in moved["notes"] if n["voice"] == "Lead" and abs(n["beat"] - 12.0) < 1e-6)
        was = next(n for n in original["notes"] if n["voice"] == "Lead" and abs(n["beat"] - 12.0) < 1e-6)
        assert adjust.midi_of(lead["pitch"]) == adjust.midi_of(was["pitch"]) - 1
        assert len(moved["notes"]) == len(original["notes"])

        octaved = rewrite_to(FIXTURE, tmp / "octaved.musicxml", ["--octave", "Baritone", "32.0", "down"])
        bari = next(n for n in octaved["notes"] if n["voice"] == "Baritone" and abs(n["beat"] - 32.0) < 1e-6)
        assert adjust.midi_of(bari["pitch"]) == adjust.midi_of("B2") - 12

        # One adjacent same-pitch pair on the fixture.
        pair = None
        by_voice = {}
        for note in original["notes"]:
            by_voice.setdefault(note["voice"], []).append(note)
        for voice, notes in by_voice.items():
            notes = sorted(notes, key=lambda n: n["beat"])
            for a, b in zip(notes, notes[1:]):
                if a["pitch"] == b["pitch"] and abs(a["beat"] + a["beats"] - b["beat"]) < 1e-6:
                    pair = (voice, a["beat"], a["beats"] + b["beats"], a["pitch"])
                    break
            if pair:
                break
        assert pair, "fixture has no repeated neighbour to join"
        joined = rewrite_to(FIXTURE, tmp / "joined.musicxml", ["--join", pair[0], str(pair[1])])
        assert len(joined["notes"]) == len(original["notes"]) - 1
        kept_note = next(n for n in joined["notes"]
                         if n["voice"] == pair[0] and abs(n["beat"] - pair[1]) < 1e-6)
        assert kept_note["pitch"] == pair[3]
        assert abs(kept_note["beats"] - pair[2]) < 1e-6

        missing = tmp / "missing.musicxml"
        try:
            adjust.main(["rewrite", str(FIXTURE), "--drop", "Lead", "999", "-o", str(missing)])
        except SystemExit:
            pass
        else:
            raise SystemExit("unknown note id should fail")
        assert not missing.exists()

    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
