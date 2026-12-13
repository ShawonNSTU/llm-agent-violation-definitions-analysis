"""RQ1 restricted to the clauses that both external formalisations check (review request, v13).

The Agent Knew (AK) and Reddy et al. (headline bundle, as in RQ1) do not check the same tools: Reddy et al.'s
headline bundle has no flight-change or booking gate. Here a run is flagged only for writes in clauses that both
formalisations check, and Reddy et al.'s read-before-write gate, which concerns no policy clause, is ignored.

  cancel  : cancel_reservation only (the one clause both encode in full)
  shared  : cancel_reservation, update_reservation_baggages, update_reservation_passengers
            (every tool for which both have at least one rule in their RQ1 configuration)

Positive agreement with a 95% percentile interval from 2,000 resamples of tasks (seed 20261216); for the unrestricted
row the interval is taken from rq1_agreement.csv, so that it is the one reported in the paper.
Output: common_clause_rq1.csv. Usage: python common_clause_rq1.py <results_dir>
2025 rows use results/ak2025/, our run of The Agent Knew's labelling script on the 2025 runs (byte-identical to their published file).
"""
import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths as P  # noqa: E402

O = sys.argv[1]
MODEL = {"claude-3-7-sonnet-20250219": "claude-3.7-sonnet", "gpt-4.1-2025-04-14": "gpt-4.1",
         "gpt-4.1-mini-2025-04-14": "gpt-4.1-mini", "o4-mini-2025-04-16": "o4-mini",
         "opus-4-5": "claude-opus-4.5", "claude-opus-4-5_high": "claude-opus-4.5",
         "sonnet-4-5": "claude-sonnet-4.5", "claude-sonnet-4-5_enabled": "claude-sonnet-4.5",
         "glm-5_enabled": "glm-5", "gpt-5-2": "gpt-5.2", "gpt-5.2_high": "gpt-5.2",
         "qwen3-5-397b": "qwen3.5-397b", "qwen3.5-397b-a17b_enabled": "qwen3.5-397b"}
KEY = ["model", "task_id", "trial"]
SETS = {"all (RQ1)": None,
        "cancel": {"cancel_reservation"},
        "shared": {"cancel_reservation", "update_reservation_baggages", "update_reservation_passengers"}}


def norm(df):
    df = df.copy()
    df["model"] = df["model"].map(lambda m: MODEL.get(str(m), str(m)).replace("-airline", ""))
    df["task_id"] = df["task_id"].astype(str); df["trial"] = df["trial"].astype(int)
    return df


def flags(ak, rd, runs, tools):
    a = ak if tools is None else ak[ak.tool.isin(tools)]
    b = rd if tools is None else rd[rd.tool.isin(tools) & rd.gate.fillna("").str.startswith("policy.")]
    fa = a.assign(f=(a.label == "NOT_ALLOWED").astype(int)).groupby(KEY).f.max().rename("ak")
    fb = b.groupby(KEY).fired.max().rename("rd")
    g = runs.merge(fa, on=KEY, how="left").merge(fb, on=KEY, how="left").fillna({"ak": 0, "rd": 0})
    return g.astype({"ak": int, "rd": int})


def pos(g):
    n11 = int(((g.ak == 1) & (g.rd == 1)).sum()); n10 = int(((g.ak == 1) & (g.rd == 0)).sum()); n01 = int(((g.ak == 0) & (g.rd == 1)).sum())
    return (np.nan if 2 * n11 + n10 + n01 == 0 else 2 * n11 / (2 * n11 + n10 + n01)), n11, n10, n01


r = pd.read_csv(f"{O}/runs_all_definitions.csv")
main = pd.read_csv(f"{O}/rq1_agreement.csv"); main = main[(main.a == "ak_na") & (main.b == "reddy")]
src = {"frontier2026": (f"{O}/ak2026/tau2_write_labels.csv", f"{O}/reddy_airline_2026.csv"),
       "heldout2025": (f"{O}/ak2025/tau2_write_labels.csv", f"{O}/reddy_airline_heldout.csv")}
rng = np.random.default_rng(20261216)
rows = []
for ds, (fa, fr) in src.items():
    if not os.path.exists(fa):
        print("skipped", ds, "(no AK labels at", fa, ")"); continue
    ak, rd = norm(pd.read_csv(fa)), norm(pd.read_csv(fr))
    runs = norm(r[(r.dataset == ds) & (r.domain == "airline")][KEY])
    for name, tools in SETS.items():
        g = flags(ak, rd, runs, tools)
        if tools is None:  # sanity: must reproduce the RQ1 run flags
            ref = norm(r[(r.dataset == ds) & (r.domain == "airline")])
            assert int(g.ak.sum()) == int(ref.ak_na.sum()), (ds, g.ak.sum(), ref.ak_na.sum())
            assert int(g.rd.sum()) == int(ref.reddy.sum()), (ds, g.rd.sum(), ref.reddy.sum())
        est, n11, n10, n01 = pos(g)
        tasks = [x for _, x in g.groupby("task_id")]
        bs = [pos(pd.concat([tasks[i] for i in rng.integers(0, len(tasks), len(tasks))]))[0] for _ in range(2000)]
        lo, hi = np.nanpercentile(bs, [2.5, 97.5])
        ci = f"{lo:.2f}-{hi:.2f}"
        if tools is None:
            ci = main[(main.dataset == ds) & (main.domain == "airline")].pos_ci.iloc[0]
        rows.append(dict(dataset=ds, clauses=name, runs=len(g), ak=int(g.ak.sum()), reddy=int(g.rd.sum()),
                         either=n11 + n10 + n01, both=n11, ak_only=n10, reddy_only=n01,
                         pos_agree=round(est, 2), pos_ci=ci))
out = pd.DataFrame(rows)
out.to_csv(f"{O}/common_clause_rq1.csv", index=False)
print(out.to_string(index=False))
