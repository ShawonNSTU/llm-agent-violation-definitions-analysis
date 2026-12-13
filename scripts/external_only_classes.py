"""Disagreement classes that remain when our earlier monitor is left out (review request, v13).

A class remains if, in at least one of its regions, the formalisations kept disagree. Variants:
  A  The Agent Knew, Reddy et al., Symbolic Guardrails; 'conditional' is its own verdict; a tool rejection
     (env-reject) counts as a block, as in the paper
  B  as A, but The Agent Knew's 'conditional' counted as allowed (as in RQ1's main flag)
  C  the external pair only (The Agent Knew and Reddy et al.), 'conditional' its own verdict
  D  as C, 'conditional' counted as allowed
Classes come from the regions (rater_form/part_b_regions.csv: verdict pattern and assigned class); regions can
overlap, so the number of disagreeing states is counted from the per-state files (psd_*.csv) instead.
Output: external_only_classes.csv. Usage: python external_only_classes.py <results_dir>
"""
import sys
import pandas as pd

O = sys.argv[1]
reg = pd.read_csv(f"{O}/rater_form/part_b_regions.csv")
NAME = {"ak": "ak", "reddy": "reddy", "reddy_all": "reddy", "ours": "ours", "sg": "sg"}
VARIANTS = {"A: AK, Reddy, SG": ({"ak", "reddy", "sg"}, False),
            "B: AK, Reddy, SG; conditional = allowed": ({"ak", "reddy", "sg"}, True),
            "C: AK, Reddy": ({"ak", "reddy"}, False),
            "D: AK, Reddy; conditional = allowed": ({"ak", "reddy"}, True)}


STATE_FILES = {"cancellation": "psd_cancel4.csv", "flight_change": "psd_flights.csv", "baggage": "psd_bags.csv",
               "booking": "psd_booking.csv", "retail": "psd_retail.csv"}


def norm(v, cond_ok):
    v = "violation" if str(v).startswith("env") else v
    return "ok" if (cond_ok and v == "conditional") else v


rows = []
for name, (keep, cond_ok) in VARIANTS.items():
    live = []
    for _, x in reg.iterrows():
        fs = [NAME[f] for f in x.formalisations.split("/")]; vs = x.verdicts.split("/")
        kept = {norm(v, cond_ok) for f, v in zip(fs, vs) if f in keep}
        if len(kept) > 1:
            live.append((x.assigned_class, x.states))
    cls = sorted({c for c, _ in live}, key=lambda c: (c[0] not in "CFBK", "CFBKR".index(c[0]), c))
    states = 0
    for f in STATE_FILES.values():
        d = pd.read_csv(f"{O}/{f}").rename(columns={"reddy_all": "reddy"})
        cols = [c for c in ["ak", "reddy", "sg"] if c in d.columns and c in keep]
        if len(cols) > 1:
            states += int((d[cols].apply(lambda col: col.map(lambda v: norm(v, cond_ok))).nunique(axis=1) > 1).sum())
    rows.append(dict(variant=name, classes=len(cls), class_list=" ".join(cls), regions=len(live), states=states))
all_cls = reg.assigned_class.nunique()
out = pd.DataFrame(rows)
out.to_csv(f"{O}/external_only_classes.csv", index=False)
n_all = 0
for f in STATE_FILES.values():
    d = pd.read_csv(f"{O}/{f}").rename(columns={"reddy_all": "reddy"})
    n_all += int((d[[c for c in ["ak", "reddy", "ours", "sg"] if c in d.columns]].nunique(axis=1) > 1).sum())
print("all formalisations:", all_cls, "classes,", len(reg), "regions,", n_all, "disagreeing states")
print(out.to_string(index=False))
