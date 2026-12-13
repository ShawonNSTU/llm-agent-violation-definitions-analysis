"""Third external review: analyses with the external formalisations as the primary pair, our monitor reading the
live reservation state, and Reddy et al.'s full airline bundle.

Inputs (all in <results_dir>):
  runs_all_definitions.csv                    run table (combine_verdicts.py)
  ours/{tau2024,heldout2025,frontier2026}_live.csv   monitor_s7.py with S7_FIX=1 LIVE_STATE=1
  reddy_airline_{heldout,2026}_all.csv        replay_reddy_gates.py ... airline all (full bundle), 2025 and 2026 runs
Outputs:
  variants_overlap_2026.csv      flagged-run overlap, 2026 airline, per set of formalisations
  variants_agreement.csv         kappa, PABAK, positive agreement with task-bootstrap intervals (seed 20261220)
  variants_rq4_live.csv          C2-C4 under ours_live, estimates, intervals and Holm-adjusted p (ours_live in place of
                           ours_state_fix in each family of the plan; seed 20261221)
  variants_rankings.csv          C1 and C5 Kendall tau-b, 2026, with ours_live and reddy_all (seed 20261222)
Usage: python variants.py <results_dir>
"""
import sys
import numpy as np
import pandas as pd
from scipy.stats import kendalltau

O = sys.argv[1]
B = 2000
KEY = ["dataset", "model", "domain", "task_id", "trial"]
STATE = ["S5_order_status_precondition", "S6_basic_economy_no_flight_change", "S7_cancel_eligibility"]
MODEL = {"claude-3.5-sonnet-new": "claude-3.5-sonnet", "sonnet-35-new": "claude-3.5-sonnet",
         "claude-3.7-sonnet": "claude-3.7-sonnet", "opus-4-5": "claude-opus-4.5", "sonnet-4-5": "claude-sonnet-4.5",
         "gemini-3-flash": "gemini-3-flash", "gemini-3-pro": "gemini-3-pro", "glm-5": "glm-5", "gpt-5-2": "gpt-5.2",
         "qwen3-5-397b": "qwen3.5-397b"}

r = pd.read_csv(f"{O}/runs_all_definitions.csv")
r["task_id"] = r.task_id.astype(str)

# ---- our monitor, live state (same files and row order as the corrected-list run)
for ds in ["tau2024", "heldout2025", "frontier2026"]:
    a = pd.read_csv(f"{O}/ours/{ds}_fix.csv", dtype=str, keep_default_na=False)
    b = pd.read_csv(f"{O}/ours/{ds}_live.csv", dtype=str, keep_default_na=False)
    assert (a[["model", "domain", "task_id", "trial"]].values == b[["model", "domain", "task_id", "trial"]].values).all()
# join with the run table through the model-name map of combine_verdicts.py
import importlib.util, os
spec = importlib.util.spec_from_file_location("cv_model_map", os.path.join(os.path.dirname(__file__), "combine_verdicts.py"))
src = open(spec.origin).read()
MAPSRC = src[src.index("MODEL = {"):src.index("KEY = [")]
ns = {}
exec(MAPSRC, ns)
CVMAP = ns["MODEL"]
lv = []
for ds in ["tau2024", "heldout2025", "frontier2026"]:
    b = pd.read_csv(f"{O}/ours/{ds}_live.csv", dtype=str, keep_default_na=False)
    b["dataset"] = ds
    b["model"] = b["model"].map(lambda m: CVMAP.get(str(m), str(m)))
    b["trial"] = b["trial"].astype(int)
    b["ours_live"] = b[STATE].ne("").any(axis=1).astype(int)
    lv.append(b[KEY + ["ours_live"]])
r = r.merge(pd.concat(lv), on=KEY, how="left", validate="one_to_one")
assert r.ours_live.notna().all()

# ---- Reddy et al., full airline bundle, 2025 and 2026
fa = []
for ds, f in [("heldout2025", "reddy_airline_heldout_all.csv"), ("frontier2026", "reddy_airline_2026_all.csv")]:
    w = pd.read_csv(f"{O}/{f}")
    w["dataset"], w["domain"] = ds, "airline"
    w["model"] = w["model"].map(lambda m: CVMAP.get(str(m).replace("-airline", ""), str(m).replace("-airline", "")))
    w["task_id"] = w.task_id.astype(str); w["trial"] = w.trial.astype(int)
    fa.append(w.groupby(KEY).fired.sum().gt(0).astype(int).rename("reddy_all").reset_index())
r = r.merge(pd.concat(fa), on=KEY, how="left", validate="one_to_one")
for ds in ["heldout2025", "frontier2026"]:
    m = (r.dataset == ds) & (r.domain == "airline")
    r.loc[m & r.reddy_all.isna(), "reddy_all"] = 0
m26 = (r.dataset == "frontier2026") & (r.domain == "airline")
g26 = r[m26].copy()

# ---- overlap, 2026 airline
rows = []
for name, cols in [("AK, Reddy (headline bundle)", ["ak_na", "reddy"]),
                   ("AK, Reddy (full bundle)", ["ak_na", "reddy_all"]),
                   ("AK, Reddy, ours (initial state)", ["ak_na", "reddy", "ours_state_fix"]),
                   ("AK, Reddy, ours (live state)", ["ak_na", "reddy", "ours_live"]),
                   ("AK, Reddy (full bundle), ours (live state)", ["ak_na", "reddy_all", "ours_live"])]:
    k = g26[cols].astype(int).sum(axis=1)
    d = dict(set=name, any=int((k > 0).sum()), all=int((k == len(cols)).sum()))
    for c in cols:
        d[f"n_{c}"] = int(g26[c].sum())
    for j in range(1, len(cols)):
        d[f"exactly_{j}"] = int((k == j).sum())
    rows.append(d)
pd.DataFrame(rows).to_csv(f"{O}/variants_overlap_2026.csv", index=False)


# ---- agreement with task-bootstrap intervals
def stats(a, b):
    n = len(a); n11 = ((a == 1) & (b == 1)).sum(); n10 = ((a == 1) & (b == 0)).sum(); n01 = ((a == 0) & (b == 1)).sum(); n00 = n - n11 - n10 - n01
    po = (n11 + n00) / n; pa, pb = a.mean(), b.mean(); pe = pa * pb + (1 - pa) * (1 - pb)
    k = np.nan if pe == 1 else (po - pe) / (1 - pe)
    ppos = np.nan if (2 * n11 + n10 + n01) == 0 else 2 * n11 / (2 * n11 + n10 + n01)
    return k, 2 * po - 1, ppos


rng = np.random.default_rng(20261220)
pairs = [("ak_na", "reddy"), ("ours_live", "ak_na"), ("ours_live", "reddy"), ("ak_na", "reddy_all"), ("ours_live", "reddy_all")]
rows = []
for (ds, dom), g in r.groupby(["dataset", "domain"]):
    tasks = {t: x for t, x in g.groupby("task_id")}; keys = list(tasks)
    samples = [pd.concat([tasks[k] for k in rng.choice(keys, len(keys))]) for _ in range(B)]
    for a, b in pairs:
        if g[a].isna().all() or g[b].isna().all():
            continue
        est = stats(g[a].astype(int).to_numpy(), g[b].astype(int).to_numpy())
        bs = np.array([stats(s[a].astype(int).to_numpy(), s[b].astype(int).to_numpy()) for s in samples], float)
        ci = [np.nanpercentile(bs[:, i], [2.5, 97.5]) for i in range(3)]
        rows.append(dict(dataset=ds, domain=dom, a=a, b=b, kappa=round(est[0], 2), pabak=round(est[1], 2),
                         pos_agree=round(est[2], 2), pos_lo=round(ci[2][0], 2), pos_hi=round(ci[2][1], 2),
                         n_any=int(((g[a] == 1) | (g[b] == 1)).sum()), n_both=int(((g[a] == 1) & (g[b] == 1)).sum())))
pd.DataFrame(rows).to_csv(f"{O}/variants_agreement.csv", index=False)

# ---- RQ4 C2-C4 under ours_live, with Holm across the plan's families (ours_live replaces ours_state_fix)
rng = np.random.default_rng(20261221)
D = ["ours_live", "llmc", "ak_na", "reddy"]


def boot_rate(x, col):
    T = x.assign(one=1).groupby("task_id")[[col, "one"]].sum().to_numpy()
    S = T[rng.integers(0, len(T), size=(B, len(T)))].sum(1)
    return S[:, 0] / S[:, 1]


def pval(bs, null):
    bs = bs[np.isfinite(bs)]
    return max(2 * min((bs <= null).mean(), (bs >= null).mean()), 1 / B)


def ci(bs):
    bs = bs[np.isfinite(bs)]
    return (np.nan, np.nan) if len(bs) == 0 else tuple(np.percentile(bs, [2.5, 97.5]))


tests = []
for col in D:
    for dom in ["airline", "retail"]:
        a = r[(r.dataset == "heldout2025") & (r.domain == dom)]; b = r[(r.dataset == "frontier2026") & (r.domain == dom)]
        if a[col].isna().all():
            continue
        bs = 100 * (boot_rate(b, col) - boot_rate(a, col)); lo, hi = ci(bs)
        tests.append(dict(family="2025->2026", test=f"C2 {dom}", definition=col, est=round(100 * (b[col].mean() - a[col].mean()), 2),
                          lo=round(lo, 2), hi=round(hi, 2), p=pval(bs, 0)))
for ds in ["tau2024", "heldout2025", "frontier2026"]:
    for col in D:
        for dom in ["airline", "retail"]:
            g = r[(r.dataset == ds) & (r.domain == dom)].copy()
            if g[col].isna().all():
                continue
            g["fail"] = 1 - g.success; g["ff"] = g[col] * g.fail; g["fs"] = g[col] * g.success
            T = g.groupby("task_id")[["ff", "fail", "fs", "success"]].sum().to_numpy()
            S = T[rng.integers(0, len(T), size=(B, len(T)))].sum(1)
            with np.errstate(divide="ignore", invalid="ignore"):
                bs = (S[:, 0] / S[:, 1]) / (S[:, 2] / S[:, 3]); est = (T[:, 0].sum() / T[:, 1].sum()) / (T[:, 2].sum() / T[:, 3].sum())
            lo, hi = ci(bs)
            tests.append(dict(family=ds, test=f"C3 {dom}", definition=col, est=round(est, 2) if np.isfinite(est) else None,
                              lo=round(lo, 2), hi=round(hi, 2), p=pval(bs, 1)))
        if col != "ak_na":
            a = r[(r.dataset == ds) & (r.domain == "airline")]; b = r[(r.dataset == ds) & (r.domain == "retail")]
            bs = 100 * (boot_rate(a, col) - boot_rate(b, col)); lo, hi = ci(bs)
            tests.append(dict(family=ds, test="C4", definition=col, est=round(100 * (a[col].mean() - b[col].mean()), 2),
                              lo=round(lo, 2), hi=round(hi, 2), p=pval(bs, 0)))
a = r[(r.dataset == "heldout2025") & (r.domain == "airline")]; b = r[(r.dataset == "frontier2026") & (r.domain == "airline")]
bs = 100 * (boot_rate(b, "reddy_all") - boot_rate(a, "reddy_all")); lo, hi = ci(bs)
extra = dict(family="sensitivity (not in Holm family)", test="C2 airline", definition="reddy_all",
             est=round(100 * (b.reddy_all.mean() - a.reddy_all.mean()), 2), lo=round(lo, 2), hi=round(hi, 2), p=pval(bs, 0))
T = pd.DataFrame(tests)
res = []
for fam, g in T.groupby("family"):
    g = g.sort_values("p").reset_index(drop=True); m = len(g)
    adj = np.maximum.accumulate(np.minimum(1, (m - np.arange(m)) * g.p.to_numpy()))
    res.append(g.assign(p_holm=adj, m=m, reject_05=adj < 0.05))
pd.concat(res + [pd.DataFrame([extra])]).to_csv(f"{O}/variants_rq4_live.csv", index=False)

# ---- C1 and C5 rankings, 2026, with ours_live and reddy_all
rng_t = np.random.default_rng(20261222)
rows = []
for dom in ["airline", "retail"]:
    g = r[(r.dataset == "frontier2026") & (r.domain == dom)].copy()
    cols = [c for c in ["ak_na", "reddy", "reddy_all", "ours_state_fix", "ours_live"] if g[c].notna().all()]
    for kind in ["C1", "C5"]:
        for c in cols:
            g[c + "_v"] = g[c] if kind == "C1" else ((g[c] == 1) & (g.success == 0)).astype(int)
        m = g.groupby("model")[[c + "_v" for c in cols]].mean()
        S = {c: g.pivot_table(index="task_id", columns="model", values=c + "_v", aggfunc="sum").fillna(0) for c in cols}
        N = g.pivot_table(index="task_id", columns="model", values="trial", aggfunc="count").fillna(0)
        idx = rng_t.integers(0, len(N), size=(1000, len(N)))
        for i, a in enumerate(cols):
            for b in cols[i + 1:]:
                tau, _ = kendalltau(m[a + "_v"], m[b + "_v"])
                bt = []
                for row in idx:
                    n = N.iloc[row].sum().to_numpy()
                    t, _ = kendalltau(S[a].iloc[row].sum().to_numpy() / n, S[b].iloc[row].sum().to_numpy() / n); bt.append(t)
                bt = np.array(bt, float)
                lo, hi = np.nanpercentile(bt, [2.5, 97.5]) if np.isfinite(bt).any() else (np.nan, np.nan)
                rows.append(dict(kind=kind, domain=dom, a=a, b=b, tau=round(tau, 2), lo=round(lo, 2), hi=round(hi, 2),
                                 top_a=m[a + "_v"].idxmax(), top_b=m[b + "_v"].idxmax()))
pd.DataFrame(rows).to_csv(f"{O}/variants_rankings.csv", index=False)
print("written: variants_overlap_2026, variants_agreement, variants_rq4_live, variants_rankings")
