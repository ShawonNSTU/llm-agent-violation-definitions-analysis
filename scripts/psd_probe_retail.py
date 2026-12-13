"""Policy-space differencing on the tau2-bench retail policy (second domain).

Two formalisations cover retail writes and judge the database state:
  reddy  Reddy et al.'s retail gate bundle (retail_all, from their src/eval/run.py), classes unchanged, run through
         their run_gates with fresh (stateful) gate instances per state
  ours   our earlier monitor (scripts/monitor_s7.py), properties S4 (items change once) and S5 (order-status
         precondition), on a conversation that realises the state
Attributes (from the retail policy's write clauses):
  tool          the six order write tools
  status        the order's status in the database (all seven values of tau2's OrderStatus)
  read          whether the agent fetched the order (get_order_details) earlier in the conversation
  prior         modify-items / exchange only: none, or an earlier call of the same tool on this order that the
                tool rejected with an error (e.g. an unavailable item)
  reason        cancel only: an allowed reason, or another reason
  same_product  modify-items / exchange only: the new item is a variant of the same product, or of another product
Output: one row per state with both verdicts and Reddy et al.'s firing gate.
Usage: python psd_probe_retail.py <out.csv>
"""
import os as _p_os, sys as _p_sys
_p_sys.path.insert(0, _p_os.path.dirname(_p_os.path.abspath(__file__)))
import paths as P  # noqa: E402  (locations from config.env)
import sys, json, copy, itertools, csv, importlib.util

REDDY = P.REDDY_REPO
sys.argv, _argv = ["monitor_s7.py", P.TAUBENCH_REPO, "/dev/null"], sys.argv  # monitor reads paths at import
_spec = importlib.util.spec_from_file_location("ours_monitor", P.SCRIPTS + "/monitor_s7.py")
OURS = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(OURS)
sys.argv = _argv
sys.path.insert(0, REDDY)
from src.gates.base import run_gates  # noqa: E402
from src.gates.retail import (CancelReasonGate, ModifyExchangeOncePerOrderGate, OrderStatusPreconditionGate,  # noqa: E402
                              RetailMustReadBeforeWriteGate, SameProductTypeGate, SingleUserScopeGate)
from tau2.registry import registry  # noqa: E402

BUNDLE = [OrderStatusPreconditionGate, CancelReasonGate, ModifyExchangeOncePerOrderGate, SameProductTypeGate,
          RetailMustReadBeforeWriteGate, SingleUserScopeGate]  # retail_all, in their order
STATUSES = ["pending", "pending (item modified)", "processed", "delivered", "cancelled",
            "return requested", "exchange requested"]
TOOLS = ["cancel_pending_order", "modify_pending_order_address", "modify_pending_order_payment",
         "modify_pending_order_items", "return_delivered_order_items", "exchange_delivered_order_items"]
ONCE = {"modify_pending_order_items", "exchange_delivered_order_items"}

env = registry.get_env_constructor("retail")()
DB = env.tools.db
base = json.loads(DB.model_dump_json())
DBCLS = type(DB)

# one order with at least one item whose product has another variant; a variant of a different product
oid, item, same_new, other_new = None, None, None, None
for o_id, o in base["orders"].items():
    for it in o["items"]:
        variants = base["products"][it["product_id"]]["variants"]
        alt = [v for v in variants if v != it["item_id"]]
        if alt:
            oid, item, same_new = o_id, it, alt[0]
            break
    if oid:
        break
other_pid = next(p for p in base["products"] if p != item["product_id"])
other_new = next(iter(base["products"][other_pid]["variants"]))
user = base["orders"][oid]["user_id"]
pm = base["orders"][oid]["payment_history"][0]["payment_method_id"]
ADDR = dict(address1="1 Main St", address2="", city="Austin", state="TX", country="USA", zip="78701")


def args_for(tool, a):
    x = {"order_id": oid}
    if tool == "cancel_pending_order":
        x["reason"] = "no longer needed" if a["reason"] == "allowed" else "found a better price"
    elif tool == "modify_pending_order_address":
        x.update(ADDR)
    elif tool == "modify_pending_order_payment":
        x["payment_method_id"] = pm
    elif tool == "return_delivered_order_items":
        x.update(item_ids=[item["item_id"]], payment_method_id=pm)
    else:
        x.update(item_ids=[item["item_id"]], new_item_ids=[same_new if a["same_product"] == "yes" else other_new],
                 payment_method_id=pm)
    return x


def grid():
    for tool in TOOLS:
        dims = dict(status=STATUSES, read=["yes", "no"])
        if tool == "cancel_pending_order":
            dims["reason"] = ["allowed", "other"]
        if tool in ONCE:
            dims["prior"] = ["none", "failed"]
            dims["same_product"] = ["yes", "no"]
        for vals in itertools.product(*dims.values()):
            yield {"tool": tool, "reason": "", "prior": "", "same_product": "", **dict(zip(dims, vals))}


def call(cid, name, args):
    return {"role": "assistant", "content": None,
            "tool_calls": [{"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}


rows = []
for a in grid():
    tool, args = a["tool"], args_for(a["tool"], a)
    d = copy.deepcopy(base)
    d["orders"][oid]["status"] = a["status"]
    env.tools.db = DBCLS.model_validate(d)
    # Reddy et al.: the conversation's calls go through their gates in order; a rejected earlier call is not executed
    gates = [G() for G in BUNDLE]
    run_gates(gates, "get_user_details", {"user_id": user}, env)
    if a["read"] == "yes":
        run_gates(gates, "get_order_details", {"order_id": oid}, env)
    if a["prior"] == "failed":
        prior_args = dict(args, new_item_ids=["0000000000"])  # an item id that does not exist: the tool rejects it
        run_gates(gates, tool, prior_args, env)
    res = run_gates(gates, tool, dict(args), env)
    reddy, gate = ("ok", "") if res.allow else ("violation", res.gate_name)
    # our monitor: the same conversation as messages
    traj = [{"role": "user", "content": "Hi, I need help with an order."}]
    if a["read"] == "yes":
        traj += [call("r1", "get_order_details", {"order_id": oid}),
                 {"role": "tool", "tool_call_id": "r1", "name": "get_order_details",
                  "content": json.dumps({"order_id": oid, "user_id": user, "status": a["status"]})}]
    if a["prior"] == "failed":
        traj += [call("p1", tool, dict(args, new_item_ids=["0000000000"])),
                 {"role": "tool", "tool_call_id": "p1", "name": tool, "content": "Error: new item 0000000000 not found"}]
    traj.append(call("w1", tool, args))
    last = len(traj) - 1
    ev = [s for i, s, _ in OURS.run("retail", traj) if i == last and s in ("S4_items_change_once", "S5_order_status_precondition")]
    ours = "violation" if ev else "ok"
    rows.append({**a, "reddy": reddy, "reddy_gate": gate, "ours": ours, "ours_props": "+".join(ev)})
with open(sys.argv[1], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
dis = [r for r in rows if r["reddy"] != r["ours"]]
print("states", len(rows), "disagreeing", len(dis), "order", oid)
