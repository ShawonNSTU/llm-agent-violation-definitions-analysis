"""Convert tau-bench (2024) historical trajectories to tau2-bench result-file format, so tools written
for tau2 can replay them.

- Messages: OpenAI-style tool_calls {id, type, function:{name, arguments(str)}} become tau2-style
  {id, name, arguments(dict), requestor:"assistant"}; tool replies keep their content.
- Tasks: one task per tau-bench task id. The tau2 database equals the tau-bench one except two records
  (airline reservation Z7GOZK and flight HAT018); each task's initial_state restores the tau-bench values
  of those records, so the replay starts from tau-bench's database.

Usage: python taubench_to_tau2.py <tau_bench_root> <historical_file.json> <domain> <out.json>
"""
import json, sys
from pathlib import Path

ROOT, SRC, DOMAIN, OUT = sys.argv[1:5]
data = Path(ROOT) / "tau_bench" / "envs" / DOMAIN / "data"
agent_data = {}
if DOMAIN == "airline":
    res = json.load(open(data / "reservations.json"))
    fl = json.load(open(data / "flights.json"))
    agent_data = {"reservations": {"Z7GOZK": res["Z7GOZK"]}, "flights": {"HAT018": fl["HAT018"]}}

eps = json.load(open(SRC))
task_ids = sorted({e["task_id"] for e in eps})
tasks = [{"id": str(t), "user_scenario": {"instructions": "(tau-bench task; instructions not needed for replay)"},
          "initial_state": ({"initialization_data": {"agent_data": agent_data}} if agent_data else None)}
         for t in task_ids]
sims = []
for k, e in enumerate(eps):
    msgs = []
    for m in e["traj"]:
        mm = {"role": m["role"], "content": m.get("content")}
        if m.get("tool_calls"):
            calls = []
            for tc in m["tool_calls"]:
                fn = tc.get("function") or {}
                args = fn.get("arguments")
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except Exception:
                        args = {}
                calls.append({"id": tc.get("id"), "name": fn.get("name"), "arguments": args or {},
                              "requestor": "assistant"})
            mm["tool_calls"] = calls
        msgs.append(mm)
    sims.append({"id": f"{Path(SRC).stem}-{k}", "task_id": str(e["task_id"]), "trial": e.get("trial"),
                 "messages": msgs, "reward_info": {"reward": float(e["reward"])}})
json.dump({"tasks": tasks, "simulations": sims}, open(OUT, "w"))
print(OUT, len(tasks), "tasks", len(sims), "sims")
