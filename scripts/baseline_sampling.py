"""Baselines for policy-space differencing (third external review).

Which disagreement classes would cheaper strategies find?
  (a) observed runs (run-level differencing): a class is found if at least one observed write falls in it
      (psd_region_calls.csv, from coverage_summary_v2.py);
  (b) a pairwise (2-way) covering array over each clause's attributes, built greedily from the feasible states
      (random tie-breaking, 200 arrays per clause; seed 20261223);
  (c) uniform random samples of states, of the same size as each pairwise array, and of 25% and 50% of each
      clause's states (1,000 samples each).
Class membership of a state follows Table 5 (verdict pattern, plus the attribute that splits a pattern into classes).
Outputs: baseline_sampling.csv (per clause and strategy), printed summary.
Usage: python baseline_sampling.py <results_dir>
"""
import sys
from itertools import combinations
import numpy as np
import pandas as pd

O = sys.argv[1]
rng = np.random.default_rng(20261223)


def cancel_class(d):
    p = d.ak + "/" + d.reddy + "/" + d.ours + "/" + d.sg
    return p.map({"ok/violation/ok/ok": "C1", "conditional/ok/ok/ok": "C2", "conditional/ok/violation/violation": "C3"}).fillna("")


def flight_class(d):
    p = d.ak + "/" + d.reddy_all + "/" + d.ours + "/" + d.sg
    out = []
    for pat, ch, trip in zip(p, d.change, d.trip):
        if pat == "violation/ok/ok/violation":
            out.append("F1" if ch == "date" else "F2")
        elif pat == "violation/violation/ok/violation":
            out.append("F3" if ch == "origin" else "F4" if (ch == "dest" and trip == "one_way") else "F5")
        else:
            out.append("")
    return pd.Series(out, index=d.index)


def bag_class(d):
    p = d.ak + "/" + d.reddy + "/" + d.ours + "/" + d.sg
    return p.map({"ok/violation/ok/violation": "B1", "violation/violation/violation/ok": "B2"}).fillna("")


def booking_class(d):
    p = d.ak + "/" + d.reddy + "/" + d.ours + "/" + d.sg.replace("env", "env")
    out = []
    for x in p:
        if x.startswith("violation/ok/violation/"):
            out.append("K3")
        elif x.startswith("ok/ok/violation/"):
            out.append("K1")
        elif x == "ok/ok/ok/violation":
            out.append("K2")
        else:
            out.append("")
    return pd.Series(out, index=d.index)


def retail_class(d):
    out = []
    for r, o, g, st in zip(d.reddy, d.ours, d.reddy_gate, d.status):
        if r == o:
            out.append("")
        elif g == "retail.cancel_reason":
            out.append("R1")
        elif g == "retail.modify_exchange_once":
            out.append("R2")
        elif g == "retail.same_product_type":
            out.append("R3")
        elif o == "violation" and st == "pending (item modified)":
            out.append("R4")
        else:
            out.append("R?")
    return pd.Series(out, index=d.index)


CL = {"cancellation": ("psd_cancel4.csv", ["flown", "within24", "airline_cancelled", "cabin", "insurance", "reason"], cancel_class),
      "flight change": ("psd_flights.csv", ["trip", "cabin", "cabin_change", "change", "flown"], flight_class),
      "baggage": ("psd_bags.csv", ["membership", "cabin", "passengers", "cur_total", "new_total", "nonfree"], bag_class),
      "booking": ("psd_booking.csv", ["passengers", "certificates", "credit_cards", "gift_cards", "in_profile", "nonfree_bags"], booking_class),
      "retail": ("psd_retail.csv", ["tool", "reason", "prior", "same_product", "status", "read"], retail_class)}


def pairwise(states):
    """Greedy 2-way covering array over the given feasible states (rows of strings); random tie-breaking."""
    rows = [tuple(r) for r in states]
    k = len(rows[0])
    need = set()
    for r in rows:
        for i, j in combinations(range(k), 2):
            need.add((i, j, r[i], r[j]))
    pairs_of = [{(i, j, r[i], r[j]) for i, j in combinations(range(k), 2)} for r in rows]
    chosen = []
    while need:
        gains = np.array([len(p & need) for p in pairs_of], float) + rng.random(len(rows)) * 0.5
        b = int(np.argmax(gains))
        chosen.append(b)
        need -= pairs_of[b]
    return chosen


calls = pd.read_csv(f"{O}/psd_region_calls.csv", index_col=0)["calls"]
rows = []
for name, (f, attrs, fn) in CL.items():
    d = pd.read_csv(f"{O}/{f}", dtype=str, keep_default_na=False)
    d["cls"] = fn(d)
    assert not (d.cls == "R?").any()
    classes = sorted(set(d.cls) - {""})
    obs = [c for c in classes if calls.get(c, calls.get(f"{c} (customer's words)", 0)) > 0]
    st = d[attrs].astype(str).values
    pw_sizes, pw_found, rnd_found = [], [], []
    for _ in range(200):
        ch = pairwise(st)
        pw_sizes.append(len(ch))
        pw_found.append(len(set(d.cls.iloc[ch]) - {""}))
    n = int(np.median(pw_sizes))
    for _ in range(1000):
        ch = rng.choice(len(d), size=n, replace=False)
        rnd_found.append(len(set(d.cls.iloc[ch]) - {""}))
    extra = {}
    for frac in (0.25, 0.5):
        m = int(round(frac * len(d)))
        extra[f"random{int(frac*100)}_found_mean"] = round(float(np.mean([len(set(d.cls.iloc[rng.choice(len(d), size=m, replace=False)]) - {""})
                                                                         for _ in range(1000)])), 2)
    rows.append(dict(clause=name, states=len(d), classes=len(classes), observed_runs=len(obs), **extra,
                     pairwise_size=n, pairwise_found_mean=round(float(np.mean(pw_found)), 2),
                     pairwise_all_found=round(float(np.mean(np.array(pw_found) == len(classes))), 2),
                     random_found_mean=round(float(np.mean(rnd_found)), 2),
                     random_all_found=round(float(np.mean(np.array(rnd_found) == len(classes))), 2),
                     missed_by_runs=" ".join(c for c in classes if c not in obs)))
res = pd.DataFrame(rows)
tot = dict(clause="all", states=res.states.sum(), classes=res.classes.sum(), observed_runs=res.observed_runs.sum(),
           pairwise_size=res.pairwise_size.sum(), pairwise_found_mean=round(res.pairwise_found_mean.sum(), 2),
           random_found_mean=round(res.random_found_mean.sum(), 2), random25_found_mean=round(res.random25_found_mean.sum(), 2),
           random50_found_mean=round(res.random50_found_mean.sum(), 2), missed_by_runs=" ".join(x for x in res.missed_by_runs if x))
res = pd.concat([res, pd.DataFrame([tot])], ignore_index=True)
res.to_csv(f"{O}/baseline_sampling.csv", index=False)
print(res.to_string(index=False))
