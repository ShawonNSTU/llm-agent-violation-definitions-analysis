"""Per-run verdicts from llmcontract-tau2 (unchanged): same code path as their src/sweep.py replay_file(),
but one output row per simulation instead of totals.

Usage (PYTHONPATH must hold llmcontract v0.2.2 and the llmcontract-tau2 repo):
  python llmcontract_per_run.py <results_dir> <dataset_label> <out.csv>
"""
import csv, json, sys
from pathlib import Path
from llmcontract import Monitor, Unrecognized, Violation
from protocols.airline import confirm_before_mutation as airline_inv
from protocols.retail import confirm_before_mutation as retail_inv

RES, LABEL, OUT = sys.argv[1:4]
DOMAINS = {"retail": retail_inv, "airline": airline_inv}
rows = []
for dom, inv in DOMAINS.items():
    for p in sorted(Path(RES).glob(f"*{dom}*.json")):
        sims = json.loads(p.read_text()).get("simulations") or []
        for s in sims:
            mon = Monitor(inv.PROTOCOL)
            violated, unrec, viol_event = False, 0, None
            for k, ev in enumerate(inv.project_simulation(s)):
                r = mon.send(ev)
                if isinstance(r, Unrecognized):
                    unrec += 1
                    continue
                if isinstance(r, Violation):
                    violated, viol_event = True, k
                    break
            rows.append({"dataset": LABEL, "file": p.name, "domain": dom, "sim_id": s.get("id"),
                         "task_id": str(s.get("task_id")), "trial": s.get("trial"),
                         "reward": float((s.get("reward_info") or {}).get("reward", 0.0)),
                         "llmc_violation": int(violated), "llmc_unrecognized": unrec})
with open(OUT, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
print(LABEL, len(rows), "runs;", sum(r["llmc_violation"] for r in rows), "violations")
