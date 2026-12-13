"""Adapter for Symbolic Guardrails (arXiv 2604.15579), repo hyn0027/agent-symbolic-guardrails (cloned, unchanged).
Loads their tau2 airline tool module with their own tau2 full_config (only file paths changed; safeguard flags as
published: API_CHECK and API_REDESIGN true) and a stub for the fastmcp decorator. A tool call that their checks reject
raises ValueError (their process_error with SILENT_CHECK false) and is a violation.
"""
import os as _p_os, sys as _p_sys
_p_sys.path.insert(0, _p_os.path.dirname(_p_os.path.abspath(__file__)))
import paths as P  # noqa: E402  (locations from config.env)
import sys, json
SG_SRC = P.SG_REPO + "/experiments/mcp-server/src"
_argv = sys.argv
import tempfile as _tf
_cfg = open(P.ADAPTERS + "/sg_full_config.yml").read().replace("${SG_REPO}", P.SG_REPO)
_cfgf = _tf.NamedTemporaryFile("w", suffix=".yml", delete=False); _cfgf.write(_cfg); _cfgf.close()
sys.argv = [_argv[0], "--config", _cfgf.name]
sys.path.insert(0, P.ADAPTERS + "/sg_stub")
sys.path.insert(0, SG_SRC)
import config_loader  # noqa: E402  (reads --config at import)
from dataset_domains.tau2.airlines import tools as SGT  # noqa: E402
from dataset_domains.tau2.airlines import data_model as SGM  # noqa: E402
sys.argv = _argv

REASON = {"sick": ("other", True), "unwell": ("other", True), "covered": ("other", True),
          "weather": ("other", True), "airline": ("airline_cancelled_flight", False),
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
