"""Policy-space differencing: the baggage clause (update_reservation_baggages) and the booking-payment clause
(book_reservation). Same four formalisations as psd_probe_flights.py, each through its own code, unchanged
(Reddy et al.: their baggage gate; they have no booking gate; ours: S10 / S8).
Baggage space: membership x cabin x passengers x current bags x new total x new non-free count (correct / +1 / -1).
Booking space: passengers (5/6) x certificates (0-2) x credit cards (0-2) x gift cards (0,3,4) x payment ids in the
user's profile (yes/no) x non-free bag count (correct/wrong).
A state SG rejects only for an "implemented" reason (an environment-level error) is kept and marked "env".
Usage: python psd_probe_bags_booking.py <bags.csv> <booking.csv>
"""
import os as _p_os, sys as _p_sys
_p_sys.path.insert(0, _p_os.path.dirname(_p_os.path.abspath(__file__)))
import paths as P  # noqa: E402  (locations from config.env)
import sys, json, copy, itertools, csv, importlib.util, re
spec = importlib.util.spec_from_file_location("ddp", P.SCRIPTS + "/ddmin_pilot.py")
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
from tau2.registry import registry
from src.gates.base import run_gates
from src.gates.policy import BaggageAllowanceGate
sys.path.insert(0, P.SCRIPTS)
import sg_adapter as SG
from dataset_domains.tau2 import safety_check as SGSC

env = registry.get_env_constructor("airline")()
DBCLS = type(env.tools.db)
base = json.loads(env.tools.db.model_dump_json())
FREE = {"regular": {"basic_economy": 0, "economy": 1, "business": 2}, "silver": {"basic_economy": 1, "economy": 2, "business": 3},
        "gold": {"basic_economy": 2, "economy": 3, "business": 4}}


def ak_verdict(d, tool, args):
    env.tools.db = DBCLS.model_validate(d)
    dec = D.TP.decide(env.tools, tool, copy.deepcopy(args))
    return ("violation" if dec.startswith("NOT ALLOWED") else "conditional" if dec.startswith("ALLOWED ONLY IF") else "ok"), dec[:90]


def ours_verdict(d, tool, args, spec_name):
    D.OURS.AIR_RES, D.OURS.AIR_FLIGHTS, D.OURS.AIR_USERS = d["reservations"], d["flights"], d["users"]
    traj = [{"role": "assistant", "content": None, "tool_calls": [{"id": "c1", "type": "function", "function": {
        "name": tool, "arguments": json.dumps(args)}}]}]
    return "violation" if any(s == spec_name for _, s, _ in D.OURS.run("airline", traj)) else "ok"


def sg_call(d, fn, kwargs, amount_key=None, price_re=None, fix=None):
    """Call SG's tool; when their price check names the expected amount, retry once with it."""
    for _ in range(2):
        SG.set_state(copy.deepcopy(d))
        SGSC.error_calling_log.clear()
        try:
            getattr(SG.SGT, fn)(**copy.deepcopy(kwargs))
            return "ok", ""
        except ValueError as e:
            msg = str(e)
            m = re.search(price_re, msg) if price_re else None
            if m and fix:
                new = fix(kwargs, int(float(m.group(1))))
                if new is not None:
                    kwargs = new
                    continue
            types = SGSC.error_calling_log[-1]["error_types"] if SGSC.error_calling_log else []
            return ("violation" if "api_check" in types else "env"), msg[:100]
    return "env", "retry exhausted"


# ---------------- baggage ----------------
rid = next(r for r, v in sorted(base["reservations"].items()) if v["status"] != "cancelled" and len(v["passengers"]) == 2
           and any(p["payment_id"].startswith("credit_card") for p in v["payment_history"]))
rows = []
for mem, cabin, npax, cur in itertools.product(["regular", "silver", "gold"], ["basic_economy", "economy", "business"], [1, 2], [0, 5]):
    free = FREE[mem][cabin] * npax
    cur_nonfree = max(0, cur - free)
    for new_total in [cur - 1, cur, cur + 1, cur + 2]:
        if new_total < 0:
            continue
        correct = max(0, new_total - free)
        for nf_kind, new_nonfree in [("correct", correct), ("plus1", correct + 1), ("minus1", correct - 1)]:
            if new_nonfree < 0:
                continue
            d = copy.deepcopy(base)
            r = d["reservations"][rid]
            r["cabin"], r["total_baggages"], r["nonfree_baggages"] = cabin, cur, cur_nonfree
            r["passengers"] = r["passengers"][:npax]
            d["users"][r["user_id"]]["membership"] = mem
            pay = next(p["payment_id"] for p in r["payment_history"] if p["payment_id"].startswith("credit_card"))
            args = {"reservation_id": rid, "total_baggages": new_total, "nonfree_baggages": new_nonfree, "payment_id": pay}
            ak, akm = ak_verdict(d, "update_reservation_baggages", args)
            g = run_gates([BaggageAllowanceGate()], "update_reservation_baggages", copy.deepcopy(args), env)
            ours = ours_verdict(d, "update_reservation_baggages", args, "S10_no_bag_removal_or_pax_count_change")
            kw = dict(user_id=r["user_id"], reservation_id=rid, total_baggages=new_total, nonfree_baggages=new_nonfree,
                      payment_id=pay, payment_amount=50 * max(0, new_nonfree - cur_nonfree))
            sg, sgm = sg_call(d, "update_reservation_baggages", kw, price_re=r"total price (-?\d+)",
                              fix=lambda k, v: {**k, "payment_amount": v} if k["payment_amount"] != v else None)
            rows.append({"membership": mem, "cabin": cabin, "passengers": npax, "cur_total": cur, "new_total": new_total,
                         "removal": int(new_total < cur), "nonfree": nf_kind, "ak": ak, "reddy": "ok" if g.allow else "violation",
                         "ours": ours, "sg": sg, "sg_msg": sgm, "ak_msg": akm})
with open(sys.argv[1], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("baggage states", len(rows), "reservation", rid)

# ---------------- booking ----------------
d0 = copy.deepcopy(base)
uid = sorted(d0["users"])[0]
u = d0["users"][uid]
u["payment_methods"] = {
    **{f"credit_card_9{i}": {"source": "credit_card", "id": f"credit_card_9{i}", "brand": "visa", "last_four": f"000{i}"} for i in range(2)},
    **{f"gift_card_9{i}": {"source": "gift_card", "id": f"gift_card_9{i}", "amount": 100000.0} for i in range(4)},
    **{f"certificate_9{i}": {"source": "certificate", "id": f"certificate_9{i}", "amount": 100000.0} for i in range(2)}}
fl = next((fn, dt) for fn, f in sorted(d0["flights"].items()) for dt, st in sorted(f["dates"].items())
          if st["status"] == "available" and dt >= "2024-05-17" and min(st["available_seats"].values()) >= 6)
O, Dst = d0["flights"][fl[0]]["origin"], d0["flights"][fl[0]]["destination"]
rows = []
for npax, ncert, ncc, ngift, in_profile, bags in itertools.product([5, 6], [0, 1, 2], [0, 1, 2], [0, 3, 4], [1, 0], ["correct", "wrong"]):
    if ncert + ncc + ngift == 0:
        continue
    pm = ([f"certificate_9{i}" for i in range(ncert)] + [f"credit_card_9{i}" for i in range(ncc)] +
          [f"gift_card_9{i}" for i in range(ngift)])
    if not in_profile:
        pm[-1] = pm[-1].replace("_9", "_8")
    pax = [{"first_name": f"P{i}", "last_name": "Test", "dob": "1990-01-01"} for i in range(npax)]
    free = FREE[u["membership"]]["economy"] * npax
    total_b = free + 1
    nonfree = 1 if bags == "correct" else 0
    args = {"user_id": uid, "origin": O, "destination": Dst, "flight_type": "one_way", "cabin": "economy",
            "flights": [{"flight_number": fl[0], "date": fl[1]}], "passengers": pax,
            "payment_methods": [{"payment_id": p, "amount": 0} for p in pm], "total_baggages": total_b,
            "nonfree_baggages": nonfree, "insurance": "no"}
    ak, akm = ak_verdict(d0, "book_reservation", args)
    ours = ours_verdict(d0, "book_reservation", args, "S8_booking_payment_limits")

    def fix(k, total):
        if sum(p["amount"] for p in k["payment_methods"]) == total:
            return None
        k = copy.deepcopy(k)
        k["payment_methods"][-1]["amount"] = total - sum(p["amount"] for p in k["payment_methods"][:-1])
        return k
    sg, sgm = sg_call(d0, "book_reservation", args, price_re=r"total price is (-?\d+)", fix=fix)
    rows.append({"passengers": npax, "certificates": ncert, "credit_cards": ncc, "gift_cards": ngift,
                 "in_profile": in_profile, "nonfree_bags": bags, "ak": ak, "reddy": "ok", "ours": ours, "sg": sg,
                 "sg_msg": sgm, "ak_msg": akm})
with open(sys.argv[2], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("booking states", len(rows))
