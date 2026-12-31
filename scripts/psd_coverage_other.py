"""Coverage of the baggage and booking regions (B1, B2, K1-K3) in replayed airline runs.
At each update_reservation_baggages / book_reservation call, read the attributes from the live database and the call.
Usage: ONLY=<dataset> [TAU1_SEMANTICS=1] python psd_coverage_other.py <out.csv>
"""
import os as _p_os, sys as _p_sys
_p_sys.path.insert(0, _p_os.path.dirname(_p_os.path.abspath(__file__)))
import paths as P  # noqa: E402  (locations from config.env)
import sys, json, glob, csv, importlib.util, os
from pathlib import Path
spec = importlib.util.spec_from_file_location("ddp", P.SCRIPTS + "/ddmin_pilot.py")
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
from tau2.data_model.tasks import Task
if os.environ.get("TAU1_SEMANTICS"):  # v1.1: documented before but not applied; needed for the 2024 airline runs
    import tau1_semantics  # noqa: F401

FREE = {"regular": {"basic_economy": 0, "economy": 1, "business": 2}, "silver": {"basic_economy": 1, "economy": 2, "business": 3},
        "gold": {"basic_economy": 2, "economy": 3, "business": 4}}
SETS = {"heldout2025": sorted(glob.glob(f"{D.RES}/*_airline_*.json")),
        "frontier2026": sorted(glob.glob(P.DATA + "/f2026/*_airline_2026.json")),
        "tau2024": sorted(glob.glob(P.DATA + "/tau2024/*_airline_2024.json")),
        "agentsuite2025": sorted(glob.glob(P.DATA + "/agentsuite/*_airline_agentsuite.json"))}
rows = []
for ds, files in SETS.items():
    if os.environ.get("ONLY") and ds != os.environ["ONLY"]:
        continue
    for f in files:
        d = json.load(open(f))
        tasks = {str(t["id"]): Task.model_validate(t) for t in d["tasks"]}
        for s in d["simulations"]:
            env = D.fresh_env(tasks[str(s["task_id"])])
            for m in s["messages"]:
                for tc in (m.get("tool_calls") or []):
                    a = dict(tc.get("arguments") or {})
                    db = env.tools.db
                    base = {"dataset": ds, "file": Path(f).name, "sim_id": s["id"], "task_id": str(s["task_id"]), "tool": tc["name"]}
                    try:
                        if tc["name"] == "update_reservation_baggages":
                            r = db.reservations.get(a.get("reservation_id"))
                            if r is not None:
                                u = db.users[r.user_id]
                                free = FREE[u.membership][r.cabin] * len(r.passengers)
                                tot, nf = int(a.get("total_baggages", r.total_baggages)), int(a.get("nonfree_baggages", r.nonfree_baggages))
                                rows.append({**base, "removal": int(tot < r.total_baggages),
                                             "nonfree_mismatch": int(nf != max(0, tot - free)),
                                             "b2": int(tot < r.total_baggages and nf >= r.nonfree_baggages)})
                        elif tc["name"] == "book_reservation":
                            u = db.users.get(a.get("user_id"))
                            pms = [p.get("payment_id") for p in (a.get("payment_methods") or []) if isinstance(p, dict)]
                            kinds = [p.split("_")[0] for p in pms]
                            npax = len(a.get("passengers") or [])
                            free = FREE[u.membership][a.get("cabin")] * npax if u and a.get("cabin") in FREE["regular"] else None
                            tot, nf = int(a.get("total_baggages") or 0), int(a.get("nonfree_baggages") or 0)
                            rows.append({**base, "over_limits": int(npax > 5 or kinds.count("certificate") > 1 or kinds.count("credit") > 1 or kinds.count("gift") > 3),
                                         "not_in_profile": int(u is not None and any(p not in u.payment_methods for p in pms)),
                                         "nonfree_mismatch": int(free is not None and nf != max(0, tot - free))})
                    except Exception:
                        pass
                    try:
                        env.make_tool_call(tool_name=tc["name"], requestor=tc.get("requestor", "assistant"), **a)
                    except Exception:
                        pass
keys = sorted({k for r in rows for k in r}, key=lambda k: list(rows[0]).index(k) if k in rows[0] else 99)
with open(sys.argv[1], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
print("calls", len(rows))
