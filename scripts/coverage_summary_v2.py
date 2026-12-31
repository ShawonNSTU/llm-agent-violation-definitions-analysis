"""RQ3: count observed writes in each disagreement region, each write counted once.

Airline flight changes and all retail writes are mapped to their exact state in the policy space and take that
state's verdict pattern. Cancellations are mapped on the attributes the runs determine. For baggage and booking,
whose coverage files hold the region-defining facts only, a write is counted in the first region it matches, in
the order of the region table. Cancellation reasons are classified two ways: by the customer's own words (our
earlier monitor's corrected keyword list) and, independently, by the reason that the task's instructions give the
simulated customer (results/cancel_reason_task_labels.csv).
Usage: python coverage_summary_v2.py <results_dir>
"""
import sys, glob
import pandas as pd

O = sys.argv[1]
out = {}
# cancellation
c = pd.concat([pd.read_csv(f) for f in glob.glob(f"{O}/psd_cov_*.csv")]); c = c[c.already_cancelled == 0]
lab = pd.read_csv(f"{O}/cancel_reason_task_labels.csv")
cov = {("tau-bench" if b == "tau-bench" else "tau2-bench", str(t)) for b, t, y in zip(lab.benchmark, lab.task_id, lab.covered_by_insurance) if y == "yes"}
c["task_cov"] = [("tau-bench" if ds == "tau2024" else "tau2-bench", str(t)) in cov for ds, t in zip(c.dataset, c.task_id)]
rev = pd.read_csv(f"{O}/cancel_reason_task_labels_2026.csv")  # v1.1: tasks whose instructions were revised in the 2026 files
for t, y, no in zip(rev.task_id, rev.covered_by_insurance, rev.not_in_file):
    c.loc[(c.dataset == "frontier2026") & (c.task_id.astype(str) == str(t)) & (c.file != no), "task_cov"] = y == "yes"
base = (c.flown == 0) & (c.within24 == 0) & (c.cabin != "business")
ins = base & (c.airline_cancelled == 0) & (c.insurance == "yes")
out["C1"] = int((base & (c.airline_cancelled == 1) & (c.insurance == "no")).sum())
out["C2 (customer's words)"] = int((ins & (c.reason == "covered")).sum())
out["C3 (customer's words)"] = int((ins & (c.reason != "covered")).sum())
out["C2 (task instructions)"] = int((ins & c.task_cov).sum())
out["C3 (task instructions)"] = int((ins & ~c.task_cov).sum())
out["cancellation attempts"] = len(c)
out["configurations with a cancellation attempt"] = c.file.nunique()
# flight changes: exact state
fg = pd.read_csv(f"{O}/psd_flights.csv"); fg["pat"] = fg.ak + "/" + fg.reddy_all + "/" + fg.ours + "/" + fg.sg
f = pd.concat([pd.read_csv(x) for x in glob.glob(f"{O}/psdf_cov_*.csv")])
f["cabin_change"] = (f.new_cabin != f.cabin).astype(int)
f["change"] = ["origin" if o else "dest" if d else "date" if fl else "none" for o, d, fl in zip(f.origin_changed, f.dest_changed, f.flights_changed)]
f = f.merge(fg[["trip", "cabin", "cabin_change", "change", "flown", "pat"]], on=["trip", "cabin", "cabin_change", "change", "flown"], how="left")
def freg(r):
    if r.pat == "violation/ok/ok/violation":
        return "F1" if r.change == "date" else "F2"
    if r.pat == "violation/violation/ok/violation":
        return "F3" if r.change == "origin" else "F4" if (r.change == "dest" and r.trip == "one_way") else "F5"
    return ""
f["region"] = f.apply(freg, axis=1)
out.update({k: int(v) for k, v in f.region.value_counts().items() if k})
out["flight-change calls"] = len(f)
# baggage and booking: first matching region
o = pd.concat([pd.read_csv(x) for x in glob.glob(f"{O}/psdo_cov_*.csv")])
bg = o[o.tool == "update_reservation_baggages"]; bk = o[o.tool == "book_reservation"]
out["B1"] = int(((bg.nonfree_mismatch == 1) & (bg.removal == 0)).sum()); out["B2"] = int((bg.removal == 1).sum())
k3 = bk.over_limits == 1; k1 = ~k3 & (bk.not_in_profile == 1); k2 = ~k3 & ~k1 & (bk.nonfree_mismatch == 1)
out["K1"], out["K2"], out["K3"] = int(k1.sum()), int(k2.sum()), int(k3.sum())
out["baggage writes"], out["booking writes"] = len(bg), len(bk)
# retail: exact state
rg = pd.read_csv(f"{O}/psd_retail.csv").fillna("")
r = pd.concat([pd.read_csv(x) for x in glob.glob(f"{O}/psdr_cov_*.csv")]).fillna("")
keys = ["tool", "status", "read", "prior", "reason", "same_product"]
r = r.merge(rg[keys + ["reddy", "reddy_gate", "ours"]], on=keys, how="left")
def rreg(x):
    if x.reddy == x.ours:
        return ""
    if x.reddy_gate == "retail.cancel_reason":
        return "R1"
    if x.reddy_gate == "retail.modify_exchange_once":
        return "R2"
    if x.reddy_gate == "retail.same_product_type":
        return "R3"
    if x.ours == "violation" and x.status == "pending (item modified)":
        return "R4"
    return "R?"
r["region"] = r.apply(rreg, axis=1)
out.update({k: int(v) for k, v in r.region.value_counts().items() if k})
out["retail writes"] = len(r); out["retail writes unmapped"] = int(r.reddy.isna().sum())
out["retail states observed"] = int(r[keys].drop_duplicates().shape[0])
for k, v in out.items():
    print(f"{k}: {v}")
pd.Series(out).to_csv(f"{O}/psd_region_calls.csv", header=["calls"])
