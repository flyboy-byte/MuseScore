"""Same songs, same measure: current engine (told the type and 4 parts) vs the decoder, and where the decoder fails."""
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import decode as d  # noqa: E402
from decode import lab, music, night  # noqa: E402

songs = night.all_songs()
base = {h["name"]: h["split"] for h in lab.fetch_hymns()}
other = [n for n in songs if songs[n]["split"] == "dev" and n not in base]
ranges = d.part_ranges(songs, other, "quartet")
W = dict(d.ZERO)
for _, extra in d.STEPS:
    W.update(extra)

with tempfile.TemporaryDirectory() as tmp:
    tracer = night.Tracer(lab.ENGINE, Path(tmp) / "cache")
    for split in ("dev", "holdout"):
        names = [n for n in base if base[n] == split]
        for cond in ("quartet", "rough"):
            now, new, cand, anyp, oracle_assign = [], [], [], [], []
            per = np.zeros((2, 4))
            for n in names:
                report, _ = tracer.run(night.wav_for(songs[n], cond),
                                       ["--separate", "off", "--ensemble", "male", "--voices", "4"], {}, Path(tmp))
                score, obs, edges, truth, _, _ = d.hymn_data(songs[n], cond)
                a = night.final_notes(report)
                b = d.as_notes(d.decode(obs, score["fifths"], ranges, W), edges)
                now.append(music.accuracy(truth, a)["frames"])
                new.append(music.accuracy(truth, b)["frames"])
                for i in range(4):
                    t = [x for x in truth if x[0] == i]
                    per[0, i] += music.accuracy(t, [x for x in a if x[0] == i])["frames"] / len(names)
                    per[1, i] += music.accuracy(t, [x for x in b if x[0] == i])["frames"] / len(names)
                # ignore which part sang it
                anyp.append(music.accuracy([(0, s, e, m) for _, s, e, m in truth],
                                           [(0, s, e, m) for _, s, e, m in b])["frames"])
                # is the true note even among the 9 strongest pitches of its slot?
                mids = [(x + y) / 2 for x, y in zip(edges, edges[1:])]
                top = [set(np.argsort(o)[::-1][:9] + 21) for o in obs]
                hits = [m in top[k] for _, s, e, m in truth for k, t in enumerate(mids) if s <= t < e]
                cand.append(100 * np.mean(hits))
            print(f"{split:7} {cond:7} current engine {np.mean(now):5.1f} | decoder {np.mean(new):5.1f} | "
                  f"decoder ignoring part {np.mean(anyp):5.1f} | true note among candidates {np.mean(cand):5.1f}")
            print("          by part, current:", per[0].round(0), " decoder:", per[1].round(0))
