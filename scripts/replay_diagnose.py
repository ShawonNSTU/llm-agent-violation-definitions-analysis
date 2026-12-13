"""Tabulate replay mismatches by tool and by the first differing field path (run inside a tau2 venv).
Usage: python replay_diagnose.py <tau2_result.json> <domain>"""
import os as _p_os, sys as _p_sys
_p_sys.path.insert(0, _p_os.path.dirname(_p_os.path.abspath(__file__)))
import paths as P  # noqa: E402  (locations from config.env)
import os as _os, sys as _sys
if _os.environ.get("TAU1_SEMANTICS"):
    _sys.path.insert(0, P.SCRIPTS)
    import tau1_semantics  # noqa: F401  (restores tau-bench 2024 tool behaviour; see module docstring)
import json, sys
from collections import Counter
SRC, DOMAIN = sys.argv[1:3]


def _canon(v):
    if isinstance(v, bool) or v is None:
        return v
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, dict):
        return {k: _canon(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_canon(x) for x in v]
    if isinstance(v, str):
        s = v.strip()
        return float(s) if s.replace(".", "", 1).lstrip("-").isdigit() else s
    return v


class RC:
    @staticmethod
    def parsed(x):
        if isinstance(x, str):
            try:
                return _canon(json.loads(x))
            except Exception:
                return _canon(x)
        return _canon(x)


def first_diff(rec, out, p=""):
    alias = {"province": "state"}
    if isinstance(rec, dict) and isinstance(out, dict):
        for k, v in rec.items():
            kk = k if k in out else alias.get(k)
            if kk not in out:
                return p + "/" + k + " (missing)"
            r = first_diff(v, out[kk], p + "/" + k)
            if r:
                return r
        return None
    if isinstance(rec, list) and isinstance(out, list):
        if len(rec) != len(out):
            return p + f" (len {len(rec)} vs {len(out)})"
        for i, (a, b) in enumerate(zip(rec, out)):
            r = first_diff(a, b, p + "[]")
            if r:
                return r
        return None
    return None if rec == out else p + f" ({str(rec)[:40]} vs {str(out)[:40]})"


from tau2.data_model.tasks import Task  # noqa: E402
from tau2.registry import registry  # noqa: E402
d = json.load(open(SRC))
tasks = {str(t["id"]): Task.model_validate(t) for t in d["tasks"]}
by_tool, by_path, n = Counter(), Counter(), Counter()
for sim in d["simulations"]:
    st = tasks[sim["task_id"]].initial_state
    env = registry.get_env_constructor(DOMAIN)()
    env.set_state(initialization_data=st.initialization_data if st else None,
                  initialization_actions=st.initialization_actions if st else None, message_history=[])
    msgs = sim["messages"]
    for i, m in enumerate(msgs):
        replies = []
        for x in msgs[i + 1:]:
            if x["role"] != "tool":
                break
            replies.append(x.get("content"))
        for j, tc in enumerate(m.get("tool_calls") or []):
            if tc["name"] == "think":
                continue
            rec = replies[j] if j < len(replies) else None
            n[tc["name"]] += 1
            try:
                out = env.to_json_str(env.make_tool_call(tool_name=tc["name"], requestor="assistant", **(tc.get("arguments") or {})))
            except Exception as e:
                if not str(rec).lower().startswith("error"):
                    by_tool[tc["name"]] += 1
                    by_path[(tc["name"], "replay raised: " + type(e).__name__ + ": " + str(e)[:50])] += 1
                continue
            fd = first_diff(RC.parsed(rec), RC.parsed(out))
            if fd:
                by_tool[tc["name"]] += 1
                key = fd.split(" (")[0]
                by_path[(tc["name"], key)] += 1
print(SRC)
for t in sorted(n):
    print(f"  {t:32s} calls {n[t]:5d} mismatched {by_tool[t]:5d}")
print("  top differing fields:")
for (t, p), c in by_path.most_common(15):
    print(f"    {c:5d}  {t}  {p}")
