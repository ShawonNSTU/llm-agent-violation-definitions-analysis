"""Where the 2026 airline flags of the two external formalisations come from: per agent and per task.
Outputs: concentration_by_agent.csv, concentration_by_task.csv. Usage: python concentration.py <results_dir>
"""
import sys
import pandas as pd
O = sys.argv[1]
r = pd.read_csv(f"{O}/runs_all_definitions.csv")
g = r[(r.dataset == "frontier2026") & (r.domain == "airline")].copy()
g[["ak_na", "reddy"]] = g[["ak_na", "reddy"]].fillna(0).astype(int)
g["any"] = g.ak_na | g.reddy; g["both"] = g.ak_na & g.reddy; g["one"] = g["any"] & ~g["both"]
m = g.groupby("model")[["ak_na", "reddy", "any", "both"]].sum()
t = g[g["any"] == 1].groupby("task_id")[["ak_na", "reddy", "any", "both", "one"]].sum().sort_values("any", ascending=False)
m.to_csv(f"{O}/concentration_by_agent.csv"); t.to_csv(f"{O}/concentration_by_task.csv")
h = g[g.model != "claude-sonnet-4.5"]
print(m.to_string()); print(t.to_string())
print("without Claude Sonnet 4.5: any", int(h["any"].sum()), "both", int(h.both.sum()))
