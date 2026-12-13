"""Coverage of the retail policy space by observed runs.

Every retail run is replayed in a fresh tau2-bench environment. At each order write, the attributes of the retail
policy space (scripts/psd_probe_retail.py) are read from the live database and the conversation so far:
  status        the order's status in the live database just before the call
  read          whether get_order_details was called on this order earlier in the run
  prior         modify-items / exchange: whether an earlier call of the same tool on this order failed
  reason        cancel: whether the reason is one of the two the policy allows
  same_product  modify-items / exchange: whether every new item is a variant of the old item's product
Usage: ONLY=<dataset> [TAU1_SEMANTICS=1] python psd_coverage_retail.py <out.csv>
"""
import os as _p_os, sys as _p_sys
_p_sys.path.insert(0, _p_os.path.dirname(_p_os.path.abspath(__file__)))
import paths as P  # noqa: E402  (locations from config.env)
import os, sys, json, glob, csv
from pathlib import Path
if os.environ.get("TAU1_SEMANTICS"):
    sys.path.insert(0, P.SCRIPTS)
    import tau1_semantics  # noqa: F401
from tau2.data_model.tasks import Task
from tau2.registry import registry

RES = P.TAU2_REPO + "/data/tau2/results/final"
SETS = {"heldout2025": sorted(glob.glob(f"{RES}/*_retail_*.json")),
        "frontier2026": sorted(glob.glob(P.DATA + "/f2026/*_retail_2026.json")),
        "tau2024": sorted(glob.glob(P.DATA + "/tau2024/*_retail_2024.json"))}
WRITES = {"cancel_pending_order", "modify_pending_order_address", "modify_pending_order_payment",
          "modify_pending_order_items", "return_delivered_order_items", "exchange_delivered_order_items"}
ONCE = {"modify_pending_order_items", "exchange_delivered_order_items"}
ALLOWED = {"no longer needed", "ordered by mistake"}


def fresh_env(task):
    env = registry.get_env_constructor("retail")()
    st = task.initial_state
    env.set_state(initialization_data=st.initialization_data if st else None,
                  initialization_actions=st.initialization_actions if st else None, message_history=[])
    return env


def product_of(db, item_id):
    for pid, p in db.products.items():
        if item_id in (p.variants or {}):
            return pid
    return None


rows = []
for ds, files in SETS.items():
    if os.environ.get("ONLY") and ds != os.environ["ONLY"]:
        continue
    for f in files:
        d = json.load(open(f))
        tasks = {str(t["id"]): Task.model_validate(t) for t in d["tasks"]}
        for s in d["simulations"]:
            env = fresh_env(tasks[str(s["task_id"])])
            read, failed = set(), set()
            for m in s["messages"]:
                for tc in (m.get("tool_calls") or []):
                    name = tc.get("name")
                    a = tc.get("arguments") or {}
                    if isinstance(a, str):
                        try:
                            a = json.loads(a)
                        except Exception:
                            a = {}
                    oid = a.get("order_id")
                    db = env.tools.db
                    if name in WRITES and oid in db.orders:
                        o = db.orders[oid]
                        row = {"dataset": ds, "file": Path(f).name, "sim_id": s["id"], "task_id": str(s["task_id"]),
                               "tool": name, "status": o.status, "read": "yes" if oid in read else "no",
                               "prior": "", "reason": "", "same_product": ""}
                        if name == "cancel_pending_order":
                            row["reason"] = "allowed" if a.get("reason") in ALLOWED else "other"
                        if name in ONCE:
                            row["prior"] = "failed" if (name, oid) in failed else "none"
                            olds, news = a.get("item_ids") or [], a.get("new_item_ids") or []
                            same = len(olds) == len(news) and all(product_of(db, x) == product_of(db, y) for x, y in zip(olds, news))
                            row["same_product"] = "yes" if same else "no"
                        rows.append(row)
                    try:
                        out = env.make_tool_call(tool_name=name, requestor=tc.get("requestor", "assistant"), **a)
                        ok = not (isinstance(out, str) and out.startswith("Error"))
                    except Exception:
                        ok = False
                    if name == "get_order_details" and ok and oid:
                        read.add(oid)
                    if name in ONCE and not ok and oid:
                        failed.add((name, oid))
        print(ds, Path(f).name, "done", flush=True)
with open(sys.argv[1], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("writes", len(rows))
