"""A stricter chance baseline for the ranking comparisons of RQ4 (review request, v13).

The baseline in robustness_checks.py compares two independent bootstrap replicates of one formalisation, so both
sides carry sampling noise and the baseline is lenient. Here each formalisation's full-sample ranking is compared
with one task-bootstrap replicate of itself (noise on one side only). An observed between-formalisation tau-b below
the 2.5th percentile of this baseline means the two rankings differ more than resampling one formalisation does.

Output: tau_baseline_strict.csv. Usage: python tau_baseline_strict.py <results_dir>
"""
import sys
import numpy as np
import pandas as pd
from scipy.stats import kendalltau

O = sys.argv[1]
r = pd.read_csv(f"{O}/runs_all_definitions.csv")
obs = pd.read_csv(f"{O}/rq4_c1_rankings.csv")
rng = np.random.default_rng(20261217)
rows = []
for dom, cols in [("airline", ["ours_state_fix", "ak_na", "reddy"]), ("retail", ["ours_state_fix", "reddy"])]:
    g = r[(r.dataset == "frontier2026") & (r.domain == dom)]
    N = g.pivot_table(index="task_id", columns="model", values="trial", aggfunc="count").fillna(0)
    base = {}
    for c in cols:
        S = g.pivot_table(index="task_id", columns="model", values=c, aggfunc="sum").fillna(0)
        full = S.sum().to_numpy() / N.sum().to_numpy()
        taus = np.array([kendalltau(full, S.iloc[i].sum().to_numpy() / N.iloc[i].sum().to_numpy())[0]
                         for i in (rng.integers(0, len(N), len(N)) for _ in range(1000))], float)
        base[c] = taus
        rows.append(dict(domain=dom, kind="baseline", a=c, b=c, tau=round(float(np.nanmedian(taus)), 2),
                         p025=round(float(np.nanpercentile(taus, 2.5)), 2), p05=round(float(np.nanpercentile(taus, 5)), 2)))
    for i, a in enumerate(cols):
        for b in cols[i + 1:]:
            o = obs[(obs.dataset == "frontier2026") & (obs.domain == dom) & (((obs.a == a) & (obs.b == b)) | ((obs.a == b) & (obs.b == a)))]
            t = float(o.tau.iloc[0])
            lo = min(np.nanpercentile(base[a], 2.5), np.nanpercentile(base[b], 2.5))
            rows.append(dict(domain=dom, kind="observed", a=a, b=b, tau=t, p025=round(float(lo), 2),
                             below=bool(t < lo),
                             share_a=round(float(np.nanmean(base[a] <= t)), 3), share_b=round(float(np.nanmean(base[b] <= t)), 3)))
out = pd.DataFrame(rows)
out.to_csv(f"{O}/tau_baseline_strict.csv", index=False)
print(out.to_string(index=False))
