"""Adapter: our converted log format (list of {task_id, trial, reward, traj}) -> tau2-bench result JSON
({"simulations": [{"task_id", "trial", "messages", "reward_info": {"reward"}}]}).
Messages are passed through unchanged (OpenAI-style roles and tool_calls)."""
import json, sys
src, dst = sys.argv[1], sys.argv[2]
eps = json.load(open(src))
sims = [{"task_id": e["task_id"], "trial": e["trial"], "messages": e["traj"],
         "reward_info": {"reward": float(e["reward"])}} for e in eps]
json.dump({"simulations": sims}, open(dst, "w"))
print(dst, len(sims))
