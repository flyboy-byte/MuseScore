"""Is the engine's clashing caused by staggered note starts, or by wrong pitches even when parts start together?"""
import collections, sys
sys.path.insert(0, sys.argv[1])
from compare import parse_xml, chord_kind
parts, _ = parse_xml(sys.argv[2])
onsets = collections.Counter(t for p in parts for t, _, _ in p)
edges = sorted({e for p in parts for t, d, _ in p for e in (t, t + d)})
res = collections.defaultdict(collections.Counter)
for a, b in zip(edges, edges[1:]):
    s = [m for p in parts for t, d, m in p if t <= a < t + d]
    if len(s) < 3: continue
    k = chord_kind({m % 12 for m in s}) == "no chord (clash)"
    fresh = sum(1 for p in parts for t, d, _ in p if t == a)
    res[(len(s), fresh)]["clash" if k else "ok"] += float(b - a)
for key in sorted(res):
    c = res[key]; n = c["clash"] + c["ok"]
    print(f"{key[0]} sounding, {key[1]} started together here: {n:6.1f} beats, clash {100*c['clash']/n:4.0f}%")
