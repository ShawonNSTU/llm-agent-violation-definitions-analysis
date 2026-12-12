"""Planned analysis (ANALYSIS_PLAN.md, C5): over the 13 agents, Spearman correlation between pass^1 and each definition's
gate value (share of runs flagged and failed: runs a perfect gate would stop; share flagged and successful: runs it
would block), with a 95% interval from 2,000 bootstrap replicates that resample agents and, within each, tasks.
Usage: python spearman_c5.py <results_dir>
"""
import sys
import numpy as np, pandas as pd
from scipy.stats import spearmanr
O = sys.argv[1]
r = pd.read_csv(f"{O}/runs_all_definitions.csv")
rng = np.random.default_rng(20261218)
rows = []
for dom in ["airline", "retail"]:
    g = r[r.domain == dom].copy()
    for col in ["ours_state_fix", "llmc", "ak_na", "reddy"]:
        if g[col].isna().all():
            continue
        g["stop"] = ((g[col] == 1) & (g.success == 0)).astype(int); g["block"] = ((g[col] == 1) & (g.success == 1)).astype(int)
        # per agent: per-task sums of runs, successes, stops and blocks, so a replicate resamples tasks cheaply
        A = [x.groupby("task_id")[["success", "stop", "block"]].agg(["sum", "count"]) for _, x in g.groupby(["dataset", "model"])]
        A = [np.c_[x[("success", "count")], x[("success", "sum")], x[("stop", "sum")], x[("block", "sum")]] for x in A]
        def stat(arrs):
            tot = np.array([a.sum(0) for a in arrs]); p = tot[:, 1] / tot[:, 0]
            return spearmanr(p, tot[:, 2] / tot[:, 0])[0], spearmanr(p, tot[:, 3] / tot[:, 0])[0]
        est = stat(A)
        bs = []
        for _ in range(2000):
            samp = [A[k][rng.integers(0, len(A[k]), len(A[k]))] for k in rng.integers(0, len(A), len(A))]
            bs.append(stat(samp))
        bs = np.array(bs, float)
        for i, what in enumerate(["stop", "block"]):
            lo, hi = np.nanpercentile(bs[:, i], [2.5, 97.5])
            rows.append(dict(domain=dom, definition=col, gate_value=what, rho=round(est[i], 2), lo=round(lo, 2), hi=round(hi, 2)))
pd.DataFrame(rows).to_csv(f"{O}/rq4_c5_spearman.csv", index=False)
print(pd.DataFrame(rows).to_string(index=False))
