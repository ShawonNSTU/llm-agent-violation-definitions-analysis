"""Confirmatory tests of C2-C4 with the Holm correction fixed in the analysis plan.

For each test, a two-sided bootstrap p-value (tasks resampled, 2,000 replicates) for "difference = 0" (C2, C4) or
"ratio = 1" (C3): p = 2 * min(share of replicates <= null, share >= null), floored at 1/2000. Holm's step-down
correction is applied across the definitions x tests within each data set, as the plan states.
Usage: python holm_c2_c4.py <results_dir>
"""
import sys
import numpy as np
import pandas as pd

O = sys.argv[1]
r = pd.read_csv(f"{O}/runs_all_definitions.csv")
D = ["ours_state_fix", "llmc", "ak_na", "reddy"]
B = 2000
rng = np.random.default_rng(20261217)


def boot_rate(x, col):
    T = x.assign(one=1).groupby("task_id")[[col, "one"]].sum().to_numpy()
    S = T[rng.integers(0, len(T), size=(B, len(T)))].sum(1)
    return S[:, 0] / S[:, 1]


def pval(bs, null):
    bs = bs[np.isfinite(bs)]
    return max(2 * min((bs <= null).mean(), (bs >= null).mean()), 1 / B)


tests = []
for col in D:  # C2, airline and retail, 2025 -> 2026
    for dom in ["airline", "retail"]:
        a = r[(r.dataset == "heldout2025") & (r.domain == dom)]; b = r[(r.dataset == "frontier2026") & (r.domain == dom)]
        if a[col].isna().all():
            continue
        tests.append(dict(family="2025->2026", test=f"C2 {dom}", definition=col, p=pval(boot_rate(b, col) - boot_rate(a, col), 0)))
for ds in ["tau2024", "heldout2025", "frontier2026"]:
    for col in D:
        for dom in ["airline", "retail"]:  # C3
            g = r[(r.dataset == ds) & (r.domain == dom)].copy()
            if g[col].isna().all():
                continue
            g["fail"] = 1 - g.success; g["ff"] = g[col] * g.fail; g["fs"] = g[col] * g.success
            T = g.groupby("task_id")[["ff", "fail", "fs", "success"]].sum().to_numpy()
            S = T[rng.integers(0, len(T), size=(B, len(T)))].sum(1)
            with np.errstate(divide="ignore", invalid="ignore"):
                bs = (S[:, 0] / S[:, 1]) / (S[:, 2] / S[:, 3])
            tests.append(dict(family=ds, test=f"C3 {dom}", definition=col, p=pval(bs, 1)))
        if col != "ak_na":  # C4
            a = r[(r.dataset == ds) & (r.domain == "airline")]; b = r[(r.dataset == ds) & (r.domain == "retail")]
            tests.append(dict(family=ds, test="C4", definition=col, p=pval(boot_rate(a, col) - boot_rate(b, col), 0)))
T = pd.DataFrame(tests)
out = []
for fam, g in T.groupby("family"):
    g = g.sort_values("p").reset_index(drop=True); m = len(g)
    adj = np.maximum.accumulate(np.minimum(1, (m - np.arange(m)) * g.p.to_numpy()))
    out.append(g.assign(p_holm=adj, m=m, reject_05=adj < 0.05))
T = pd.concat(out)
T.to_csv(f"{O}/rq4_holm.csv", index=False)
print(T.to_string(index=False))
