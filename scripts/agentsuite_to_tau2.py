"""AgentSuite/tau2-bench-trajectories (Hugging Face; 30 models x 278 tasks, 1 trial, run Aug 2025) -> tau2 result
files for the airline domain, with task initial states from tau2 commit 40f46d3 (the version current at the runs).
Usage: python agentsuite_to_tau2.py <raw_dir> <tasks_40f46d3.json> <out_dir>
"""
import sys, json, glob
from pathlib import Path
raw, tasks_f, out = sys.argv[1:4]
tasks = json.load(open(tasks_f))
BY_DESC = {}
for t in tasks:
    BY_DESC.setdefault(json.dumps(t.get("description"), sort_keys=True), []).append(str(t["id"]))


def task_id_of(meta):
    """Match on the task description (ids are stored inconsistently across files); check against a stored id."""
    cands = BY_DESC.get(json.dumps(meta.get("task_description"), sort_keys=True), [])
    stored = str(meta.get("task_id", meta.get("id", ""))).replace("airline_", "")
    tid = cands[0] if len(cands) == 1 else (stored if stored in cands else None)  # identical descriptions: stored id decides
    if tid is None:
        raise SystemExit(f"unmatched task description, stored id {stored}")
    return tid, stored
for f in sorted(glob.glob(f"{raw}/*.jsonl")):
    model = Path(f).stem
    sims, mism = [], 0
    for line in open(f):
        r = json.loads(line)
        if r["task_name"] != "airline":
            continue
        msgs = [m for m in r["messages"] if m.get("role") != "system"]
        tid, stored = task_id_of(r["meta"])
        mism += stored != tid
        sims.append({"id": f"{model}-{tid}", "task_id": tid, "trial": 0,
                     "messages": msgs, "reward_info": {"reward": float(bool(r["meta"].get("is_correct")))}})
    json.dump({"tasks": tasks, "simulations": sims}, open(f"{out}/{model}_airline_agentsuite.json", "w"))
    print(model, len(sims), "distinct tasks", len({x["task_id"] for x in sims}), "stored-id mismatches", mism)
