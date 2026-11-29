"""Real singers with an answer key: the Choral Singing Dataset (CC BY 4.0, zenodo.org/records/1286570).

Unpacks lab/out/datasets/csd/csd.zip, makes one-singer-per-part quartet mixes (singer k of each section) and
reads the per-part MIDI. `python -I csd_data.py` also checks that the MIDI lines up with the audio.
"""
import sys
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import decode as d  # noqa: E402

ROOT = d.LAB / "out" / "datasets" / "csd"
PIECES = {"locus": "Locus Iste", "nino": "Nino Dios", "rossinyol": "El Rossinyol"}
SECTIONS = ["soprano", "alto", "tenor", "bajo"]
WAV_PATTERN = {"soprano": "Soprano_", "alto": "ContraAlt_", "tenor": "tenor", "bajo": "Bajos_"}


def folder(piece):
    target = ROOT / "x"
    if not target.exists():
        with zipfile.ZipFile(ROOT / "csd.zip") as z:
            names = [n for n in z.namelist() if n.endswith((".wav", ".mid")) and not n.startswith(("/", "__"))
                     and ".." not in n.split("/")]
            z.extractall(target, names)
    return target / "ChoralSingingDataset" / PIECES[piece]


def tracks(piece, section):
    """The four singers' files of one section, in singer order."""
    found = sorted(p for p in (folder(piece) / "Individual voices").glob("*.wav")
                   if p.name.split("_", 1)[1].lower().startswith(WAV_PATTERN[section].lower()))
    if len(found) != 4:
        raise RuntimeError(f"{piece}/{section}: expected 4 singers, found {[p.name for p in found]}")
    return found


def truth(piece):
    """[(part 0..3, start s, end s, midi)]"""
    import pretty_midi
    notes = []
    for i, section in enumerate(SECTIONS):
        path = next(p for p in (folder(piece) / "midi").glob("*.mid") if section in p.name.lower())
        midi = pretty_midi.PrettyMIDI(str(path))
        notes += [(i, n.start, n.end, n.pitch) for inst in midi.instruments for n in inst.notes]
    return notes


def solo(piece, section, k):
    import librosa
    y, _ = librosa.load(str(tracks(piece, section)[k]), sr=22050, mono=True)
    return y


def quartet(piece, k):
    """Singer k of every section, each at the same loudness."""
    import soundfile as sf
    path = d.CACHE / f"csd-{piece}-{k + 1}.wav"
    if not path.exists():
        voices = [solo(piece, s, k) for s in SECTIONS]
        voices = [v / (np.sqrt(np.mean(v[np.abs(v) > 0.01] ** 2)) + 1e-9) for v in voices]
        n = max(map(len, voices))
        mix = sum(np.pad(v, (0, n - len(v))) for v in voices)
        d.CACHE.mkdir(parents=True, exist_ok=True)
        sf.write(path, 0.5 * mix / np.abs(mix).max(), 22050)
    return path


def prepare():
    """Write every quartet mix and its answer key; print the list as JSON on the last line."""
    import json
    out = []
    for piece in PIECES:
        key = d.CACHE / f"csd-{piece}.truth.json"
        key.write_text(json.dumps(truth(piece)))
        out += [{"name": f"csd-{piece}-{k + 1}", "audio": str(quartet(piece, k)), "truth": str(key)} for k in range(4)]
    print(json.dumps(out))


def main():
    """For each solo track: how often is the strongest pitch the MIDI pitch, and does a time shift help?"""
    import soundfile as sf
    for piece in PIECES:
        notes = truth(piece)
        for i, section in enumerate(SECTIONS):
            path = d.CACHE / f"csdsolo-{piece}-{section}.wav"
            if not path.exists():
                sf.write(path, solo(piece, section, 0), 22050)
            note, _, times = d.activations(path)
            part = [(s, e, m) for p, s, e, m in notes if p == i]

            def share(offset, within=0):
                hit = total = 0
                for s, e, m in part:
                    a, b = np.searchsorted(times, [s + offset, e + offset])
                    if b > a:
                        best = note[a:b].argmax(axis=1) + 21
                        hit += (np.abs(best - m) <= within).sum()
                        total += b - a
                return 100 * hit / max(total, 1)

            shifts = np.arange(-2, 2.01, 0.05)
            values = [share(o) for o in shifts]
            best = int(np.argmax(values))
            print(f"{piece:10} {section:8} as written {share(0):5.1f}%  best {values[best]:5.1f}% at {shifts[best]:+.2f} s  "
                  f"(within a semitone {share(shifts[best], 1):5.1f}%)  notes {len(part)}  "
                  f"end {max(e for _, e, _ in part):.0f} s of {times[-1]:.0f} s", flush=True)


if __name__ == "__main__":
    prepare() if "--prepare" in sys.argv else main()
