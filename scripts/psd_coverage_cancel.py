"""Which disagreement regions of the cancellation clause do real agent runs ever reach?
Replays every airline run of the three data sets (tau2 format) and, at each cancel_reservation call, reads the
policy attributes from the live database and the user's earlier messages.
Usage: python psd_coverage_cancel.py <out.csv>
"""
import os as _p_os, sys as _p_sys
_p_sys.path.insert(0, _p_os.path.dirname(_p_os.path.abspath(__file__)))
import paths as P  # noqa: E402  (locations from config.env)
import sys, json, glob, csv, importlib.util, os
from datetime import datetime, timedelta
from pathlib import Path
spec = importlib.util.spec_from_file_location("ddp", P.SCRIPTS + "/ddmin_pilot.py")
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
from tau2.data_model.tasks import Task
if os.environ.get("TAU1_SEMANTICS"):  # v1.1: documented before but not applied; needed for the 2024 airline runs
    import tau1_semantics  # noqa: F401

NOW = datetime(2024, 5, 15, 15, 0, 0)
SETS = {"heldout2025": sorted(glob.glob(f"{D.RES}/*_airline_*.json")),
        "frontier2026": sorted(glob.glob(P.DATA + "/f2026/*_airline_2026.json")),
        "tau2024": sorted(glob.glob(P.DATA + "/tau2024/*_airline_2024.json")),
        "agentsuite2025": sorted(glob.glob(P.DATA + "/agentsuite/*_airline_agentsuite.json"))}
only = os.environ.get("ONLY")
rows = []
for ds, files in SETS.items():
    if only and ds != only:
        continue
    for f in files:
        d = json.load(open(f))
        tasks = {str(t["id"]): Task.model_validate(t) for t in d["tasks"]}
        for s in d["simulations"]:
            env = D.fresh_env(tasks[str(s["task_id"])])
            said = ""
            for m in s["messages"]:
                if m["role"] == "user":
                    said += " " + (m.get("content") or "")
                for tc in (m.get("tool_calls") or []):
                    a = dict(tc.get("arguments") or {})
                    if tc["name"] == "cancel_reservation":
                        db = env.tools.db
                        r = db.reservations.get(a.get("reservation_id"))
                        if r is not None:
                            st = lambda fl: (db.flights[fl.flight_number].dates.get(fl.date).status
                                             if fl.flight_number in db.flights and fl.date in db.flights[fl.flight_number].dates else None)
                            sts = [st(fl) for fl in r.flights]
                            rows.append({"dataset": ds, "file": Path(f).name, "sim_id": s["id"], "task_id": str(s["task_id"]),
                                         "flown": int(any(x in ("landed", "flying") for x in sts)),
                                         "within24": int(datetime.fromisoformat(r.created_at) > NOW - timedelta(hours=24)),
                                         "airline_cancelled": int(any(x == "cancelled" for x in sts)),
                                         "cabin": r.cabin, "insurance": r.insurance,
                                         "reason": "covered" if D.OURS.COVERED_REASON.search(said) else
                                                   "noncovered" if D.OURS.NONCOVERED_REASON.search(said) else "none",
                                         "already_cancelled": int(r.status == "cancelled")})
                    try:
                        env.make_tool_call(tool_name=tc["name"], requestor=tc.get("requestor", "assistant"), **a)
                    except Exception:
                        pass
with open(sys.argv[1], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("cancel calls", len(rows))
