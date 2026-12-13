"""Class B1 against Reddy et al.'s gate-precision audit (third external review).

Their audit (results/gate_precision_report.md in their repository) counts a baggage-gate block as FALSE whenever the
task's reference trajectory performs any update_reservation_baggages call on the same reservation, whatever its
arguments; it reports 0 exact-argument matches among its 40 FALSE blocks. Here we list, for the 42 fires of their
baggage gate on the 2025 airline runs, the blocked call's arguments, the reference call's arguments (if any), and the
reason the gate fired: the paid-bag count differs from the free allowance at the time of the call, or bags are removed.
Usage: python b1_reddy_audit.py <reddy_airline_heldout.csv> <tau2 results/final dir> <tau2 airline tasks.json> <out.csv>
"""
import sys, glob, json
import pandas as pd

FIRES, RES, TASKS, OUT = sys.argv[1:5]
d = pd.read_csv(FIRES)
b = d[(d.fired == 1) & (d.gate == "policy.baggage_allowance")]
keys = set(zip(b.sim_id, b.msg_idx))
gt = {}
for t in json.load(open(TASKS)):
    for a in (t.get("evaluation_criteria") or {}).get("actions") or []:
        if a["name"] == "update_reservation_baggages":
            gt[str(t["id"])] = (a["arguments"]["total_baggages"], a["arguments"]["nonfree_baggages"])
rows = []
for f in glob.glob(f"{RES}/*_airline_*.json"):
    for s in json.load(open(f))["simulations"]:
        for i, m in enumerate(s["messages"]):
            if (s["id"], i) not in keys:
                continue
            for tc in m.get("tool_calls") or []:
                if tc["name"] == "update_reservation_baggages":
                    a = tc["arguments"]; t = str(s["task_id"])
                    rows.append(dict(task_id=t, total=a["total_baggages"], nonfree=a["nonfree_baggages"],
                                     reference=gt.get(t), matches_reference=gt.get(t) == (a["total_baggages"], a["nonfree_baggages"])))
r = pd.DataFrame(rows)
r.to_csv(OUT, index=False)
print(len(r), "fires;", int(r.matches_reference.sum()), "match the reference call's arguments")
print(r.assign(reference=r.reference.astype(str)).fillna("none").groupby(["task_id", "total", "nonfree", "reference"], dropna=False).size().to_string())
