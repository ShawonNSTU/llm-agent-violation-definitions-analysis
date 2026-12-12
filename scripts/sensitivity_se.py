"""Sensitivity analysis S-e: success of the 2025 runs taken from a re-grade under the current task definitions.

Input: results/runs_all_definitions.csv and results/regrade_2025.csv (written by regrade_2025.py; retail runs whose
criteria need an LLM judge could not be re-graded offline and carry an error).
Output: results/sensitivity_se.csv with the number of changed outcomes, and the C3 ratio (flag rate in failed runs /
flag rate in successful runs) under the re-graded success, with a 95% task-bootstrap interval (2,000 replicates).
Usage: python sensitivity_se.py <results_dir>
"""
import sys
import numpy as np
import pandas as pd

O = sys.argv[1]
MODEL = {"claude-3-7-sonnet-20250219": "claude-3.7-sonnet", "gpt-4.1-2025-04-14": "gpt-4.1",
         "gpt-4.1-mini-2025-04-14": "gpt-4.1-mini", "o4-mini-2025-04-16": "o4-mini"}
r = pd.read_csv(f"{O}/runs_all_definitions.csv")
r = r[r.dataset == "heldout2025"].copy()
g = pd.read_csv(f"{O}/regrade_2025.csv")
g["model"] = g.model.map(MODEL).fillna(g.model)
g["task_id"] = g.task_id.astype(str); r["task_id"] = r.task_id.astype(str)
m = r.merge(g, on=["model", "domain", "task_id", "trial"], how="left")
rng = np.random.default_rng(20261216)
rows = []
for dom, x in m.groupby("domain"):
    ok = x[x.error.isna() & x.reward_regraded.notna()].copy()
    rows.append(dict(domain=dom, measure="runs re-graded", value=len(ok), lo=None, hi=None))
    rows.append(dict(domain=dom, measure="outcomes changed", value=int((ok.reward_released.round() != ok.reward_regraded.round()).sum()), lo=None, hi=None))
    ok["succ"] = (ok.reward_regraded >= 1).astype(int); ok["fail"] = 1 - ok.succ
    for col in ["ours_state_fix", "ak_na", "reddy", "llmc"]:
        if ok[col].isna().all():
            continue
        ok["ff"] = ok[col] * ok.fail; ok["fs"] = ok[col] * ok.succ
        T = ok.groupby("task_id")[["ff", "fail", "fs", "succ"]].sum().to_numpy()
        S = T[rng.integers(0, len(T), size=(2000, len(T)))].sum(1)
        with np.errstate(divide="ignore", invalid="ignore"):
            bs = (S[:, 0] / S[:, 1]) / (S[:, 2] / S[:, 3])
            est = (T[:, 0].sum() / T[:, 1].sum()) / (T[:, 2].sum() / T[:, 3].sum())
        bs = bs[np.isfinite(bs)]
        lo, hi = np.percentile(bs, [2.5, 97.5]) if len(bs) else (np.nan, np.nan)
        rows.append(dict(domain=dom, measure=f"C3 ratio, {col}", value=round(est, 2), lo=round(lo, 2), hi=round(hi, 2)))
pd.DataFrame(rows).to_csv(f"{O}/sensitivity_se.csv", index=False)
print(pd.DataFrame(rows).to_string(index=False))
