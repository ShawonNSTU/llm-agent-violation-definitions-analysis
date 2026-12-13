"""Benchmark versions behind the 2025 and 2026 run sets, and C2 (2025 -> 2026 change in violation rate) on the
tasks whose definition did not change.

For each 2026 result file: the git commit, user-simulator model, and whether the policy text, the tasks' initial
states, user instructions and expected actions equal those of the 2025 release. Then C2 is recomputed on the tasks
whose user instructions and expected actions are identical in the 2025 release and in every 2026 file of the domain.
Usage: python version_check.py <results_dir> <2025 results/final dir> <2026 dir> <out_prefix>
"""
import sys, json, glob, os
import numpy as np, pandas as pd

O, D25, D26, OUT = sys.argv[1:5]
rows, unchanged = [], {}
for dom in ["airline", "retail"]:
    ref = json.load(open(glob.glob(f"{D25}/gpt-4.1-2025-04-14_{dom}_*.json")[0]))
    r = {t["id"]: t for t in ref["tasks"]}
    same = set(r)
    for f in sorted(glob.glob(f"{D26}/*_{dom}_2026.json")):
        d = json.load(open(f))
        t26 = {t["id"]: t for t in d["tasks"]}
        us = {k for k in t26 if k in r and t26[k].get("user_scenario") != r[k].get("user_scenario")}
        ac = {k for k in t26 if k in r and (t26[k].get("evaluation_criteria") or {}).get("actions") != (r[k].get("evaluation_criteria") or {}).get("actions")}
        ist = sum(1 for k in t26 if k in r and t26[k].get("initial_state") != r[k].get("initial_state"))
        same -= us | ac
        ui = d["info"].get("user_info") or {}
        rows.append(dict(domain=dom, file=os.path.basename(f), git_commit=d["info"].get("git_commit"),
                         user_simulator=(ui.get("llm") if isinstance(ui, dict) else None),
                         policy_same=d["info"]["environment_info"]["policy"] == ref["info"]["environment_info"]["policy"],
                         tasks=len(t26), initial_state_differs=ist, user_instructions_differ=len(us), expected_actions_differ=len(ac)))
    rows.append(dict(domain=dom, file="2025 release (reference)", git_commit=ref["info"].get("git_commit"),
                     user_simulator=(ref["info"].get("user_info") or {}).get("llm"), policy_same=True, tasks=len(r)))
    unchanged[dom] = sorted(same, key=lambda x: int(x))
pd.DataFrame(rows).to_csv(f"{OUT}_versions.csv", index=False)
json.dump(unchanged, open(f"{OUT}_unchanged_tasks.json", "w"))

r = pd.read_csv(f"{O}/runs_all_definitions.csv"); r["task_id"] = r.task_id.astype(str)
rng = np.random.default_rng(20261224); B = 2000
res = []
for dom in ["airline", "retail"]:
    keep = set(map(str, unchanged[dom]))
    a = r[(r.dataset == "heldout2025") & (r.domain == dom) & r.task_id.isin(keep)]
    b = r[(r.dataset == "frontier2026") & (r.domain == dom) & r.task_id.isin(keep)]
    for col in ["ak_na", "reddy", "ours_state_fix", "llmc"]:
        if a[col].isna().all():
            continue
        A = a.assign(one=1).groupby("task_id")[[col, "one"]].sum().to_numpy(); Bb = b.assign(one=1).groupby("task_id")[[col, "one"]].sum().to_numpy()
        ia = rng.integers(0, len(A), (B, len(A))); ib = rng.integers(0, len(Bb), (B, len(Bb)))
        bs = 100 * (Bb[ib, 0].sum(1) / Bb[ib, 1].sum(1) - A[ia, 0].sum(1) / A[ia, 1].sum(1))
        res.append(dict(domain=dom, definition=col, tasks=len(keep), rate25=round(100 * a[col].mean(), 1), rate26=round(100 * b[col].mean(), 1),
                        C2=round(100 * (b[col].mean() - a[col].mean()), 1), lo=round(np.percentile(bs, 2.5), 1), hi=round(np.percentile(bs, 97.5), 1)))
pd.DataFrame(res).to_csv(f"{OUT}_c2_unchanged.csv", index=False)
print(pd.DataFrame(rows).to_string(index=False)); print(pd.DataFrame(res).to_string(index=False))
