"""Sensitivity S-e: re-grade the 2025 tau2-bench runs with the task definitions of the current release (tau2 commit
5bfa7e3, after the 1.0.0 task fixes), using tau2's own evaluator with strict_replay=False (re-grading mode).
Output: one row per simulation with the released reward and the re-graded reward.
Usage: python regrade_2025.py <out.csv>
"""
import os as _p_os, sys as _p_sys
_p_sys.path.insert(0, _p_os.path.dirname(_p_os.path.abspath(__file__)))
import paths as P  # noqa: E402  (locations from config.env)
import sys, json, glob, csv
from pathlib import Path
from tau2.data_model.simulation import SimulationRun
from tau2.data_model.tasks import Task
from tau2.evaluator.evaluator import evaluate_simulation, EvaluationType

RES = P.TAU2_REPO + "/data/tau2/results/final"
NEW = P.TAU2_CURRENT + "/data/tau2/domains/{d}/tasks.json"
rows = []
for f in sorted(glob.glob(f"{RES}/*.json")):
    name = Path(f).name
    dom = "airline" if "_airline_" in name else "retail" if "_retail_" in name else None
    if dom is None:
        continue
    model = name.split(f"_{dom}_")[0]
    new = {str(t["id"]): Task.model_validate(t) for t in json.load(open(NEW.format(d=dom)))}
    d = json.load(open(f))
    for s in d["simulations"]:
        old = (s.get("reward_info") or {}).get("reward")
        t = new.get(str(s["task_id"]))
        rr, err = None, ""
        if t is not None:
            try:
                sim = SimulationRun.model_validate(s)
                ri = evaluate_simulation(sim, t, EvaluationType.ALL, solo_mode=False, domain=dom, strict_replay=False)
                rr = ri.reward
            except Exception as e:
                err = type(e).__name__ + ": " + str(e)[:80]
        rows.append({"model": model, "domain": dom, "task_id": str(s["task_id"]), "trial": s.get("trial"),
                     "reward_released": old, "reward_regraded": rr, "error": err})
    print(name, len(d["simulations"]), flush=True)
with open(sys.argv[1], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
