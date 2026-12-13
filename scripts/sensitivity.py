"""Sensitivity analyses S-a to S-d and S-i (paper, Section 'RQ4', paragraph 'Sensitivity'). S-e: see regrade_2025.py.
S-d is the planned variant: only the formalisations whose published numbers we reproduced exactly (our monitor,
The Agent Knew, llmcontract), so Reddy et al. are left out and every entry that involves them is empty.
S-i (The Agent Knew counting conditional writes) was labelled S-d in versions before v13; its values are unchanged.
Usage: python sensitivity.py <results_dir>
"""
import sys
import numpy as np
import pandas as pd
from scipy.stats import kendalltau

O = sys.argv[1]
r0 = pd.read_csv(f"{O}/runs_all_definitions.csv")
rng = np.random.default_rng(7); B = 1000


def rate(g, c): return 100 * g[c].mean()


def boot_diff(a, b, col):
    A = a.assign(one=1).groupby("task_id")[[col, "one"]].sum().to_numpy(); Bb = b.assign(one=1).groupby("task_id")[[col, "one"]].sum().to_numpy()
    ia = rng.integers(0, len(A), (B, len(A))); ib = rng.integers(0, len(Bb), (B, len(Bb)))
    return np.percentile(100 * (Bb[ib, 0].sum(1) / Bb[ib, 1].sum(1) - A[ia, 0].sum(1) / A[ia, 1].sum(1)), [2.5, 97.5])


def summary(r, ours, ak, tag, reddy=True):
    out = {"variant": tag}
    a = r[(r.dataset == "heldout2025") & (r.domain == "airline")]; b = r[(r.dataset == "frontier2026") & (r.domain == "airline")]
    for col, n in [(ours, "ours"), (ak, "ak"), ("reddy", "reddy"), ("llmc", "llmc")]:
        if n == "reddy" and not reddy:
            out[f"C2_{n}"] = out[f"rate25_{n}"] = out[f"rate26_{n}"] = ""; continue
        lo, hi = boot_diff(a, b, col); out[f"C2_{n}"] = f"{rate(b, col) - rate(a, col):.1f} [{lo:.1f},{hi:.1f}]"
        out[f"rate25_{n}"] = round(rate(a, col), 1); out[f"rate26_{n}"] = round(rate(b, col), 1)
    for dom in ["airline", "retail"]:
        g = r[(r.dataset == "frontier2026") & (r.domain == dom)]
        m = g.groupby("model")[[ours, "reddy", "llmc"] + ([ak] if dom == "airline" else [])].mean()
        out[f"C1_{dom}_ours_reddy"] = round(kendalltau(m[ours], m["reddy"])[0], 2) if reddy else ""
        if dom == "airline":
            out["C1_airline_ours_ak"] = round(kendalltau(m[ours], m[ak])[0], 2)
            out["C1_airline_ak_reddy"] = round(kendalltau(m[ak], m["reddy"])[0], 2) if reddy else ""
    for ds in ["heldout2025", "frontier2026"]:
        a = r[(r.dataset == ds) & (r.domain == "airline")]; b = r[(r.dataset == ds) & (r.domain == "retail")]
        for col, n in [(ours, "ours"), ("reddy", "reddy")]:
            if n == "reddy" and not reddy:
                out[f"C4_{ds[-4:]}_{n}"] = ""; continue
            lo, hi = boot_diff(b, a, col); out[f"C4_{ds[-4:]}_{n}"] = f"{rate(a, col) - rate(b, col):.1f} [{lo:.1f},{hi:.1f}]"
    g = r[(r.dataset == "frontier2026") & (r.domain == "airline")]
    for x, y, n in [(ours, ak, "pos_ours_ak"), (ours, "reddy", "pos_ours_reddy"), (ak, "reddy", "pos_ak_reddy")]:
        if y == "reddy" and not reddy:
            out[n] = ""; continue
        n11 = ((g[x] == 1) & (g[y] == 1)).sum(); n10 = ((g[x] == 1) & (g[y] == 0)).sum(); n01 = ((g[x] == 0) & (g[y] == 1)).sum()
        out[n] = round(2 * n11 / (2 * n11 + n10 + n01), 2)
    return out


rows = [summary(r0, "ours_state_fix", "ak_na", "main"),
        summary(r0, "ours_state", "ak_na", "S-a frozen keyword list"),
        summary(r0[~((r0.dataset == "tau2024") & (r0.replay_write_mismatch == 1))], "ours_state_fix", "ak_na", "S-b excl. 61 replay-mismatch runs"),
        summary(r0[~((r0.dataset == "frontier2026") & (r0.domain == "airline") & (r0.model == "claude-sonnet-4.5"))], "ours_state_fix", "ak_na", "S-c excl. Claude Sonnet 4.5 airline 2026"),
        summary(r0, "ours_state_fix", "ak_na_cond", "S-i AK incl. conditional")]
# computed last so that the random draws of the variants above, and their values, are those of earlier versions
rows.append(summary(r0, "ours_state_fix", "ak_na", "S-d exactly reproduced only (no Reddy et al.)", reddy=False))
order = ["main", "S-a frozen keyword list", "S-b excl. 61 replay-mismatch runs", "S-c excl. Claude Sonnet 4.5 airline 2026",
         "S-d exactly reproduced only (no Reddy et al.)", "S-i AK incl. conditional"]
pd.DataFrame(rows).set_index("variant").loc[order].T.to_csv(f"{O}/sensitivity.csv")
print("written: sensitivity.csv")
