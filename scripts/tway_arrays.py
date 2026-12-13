"""t-way covering arrays over each clause's feasible states (t = 1 .. number of attributes): how many states each
needs, and how many disagreement classes it finds. Greedy construction with random tie-breaking, 100 arrays per t
and clause (seed 20261225). Class membership as in baseline_sampling.py.
Output: tway_arrays.csv. Usage: python tway_arrays.py <results_dir>
"""
import sys, os
from itertools import combinations
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
import importlib.util
spec = importlib.util.spec_from_file_location("bs", os.path.join(os.path.dirname(__file__), "baseline_sampling.py"))
src = open(spec.origin).read()
ns = {"__name__": "bs_defs"}
exec(src[:src.index("def pairwise(")], ns)   # class definitions and CL only
CL = ns["CL"]
O = sys.argv[1]
rng = np.random.default_rng(20261225)


def tway(states, t):
    rows = [tuple(r) for r in states]; k = len(rows[0])
    combos = list(combinations(range(k), t))
    tup = [{(c, tuple(r[i] for i in c)) for c in combos} for r in rows]
    need = set().union(*tup)
    chosen = []
    while need:
        g = np.array([len(p & need) for p in tup], float) + rng.random(len(rows)) * 0.5
        b = int(np.argmax(g)); chosen.append(b); need -= tup[b]
    return chosen


out = []
for name, (f, attrs, fn) in CL.items():
    d = pd.read_csv(f"{O}/{f}", dtype=str, keep_default_na=False)
    d["cls"] = fn(d)
    classes = set(d.cls) - {""}
    st = d[attrs].astype(str).values
    for t in range(1, len(attrs) + 1):
        sizes, found, allf = [], [], []
        for _ in range(100):
            ch = tway(st, t)
            got = set(d.cls.iloc[ch]) - {""}
            sizes.append(len(ch)); found.append(len(got)); allf.append(got == classes)
        out.append(dict(clause=name, states=len(d), classes=len(classes), t=t, size_median=int(np.median(sizes)),
                        found_mean=round(float(np.mean(found)), 2), share_all_found=round(float(np.mean(allf)), 2)))
res = pd.DataFrame(out)
res.to_csv(f"{O}/tway_arrays.csv", index=False)
print(res.to_string(index=False))
