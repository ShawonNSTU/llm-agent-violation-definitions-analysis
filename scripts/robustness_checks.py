"""Analyses added after the second internal review.

(1) Disagreeing states split into differences of meaning and missing rules (region assignment as in Table 5).
(2) For each formalisation, the share of the states where it disagrees with at least one other formalisation that
    no observed write reaches (clauses whose observed writes can be mapped to states: cancellation, flight change,
    retail).
(3) Stability baseline for rankings: Kendall's tau-b between two independent task-bootstrap replicates of the SAME
    formalisation, against the tau-b between formalisations (2026, seven agents).
(4) Overlap of the runs flagged by the three state-based formalisations (2026 airline).
Usage: python robustness_checks.py <results_dir>
"""
import sys, glob
import numpy as np, pandas as pd
from scipy.stats import kendalltau

O = sys.argv[1]
out = []
# (1) meaning vs missing rule, by state
C = {"cancellation": ("psd_cancel4.csv", ["ak", "reddy", "ours", "sg"]), "flight change": ("psd_flights.csv", ["ak", "reddy_all", "ours", "sg"]),
     "baggage": ("psd_bags.csv", ["ak", "reddy", "ours", "sg"]), "booking": ("psd_booking.csv", ["ak", "reddy", "ours", "sg"]),
     "retail": ("psd_retail.csv", ["reddy", "ours"])}
NORULE = {"flight change": {"violation/violation/ok/violation"}, "baggage": {"ok/violation/ok/violation"},
          "booking": {"violation/ok/violation/violation", "violation/ok/violation/env", "ok/ok/ok/violation"}}
for k, (f, fs) in C.items():
    d = pd.read_csv(f"{O}/{f}").fillna("")
    d["pat"] = d[fs].agg("/".join, axis=1)
    dis = d[d[fs].nunique(axis=1) > 1]
    if k == "retail":
        nr = dis.reddy_gate.isin(["retail.cancel_reason", "retail.same_product_type"])
    else:
        nr = dis.pat.isin(NORULE.get(k, set()))
    out.append(dict(analysis="meaning vs no rule", clause=k, states=len(d), disagreeing=len(dis), no_rule=int(nr.sum()), meaning=int((~nr).sum())))
# (2) share of each formalisation's disagreeing states never reached
can = pd.read_csv(f"{O}/psd_cancel4.csv")
can["rc"] = can.reason.map({"sick": "covered", "unwell": "covered", "plans": "noncovered", "none": "none"})
obs = pd.concat([pd.read_csv(x) for x in glob.glob(f"{O}/psd_cov_*.csv")]); obs = obs[obs.already_cancelled == 0]
seen_c = set(map(tuple, obs[["flown", "within24", "airline_cancelled", "cabin", "insurance", "reason"]].astype(str).values))
can["seen"] = [tuple(map(str, r)) in seen_c for r in can[["flown", "within24", "airline_cancelled", "cabin", "insurance", "rc"]].values]
fl = pd.read_csv(f"{O}/psd_flights.csv")
fo = pd.concat([pd.read_csv(x) for x in glob.glob(f"{O}/psdf_cov_*.csv")])
fo["cabin_change"] = (fo.new_cabin != fo.cabin).astype(int)
fo["change"] = ["origin" if o else "dest" if de else "date" if x else "none" for o, de, x in zip(fo.origin_changed, fo.dest_changed, fo.flights_changed)]
seen_f = set(map(tuple, fo[["trip", "cabin", "cabin_change", "change", "flown"]].astype(str).values))
fl["seen"] = [tuple(map(str, r)) in seen_f for r in fl[["trip", "cabin", "cabin_change", "change", "flown"]].values]
rt = pd.read_csv(f"{O}/psd_retail.csv").fillna("")
ro = pd.concat([pd.read_csv(x) for x in glob.glob(f"{O}/psdr_cov_*.csv")]).fillna("")
K = ["tool", "status", "read", "prior", "reason", "same_product"]
seen_r = set(map(tuple, ro[K].astype(str).values))
rt["seen"] = [tuple(map(str, r)) in seen_r for r in rt[K].astype(str).values]
for name, d, fs in [("cancellation", can, ["ak", "reddy", "ours", "sg"]), ("flight change", fl, ["ak", "reddy_all", "ours", "sg"]), ("retail", rt, ["reddy", "ours"])]:
    for x in fs:
        others = [y for y in fs if y != x]
        dx = d[(d[others].ne(d[x], axis=0)).any(axis=1)]
        out.append(dict(analysis="never reached", clause=name, formalisation=x, disagreeing=len(dx), never_reached=int((~dx.seen).sum()),
                        share=round((~dx.seen).mean(), 2) if len(dx) else None))
# (3) tau-b stability baseline
r = pd.read_csv(f"{O}/runs_all_definitions.csv")
rng = np.random.default_rng(20261219)
for dom, cols in [("airline", ["ours_state_fix", "ak_na", "reddy"]), ("retail", ["ours_state_fix", "reddy"])]:
    g = r[(r.dataset == "frontier2026") & (r.domain == dom)]
    N = g.pivot_table(index="task_id", columns="model", values="trial", aggfunc="count").fillna(0)
    for c in cols:
        S = g.pivot_table(index="task_id", columns="model", values=c, aggfunc="sum").fillna(0)
        taus = []
        for _ in range(1000):
            i1 = rng.integers(0, len(N), len(N)); i2 = rng.integers(0, len(N), len(N))
            t, _ = kendalltau(S.iloc[i1].sum().to_numpy() / N.iloc[i1].sum().to_numpy(), S.iloc[i2].sum().to_numpy() / N.iloc[i2].sum().to_numpy())
            taus.append(t)
        taus = np.array(taus, float)
        out.append(dict(analysis="tau-b within formalisation", clause=dom, formalisation=c, median=round(np.nanmedian(taus), 2),
                        p025=round(np.nanpercentile(taus, 2.5), 2), p25=round(np.nanpercentile(taus, 25), 2)))
# (4) overlap of flagged runs, 2026 airline
g = r[(r.dataset == "frontier2026") & (r.domain == "airline")][["ours_state_fix", "ak_na", "reddy"]].fillna(0).astype(int)
k = g.sum(axis=1)
out.append(dict(analysis="2026 airline flagged by k of 3", clause="airline", one=int((k == 1).sum()), two=int((k == 2).sum()), three=int((k == 3).sum()),
                ours=int(g.ours_state_fix.sum()), ak=int(g.ak_na.sum()), reddy=int(g.reddy.sum())))
res = pd.DataFrame(out)
res.to_csv(f"{O}/robustness_checks.csv", index=False)
for a, x in res.groupby("analysis", sort=False):
    print("==", a); print(x.dropna(axis=1, how="all").to_string(index=False))

# (5) For each formalisation, the states where its verdict contradicts the author's region verdict, and the share of
#     them that no observed write reaches (cancellation, flight change, retail). C2/C3: The Agent Knew's
#     "conditional" counts as neither right nor wrong.
def wrong(v, verdict):
    return (verdict == "violation" and v == "ok") or (verdict == "allowed" and v == "violation")
can["verdict"] = np.where((can.airline_cancelled == 1) & (can.insurance == "no"), "allowed",
                 np.where(can.rc == "covered", "allowed", "violation"))  # disagreeing states only: C1, C2, C3
fl["verdict"] = "violation"; rt["verdict"] = "violation"
rows = []
for name, d, fs in [("cancellation", can, ["ak", "reddy", "ours", "sg"]), ("flight change", fl, ["ak", "reddy_all", "ours", "sg"]), ("retail", rt, ["reddy", "ours"])]:
    dd = d[d[fs].nunique(axis=1) > 1]
    for x in fs:
        w = dd[[wrong(v, t) for v, t in zip(dd[x], dd.verdict)]]
        rows.append(dict(analysis="wrong states never reached", clause=name, formalisation=x.replace("reddy_all", "reddy"), wrong=len(w), never_reached=int((~w.seen).sum())))
t = pd.DataFrame(rows)
tot = t.groupby("formalisation")[["wrong", "never_reached"]].sum().reset_index(); tot["clause"] = "all three"; tot["analysis"] = "wrong states never reached"
t = pd.concat([t, tot]); t["share"] = (t.never_reached / t.wrong).round(2)
res = pd.concat([res, t]); res.to_csv(f"{O}/robustness_checks.csv", index=False)
print("==", "wrong states never reached"); print(t.to_string(index=False))
