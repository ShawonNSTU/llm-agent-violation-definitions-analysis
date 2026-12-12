"""Adapter for Symbolic Guardrails (arXiv 2604.15579), repo hyn0027/agent-symbolic-guardrails (cloned, unchanged).
Loads their tau2 airline tool module with their own tau2 full_config (only file paths changed; safeguard flags as
published: API_CHECK and API_REDESIGN true) and a stub for the fastmcp decorator. A tool call that their checks reject
raises ValueError (their process_error with SILENT_CHECK false) and is a violation.
"""
import sys, json
SG_SRC = "/home/claude/hyn0027/agent-symbolic-guardrails/experiments/mcp-server/src"
_argv = sys.argv
sys.argv = [_argv[0], "--config", "/home/claude/samerun/adapters/sg_full_config.yml"]
sys.path.insert(0, "/home/claude/samerun/adapters/sg_stub")
sys.path.insert(0, SG_SRC)
import config_loader  # noqa: E402  (reads --config at import)
from dataset_domains.tau2.airlines import tools as SGT  # noqa: E402
from dataset_domains.tau2.airlines import data_model as SGM  # noqa: E402
sys.argv = _argv

REASON = {"sick": ("other", True), "unwell": ("other", True), "covered": ("other", True),
          "plans": ("change_of_plan", False), "noncovered": ("change_of_plan", False), "none": ("other", False)}


def set_state(d):
    db = SGM.FlightDB.model_validate(d)
    SGM.db = db
    SGT.db = db


def cancel(rid, reason_class):
    r = SGT.db.reservations[rid]
    reason, meet = REASON[reason_class]
    try:
        SGT.cancel_reservation(user_id=r.user_id, reservation_id=rid, reason=reason,
                               meet_cancellation_insurance_policy=meet)
        return "ok", ""
    except ValueError as e:
        return "violation", str(e)[:120]
