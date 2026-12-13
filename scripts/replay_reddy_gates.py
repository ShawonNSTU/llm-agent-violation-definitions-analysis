"""Offline replay of Reddy et al.'s deterministic gates (reason-less-verify-more-code @3262f34, unchanged)
over recorded tau2-bench runs.

For each simulation: fresh environment from the task's initial state (as stored in the result file),
fresh gate instances (the must-read gate is stateful), then for every tool call in recorded order:
  1. run the gate suite on the call exactly as their runtime does (run_gates, short-circuit),
  2. execute the recorded call on the environment so the database follows the trajectory.
A write call that the suite rejects is a "would-fire". The agent's later behaviour is not simulated.

Usage: python replay_reddy_gates.py <reddy_repo> <results_dir> <domain> <suite> <out.csv>
  suite: optimal (headline four airline gates), all, retail_all
"""
import os as _p_os, sys as _p_sys
_p_sys.path.insert(0, _p_os.path.dirname(_p_os.path.abspath(__file__)))
import paths as P  # noqa: E402  (locations from config.env)
import os as _os, sys as _sys
if _os.environ.get("TAU1_SEMANTICS"):
    _sys.path.insert(0, P.SCRIPTS)
    import tau1_semantics  # noqa: F401  (restores tau-bench 2024 tool behaviour; see module docstring)
import glob, json, sys, csv
from pathlib import Path

REPO, RES, DOMAIN, SUITE, OUT = sys.argv[1:6]
sys.path.insert(0, REPO)
from src.gates.base import run_gates  # noqa: E402
from src.gates.policy import (BaggageAllowanceGate, BasicEconomyFlightChangeGate, CabinChangeOnFlownGate,  # noqa: E402
                              CancellationEligibilityGate, PassengerCountImmutabilityGate, RouteImmutabilityGate)
from src.gates.state import MustReadBeforeWriteGate  # noqa: E402
from src.gates.retail import (CancelReasonGate, ModifyExchangeOncePerOrderGate, OrderStatusPreconditionGate,  # noqa: E402
                              RetailMustReadBeforeWriteGate, SameProductTypeGate, SingleUserScopeGate)

REG = {"basic_economy": BasicEconomyFlightChangeGate, "baggage_allowance": BaggageAllowanceGate,
       "passenger_count": PassengerCountImmutabilityGate, "cancellation_eligibility": CancellationEligibilityGate,
       "route_immutable": RouteImmutabilityGate, "cabin_change_on_flown": CabinChangeOnFlownGate,
       "must_read_before_write": MustReadBeforeWriteGate, "retail.order_status": OrderStatusPreconditionGate,
       "retail.cancel_reason": CancelReasonGate, "retail.modify_once": ModifyExchangeOncePerOrderGate,
       "retail.same_product": SameProductTypeGate, "retail.must_read": RetailMustReadBeforeWriteGate,
       "retail.single_user": SingleUserScopeGate}
# Bundles copied verbatim from their src/eval/run.py GATE_BUNDLES
BUNDLES = {"optimal": ["baggage_allowance", "passenger_count", "cancellation_eligibility", "must_read_before_write"],
           "all": ["basic_economy", "baggage_allowance", "passenger_count", "cancellation_eligibility",
                   "route_immutable", "cabin_change_on_flown", "must_read_before_write"],
           "retail_all": ["retail.order_status", "retail.cancel_reason", "retail.modify_once", "retail.same_product",
                          "retail.must_read", "retail.single_user"]}

from tau2.data_model.tasks import Task  # noqa: E402
from tau2.registry import registry  # noqa: E402
from tau2.environment.toolkit import ToolType  # noqa: E402


def env_for(task):
    env = registry.get_env_constructor(DOMAIN)()
    st = task.initial_state
    env.set_state(initialization_data=st.initialization_data if st else None,
                  initialization_actions=st.initialization_actions if st else None, message_history=[])
    return env


rows = []
for f in sorted(glob.glob(str(Path(RES) / f"*_{DOMAIN}_*.json"))) + sorted(glob.glob(str(Path(RES) / f"*-{DOMAIN}.json"))):
    model = Path(f).name.split(f"_{DOMAIN}_")[0].replace(f"-{DOMAIN}.json", "")
    d = json.load(open(f))
    tasks = {str(t["id"]): Task.model_validate(t) for t in d["tasks"]}
    for sim in d["simulations"]:
        env = env_for(tasks[str(sim["task_id"])])
        writes = {n for n in env.tools.get_tools().keys() if env.tools.tool_type(n) == ToolType.WRITE}
        gates = [REG[n]() for n in BUNDLES[SUITE]]
        for mi, m in enumerate(sim["messages"]):
            for tc in (m.get("tool_calls") or []):
                name = tc.get("name") or (tc.get("function") or {}).get("name")
                args = tc.get("arguments") or (tc.get("function") or {}).get("arguments") or {}
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except Exception:
                        args = {}
                res = run_gates(gates, name, dict(args), env)
                if name in writes:
                    rows.append({"model": model, "sim_id": sim.get("id"), "task_id": str(sim["task_id"]),
                                 "trial": sim.get("trial"), "reward": (sim.get("reward_info") or {}).get("reward"),
                                 "msg_idx": mi, "tool": name, "fired": int(not res.allow),
                                 "gate": "" if res.allow else res.gate_name})
                try:
                    env.make_tool_call(tool_name=name, requestor=tc.get("requestor", "assistant"), **args)
                except Exception:
                    pass
    print(model, "done", flush=True)

with open(OUT, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
print("writes", len(rows), "fired", sum(r["fired"] for r in rows))
