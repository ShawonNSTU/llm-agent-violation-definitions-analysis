"""Can a benchmark run reach class C1 at all? (review request, v18)

C1: cancelling an uninsured, non-business reservation, booked more than 24 hours before the environment's fixed time
(2024-05-15 15:00 EST), with nothing flown and at least one flight cancelled by the airline. The policy permits the
cancellation; Reddy et al.'s gate blocks it. An agent acts only on the reservations of the customer in its task, so a
run can reach C1 only if some task's customer owns such a reservation. This script lists the reservations in the C1
state in the tau-bench and tau2-bench airline databases and the tasks whose customer owns one (by user id or
reservation id anywhere in the task definition).
Output: c1_reachability.csv. Usage: python c1_reachability.py <results_dir>
"""
import csv, json, os, sys
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths as P  # noqa: E402

NOW = datetime(2024, 5, 15, 15, 0)
O = sys.argv[1]
BENCH = {
    "tau2-bench": (f"{P.TAU2_REPO}/data/tau2/domains/airline/db.json", [f"{P.TAU2_REPO}/data/tau2/domains/airline/tasks.json"]),
    "tau-bench": (None, [f"{P.TAUBENCH_REPO}/tau_bench/envs/airline/tasks_test.py", f"{P.TAUBENCH_REPO}/tau_bench/envs/airline/tasks.py"]),
}
rows = []
for bench, (dbf, taskfiles) in BENCH.items():
    if dbf:
        db = json.load(open(dbf)); fl, res = db["flights"], db["reservations"]
    else:
        d = f"{P.TAUBENCH_REPO}/tau_bench/envs/airline/data"
        fl, res = json.load(open(f"{d}/flights.json")), json.load(open(f"{d}/reservations.json"))
    tasks = "".join(open(f).read() for f in taskfiles if os.path.exists(f))
    status = lambda f: fl[f["flight_number"]]["dates"].get(f["date"], {}).get("status")
    for rid, r in sorted(res.items()):
        st = [status(f) for f in r["flights"]]
        if "cancelled" not in st:
            continue
        flown = any(s in ("landed", "flying", "departed") for s in st)
        older = (NOW - datetime.fromisoformat(r["created_at"])).total_seconds() > 24 * 3600
        if not flown and r["cabin"] != "business" and r["insurance"] == "no" and older:
            rows.append(dict(benchmark=bench, reservation=rid, user=r["user_id"], cabin=r["cabin"],
                             flights_cancelled=st.count("cancelled"), flights=len(st),
                             in_any_task=int(rid in tasks or r["user_id"] in tasks)))
with open(f"{O}/c1_reachability.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for b in BENCH:
    rs = [r for r in rows if r["benchmark"] == b]
    print(b, "C1-state reservations:", len(rs), " involved in a task:", sum(r["in_any_task"] for r in rs),
          " all flights cancelled:", sum(r["flights_cancelled"] == r["flights"] for r in rs))
