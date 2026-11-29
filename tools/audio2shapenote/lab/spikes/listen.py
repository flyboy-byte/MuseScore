"""Write the current engine's score and the searched model's score (best three averaged) for one recording.

Timing, key, meter and voicing come from the current engine; only the notes differ. The model is decoded in 0.2 s
slots as tested, then read onto the engine's eighth-note grid, with the engine's one-beat rest closing applied.
"""
import shutil
import tempfile
from pathlib import Path

import numpy as np

GRID = 2  # slots per beat


def render(nets, predict, decode, ranked, audio, ct):
    ev, d, lab, night = ct.ev, ct.d, ct.lab, ct.night
    out = lab.OUT / "listen"
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=d.CACHE) as tmp:
        tmp = Path(tmp)
        tracer = night.Tracer(lab.ENGINE, lab.OUT / "listen" / "cache")
        report, _ = tracer.run(audio, [], {}, tmp)
        engine = tracer.engine
        shutil.copy(report["output"], out / "current.musicxml")
        source = tmp / f"listen-{audio.stat().st_size}.wav"
        if report["separated"]:
            import soundfile as sf
            import separate
            voc, sr = separate.separate_vocals(audio)
            sf.write(source, voc.T, sr)
        else:
            source = audio
        (d.CACHE / (source.stem + ".npz")).unlink(missing_ok=True)
        note, onset, times = d.activations(source)
        (d.CACHE / (source.stem + ".npz")).unlink(missing_ok=True)

    s = ev.labelled(note, onset, times, list(np.arange(0, times[-1], ev.SLOT)), report["sharps"], [])
    probs = [predict(n, s["x"]) for n in nets]
    got = decode(sum(probs) / len(probs), s, ranked[0]["config"])[ranked[0]["threshold"]]

    beats = np.asarray(report["beat_seconds"])
    at = np.interp(np.arange((len(beats) - 1) * GRID + 1) / GRID, np.arange(len(beats)), beats)
    voices = []
    for part in range(4):
        mine = [(a, b, m) for p, a, b, m in got if p == part]
        notes = []  # [start slot, length, midi]
        for k, (a, b) in enumerate(zip(at, at[1:])):
            mid = (a + b) / 2
            m = next((m for s0, e0, m in mine if s0 <= mid < e0), None)
            if m is None:
                continue
            i, j = np.searchsorted(times, [a - 0.08, a + 0.08])
            struck = 21 <= m <= 108 and onset[i:j + 1, m - 21].max(initial=0) > 0.5
            if notes and notes[-1][2] == m and notes[-1][0] + notes[-1][1] == k and not struck:
                notes[-1][1] += 1
            else:
                notes.append([k, 1, m])
        for prev, nxt in zip(notes, notes[1:]):  # the engine's legato: close rests up to one beat
            if 0 < nxt[0] - prev[0] - prev[1] <= GRID:
                prev[1] = nxt[0] - prev[0]
        voices.append([tuple(n) for n in notes])

    names = report["voices"]
    voice_set = next(sets[4] for sets in engine.ENSEMBLES.values() if [v[0] for v in sets[4]] == names)
    score, _ = engine.build_score(voices, voice_set, report["bpm"], int(report["time_signature"].split("/")[0]),
                                  round(report["pickup_beats"] * GRID), GRID, report["sharps"], report["system"],
                                  "NEW MODEL - " + audio.stem)
    score.write("musicxml", fp=str(out / "model.musicxml"))
    print(f"{report['ensemble']}, {report['bpm']} BPM, separated {report['separated']}")
    print("notes per part, model:", {n: len(v) for n, v in zip(names, voices)})
    print("written to", out)
