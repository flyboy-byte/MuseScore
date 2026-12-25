#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Joint four-part decoder: Basic Pitch activations -> part model -> chord-aware notes.

Classic timing, key, meter and voicing stay in audio2shapenote.py. This module only
chooses the four pitches. Weights are optional; without them the caller keeps classic.
"""
import os
from pathlib import Path

import numpy as np

TOP, SLOT = 12, 0.2
OFFSETS = [-24, -19, -12, -7, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 7, 12, 19, 24]
# leap 3.2 chosen 2026-12-24 on tuning hymns: frames held, leaps fell.
# Held-out hymns: frames unchanged, leaps 1.6 -> 1.4. Real song leaps 8.1 -> 6.3.
WEIGHTS = dict(clash=1.0, offkey=0.4, move=0.03, leap=3.2)
CHORDS = [{0, 4, 7}, {0, 3, 7}, {0, 4, 7, 10}]
RARE = [{0, 3, 6}, {0, 4, 8}, {0, 3, 7, 10}, {0, 4, 7, 11}, {0, 3, 6, 10}, {0, 3, 6, 9}]


def is_chord(pcs):
    shapes = CHORDS + RARE if len(pcs) >= 3 else CHORDS[:2]
    return any(pcs <= {(x + r) % 12 for x in s} for s in shapes for r in range(12))


def chord_table():
    table = np.zeros(4096, bool)
    for m in range(4096):
        table[m] = is_chord({i for i in range(12) if m >> i & 1}) if m else True
    return table


CHORD = chord_table()


def model_candidates():
    env = os.environ.get("AUDIO2SHAPENOTE_MODEL")
    here = Path(__file__).resolve().parent
    out = []
    if env:
        out.append(Path(env))
    out += [
        here / "models" / "part-model.npz",
        here / "lab" / "out" / "train" / "model.npz",
    ]
    return out


def find_model():
    for path in model_candidates():
        if path.is_file():
            return path
    return None


def load_net(path):
    z = np.load(path)
    net = {k: z[k] for k in ("mean", "std", "p0", "p1", "p2", "p3", "p4", "p5")}
    threshold = float(z["threshold"]) if "threshold" in z.files else 0.1
    smooth = float(z["smooth"]) if "smooth" in z.files else 0.03
    return net, threshold, smooth


def predict(net, x):
    a = (x - net["mean"]) / net["std"]
    a = np.maximum(a @ net["p0"] + net["p3"], 0)
    a = np.maximum(a @ net["p1"] + net["p4"], 0)
    return 1 / (1 + np.exp(-np.clip(a @ net["p2"] + net["p5"], -30, 30)))


def activations(wav):
    from basic_pitch import ICASSP_2022_MODEL_PATH
    from basic_pitch.inference import Model, run_inference
    from basic_pitch.note_creation import model_frames_to_time

    onnx = Path(ICASSP_2022_MODEL_PATH).parent / "nmp.onnx"
    model = Model(onnx if onnx.exists() else ICASSP_2022_MODEL_PATH)
    out = run_inference(str(wav), model)
    note, onset = out["note"], out["onset"]
    return note, onset, model_frames_to_time(len(note))


def slot_obs(note, times, edges):
    obs = np.zeros((len(edges) - 1, 88))
    for k, (a, b) in enumerate(zip(edges, edges[1:])):
        i, j = np.searchsorted(times, [a + 0.15 * (b - a), b - 0.1 * (b - a)])
        obs[k] = note[i:max(j, i + 1)].mean(axis=0) if i < len(note) else 0
    return obs


def slot_onsets(onset, times, edges):
    out = np.zeros((len(edges) - 1, 88), np.float32)
    for k, when in enumerate(edges[:-1]):
        i, j = np.searchsorted(times, [when - 0.07, when + 0.07])
        if i < len(onset):
            out[k] = onset[i:j + 1].max(axis=0)
    return out


def features(obs, onset_at, fifths):
    slots = len(obs)
    pad = np.zeros((slots + 4, 88 + 48))
    pad[2:-2, 24:112] = obs
    cands = np.sort(np.argsort(obs, axis=1)[:, ::-1][:, :TOP], axis=1)[:, ::-1]
    k = np.repeat(np.arange(slots), TOP)
    p = cands.reshape(-1)
    window = np.stack([pad[k + 2 + dk, p + 24 + dp] for dk in range(-2, 3) for dp in OFFSETS], axis=1)
    strong = np.where(obs > 0.25, obs, 0)
    above = strong[:, ::-1].cumsum(axis=1)[:, ::-1] - strong
    below = strong.cumsum(axis=1) - strong
    centre = (strong * np.arange(88)).sum() / max(strong.sum(), 1e-9)
    tonic = (7 * fifths) % 12
    extra = np.column_stack([onset_at[k, p], (p + 21 - 57) / 10, (p - centre) / 10, above[k, p] / 2, below[k, p] / 2,
                             np.eye(12)[(p + 21 - tonic) % 12]])
    return np.hstack([window, extra]).astype(np.float32), cands + 21


def viterbi(prob, cands, fifths, w, beam=120):
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    states, scores, backs = [], [], []
    for k in range(len(prob)):
        lp = np.log(prob[k] + 1e-5)
        best = [np.argsort(lp[:, i])[::-1][:5] for i in range(4)]
        grid = np.stack(np.meshgrid(*best, indexing="ij"), axis=-1).reshape(-1, 4)
        combos = cands[k][grid]
        em = sum(lp[grid[:, i], i] for i in range(4))
        mask = np.bitwise_or.reduce(1 << (combos % 12), axis=1)
        em = em - w["clash"] * ~CHORD[mask] - w["offkey"] * np.isin(combos % 12, list(scale), invert=True).sum(1)
        keep = np.argsort(em)[::-1][:beam]
        combos, em = combos[keep], em[keep]
        if k:
            delta = np.abs(combos[:, None, :] - states[-1][None, :, :])
            cost = (w["move"] * np.minimum(delta, 12).sum(2)
                    + w["leap"] * (delta >= 8).sum(2)
                    + w.get("octave", 0) * (delta >= 12).sum(2))
            total = scores[-1][None, :] - cost
            b = total.argmax(1)
            em = em + total[np.arange(len(combos)), b]
            backs.append(b)
        states.append(combos)
        scores.append(em)
    path = [int(scores[-1].argmax())]
    for k in range(len(prob) - 1, 0, -1):
        path.append(int(backs[k - 1][path[-1]]))
    return np.array([states[k][i] for k, i in enumerate(path[::-1])])


def break_triples(path, sure, cands, prob, fifths):
    """Move the weakest head off a pitch that three or four parts share.

    Two parts on one pitch stay. The replacement has to stay in the key and
    keep a chord. Measured 2026-12-24: held-out frames stayed 93.0, song
    clash stayed 4.5, three-part slots fell from 37 to 3.
    """
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    path = path.copy()
    sure = sure.copy()
    for k in range(len(path)):
        counts = {}
        for midi in path[k]:
            counts[int(midi)] = counts.get(int(midi), 0) + 1
        triple = next((midi for midi, n in counts.items() if n >= 3), None)
        if triple is None:
            continue
        members = [i for i in range(4) if int(path[k, i]) == triple]
        weaker = min(members, key=lambda i: sure[k, i])
        for idx in np.argsort(prob[k, :, weaker])[::-1]:
            midi = int(cands[k, idx])
            if midi == triple:
                continue
            trial = path[k].copy()
            trial[weaker] = midi
            if sum(int(p) == midi for p in trial) >= 3:
                continue
            pcs = {int(p) % 12 for p in trial}
            if not is_chord(pcs) or any((int(p) % 12) not in scale for p in trial):
                continue
            path[k] = trial
            sure[k, weaker] = float(prob[k, idx, weaker])
            break
    return path, sure


def decode_slots(prob, cands, edges, fifths, smooth, threshold):
    prob = prob.reshape(-1, TOP, 4)
    weights = {**WEIGHTS, "move": smooth, "leap": WEIGHTS["leap"]}
    path = viterbi(prob, cands, fifths, weights)
    sure = np.array([[prob[k, list(cands[k]).index(path[k, i]), i] for i in range(4)]
                     for k in range(len(path))])
    path, sure = break_triples(path, sure, cands, prob, fifths)
    notes = [(p, edges[k], edges[k + 1], int(path[k, p])) for k in range(len(path)) for p in range(4)]
    flat = sure.reshape(-1)
    return [n for n, q in zip(notes, flat) if q >= threshold]


def notes_to_grid(got, onset, times, beat_seconds, grid=2, legato_slots=2):
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * grid + 1) / grid, np.arange(len(beats)), beats)
    voices = []
    for part in range(4):
        mine = [(a, b, m) for p, a, b, m in got if p == part]
        notes = []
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
        for prev, nxt in zip(notes, notes[1:]):
            if 0 < nxt[0] - prev[0] - prev[1] <= legato_slots:
                prev[1] = nxt[0] - prev[0]
        voices.append([tuple(n) for n in notes])
    return voices


# Shared syllable attacks. 0.65 chosen 2026-12-24 on tuning hymns: note match rose,
# and every detected attack on those hymns landed on a written note start.
SYLLABLE = 0.65


def syllable_slots(onset, times, beat_seconds, grid=2):
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * grid + 1) / grid, np.arange(len(beats)), beats)
    curve = onset.max(axis=1)
    slots, last = [], -1e9
    for i in range(1, len(curve) - 1):
        if curve[i] >= SYLLABLE and curve[i] >= curve[i - 1] and curve[i] >= curve[i + 1] and times[i] - last >= 0.14:
            k = int(np.argmin(np.abs(at - times[i])))
            if abs(at[k] - times[i]) <= 0.16:
                slots.append(k)
            last = float(times[i])
    return sorted(set(slots))


def share_rhythm(voices, onset, times, beat_seconds, grid=2):
    """Keep each part's pitches. Start a new note when the singers attack together."""
    attacks = set(syllable_slots(onset, times, beat_seconds, grid))
    if not attacks:
        return voices
    end = max((su + du for v in voices for su, du, _ in v), default=0)
    out = []
    for notes in voices:
        pitch = [None] * end
        for su, du, midi in notes:
            for s in range(su, min(end, su + du)):
                pitch[s] = midi
        written = []
        for s in range(end):
            midi = pitch[s]
            if midi is None:
                continue
            if written and written[-1][0] + written[-1][1] == s and written[-1][2] == midi and s not in attacks:
                written[-1][1] += 1
            else:
                written.append([s, 1, midi])
        out.append([tuple(n) for n in written])
    return out


def hold_wide_baritone(voices):
    """Keep the previous Baritone pitch across a leap of an octave or more.

    The hold happens only when that previous pitch still makes a chord with the
    other parts. Measured 2026-12-24 on the male quartet score: song leaps 67 to
    64, clash 4.5 to 4.0. Held-out hymns did not trigger it, and their frames
    stayed 93.0.
    """
    if len(voices) < 4:
        return voices
    baritone = 2

    def sounding(slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]

    written = []
    for su, du, midi in voices[baritone]:
        midi = int(midi)
        if written:
            prev = written[-1]
            gap = su - (prev[0] + prev[1])
            if abs(midi - prev[2]) >= 12 and gap <= 4:
                now = sounding(su)
                now[baritone] = prev[2]
                pcs = {int(m) % 12 for m in now if m is not None}
                if is_chord(pcs):
                    midi = prev[2]
        written.append((su, du, midi))
    out = [list(part) for part in voices]
    out[baritone] = written
    return out


def give_missing_unison(voices, note, times, beat_seconds, fifths, floor=0.45):
    """Lift a doubled part onto a strong pitch the page left out.

    Fires only when two parts share a pitch and Basic Pitch hears an in-key
    note at or above `floor` that nobody wrote. The weaker doubled part takes
    that pitch when the four notes still chord, stay in high-to-low order, and
    do not add a leap of a sixth or more. Measured 2026-12-24: held-out frames
    93.0 to 93.7, part F1 89.6 to 89.9, clash and leaps unchanged. Song clash
    stayed 4.0, real leaps stayed 64, Bass match stayed 84/148, Lead=Baritone
    unison 21.3 to 18.0.
    """
    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)

    def sounding(slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]

    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(slot) for slot in range(end)]
    for slot, now in enumerate(grid):
        if any(m is None for m in now):
            continue
        counts = {}
        for midi in now:
            counts[midi] = counts.get(midi, 0) + 1
        doubled = [midi for midi, n in counts.items() if n == 2]
        if len(doubled) != 1 or len(counts) != 3:
            continue
        t0 = at[slot]
        t1 = at[min(slot + 1, len(at) - 1)]
        i, j = np.searchsorted(times, [t0, t1])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        target = None
        for k in np.argsort(bp)[::-1][:8]:
            midi = 21 + int(k)
            if bp[k] < floor:
                break
            if midi not in now and (midi % 12) in scale:
                target = midi
                break
        if target is None:
            continue
        members = [p for p in range(4) if now[p] == doubled[0]]
        weaker = min(members, key=lambda p: float(bp[now[p] - 21]) if 21 <= now[p] <= 108 else 0.0)
        trial = list(now)
        trial[weaker] = target
        if not (trial[0] >= trial[1] >= trial[2] >= trial[3]):
            continue
        if not is_chord({int(m) % 12 for m in trial}):
            continue
        if slot and grid[slot - 1][weaker] is not None:
            prev = grid[slot - 1][weaker]
            if abs(target - prev) >= 8 and abs(now[weaker] - prev) < 8:
                continue
        if slot + 1 < len(grid) and grid[slot + 1][weaker] is not None:
            nxt = grid[slot + 1][weaker]
            if abs(target - nxt) >= 8 and abs(now[weaker] - nxt) < 8:
                continue
        grid[slot] = trial

    out = []
    for part in range(4):
        notes = []
        for su, du, midi in voices[part]:
            start, cur = su, int(midi)
            for slot in range(su, su + du):
                want = int(grid[slot][part]) if slot < len(grid) and grid[slot][part] is not None else cur
                if want != cur:
                    if slot > start:
                        notes.append((start, slot - start, cur))
                    start, cur = slot, want
            notes.append((start, su + du - start, cur))
        out.append(notes)
    return out


def decode_voices(wav, fifths, beat_seconds, grid=2, legato_slots=2):
    path = find_model()
    if path is None:
        raise FileNotFoundError("part model weights not found")
    net, threshold, smooth = load_net(path)
    note, onset, times = activations(wav)
    # Half-beat slots, measured 2026-12-24: held-out frames 93.68 to 94.03.
    # The 0.2 s slots stay available as SLOT for the older probes.
    beats = np.asarray(beat_seconds, float)
    edges = list(np.interp(np.arange((len(beats) - 1) * grid + 1) / grid, np.arange(len(beats)), beats))
    if not edges:
        edges = list(np.arange(0, times[-1], SLOT))
    if edges[-1] < times[-1]:
        edges.append(float(times[-1]))
    obs = slot_obs(note, times, edges)
    x, cands = features(obs, slot_onsets(onset, times, edges), fifths)
    got = decode_slots(predict(net, x), cands, edges, fifths, smooth, threshold)
    voices = notes_to_grid(got, onset, times, beat_seconds, grid, legato_slots)
    voices = share_rhythm(voices, onset, times, beat_seconds, grid)
    voices = hold_wide_baritone(voices)
    voices = give_missing_unison(voices, note, times, beat_seconds, fifths)
    voices = follow_louder_bass(voices, wav, note, times, beat_seconds, fifths)
    voices = cover_tracked_class(voices, wav, note, times, beat_seconds, fifths)
    voices = reassign_explained_bass(voices, wav, note, times, beat_seconds, fifths)
    voices = hold_loud_leap(voices, wav, beat_seconds)
    voices = rewrite_leaping_class(voices, wav, beat_seconds, fifths)
    voices = join_leap_next(voices, wav, note, times, beat_seconds)
    voices = rewrite_leap_source(voices, wav, note, times, beat_seconds)
    voices = join_leap_helper(voices, wav, note, times, beat_seconds)
    voices = cover_downbeat_class(voices, wav, note, times, beat_seconds, fifths)
    voices = lift_other_unison(voices, wav, note, times, beat_seconds, fifths)
    voices = follow_downbeat_bass(voices, wav, note, times, beat_seconds)
    voices = follow_heard_bass_class(voices, wav, note, times, beat_seconds)
    return voices, str(path)


def hold_loud_leap(voices, wav, beat_seconds):
    """Keep the previous pitch across a leap that leaves the loudest class.

    Fires only when the destination class is not the loudest vocal CQT class
    on that beat and the source class is. Holding the source must keep SATB
    order and a legal chord on every slot of the destination note. Bass is
    left alone when the written destination already matches the tracked pitch
    within 1.5 semitones. Measured 2026-12-24 on the half-beat score: held-out
    frames 94.03 to 94.05, part F1 90.26 to 90.31. Song leaps 24 to 22, clash
    stayed 4.5, Bass match stayed 87/148, sung class stayed 116/148.
    """
    import librosa

    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    hop = 512
    cqt = np.abs(librosa.cqt(y, sr=sr, hop_length=hop, fmin=librosa.midi_to_hz(36),
                             n_bins=48, bins_per_octave=12))
    cqt_times = librosa.frames_to_time(np.arange(cqt.shape[1]), sr=sr, hop_length=hop)
    f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=hop)
    midi = np.full(len(f0), np.nan)
    ok = voiced & np.isfinite(f0)
    midi[ok] = librosa.hz_to_midi(f0[ok])
    beats = np.asarray(beat_seconds, float)

    def sounding(slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]

    def loudest_class(t0, t1):
        mask = (cqt_times >= t0) & (cqt_times < t1)
        if not np.any(mask):
            return None
        mag = cqt[:, mask].mean(axis=1)
        best = {}
        for i, value in enumerate(mag):
            pc = (36 + i) % 12
            best[pc] = max(best.get(pc, 0.0), float(value))
        return max(best, key=best.get)

    def sung_median(t0, t1):
        a = int(round(t0 * sr / hop))
        b = int(round(t1 * sr / hop))
        window = midi[max(0, a):max(a + 1, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            return None
        return float(np.median(window))

    def order_ok(trial):
        heard = [m for m in trial if m is not None]
        return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))

    holds = []
    for part, notes in enumerate(voices):
        for prev, dest in zip(notes, notes[1:]):
            gap = dest[0] - (prev[0] + prev[1])
            src, dst = int(prev[2]), int(dest[2])
            if gap > 4 or abs(dst - src) < 8:
                continue
            beat = int(dest[0]) // 2
            if beat >= len(beats) - 1:
                t0 = float(beats[min(beat, len(beats) - 1)])
                t1 = t0 + 0.5
            else:
                t0, t1 = float(beats[beat]), float(beats[beat + 1])
            loud = loudest_class(t0, t1)
            if loud is None or (dst % 12) == loud or (src % 12) != loud:
                continue
            if part == 3:
                sung = sung_median(t0, t1)
                if sung is not None and abs(dst - sung) <= 1.5:
                    continue
            legal = True
            for slot in range(dest[0], dest[0] + dest[1]):
                now = sounding(slot)
                trial = list(now)
                trial[part] = src
                heard = [m for m in trial if m is not None]
                if len(heard) < 2 or not order_ok(trial) or not is_chord({int(m) % 12 for m in heard}):
                    legal = False
                    break
            if legal:
                holds.append((part, dest[0], dest[1], src))

    if not holds:
        return voices
    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(slot) for slot in range(end)]
    for part, start, dur, src in holds:
        for slot in range(start, start + dur):
            if slot < len(grid):
                grid[slot] = list(grid[slot])
                grid[slot][part] = src

    out = []
    for part in range(len(voices)):
        written = []
        for su, du, midi_n in voices[part]:
            start, cur = su, int(midi_n)
            for slot in range(su, su + du):
                want = int(grid[slot][part]) if slot < len(grid) and grid[slot][part] is not None else cur
                if want != cur:
                    if slot > start:
                        written.append((start, slot - start, cur))
                    start, cur = slot, want
            written.append((start, su + du - start, cur))
        out.append(written)
    return out


def rewrite_leaping_class(voices, wav, beat_seconds, fifths):
    """Put a missing sung class on a leaping note when that rewrite drops a leap.

    Fires only on a heard beat whose in-key sung class is absent from the
    chord at the beat start, and only on a note that is the source or
    destination of a real leap. The whole note moves to an in-range pitch of
    that class. Order and chord must survive, the rewrite must not create a
    new real leap, and the real-leap count must fall. Measured 2026-12-24
    after the loud-class leap hold, with hymn pyin caches read as MIDI:
    held-out frames stayed 94.05 and hymns did not move. Song leaps 22 to 21,
    clash stayed 4.5, Bass match stayed 87/148, sung class 116/148 to 117/148.
    """
    import librosa

    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    ranges = ((55, 81), (50, 72), (43, 67), (36, 55))
    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    hop = 512
    f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=hop)
    midi = np.full(len(f0), np.nan)
    ok = voiced & np.isfinite(f0)
    midi[ok] = librosa.hz_to_midi(f0[ok])
    beats = np.asarray(beat_seconds, float)

    def sounding(slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]

    def order_ok(trial):
        heard = [m for m in trial if m is not None]
        return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))

    def sung_pc(beat):
        if beat < 0 or beat >= len(beats) - 1:
            return None
        a = int(round(float(beats[beat]) * sr / hop))
        b = int(round(float(beats[beat + 1]) * sr / hop))
        window = midi[max(0, a):max(a + 1, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            return None
        return int(round(float(np.median(window)))) % 12

    def is_leap(prev, dest):
        gap = dest[0] - (prev[0] + prev[1])
        return gap <= 4 and abs(int(dest[2]) - int(prev[2])) >= 8

    def real_leaps(parts):
        count = 0
        for notes in parts:
            for prev, dest in zip(notes, notes[1:]):
                if is_leap(prev, dest):
                    count += 1
        return count

    def note_at(part_notes, slot):
        for i, note in enumerate(part_notes):
            if note[0] <= slot < note[0] + note[1]:
                return i, note
        return None, None

    def rewrite_note(parts, part, idx, pitch):
        out = [list(notes) for notes in parts]
        su, du, _old = out[part][idx]
        out[part][idx] = (su, du, int(pitch))
        return out

    def note_legal(parts, part, idx, pitch):
        su, du, _old = parts[part][idx]
        trial = rewrite_note(parts, part, idx, pitch)
        for slot in range(su, su + du):
            now = [next((m for s, d, m in notes if s <= slot < s + d), None) for notes in trial]
            heard = [m for m in now if m is not None]
            if len(heard) < 2 or not order_ok(now) or not is_chord({int(m) % 12 for m in heard}):
                return False
        notes = trial[part]
        old = parts[part]
        prev = notes[idx - 1] if idx else None
        nxt = notes[idx + 1] if idx + 1 < len(notes) else None
        old_prev = old[idx - 1] if idx else None
        old_nxt = old[idx + 1] if idx + 1 < len(old) else None
        if prev and is_leap(prev, notes[idx]) and not (old_prev and is_leap(old_prev, old[idx])):
            return False
        if nxt and is_leap(notes[idx], nxt) and not (old_nxt and is_leap(old[idx], old_nxt)):
            return False
        return True

    def leaping_note(parts, part, idx):
        notes = parts[part]
        if idx and is_leap(notes[idx - 1], notes[idx]):
            return True
        if idx + 1 < len(notes) and is_leap(notes[idx], notes[idx + 1]):
            return True
        return False

    changed = True
    while changed:
        changed = False
        before = real_leaps(voices)
        best = None
        for beat in range(len(beats) - 1):
            pc = sung_pc(beat)
            if pc is None or pc not in scale:
                continue
            slot = beat * 2
            now = sounding(slot)
            if any(m is not None and int(m) % 12 == pc for m in now):
                continue
            for part in range(4):
                idx, note = note_at(voices[part], slot)
                if note is None or not leaping_note(voices, part, idx):
                    continue
                lo, hi = ranges[part]
                for cand in range(lo, hi + 1):
                    if cand % 12 != pc or cand == int(note[2]):
                        continue
                    if not note_legal(voices, part, idx, cand):
                        continue
                    trial = rewrite_note(voices, part, idx, cand)
                    after = real_leaps(trial)
                    if after >= before:
                        continue
                    key = (before - after, -abs(cand - int(note[2])), -part, -cand)
                    if best is None or key > best[0]:
                        best = (key, trial)
        if best is not None:
            voices = best[1]
            changed = True
    return voices


def join_leap_next(voices, wav, note, times, beat_seconds):
    """Rewrite a one-slot leap destination onto the following same-part pitch.

    Fires when the source-to-next interval is under 8 semitones, the
    destination-beat Basic Pitch supports the following pitch more than the
    destination, the rewrite keeps SATB order and a legal chord, and the
    real-leap count falls. Bass stays put when the written destination already
    matches the tracked pitch within 1.5 semitones, and a Bass E2/E3 octave
    leap is left alone. Measured 2026-12-24 after the leaping-class rewrite:
    held-out frames stayed 94.05 and hymns did not move. Song leaps 21 to 16,
    clash stayed 4.5, Bass match stayed 87/148, sung class stayed 117/148.
    """
    import librosa

    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    hop = 512
    f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=hop)
    midi = np.full(len(f0), np.nan)
    ok = voiced & np.isfinite(f0)
    midi[ok] = librosa.hz_to_midi(f0[ok])
    beats = np.asarray(beat_seconds, float)
    bass = 3

    def sounding(parts, slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in parts]

    def order_ok(trial):
        heard = [m for m in trial if m is not None]
        return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))

    def is_leap(prev, dest):
        gap = dest[0] - (prev[0] + prev[1])
        return gap <= 4 and abs(int(dest[2]) - int(prev[2])) >= 8

    def real_leaps(parts):
        count = 0
        for notes in parts:
            for prev, dest in zip(notes, notes[1:]):
                if is_leap(prev, dest):
                    count += 1
        return count

    def rewrite_note(parts, part, idx, pitch):
        out = [list(notes) for notes in parts]
        su, du, _old = out[part][idx]
        out[part][idx] = (su, du, int(pitch))
        return out

    def dest_legal(parts, part, idx, pitch):
        su, du, _old = parts[part][idx]
        trial = rewrite_note(parts, part, idx, pitch)
        for slot in range(su, su + du):
            now = sounding(trial, slot)
            heard = [m for m in now if m is not None]
            if len(heard) < 2 or not order_ok(now) or not is_chord({int(m) % 12 for m in heard}):
                return False
        return True

    def beat_window(slot):
        beat_i = int(slot) // 2
        if beat_i >= len(beats) - 1:
            t0 = float(beats[min(beat_i, len(beats) - 1)])
            return t0, t0 + 0.5
        return float(beats[beat_i]), float(beats[beat_i + 1])

    def pyin_median(t0, t1):
        a = int(round(t0 * sr / hop))
        b = int(round(t1 * sr / hop))
        window = midi[max(0, a):max(a + 1, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            return None
        return float(np.median(window))

    def bp_mean(t0, t1):
        i, j = np.searchsorted(times, [t0, t1])
        return note[i:max(j, i + 1)].mean(axis=0)

    def bp_at(bp, midi_n):
        k = int(midi_n) - 21
        if 0 <= k < len(bp):
            return float(bp[k])
        return 0.0

    changed = True
    while changed:
        changed = False
        before = real_leaps(voices)
        best = None
        for part, notes in enumerate(voices):
            for i, (src, dest) in enumerate(zip(notes, notes[1:])):
                gap = dest[0] - (src[0] + src[1])
                src_m, dst_m = int(src[2]), int(dest[2])
                if gap > 4 or abs(dst_m - src_m) < 8:
                    continue
                if dest[1] != 1 or i + 2 >= len(notes):
                    continue
                nxt = notes[i + 2]
                next_m = int(nxt[2])
                if abs(next_m - src_m) >= 8 or next_m == dst_m:
                    continue
                if part == bass and {src_m, dst_m} == {40, 52}:
                    continue
                t0, t1 = beat_window(dest[0])
                if part == bass:
                    sung = pyin_median(t0, t1)
                    if sung is not None and abs(dst_m - sung) <= 1.5:
                        continue
                bp = bp_mean(t0, t1)
                dest_bp = bp_at(bp, dst_m)
                next_bp = bp_at(bp, next_m)
                if not (dest_bp < next_bp):
                    continue
                if not dest_legal(voices, part, i + 1, next_m):
                    continue
                trial = rewrite_note(voices, part, i + 1, next_m)
                after = real_leaps(trial)
                if after >= before:
                    continue
                key = (before - after, next_bp - dest_bp, -part, -dest[0])
                if best is None or key > best[0]:
                    best = (key, trial)
        if best is not None:
            voices = best[1]
            changed = True
    return voices


def rewrite_leap_source(voices, wav, note, times, beat_seconds):
    """Rewrite a one-slot leap source onto the destination pitch.

    Fires when source-beat Basic Pitch supports the destination pitch more
    than the source, the rewrite keeps SATB order and a legal chord, and the
    real-leap count falls. Bass stays put when the written source already
    matches the tracked pitch within 1.5 semitones, and a Bass E2/E3 octave
    leap is left alone. Measured 2026-12-24 after join-next: held-out frames
    stayed 94.05. Song leaps 16 to 15, clash stayed 4.5, Bass match stayed
    87/148, sung class stayed 117/148.
    """
    import librosa

    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    hop = 512
    f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=hop)
    midi = np.full(len(f0), np.nan)
    ok = voiced & np.isfinite(f0)
    midi[ok] = librosa.hz_to_midi(f0[ok])
    beats = np.asarray(beat_seconds, float)
    bass = 3

    def sounding(parts, slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in parts]

    def order_ok(trial):
        heard = [m for m in trial if m is not None]
        return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))

    def is_leap(prev, dest):
        gap = dest[0] - (prev[0] + prev[1])
        return gap <= 4 and abs(int(dest[2]) - int(prev[2])) >= 8

    def real_leaps(parts):
        count = 0
        for notes in parts:
            for prev, dest in zip(notes, notes[1:]):
                if is_leap(prev, dest):
                    count += 1
        return count

    def rewrite_note(parts, part, idx, pitch):
        out = [list(notes) for notes in parts]
        su, du, _old = out[part][idx]
        out[part][idx] = (su, du, int(pitch))
        return out

    def note_legal(parts, part, idx, pitch):
        su, du, _old = parts[part][idx]
        trial = rewrite_note(parts, part, idx, pitch)
        for slot in range(su, su + du):
            now = sounding(trial, slot)
            heard = [m for m in now if m is not None]
            if len(heard) < 2 or not order_ok(now) or not is_chord({int(m) % 12 for m in heard}):
                return False
        return True

    def beat_window(slot):
        beat_i = int(slot) // 2
        if beat_i >= len(beats) - 1:
            t0 = float(beats[min(beat_i, len(beats) - 1)])
            return t0, t0 + 0.5
        return float(beats[beat_i]), float(beats[beat_i + 1])

    def pyin_median(t0, t1):
        a = int(round(t0 * sr / hop))
        b = int(round(t1 * sr / hop))
        window = midi[max(0, a):max(a + 1, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            return None
        return float(np.median(window))

    def bp_mean(t0, t1):
        i, j = np.searchsorted(times, [t0, t1])
        return note[i:max(j, i + 1)].mean(axis=0)

    def bp_at(bp, midi_n):
        k = int(midi_n) - 21
        if 0 <= k < len(bp):
            return float(bp[k])
        return 0.0

    changed = True
    while changed:
        changed = False
        before = real_leaps(voices)
        best = None
        for part, notes in enumerate(voices):
            for i, (src, dest) in enumerate(zip(notes, notes[1:])):
                gap = dest[0] - (src[0] + src[1])
                src_m, dst_m = int(src[2]), int(dest[2])
                if gap > 4 or abs(dst_m - src_m) < 8:
                    continue
                if src[1] != 1 or dst_m == src_m:
                    continue
                if part == bass and {src_m, dst_m} == {40, 52}:
                    continue
                t0, t1 = beat_window(src[0])
                if part == bass:
                    sung = pyin_median(t0, t1)
                    if sung is not None and abs(src_m - sung) <= 1.5:
                        continue
                bp = bp_mean(t0, t1)
                src_bp = bp_at(bp, src_m)
                dest_bp = bp_at(bp, dst_m)
                if not (dest_bp > src_bp):
                    continue
                if not note_legal(voices, part, i, dst_m):
                    continue
                trial = rewrite_note(voices, part, i, dst_m)
                after = real_leaps(trial)
                if after >= before:
                    continue
                key = (before - after, dest_bp - src_bp, -part, -src[0])
                if best is None or key > best[0]:
                    best = (key, trial)
        if best is not None:
            voices = best[1]
            changed = True
    return voices


def join_leap_helper(voices, wav, note, times, beat_seconds):
    """Join a leap destination onto the next pitch, with one helper part.

    Fires when join-next would apply except the destination rewrite alone is
    not a legal chord in SATB order. The destination moves onto the following
    same-part pitch, and one other sounding part moves on the same slot.
    Destination-beat Basic Pitch must support the following pitch more than
    the destination, and must not weaken the helper. Both notes keep SATB
    order and a legal chord, and the real-leap count falls. Bass stays put
    when the written pitch already matches the tracked pitch within 1.5
    semitones, and a Bass E2/E3 octave leap is left alone. Measured
    2026-12-24 after the source-leap rewrite: held-out frames stayed 94.05
    and hymns did not move. Song leaps 15 to 14, clash stayed 4.5, Bass
    match stayed 87/148, sung class stayed 117/148.
    """
    import librosa

    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    hop = 512
    f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=hop)
    midi = np.full(len(f0), np.nan)
    ok = voiced & np.isfinite(f0)
    midi[ok] = librosa.hz_to_midi(f0[ok])
    beats = np.asarray(beat_seconds, float)
    bass = 3
    ranges = ((55, 81), (50, 72), (43, 67), (36, 55))

    def sounding(parts, slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in parts]

    def order_ok(trial):
        heard = [m for m in trial if m is not None]
        return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))

    def is_leap(prev, dest):
        gap = dest[0] - (prev[0] + prev[1])
        return gap <= 4 and abs(int(dest[2]) - int(prev[2])) >= 8

    def real_leaps(parts):
        count = 0
        for notes in parts:
            for prev, dest in zip(notes, notes[1:]):
                if is_leap(prev, dest):
                    count += 1
        return count

    def rewrite_note(parts, part, idx, pitch):
        out = [list(notes) for notes in parts]
        su, du, _old = out[part][idx]
        out[part][idx] = (su, du, int(pitch))
        return out

    def note_legal(parts, part, idx):
        su, du, _old = parts[part][idx]
        for slot in range(su, su + du):
            now = sounding(parts, slot)
            heard = [m for m in now if m is not None]
            if len(heard) < 2 or not order_ok(now) or not is_chord({int(m) % 12 for m in heard}):
                return False
        return True

    def find_note(parts, part, slot):
        for i, item in enumerate(parts[part]):
            if item[0] <= slot < item[0] + item[1]:
                return i, item
        return None, None

    def beat_window(slot):
        beat_i = int(slot) // 2
        if beat_i >= len(beats) - 1:
            t0 = float(beats[min(beat_i, len(beats) - 1)])
            return t0, t0 + 0.5
        return float(beats[beat_i]), float(beats[beat_i + 1])

    def pyin_median(t0, t1):
        a = int(round(t0 * sr / hop))
        b = int(round(t1 * sr / hop))
        window = midi[max(0, a):max(a + 1, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            return None
        return float(np.median(window))

    def bp_mean(t0, t1):
        i, j = np.searchsorted(times, [t0, t1])
        return note[i:max(j, i + 1)].mean(axis=0)

    def bp_at(bp, midi_n):
        k = int(midi_n) - 21
        if 0 <= k < len(bp):
            return float(bp[k])
        return 0.0

    changed = True
    while changed:
        changed = False
        before = real_leaps(voices)
        best = None
        for part, notes in enumerate(voices):
            for i, (src, dest) in enumerate(zip(notes, notes[1:])):
                gap = dest[0] - (src[0] + src[1])
                src_m, dst_m = int(src[2]), int(dest[2])
                if gap > 4 or abs(dst_m - src_m) < 8:
                    continue
                if dest[1] != 1 or i + 2 >= len(notes):
                    continue
                nxt = notes[i + 2]
                next_m = int(nxt[2])
                if abs(next_m - src_m) >= 8 or next_m == dst_m:
                    continue
                if part == bass and {src_m, dst_m} == {40, 52}:
                    continue
                t0, t1 = beat_window(dest[0])
                sung = pyin_median(t0, t1)
                if part == bass and sung is not None and abs(dst_m - sung) <= 1.5:
                    continue
                bp = bp_mean(t0, t1)
                dest_bp = bp_at(bp, dst_m)
                next_bp = bp_at(bp, next_m)
                if not (next_bp > dest_bp):
                    continue
                dest_only = rewrite_note(voices, part, i + 1, next_m)
                if note_legal(dest_only, part, i + 1):
                    continue
                now = sounding(voices, dest[0])
                for helper in range(4):
                    if helper == part or now[helper] is None:
                        continue
                    h_idx, h_note = find_note(voices, helper, dest[0])
                    if h_idx is None:
                        continue
                    written_h = int(h_note[2])
                    if helper == bass and sung is not None and abs(written_h - sung) <= 1.5:
                        continue
                    lo, hi = ranges[helper]
                    written_h_bp = bp_at(bp, written_h)
                    for pitch in range(lo, hi + 1):
                        if pitch == written_h:
                            continue
                        helper_bp = bp_at(bp, pitch)
                        if helper_bp + 1e-9 < written_h_bp:
                            continue
                        trial = rewrite_note(voices, part, i + 1, next_m)
                        trial = rewrite_note(trial, helper, h_idx, pitch)
                        if not note_legal(trial, part, i + 1):
                            continue
                        if not note_legal(trial, helper, h_idx):
                            continue
                        after = real_leaps(trial)
                        if after >= before:
                            continue
                        key = (
                            before - after,
                            (next_bp - dest_bp) + (helper_bp - written_h_bp),
                            -part,
                            -dest[0],
                            -helper,
                        )
                        if best is None or key > best[0]:
                            best = (key, trial)
        if best is not None:
            voices = best[1]
            changed = True
    return voices


def cover_downbeat_class(voices, wav, note, times, beat_seconds, fifths, floor=0.25):
    """Write the downbeat class when the attack hears it and Basic Pitch agrees.

    The class score uses the whole-beat median, and a downbeat can still miss
    the pitch heard at the attack. This repair fires only when the downbeat
    half-beat class matches the whole-beat class, that class is missing and in
    key, and downbeat-half Basic Pitch of the new pitch is at least the written
    pitch and at least 0.25. Only the downbeat slot moves. Bass stays put when
    the written pitch already matches the tracked pitch within 1.5 semitones.
    Measured 2026-12-24 after the join-helper rewrite: held-out frames stayed
    94.05 and hymns did not move. Song class 117/148 to 119/148, clash stayed
    4.5, Bass match stayed 87/148, real leaps stayed 14. Fires: Baritone beat
    91 A3 to F#3, Tenor beat 104 B4 to E4.
    """
    import librosa

    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    hop = 512
    f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=hop)
    midi = np.full(len(f0), np.nan)
    ok = voiced & np.isfinite(f0)
    midi[ok] = librosa.hz_to_midi(f0[ok])
    beats = np.asarray(beat_seconds, float)
    scale = {(7 * int(fifths) + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    ranges = ((55, 81), (50, 72), (43, 67), (36, 55))
    bass = 3

    def sounding(parts, slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in parts]

    def order_ok(trial):
        heard = [m for m in trial if m is not None]
        return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))

    def slot_ok(parts, slot):
        now = sounding(parts, slot)
        heard = [m for m in now if m is not None]
        return len(heard) >= 2 and order_ok(now) and is_chord({int(m) % 12 for m in heard})

    def median(t0, t1):
        a = int(round(t0 * sr / hop))
        b = int(round(t1 * sr / hop))
        window = midi[max(0, a):max(a + 1, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            return None
        return float(np.median(window))

    def bp_at(t0, t1, midi_n):
        i, j = np.searchsorted(times, [t0, t1])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        k = int(midi_n) - 21
        if 0 <= k < len(bp):
            return float(bp[k])
        return 0.0

    def find_note(parts, part, slot):
        for i, item in enumerate(parts[part]):
            if item[0] <= slot < item[0] + item[1]:
                return i, item
        return None, None

    def rewrite_slot(parts, part, slot, pitch):
        out = [list(notes) for notes in parts]
        idx, item = find_note(out, part, slot)
        if item is None:
            out[part].append((slot, 1, int(pitch)))
            out[part].sort(key=lambda row: row[0])
            return out
        su, du, old = item
        if du == 1 and su == slot:
            out[part][idx] = (su, du, int(pitch))
            return out
        kept = []
        for i, (start, dur, midi_n) in enumerate(out[part]):
            if i != idx:
                kept.append((start, dur, midi_n))
                continue
            if slot > start:
                kept.append((start, slot - start, midi_n))
            kept.append((slot, 1, int(pitch)))
            end = start + dur
            if slot + 1 < end:
                kept.append((slot + 1, end - (slot + 1), midi_n))
        out[part] = kept
        return out

    def is_leap(prev, dest):
        gap = dest[0] - (prev[0] + prev[1])
        return gap <= 4 and abs(int(dest[2]) - int(prev[2])) >= 8

    def new_leap(before, after, part):
        old = set()
        notes = before[part]
        for i in range(1, len(notes)):
            if is_leap(notes[i - 1], notes[i]):
                old.add((notes[i - 1][0], notes[i][0]))
        notes = after[part]
        for i in range(1, len(notes)):
            if is_leap(notes[i - 1], notes[i]) and (notes[i - 1][0], notes[i][0]) not in old:
                return True
        return False

    def real_leaps(parts):
        count = 0
        for notes in parts:
            for prev, dest in zip(notes, notes[1:]):
                if is_leap(prev, dest):
                    count += 1
        return count

    def bass_hits(parts):
        hit = 0
        for beat in range(len(beats) - 1):
            sung = median(float(beats[beat]), float(beats[beat + 1]))
            if sung is None:
                continue
            written = next((m for su, du, m in parts[bass] if su <= beat * 2 < su + du), None)
            if written is not None and abs(written - sung) <= 1.5:
                hit += 1
        return hit

    changed = True
    while changed:
        changed = False
        best = None
        before_leaps = real_leaps(voices)
        before_bass = bass_hits(voices)
        for beat in range(len(beats) - 1):
            t0 = float(beats[beat])
            t1 = float(beats[beat + 1])
            mid = t0 + 0.5 * (t1 - t0)
            whole = median(t0, t1)
            down = median(t0, mid)
            if whole is None or down is None:
                continue
            pc = int(round(down)) % 12
            if pc != int(round(whole)) % 12 or pc not in scale:
                continue
            slot = beat * 2
            now = sounding(voices, slot)
            if any(m is not None and int(m) % 12 == pc for m in now):
                continue
            for part in range(4):
                written = now[part]
                if written is None:
                    continue
                if part == bass and abs(written - whole) <= 1.5:
                    continue
                written_bp = bp_at(t0, mid, written)
                lo, hi = ranges[part]
                for cand in range(lo, hi + 1):
                    if cand % 12 != pc or cand == written:
                        continue
                    cand_bp = bp_at(t0, mid, cand)
                    if cand_bp + 1e-9 < written_bp or cand_bp < floor:
                        continue
                    trial = rewrite_slot(voices, part, slot, cand)
                    if not slot_ok(trial, slot):
                        continue
                    if not any(m is not None and int(m) % 12 == pc for m in sounding(trial, slot)):
                        continue
                    if new_leap(voices, trial, part):
                        continue
                    if real_leaps(trial) > before_leaps:
                        continue
                    if bass_hits(trial) < before_bass:
                        continue
                    key = (cand_bp - written_bp, -abs(cand - written), -part, -beat)
                    if best is None or key > best[0]:
                        best = (key, trial)
        if best is not None:
            voices = best[1]
            changed = True
    return voices


def lift_other_unison(voices, wav, note, times, beat_seconds, fifths, floor=0.45):
    """Lift the other doubled part when the weaker one cannot take the sung class.

    `give_missing_unison` tries only the weaker doubled part. When that move
    breaks high-to-low order, the slot stays even if the other doubled part
    can take the missing pitch. This repair fires on a downbeat only: all four
    parts sound, exactly one pitch is doubled, the downbeat half-beat class is
    missing and in key, and slot Basic Pitch has that class at or above 0.45
    among the top 8 bins. The weaker part must fail the order, chord, or leap
    guard, and the other doubled part must pass it. Only the downbeat slot
    moves. Measured 2026-12-24 after `cover_downbeat_class`: held-out frames
    stayed 94.05 and hymns did not move. Song class 119/148 to 120/148, clash
    stayed 4.5, Bass match stayed 87/148, real leaps stayed 14. Fire: Baritone
    beat 79 C#4 to A3.
    """
    import librosa

    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    hop = 512
    f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=hop)
    midi = np.full(len(f0), np.nan)
    ok = voiced & np.isfinite(f0)
    midi[ok] = librosa.hz_to_midi(f0[ok])
    beats = np.asarray(beat_seconds, float)
    scale = {(7 * int(fifths) + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)
    bass = 3

    def sounding(parts, slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in parts]

    def median(t0, t1):
        a = int(round(t0 * sr / hop))
        b = int(round(t1 * sr / hop))
        window = midi[max(0, a):max(a + 1, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            return None
        return float(np.median(window))

    def find_note(parts, part, slot):
        for i, item in enumerate(parts[part]):
            if item[0] <= slot < item[0] + item[1]:
                return i, item
        return None, None

    def rewrite_slot(parts, part, slot, pitch):
        out = [list(notes) for notes in parts]
        idx, item = find_note(out, part, slot)
        if item is None:
            return out
        su, du, old = item
        if du == 1 and su == slot:
            out[part][idx] = (su, du, int(pitch))
            return out
        kept = []
        for i, (start, dur, midi_n) in enumerate(out[part]):
            if i != idx:
                kept.append((start, dur, midi_n))
                continue
            if slot > start:
                kept.append((start, slot - start, midi_n))
            kept.append((slot, 1, int(pitch)))
            end = start + dur
            if slot + 1 < end:
                kept.append((slot + 1, end - (slot + 1), midi_n))
        out[part] = kept
        return out

    def is_leap(prev, dest):
        gap = dest[0] - (prev[0] + prev[1])
        return gap <= 4 and abs(int(dest[2]) - int(prev[2])) >= 8

    def real_leaps(parts):
        count = 0
        for notes in parts:
            for prev, dest in zip(notes, notes[1:]):
                if is_leap(prev, dest):
                    count += 1
        return count

    def bass_hits(parts):
        hit = 0
        for beat in range(len(beats) - 1):
            sung = median(float(beats[beat]), float(beats[beat + 1]))
            if sung is None:
                continue
            written = next((m for su, du, m in parts[bass] if su <= beat * 2 < su + du), None)
            if written is not None and abs(written - sung) <= 1.5:
                hit += 1
        return hit

    def can_take(parts, grid, slot, part, target):
        now = list(grid[slot])
        trial = list(now)
        trial[part] = target
        if any(m is None for m in trial):
            return False
        if not (trial[0] >= trial[1] >= trial[2] >= trial[3]):
            return False
        if not is_chord({int(m) % 12 for m in trial}):
            return False
        if slot and grid[slot - 1][part] is not None:
            prev = grid[slot - 1][part]
            if abs(target - prev) >= 8 and abs(now[part] - prev) < 8:
                return False
        if slot + 1 < len(grid) and grid[slot + 1][part] is not None:
            nxt = grid[slot + 1][part]
            if abs(target - nxt) >= 8 and abs(now[part] - nxt) < 8:
                return False
        return True

    changed = True
    while changed:
        changed = False
        end = max((su + du for part in voices for su, du, _ in part), default=0)
        grid = [sounding(voices, slot) for slot in range(end)]
        before_leaps = real_leaps(voices)
        before_bass = bass_hits(voices)
        best = None
        for beat in range(len(beats) - 1):
            slot = beat * 2
            if slot >= len(grid):
                continue
            now = grid[slot]
            if any(m is None for m in now):
                continue
            t0 = float(beats[beat])
            t1 = float(beats[beat + 1])
            mid = t0 + 0.5 * (t1 - t0)
            down = median(t0, mid)
            if down is None:
                continue
            pc = int(round(down)) % 12
            if pc in {int(m) % 12 for m in now} or pc not in scale:
                continue
            counts = {}
            for midi_n in now:
                counts[midi_n] = counts.get(midi_n, 0) + 1
            doubled = [midi_n for midi_n, n in counts.items() if n == 2]
            if len(doubled) != 1 or len(counts) != 3:
                continue
            i, j = np.searchsorted(times, [float(at[slot]), float(at[min(slot + 1, len(at) - 1)])])
            bp = note[i:max(j, i + 1)].mean(axis=0)
            target = None
            for k in np.argsort(bp)[::-1][:8]:
                midi_n = 21 + int(k)
                if bp[k] < floor:
                    break
                if midi_n not in now and midi_n % 12 == pc and (midi_n % 12) in scale:
                    target = midi_n
                    break
            if target is None:
                continue
            members = [p for p in range(4) if now[p] == doubled[0]]
            weaker = min(members, key=lambda p: float(bp[now[p] - 21]) if 21 <= now[p] <= 108 else 0.0)
            if can_take(voices, grid, slot, weaker, target):
                continue
            other = [p for p in members if p != weaker]
            if len(other) != 1 or not can_take(voices, grid, slot, other[0], target):
                continue
            trial = rewrite_slot(voices, other[0], slot, target)
            if real_leaps(trial) > before_leaps:
                continue
            if bass_hits(trial) < before_bass:
                continue
            key = (-slot,)
            if best is None or key > best[0]:
                best = (key, trial)
        if best is not None:
            voices = best[1]
            changed = True
    return voices


def follow_downbeat_bass(voices, wav, note, times, beat_seconds):
    """Move Bass on the downbeat onto the pitch pyin already tracks.

    Fires only when the written Bass is more than 1.5 semitones from the
    downbeat pyin median, a Bass-range pitch of that class is within 1.5
    semitones of the median, and downbeat-half Basic Pitch of the new pitch
    is at least the written pitch. Only the downbeat slot moves. Order, chord,
    leaps, and Bass match still have to survive. Measured 2026-12-24 after
    `lift_other_unison`: held-out frames stayed 94.05 and hymns did not move.
    Song Bass 87/148 to 89/148, class 120/148 to 121/148, clash stayed 4.5,
    real leaps stayed 14. Fires: Bass beat 125 E2 to D2, Bass beat 149 F#2 to D2.
    """
    import librosa

    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    hop = 512
    f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=hop)
    midi = np.full(len(f0), np.nan)
    ok = voiced & np.isfinite(f0)
    midi[ok] = librosa.hz_to_midi(f0[ok])
    beats = np.asarray(beat_seconds, float)
    bass = 3

    def sounding(parts, slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in parts]

    def median(t0, t1):
        a = int(round(t0 * sr / hop))
        b = int(round(t1 * sr / hop))
        window = midi[max(0, a):max(a + 1, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            return None
        return float(np.median(window))

    def find_note(parts, part, slot):
        for i, item in enumerate(parts[part]):
            if item[0] <= slot < item[0] + item[1]:
                return i, item
        return None, None

    def rewrite_slot(parts, part, slot, pitch):
        out = [list(notes) for notes in parts]
        idx, item = find_note(out, part, slot)
        if item is None:
            return out
        su, du, old = item
        if du == 1 and su == slot:
            out[part][idx] = (su, du, int(pitch))
            return out
        kept = []
        for i, (start, dur, midi_n) in enumerate(out[part]):
            if i != idx:
                kept.append((start, dur, midi_n))
                continue
            if slot > start:
                kept.append((start, slot - start, midi_n))
            kept.append((slot, 1, int(pitch)))
            end = start + dur
            if slot + 1 < end:
                kept.append((slot + 1, end - (slot + 1), midi_n))
        out[part] = kept
        return out

    def is_leap(prev, dest):
        gap = dest[0] - (prev[0] + prev[1])
        return gap <= 4 and abs(int(dest[2]) - int(prev[2])) >= 8

    def real_leaps(parts):
        count = 0
        for notes in parts:
            for prev, dest in zip(notes, notes[1:]):
                if is_leap(prev, dest):
                    count += 1
        return count

    def bass_hits(parts):
        hit = 0
        for beat in range(len(beats) - 1):
            sung = median(float(beats[beat]), float(beats[beat + 1]))
            if sung is None:
                continue
            written = next((m for su, du, m in parts[bass] if su <= beat * 2 < su + du), None)
            if written is not None and abs(written - sung) <= 1.5:
                hit += 1
        return hit

    def bp_at(t0, t1, midi_n):
        i, j = np.searchsorted(times, [t0, t1])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        k = int(midi_n) - 21
        if 0 <= k < len(bp):
            return float(bp[k])
        return 0.0

    def slot_ok(parts, slot):
        now = sounding(parts, slot)
        heard = [m for m in now if m is not None]
        if len(heard) < 2:
            return False
        if not all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1)):
            return False
        return is_chord({int(m) % 12 for m in heard})

    changed = True
    while changed:
        changed = False
        before_leaps = real_leaps(voices)
        before_bass = bass_hits(voices)
        best = None
        for beat in range(len(beats) - 1):
            t0 = float(beats[beat])
            t1 = float(beats[beat + 1])
            mid = t0 + 0.5 * (t1 - t0)
            down = median(t0, mid)
            if down is None:
                continue
            slot = beat * 2
            written = sounding(voices, slot)[bass]
            if written is None or abs(written - down) <= 1.5:
                continue
            written_bp = bp_at(t0, mid, written)
            pc = int(round(down)) % 12
            for cand in range(36, 56):
                if cand % 12 != pc or cand == written or abs(cand - down) > 1.5:
                    continue
                cand_bp = bp_at(t0, mid, cand)
                if cand_bp + 1e-9 < written_bp:
                    continue
                trial = rewrite_slot(voices, bass, slot, cand)
                if not slot_ok(trial, slot):
                    continue
                if real_leaps(trial) > before_leaps:
                    continue
                if bass_hits(trial) < before_bass:
                    continue
                key = (-abs(cand - down), -beat)
                if best is None or key > best[0]:
                    best = (key, trial)
        if best is not None:
            voices = best[1]
            changed = True
    return voices


def follow_heard_bass_class(voices, wav, note, times, beat_seconds, floor=0.45):
    """Move Bass onto a missing downbeat class that Basic Pitch already hears.

    `follow_downbeat_bass` leaves Bass when the destination bin is weaker than
    the written pitch. The class can still be strong on another octave. This
    repair fires only when the downbeat class matches the whole-beat class,
    that class is missing, some octave of it reaches the unison floor, and a
    Bass-range pitch of the class is within 1.5 semitones of the downbeat pyin
    median. Destination Basic Pitch may fall. Order, chord, leaps, and Bass
    match still have to survive. Measured 2026-12-24 after
    `follow_downbeat_bass`: held-out frames stayed 94.05 and hymns did not
    move. Song Bass 89/148 to 90/148, class 121/148 to 122/148, clash stayed
    4.5, real leaps stayed 14. Fire: Bass beat 39 E2 to D2.
    """
    import librosa

    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    hop = 512
    f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=hop)
    midi = np.full(len(f0), np.nan)
    ok = voiced & np.isfinite(f0)
    midi[ok] = librosa.hz_to_midi(f0[ok])
    beats = np.asarray(beat_seconds, float)
    bass = 3

    def sounding(parts, slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in parts]

    def median(t0, t1):
        a = int(round(t0 * sr / hop))
        b = int(round(t1 * sr / hop))
        window = midi[max(0, a):max(a + 1, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            return None
        return float(np.median(window))

    def find_note(parts, part, slot):
        for i, item in enumerate(parts[part]):
            if item[0] <= slot < item[0] + item[1]:
                return i, item
        return None, None

    def rewrite_slot(parts, part, slot, pitch):
        out = [list(notes) for notes in parts]
        idx, item = find_note(out, part, slot)
        if item is None:
            return out
        su, du, old = item
        if du == 1 and su == slot:
            out[part][idx] = (su, du, int(pitch))
            return out
        kept = []
        for i, (start, dur, midi_n) in enumerate(out[part]):
            if i != idx:
                kept.append((start, dur, midi_n))
                continue
            if slot > start:
                kept.append((start, slot - start, midi_n))
            kept.append((slot, 1, int(pitch)))
            end = start + dur
            if slot + 1 < end:
                kept.append((slot + 1, end - (slot + 1), midi_n))
        out[part] = kept
        return out

    def is_leap(prev, dest):
        gap = dest[0] - (prev[0] + prev[1])
        return gap <= 4 and abs(int(dest[2]) - int(prev[2])) >= 8

    def real_leaps(parts):
        count = 0
        for notes in parts:
            for prev, dest in zip(notes, notes[1:]):
                if is_leap(prev, dest):
                    count += 1
        return count

    def bass_hits(parts):
        hit = 0
        for beat in range(len(beats) - 1):
            sung = median(float(beats[beat]), float(beats[beat + 1]))
            if sung is None:
                continue
            written = next((m for su, du, m in parts[bass] if su <= beat * 2 < su + du), None)
            if written is not None and abs(written - sung) <= 1.5:
                hit += 1
        return hit

    def class_bp(t0, t1, pc):
        i, j = np.searchsorted(times, [t0, t1])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        best = 0.0
        for k, strength in enumerate(bp):
            if (21 + k) % 12 == pc and float(strength) > best:
                best = float(strength)
        return best

    def slot_ok(parts, slot):
        now = sounding(parts, slot)
        heard = [m for m in now if m is not None]
        if len(heard) < 2:
            return False
        if not all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1)):
            return False
        return is_chord({int(m) % 12 for m in heard})

    changed = True
    while changed:
        changed = False
        before_leaps = real_leaps(voices)
        before_bass = bass_hits(voices)
        best = None
        for beat in range(len(beats) - 1):
            t0 = float(beats[beat])
            t1 = float(beats[beat + 1])
            mid = t0 + 0.5 * (t1 - t0)
            down = median(t0, mid)
            whole = median(t0, t1)
            if down is None or whole is None:
                continue
            slot = beat * 2
            now = sounding(voices, slot)
            written = now[bass]
            if written is None or abs(written - down) <= 1.5:
                continue
            pc = int(round(down)) % 12
            if pc != int(round(whole)) % 12:
                continue
            if any(m is not None and int(m) % 12 == pc for m in now):
                continue
            if class_bp(t0, mid, pc) + 1e-9 < floor:
                continue
            for cand in range(36, 56):
                if cand % 12 != pc or cand == written or abs(cand - down) > 1.5:
                    continue
                trial = rewrite_slot(voices, bass, slot, cand)
                if not slot_ok(trial, slot):
                    continue
                if real_leaps(trial) > before_leaps:
                    continue
                if bass_hits(trial) < before_bass:
                    continue
                key = (-abs(cand - down), -beat)
                if best is None or key > best[0]:
                    best = (key, trial)
        if best is not None:
            voices = best[1]
            changed = True
    return voices


def cover_tracked_class(voices, wav, note, times, beat_seconds, fifths, floor=0.25):
    """Put the tracked class on the page when it is Basic Pitch's strongest class.

    Half-beat decoding cut song leaps and raised held-out frames, and the sung
    class then left the chord on a few beats. This repair fires only when that
    class is missing, in key, and the strongest Basic Pitch class on the beat.
    A silent part may take it. Order, chord, and leaps still have to survive.
    Measured 2026-12-24 with half-beat slots: holdout frames stayed 94.03,
    song leaps 63 to 26, clash 4.0 to 4.5, sung class 114/148 to 116/148,
    Bass match stayed 85/148. Holdout hymns did not move.
    """
    import librosa

    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    ranges = ((55, 81), (50, 72), (43, 67), (36, 55))
    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=512)
    midi = np.full(len(f0), np.nan)
    ok = voiced & np.isfinite(f0)
    midi[ok] = librosa.hz_to_midi(f0[ok])
    beats = np.asarray(beat_seconds, float)
    hop = 512

    def sounding(slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]

    def beat_pc(slot):
        beat = slot // 2
        if beat >= len(beats) - 1:
            return None
        a = int(round(beats[beat] * sr / hop))
        b = int(round(beats[beat + 1] * sr / hop))
        window = midi[max(0, a):max(0, b)]
        window = window[np.isfinite(window)]
        if len(window) == 0:
            return None
        return int(round(float(np.median(window)))) % 12

    def order_ok(trial):
        heard = [m for m in trial if m is not None]
        return all(heard[i] >= heard[i + 1] for i in range(len(heard) - 1))

    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(slot) for slot in range(end)]
    for slot, now in enumerate(grid):
        pc = beat_pc(slot)
        if pc is None or pc not in scale:
            continue
        if any(m is not None and int(m) % 12 == pc for m in now):
            continue
        beat = slot // 2
        if beat >= len(beats) - 1:
            continue
        i, j = np.searchsorted(times, [beats[beat], beats[beat + 1]])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        best = {}
        for k, strength in enumerate(bp):
            p = (21 + k) % 12
            best[p] = max(best.get(p, 0.0), float(strength))
        ranked = [p for p, _ in sorted(best.items(), key=lambda kv: -kv[1])]
        if not ranked or ranked[0] != pc or best.get(pc, 0.0) < floor:
            continue
        silent = [p for p in range(4) if now[p] is None]
        sounding_parts = [p for p in range(4) if now[p] is not None]
        sounding_parts.sort(key=lambda p: float(bp[int(now[p]) - 21]))
        for part in silent + sounding_parts:
            lo, hi = ranges[part]
            options = [m for m in range(lo, hi + 1) if m % 12 == pc]
            if not options:
                continue
            anchor = now[part] if now[part] is not None else (lo + hi) // 2
            cand = min(options, key=lambda m: abs(m - anchor))
            trial = list(now)
            trial[part] = cand
            heard = [m for m in trial if m is not None]
            if len(heard) < 2 or not order_ok(trial) or not is_chord({int(m) % 12 for m in heard}):
                continue
            prev = grid[slot - 1] if slot else None
            nxt = grid[slot + 1] if slot + 1 < len(grid) else None
            if now[part] is not None:
                if prev and prev[part] is not None and abs(cand - prev[part]) >= 8 and abs(now[part] - prev[part]) < 8:
                    continue
                if nxt and nxt[part] is not None and abs(cand - nxt[part]) >= 8 and abs(now[part] - nxt[part]) < 8:
                    continue
            else:
                if prev and prev[part] is not None and abs(cand - prev[part]) >= 8:
                    continue
                if nxt and nxt[part] is not None and abs(cand - nxt[part]) >= 8:
                    continue
            grid[slot] = trial
            break

    out = []
    for part in range(4):
        notes = []
        for su, du, midi_n in voices[part]:
            start, cur = su, int(midi_n)
            for slot in range(su, su + du):
                want = int(grid[slot][part]) if slot < len(grid) and grid[slot][part] is not None else cur
                if want != cur:
                    if slot > start:
                        notes.append((start, slot - start, cur))
                    start, cur = slot, want
            notes.append((start, su + du - start, cur))
        covered = set()
        for su, du, _m in notes:
            covered.update(range(su, su + du))
        slot = 0
        while slot < len(grid):
            midi_n = grid[slot][part]
            if midi_n is None or slot in covered:
                slot += 1
                continue
            start = slot
            while slot < len(grid) and grid[slot][part] == midi_n and slot not in covered:
                slot += 1
            notes.append((start, slot - start, int(midi_n)))
        out.append(sorted(notes, key=lambda n: n[0]))
    return out


def follow_louder_bass(voices, wav, note, times, beat_seconds, fifths, ratio=1.4):
    """Move Bass when another bass-range fundamental is clearly louder.

    The vocal stem is read as a constant-Q spectrum. Bass moves only when the
    louder pitch is in key, Basic Pitch still hears it, the chord and the
    high-to-low order survive, and the move does not add a leap. Measured
    2026-12-24: held-out frames stayed 93.7, clash and leaps unchanged. Song
    leaps 64 to 63, Bass match 84/148 to 85/148, 5 slots moved.
    """
    import librosa

    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    hop = 512
    cqt = np.abs(librosa.cqt(y, sr=sr, hop_length=hop, fmin=librosa.note_to_hz("C2"),
                             n_bins=48, bins_per_octave=12))
    cqt_times = librosa.frames_to_time(np.arange(cqt.shape[1]), sr=sr, hop_length=hop)
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)

    def sounding(slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]

    def energy(midi, t0, t1):
        a, b = np.searchsorted(cqt_times, [t0, t1])
        idx = int(midi) - 36
        if not (0 <= idx < cqt.shape[0]) or b <= a:
            return 0.0
        return float(cqt[idx, a:b].mean())

    end = max((su + du for part in voices for su, du, _ in part), default=0)
    grid = [sounding(slot) for slot in range(end)]
    for slot, now in enumerate(grid):
        if any(m is None for m in now):
            continue
        t0, t1 = at[slot], at[min(slot + 1, len(at) - 1)]
        written = energy(now[3], t0, t1)
        best, best_e = None, written * ratio
        for midi in range(40, 56):
            if (midi % 12) not in scale or midi == now[3]:
                continue
            heard = energy(midi, t0, t1)
            if heard > best_e:
                best, best_e = midi, heard
        if best is None:
            continue
        i, j = np.searchsorted(times, [t0, t1])
        bp = note[i:max(j, i + 1)].mean(axis=0)
        if bp[best - 21] < 0.30:
            continue
        trial = list(now)
        trial[3] = best
        if not (trial[0] >= trial[1] >= trial[2] >= trial[3]):
            continue
        if not is_chord({int(m) % 12 for m in trial}):
            continue
        if slot and grid[slot - 1][3] is not None:
            prev = grid[slot - 1][3]
            if abs(best - prev) >= 8 and abs(now[3] - prev) < 8:
                continue
        if slot + 1 < len(grid) and grid[slot + 1][3] is not None:
            nxt = grid[slot + 1][3]
            if abs(best - nxt) >= 8 and abs(now[3] - nxt) < 8:
                continue
        grid[slot] = trial

    out = []
    for part in range(4):
        notes = []
        for su, du, midi in voices[part]:
            start, cur = su, int(midi)
            for slot in range(su, su + du):
                want = int(grid[slot][part]) if slot < len(grid) and grid[slot][part] is not None else cur
                if want != cur:
                    if slot > start:
                        notes.append((start, slot - start, cur))
                    start, cur = slot, want
            notes.append((start, su + du - start, cur))
        out.append(notes)
    return out


def reassign_explained_bass(voices, wav, note, times, beat_seconds, fifths):
    """Move Bass off a high note that an upper part already owns.

    Fires only after a leap wider than an octave onto a pitch above G3, and
    only when that pitch is a unison with an upper part or its CQT energy
    disappears after the upper three harmonic templates are subtracted.
    Bass then takes an in-key pitch from E2 to G3, preferring the previous
    Bass pitch. Octave leaps stay. Measured 2026-12-24 on the half-beat
    score: held-out frames stayed 94.03 and hymns did not move. Song leaps
    26 to 24, Bass match 85/148 to 87/148, clash stayed 4.5, sung class
    stayed 116/148.
    """
    import librosa

    scale = {(7 * fifths + x) % 12 for x in (0, 2, 4, 5, 7, 9, 11)}
    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    hop = 512
    cqt = np.abs(librosa.cqt(y, sr=sr, hop_length=hop, fmin=librosa.note_to_hz("C2"),
                             n_bins=48, bins_per_octave=12))
    cqt_times = librosa.frames_to_time(np.arange(cqt.shape[1]), sr=sr, hop_length=hop)
    templates = np.zeros((88, 48), np.float32)
    for midi in range(36, 84):
        for harmonic, weight in zip((1, 2, 3, 4, 5), (1.0, 0.5, 1 / 3, 0.25, 0.2)):
            bin_ = int(round((midi - 36) + 12 * np.log2(harmonic)))
            if 0 <= bin_ < 48:
                templates[midi, bin_] += weight
    beats = np.asarray(beat_seconds, float)
    at = np.interp(np.arange((len(beats) - 1) * 2 + 1) / 2, np.arange(len(beats)), beats)

    def sounding(slot):
        return [next((m for su, du, m in part if su <= slot < su + du), None) for part in voices]

    def window(t0, t1):
        a, b = np.searchsorted(cqt_times, [t0, t1])
        if b <= a:
            return None
        return cqt[:, a:b].mean(axis=1)

    def fund(spec, midi):
        idx = int(midi) - 36
        if spec is None or not (0 <= idx < len(spec)):
            return 0.0
        return float(spec[idx])

    def residual_of(spec, uppers):
        residual = np.array(spec, float, copy=True)
        for midi in sorted(int(m) for m in uppers if m is not None):
            if not 36 <= midi < 84:
                continue
            template = templates[midi]
            denom = float(template @ template) + 1e-12
            amp = max(0.0, float(residual @ template) / denom)
            residual = np.clip(residual - amp * template, 0.0, None)
        return residual

    def explained(spec, dest, now):
        unison = dest in now[:3]
        if spec is None:
            return unison
        raw = fund(spec, dest)
        if raw <= 1e-9:
            return unison
        return unison or (fund(residual_of(spec, now[:3]), dest) / raw) <= 0.25

    def bp_at(t0, t1, midi):
        if not (21 <= int(midi) <= 108):
            return 0.0
        i, j = np.searchsorted(times, [t0, t1])
        sung = note[i:max(j, i + 1)].mean(axis=0)
        return float(sung[int(midi) - 21])

    def pick(now, prev, spec, t0, t1):
        residual = residual_of(spec, now[:3]) if spec is not None else None
        cands = []
        for midi in range(40, 56):
            if (midi % 12) not in scale:
                continue
            trial = list(now)
            trial[3] = midi
            if not (trial[0] >= trial[1] >= trial[2] >= trial[3]):
                continue
            if not is_chord({int(m) % 12 for m in trial}):
                continue
            rf = fund(residual, midi)
            heard = bp_at(t0, t1, midi)
            near = abs(midi - prev) < 8
            if midi != prev and not near and rf < 0.10 and heard < 0.20:
                continue
            cands.append((midi, rf, heard, midi == prev, abs(midi - prev), near))
        if not cands:
            return None
        held = [c for c in cands if c[3]]
        if held:
            return held[0][0]
        near = [c for c in cands if c[5]]
        pool = near or cands
        return min(pool, key=lambda c: (c[4], -c[1], -c[2]))[0]

    bass = []
    notes = [(su, du, int(m)) for su, du, m in voices[3]]
    i = 0
    while i < len(notes):
        su, du, midi = notes[i]
        if bass:
            prev = bass[-1]
            gap = su - (prev[0] + prev[1])
            if abs(midi - prev[2]) >= 13 and gap <= 4 and midi > 55:
                t0 = at[min(su, len(at) - 1)]
                t1 = at[min(su + 1, len(at) - 1)]
                spec = window(t0, t1)
                now = sounding(su)
                if not any(m is None for m in now) and explained(spec, midi, now):
                    want = pick(now, prev[2], spec, t0, t1)
                    if want is not None:
                        bass.append((su, du, want))
                        i += 1
                        while i < len(notes):
                            su2, du2, m2 = notes[i]
                            if m2 <= 55:
                                break
                            now2 = sounding(su2)
                            if any(x is None for x in now2):
                                break
                            trial = list(now2)
                            trial[3] = want
                            if not (trial[0] >= trial[1] >= trial[2] >= trial[3]):
                                break
                            if not is_chord({int(x) % 12 for x in trial}):
                                break
                            bass.append((su2, du2, want))
                            i += 1
                        continue
        bass.append((su, du, midi))
        i += 1
    out = [list(part) for part in voices]
    out[3] = bass
    return out
