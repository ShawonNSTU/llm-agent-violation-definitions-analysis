"""Fidelity check for a replay environment: re-execute every recorded tool call in order and compare the
environment's output with the tool output recorded in the log (JSON-normalised; errors compared by
error/no-error only). Reports the share of calls whose output matches.

Usage: python replay_consistency.py <tau2_result.json> <domain> [per_run_out.csv]
"""
import os as _p_os, sys as _p_sys
_p_sys.path.insert(0, _p_os.path.dirname(_p_os.path.abspath(__file__)))
import paths as P  # noqa: E402  (locations from config.env)
import os as _os, sys as _sys
if _os.environ.get("TAU1_SEMANTICS"):
    _sys.path.insert(0, P.SCRIPTS)
    import tau1_semantics  # noqa: F401  (restores tau-bench 2024 tool behaviour; see module docstring)
import json, sys
from tau2.data_model.tasks import Task
from tau2.registry import registry

SRC, DOMAIN = sys.argv[1:3]
OUT = sys.argv[3] if len(sys.argv) > 3 else None
per_run = []
d = json.load(open(SRC))
tasks = {str(t["id"]): Task.model_validate(t) for t in d["tasks"]}


def _canon(v):
    # numbers compared as floats (the tau2 database stores 100.0 where tau-bench stored 100)
    if isinstance(v, bool) or v is None:
        return v
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, dict):
        return {k: _canon(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_canon(x) for x in v]
    if isinstance(v, str):
        try:
            return float(v) if v.strip().replace(".", "", 1).lstrip("-").isdigit() else v.strip()
        except Exception:
            return v.strip()
    return v


def subset(rec, out):
    """True if every field recorded in the log has the same value in the replayed output
    (the replay may carry extra fields that the older benchmark did not print)."""
    if isinstance(rec, dict) and isinstance(out, dict):
        alias = {"province": "state"}   # tau-bench retail address field renamed in tau2, same value
        return all((k in out and subset(v, out[k])) or (alias.get(k) in out and subset(v, out[alias[k]]))
                   for k, v in rec.items())
    if isinstance(rec, list) and isinstance(out, list):
        return len(rec) == len(out) and all(subset(a, b) for a, b in zip(rec, out))
    return rec == out


def parsed(x):
    if isinstance(x, str):
        try:
            return _canon(json.loads(x))
        except Exception:
            return _canon(x)
    return _canon(x)


def norm(x):
    if isinstance(x, str):
        try:
            x = json.loads(x)
        except Exception:
            return x.strip()
    return json.dumps(_canon(x), sort_keys=True, default=str)


n = same = err_both = mismatch_examples = 0
examples = []
for sim in d["simulations"]:
    st = tasks[sim["task_id"]].initial_state
    env = registry.get_env_constructor(DOMAIN)()
    env.set_state(initialization_data=st.initialization_data if st else None,
                  initialization_actions=st.initialization_actions if st else None, message_history=[])
    msgs = sim["messages"]
    write_tools = {t for t in env.tools.get_tools().keys() if str(env.tools.tool_type(t)).endswith("WRITE")}
    r_n = r_bad = r_bad_write = 0
    for i, m in enumerate(msgs):
        calls = m.get("tool_calls") or []
        replies = []
        for x in msgs[i + 1:]:
            if x["role"] != "tool":
                break
            replies.append(x.get("content"))
        for j, tc in enumerate(calls):
            rec = replies[j] if j < len(replies) else None
            if tc["name"] == "think":          # tau-bench's no-op scratchpad tool; no state, not in tau2
                continue
            try:
                out = env.make_tool_call(tool_name=tc["name"], requestor="assistant", **(tc.get("arguments") or {}))
                out = env.to_json_str(out)
                ok = rec is not None and (norm(out) == norm(rec) or subset(parsed(rec), parsed(out)))
                is_err = False
            except Exception as e:
                ok = rec is not None and str(rec).lower().startswith("error")
                is_err = True
            n += 1
            same += ok
            r_n += 1
            r_bad += (not ok)
            r_bad_write += (not ok) and tc["name"] in write_tools
            if not ok and len(examples) < 5:
                examples.append((sim["id"], tc["name"], str(rec)[:120], "ERROR" if is_err else str(out)[:120]))
    per_run.append((sim["id"], sim["task_id"], sim.get("trial"), r_n, r_bad, r_bad_write))
if OUT:
    import csv
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["sim_id", "task_id", "trial", "calls", "mismatch", "mismatch_write"]); w.writerows(per_run)
print(f"{SRC}: tool calls {n}, recorded output reproduced {same} ({100*same/max(n,1):.1f}%)")
for e in examples:
    print("  mismatch:", e)
