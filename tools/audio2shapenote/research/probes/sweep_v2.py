#!/usr/bin/env python3
"""Sweep decoder penalties on cached activations. Does not retrain."""
import json
import sys
from pathlib import Path

ROOT = Path("<repo>/tools/audio2shapenote")
sys.path[:0] = [str(ROOT), str(ROOT / "lab")]
import music
import v2
import numpy as np

HERE = Path(__file__).resolve().parent
CACHE = HERE / "v2-cache.npz"
REPORT = json.loads((HERE / "passed-v2.json").read_text())


def load_song():
    if CACHE.exists():
        z = np.load(CACHE)
        return z["note"], z["onset"], z["times"]
    from separate import separate_vocals
    import soundfile as sf
    src = Path("<repo>/Doyle Lawson & Quicksilver - Passed All Sorrow - (original Kbps).mp3")
    voc, sr = separate_vocals(src)
    wav = HERE / "vocals.wav"
    sf.write(wav, voc.T, sr)
    note, onset, times = v2.activations(wav)
    np.savez(CACHE, note=note, onset=onset, times=times)
    return note, onset, times


def score_setting(note, onset, times, x, cands, edges, leap, octave, threshold):
    w = {**v2.WEIGHTS, "move": 0.08, "leap": leap, "octave": octave}
    prob = v2.predict(v2.load_net(v2.find_model())[0], x)
    got = []
    path_prob = prob.reshape(-1, v2.TOP, 4)
    path = v2.viterbi(path_prob, cands, REPORT["sharps"], w)
    sure = np.array([[path_prob[k, list(cands[k]).index(path[k, i]), i] for i in range(4)]
                     for k in range(len(path))])
    notes = [(p, edges[k], edges[k + 1], int(path[k, p])) for k in range(len(path)) for p in range(4)]
    for n, q in zip(notes, sure.reshape(-1)):
        if q >= threshold:
            got.append(n)
    voices = v2.notes_to_grid(got, onset, times, REPORT["beat_seconds"], 2, 2)
    # quarter-note parts for the hymn metric
    parts = [[[su / 2, du / 2, m] for su, du, m in v] for v in voices]
    look = music.plausibility(parts, REPORT["sharps"])
    return look, sum(len(p) for p in parts)


def main():
    note, onset, times = load_song()
    edges = list(np.arange(0, times[-1], v2.SLOT))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = v2.slot_obs(note, times, edges)
    x, cands = v2.features(obs, v2.slot_onsets(onset, times, edges), REPORT["sharps"])
    print("slots", len(edges) - 1)
    for leap in (0.3, 0.8, 1.6, 3.2):
        for octave in (0.0, 0.8, 1.6):
            for threshold in (0.1, 0.2):
                look, n = score_setting(note, onset, times, x, cands, edges, leap, octave, threshold)
                print(f"leap={leap:.1f} oct={octave:.1f} thr={threshold:.1f} notes={n:4d} "
                      f"clash={look['clash']:4.1f} off={look['off_key']:4.1f} "
                      f"leap%={look['big_leap']:4.1f} full={look['all_parts']:5.1f} "
                      f"together={look['together']:5.1f}", flush=True)


if __name__ == "__main__":
    main()
