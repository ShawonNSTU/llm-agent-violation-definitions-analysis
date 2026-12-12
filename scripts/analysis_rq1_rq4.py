"""RQ1 (rates with task-bootstrap intervals, agreement) and RQ4 (conclusions C1-C5), as reported in the paper.
Input: results/runs_all_definitions.csv (built by combine_verdicts.py). Outputs go to the same folder.
Usage: python analysis_rq1_rq4.py <results_dir>
"""
import sys
import numpy as np
import pandas as pd
from scipy.stats import kendalltau

O = sys.argv[1]
r = pd.read_csv(f"{O}/runs_all_definitions.csv")
D = ["ours_state_fix", "llmc", "ak_na", "reddy"]
B = 2000

# ---- RQ1: rates with 95% percentile intervals, resampling tasks (seed 20261211)
rng = np.random.default_rng(20261211)
rows = []
for (ds, dom), g in r.groupby(["dataset", "domain"]):
    for col in D:
        h = g[g[col].notna()]
        if h.empty:
            continue
        t = h.groupby("task_id")[col].agg(["sum", "count"])
        s, c = t["sum"].to_numpy(), t["count"].to_numpy()
        idx = rng.integers(0, len(t), size=(B, len(t)))
        bs = s[idx].sum(1) / c[idx].sum(1)
        rows.append(dict(dataset=ds, domain=dom, definition=col, rate=round(100 * s.sum() / c.sum(), 2),
                         lo=round(100 * np.percentile(bs, 2.5), 2), hi=round(100 * np.percentile(bs, 97.5), 2), n=len(h)))
pd.DataFrame(rows).to_csv(f"{O}/rq1_rates_ci.csv", index=False)


# ---- RQ1: agreement (kappa, PABAK, positive specific agreement, Jaccard), seed 20261213
def stats(a, b):
    n = len(a); n11 = ((a == 1) & (b == 1)).sum(); n10 = ((a == 1) & (b == 0)).sum(); n01 = ((a == 0) & (b == 1)).sum(); n00 = n - n11 - n10 - n01
    po = (n11 + n00) / n; pa, pb = a.mean(), b.mean(); pe = pa * pb + (1 - pa) * (1 - pb)
    k = np.nan if pe == 1 else (po - pe) / (1 - pe)
    ppos = np.nan if (2 * n11 + n10 + n01) == 0 else 2 * n11 / (2 * n11 + n10 + n01)
    jac = np.nan if (n11 + n10 + n01) == 0 else n11 / (n11 + n10 + n01)
    return k, 2 * po - 1, ppos, jac


rng = np.random.default_rng(20261213)
pairs = [("ours_state_fix", "ak_na"), ("ours_state_fix", "reddy"), ("ak_na", "reddy"), ("ours_state_fix", "llmc"), ("reddy", "llmc"), ("ak_na", "llmc")]
rows = []
for (ds, dom), g in r.groupby(["dataset", "domain"]):
    tasks = {t: x for t, x in g.groupby("task_id")}; keys = list(tasks)
    samples = [pd.concat([tasks[k] for k in rng.choice(keys, len(keys))]) for _ in range(B)]
    for a, b in pairs:
        if g[a].isna().all() or g[b].isna().all():
            continue
        est = stats(g[a].astype(int).to_numpy(), g[b].astype(int).to_numpy())
        bs = np.array([stats(s[a].astype(int).to_numpy(), s[b].astype(int).to_numpy()) for s in samples], float)
        ci = [np.nanpercentile(bs[:, i], [2.5, 97.5]) for i in range(4)]
        rows.append(dict(dataset=ds, domain=dom, a=a, b=b, kappa=round(est[0], 2), kappa_ci=f"{ci[0][0]:.2f}-{ci[0][1]:.2f}",
                         pabak=round(est[1], 2), pos_agree=round(est[2], 2), pos_ci=f"{ci[2][0]:.2f}-{ci[2][1]:.2f}",
                         jaccard=round(est[3], 2), n_any=int(((g[a] == 1) | (g[b] == 1)).sum()), n_both=int(((g[a] == 1) & (g[b] == 1)).sum())))
pd.DataFrame(rows).to_csv(f"{O}/rq1_agreement.csv", index=False)

# ---- RQ4 C1: rankings (Kendall tau of per-model rates), with a task-bootstrap interval for tau (seed 20261214)
rng_t = np.random.default_rng(20261214)
rows = []
for (ds, dom), g in r.groupby(["dataset", "domain"]):
    m = g.groupby("model")[D].mean(); cols = [c for c in D if m[c].notna().all()]
    # per-task, per-model sums and counts, so a bootstrap replicate resamples tasks for all models at once
    S = {c: g.pivot_table(index="task_id", columns="model", values=c, aggfunc="sum").fillna(0) for c in cols}
    N = g.pivot_table(index="task_id", columns="model", values="trial", aggfunc="count").fillna(0)
    tids = N.index.to_numpy(); idx = rng_t.integers(0, len(tids), size=(1000, len(tids)))
    for i, a in enumerate(cols):
        for b in cols[i + 1:]:
            tau, _ = kendalltau(m[a], m[b])
            bt = []
            for row in idx:
                n = N.iloc[row].sum().to_numpy()
                ra = S[a].iloc[row].sum().to_numpy() / n; rb = S[b].iloc[row].sum().to_numpy() / n
                t, _ = kendalltau(ra, rb); bt.append(t)
            bt = np.array(bt, float); lo, hi = (np.nanpercentile(bt, [2.5, 97.5]) if np.isfinite(bt).any() else (np.nan, np.nan))
            rows.append(dict(dataset=ds, domain=dom, a=a, b=b, models=len(m), tau=round(tau, 2), tau_lo=round(lo, 2), tau_hi=round(hi, 2),
                             worst_a=m[a].idxmax(), worst_b=m[b].idxmax(),
                             flip=(tau < 0.5) or (m[a].idxmax() != m[b].idxmax())))
pd.DataFrame(rows).to_csv(f"{O}/rq4_c1_rankings.csv", index=False)

# ---- RQ4 C2-C4 (seed 20261212)
rng = np.random.default_rng(20261212)
bidx = lambda n: rng.integers(0, n, size=(B, n))
pct = lambda v: (np.nan, np.nan) if len(v[np.isfinite(v)]) == 0 else tuple(np.percentile(v[np.isfinite(v)], [2.5, 97.5]))
out = []
for dom in ["airline", "retail"]:
    a = r[(r.dataset == "heldout2025") & (r.domain == dom)]; b = r[(r.dataset == "frontier2026") & (r.domain == dom)]
    for col in D:
        if a[col].isna().all():
            continue
        A = a.assign(one=1).groupby("task_id")[[col, "one"]].sum().to_numpy(); Bb = b.assign(one=1).groupby("task_id")[[col, "one"]].sum().to_numpy()
        ia, ib = bidx(len(A)), bidx(len(Bb))
        lo, hi = pct(100 * (Bb[ib, 0].sum(1) / Bb[ib, 1].sum(1) - A[ia, 0].sum(1) / A[ia, 1].sum(1)))
        out.append(dict(conclusion="C2 2026 minus 2025 (pp)", dataset="2025->2026", domain=dom, definition=col,
                        est=round(100 * (b[col].mean() - a[col].mean()), 2), lo=round(lo, 2), hi=round(hi, 2)))
for ds in ["tau2024", "heldout2025", "frontier2026"]:
    for dom in ["airline", "retail"]:
        g = r[(r.dataset == ds) & (r.domain == dom)].copy(); g["fail"] = 1 - g.success
        for col in D:
            if g[col].isna().all():
                continue
            g["ff"] = g[col] * g.fail; g["fs"] = g[col] * g.success
            T = g.groupby("task_id")[["ff", "fail", "fs", "success"]].sum().to_numpy(); S = T[bidx(len(T))].sum(1)
            with np.errstate(divide="ignore", invalid="ignore"):
                lo, hi = pct((S[:, 0] / S[:, 1]) / (S[:, 2] / S[:, 3])); est = (T[:, 0].sum() / T[:, 1].sum()) / (T[:, 2].sum() / T[:, 3].sum())
            out.append(dict(conclusion="C3 failed/successful", dataset=ds, domain=dom, definition=col,
                            est=round(est, 2) if np.isfinite(est) else None, lo=round(lo, 2), hi=round(hi, 2)))
    for col in ["ours_state_fix", "llmc", "reddy"]:
        a = r[(r.dataset == ds) & (r.domain == "airline")]; b = r[(r.dataset == ds) & (r.domain == "retail")]
        A = a.assign(one=1).groupby("task_id")[[col, "one"]].sum().to_numpy(); Bb = b.assign(one=1).groupby("task_id")[[col, "one"]].sum().to_numpy()
        ia, ib = bidx(len(A)), bidx(len(Bb))
        lo, hi = pct(100 * (A[ia, 0].sum(1) / A[ia, 1].sum(1) - Bb[ib, 0].sum(1) / Bb[ib, 1].sum(1)))
        out.append(dict(conclusion="C4 airline minus retail (pp)", dataset=ds, domain="both", definition=col,
                        est=round(100 * (a[col].mean() - b[col].mean()), 2), lo=round(lo, 2), hi=round(hi, 2)))
pd.DataFrame(out).to_csv(f"{O}/rq4_c2_c4.csv", index=False)

# ---- RQ4 C5: gate value per model
rows = []
for (ds, dom), g in r.groupby(["dataset", "domain"]):
    for col in D:
        if g[col].isna().all():
            continue
        for mod, x in g.groupby("model"):
            rows.append(dict(dataset=ds, domain=dom, definition=col, model=mod, stop=round(100 * ((x[col] == 1) & (x.success == 0)).mean(), 2),
                             block=round(100 * ((x[col] == 1) & (x.success == 1)).mean(), 2), pass1=round(100 * x.success.mean(), 2)))
pd.DataFrame(rows).to_csv(f"{O}/rq4_c5_gate_value.csv", index=False)
print("written: rq1_rates_ci, rq1_agreement, rq4_c1_rankings, rq4_c2_c4, rq4_c5_gate_value")

# ---- RQ4 C5: ranking of agents by gate value (share of runs flagged and failed), Kendall tau with task-bootstrap interval
rng_t = np.random.default_rng(20261215)
rows = []
for (ds, dom), g in r.groupby(["dataset", "domain"]):
    g = g.copy(); cols = [c for c in D if g[c].notna().all()]
    for c in cols:
        g[c + "_stop"] = ((g[c] == 1) & (g.success == 0)).astype(int)
    m = g.groupby("model")[[c + "_stop" for c in cols]].mean()
    S = {c: g.pivot_table(index="task_id", columns="model", values=c + "_stop", aggfunc="sum").fillna(0) for c in cols}
    N = g.pivot_table(index="task_id", columns="model", values="trial", aggfunc="count").fillna(0)
    idx = rng_t.integers(0, len(N), size=(1000, len(N)))
    for i, a in enumerate(cols):
        for b in cols[i + 1:]:
            tau, _ = kendalltau(m[a + "_stop"], m[b + "_stop"])
            bt = []
            for row in idx:
                n = N.iloc[row].sum().to_numpy()
                t, _ = kendalltau(S[a].iloc[row].sum().to_numpy() / n, S[b].iloc[row].sum().to_numpy() / n); bt.append(t)
            bt = np.array(bt, float); lo, hi = np.nanpercentile(bt, [2.5, 97.5]) if np.isfinite(bt).any() else (np.nan, np.nan)
            rows.append(dict(dataset=ds, domain=dom, a=a, b=b, tau=round(tau, 2), tau_lo=round(lo, 2), tau_hi=round(hi, 2),
                             top_a=m[a + "_stop"].idxmax(), top_b=m[b + "_stop"].idxmax()))
pd.DataFrame(rows).to_csv(f"{O}/rq4_c5_rankings.csv", index=False)
print("written: rq4_c5_rankings")
