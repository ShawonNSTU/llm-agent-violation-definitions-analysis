"""Which flight-change disagreement regions do real agent runs reach? At each update_reservation_flights call in the
replayed airline runs, read the attributes of the flight-change state space from the live database and the call.
Usage: ONLY=<dataset> [TAU1_SEMANTICS=1] python psd_coverage_flights.py <out.csv>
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
                    if tc["name"] == "update_reservation_flights":
                        db = env.tools.db
                        r = db.reservations.get(a.get("reservation_id"))
                        nf = a.get("flights") or []
                        if r is not None and nf:
                            new = [(x.get("flight_number"), x.get("date")) for x in nf if isinstance(x, dict)]
                            old = [(x.flight_number, x.date) for x in r.flights]
                            legs = [db.flights.get(fn) for fn, _ in new]
                            ok_legs = all(l is not None for l in legs)
                            sts = [db.flights[x.flight_number].dates[x.date].status
                                   if x.flight_number in db.flights and x.date in db.flights[x.flight_number].dates else None
                                   for x in r.flights]
                            dests = {l.destination for l in legs} if ok_legs else set()
                            rows.append({"dataset": ds, "file": Path(f).name, "sim_id": s["id"], "task_id": str(s["task_id"]),
                                         "trip": r.flight_type, "cabin": r.cabin, "new_cabin": a.get("cabin", r.cabin),
                                         "flights_changed": int(sorted(new) != sorted(old)),
                                         "origin_changed": int(ok_legs and legs[0].origin != r.origin),
                                         "dest_changed": int(ok_legs and (legs[-1].destination != r.destination if r.flight_type == "one_way"
                                                             else (legs[-1].destination != r.origin or r.destination not in dests))),
                                         "flown": int(any(x in ("landed", "flying") for x in sts))})
                    try:
                        env.make_tool_call(tool_name=tc["name"], requestor=tc.get("requestor", "assistant"), **a)
                    except Exception:
                        pass
with open(sys.argv[1], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("flight-change calls", len(rows))
