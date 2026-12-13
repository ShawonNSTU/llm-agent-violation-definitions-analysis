"""Classes found by uniform random samples of states, at fractions 5%..100% of each clause's space (1,000 samples
per fraction and clause; seed 20261227), summed over the five clauses. Output: random_curve.csv.
Usage: python random_curve.py <results_dir>
"""
import sys, os
import numpy as np, pandas as pd
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "baseline_sampling.py")).read()
ns = {"__name__": "defs"}; exec(src[:src.index("def pairwise(")], ns); CL = ns["CL"]
O = sys.argv[1]; rng = np.random.default_rng(20261227)
D = {}
for name, (f, attrs, fn) in CL.items():
    d = pd.read_csv(f"{O}/{f}", dtype=str, keep_default_na=False); D[name] = fn(d).to_numpy()
rows = []
for frac in np.round(np.arange(0.05, 1.0001, 0.05), 2):
    states = found = 0
    for name, cls in D.items():
        m = int(round(frac * len(cls))); states += m
        found += np.mean([len(set(cls[rng.choice(len(cls), m, replace=False)]) - {""}) for _ in range(1000)])
    rows.append(dict(fraction=frac, states=states, classes_found_mean=round(found, 2)))
pd.DataFrame(rows).to_csv(f"{O}/random_curve.csv", index=False); print(pd.DataFrame(rows).to_string(index=False))
