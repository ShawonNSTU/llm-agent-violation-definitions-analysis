"""Where the replication scripts find the third-party code and the run data.

Every path comes from config.env at the repository root (copy config.env.example and edit it), optionally
overridden by config.local.env (not committed) or by environment variables of the same names. Relative paths are
taken from the repository root.
"""
import os
import pathlib

REPO = pathlib.Path(__file__).resolve().parent.parent


def _load(name):
    f = REPO / name
    if f.exists():
        for line in f.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                yield k.strip(), v.strip()


_cfg = dict(_load("config.env.example"))
_cfg.update(dict(_load("config.env")))
_cfg.update(dict(_load("config.local.env")))


def _get(key):
    v = os.environ.get(key, _cfg.get(key, ""))
    p = pathlib.Path(v)
    return str(p if p.is_absolute() else (REPO / p).resolve())


SCRIPTS = str(REPO / "scripts")
ADAPTERS = str(REPO / "adapters")
RESULTS = _get("PSD_RESULTS")
DATA = _get("PSD_DATA")
TAU2_REPO = _get("TAU2_REPO")             # tau2-bench at commit 5a8fce3d (2025 release; replay environment)
TAU2_CURRENT = _get("TAU2_CURRENT")       # tau2-bench at commit 5bfa7e3 (current task definitions, S-e)
TAUBENCH_REPO = _get("TAUBENCH_REPO")     # tau-bench (2024 historical trajectories and databases)
REDDY_REPO = _get("REDDY_REPO")           # cvikasreddy/reason-less-verify-more-code @3262f34
AK_REPO = _get("AK_REPO")                 # The Agent Knew labeller (source tree)
AK_PUBLISHED = _get("AK_PUBLISHED")       # The Agent Knew release with its published write labels
SG_REPO = _get("SG_REPO")                 # hyn0027/agent-symbolic-guardrails
EARLIER_PKG = _get("EARLIER_PKG")         # replication package of the author's earlier monitor (Zenodo)
