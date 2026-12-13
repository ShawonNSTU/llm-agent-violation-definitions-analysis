"""Re-evaluate each pilot witness and print every definition's reading of its writes (for the cause taxonomy)."""
import os as _p_os, sys as _p_sys
_p_sys.path.insert(0, _p_os.path.dirname(_p_os.path.abspath(__file__)))
import paths as P  # noqa: E402  (locations from config.env)
import sys, json, collections
sys.argv = [sys.argv[0]] + sys.argv[1:]
import importlib.util
spec = importlib.util.spec_from_file_location("ddp", P.SCRIPTS + "/ddmin_pilot.py")
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
sims, tasks = D.load()
by = {s["id"]: (m, s) for m, s in sims}
rows = []
for l in open(sys.argv[1]):
    p = json.loads(l)
    m, s = by[p["sim_id"]]
    units = D.units_of(s["messages"])
    task = tasks[str(s["task_id"])]
    base = D.evaluate(task, units)
    w = D.evaluate(task, [units[i] for i in p["witness_units"]], base["ok"])
    for c, dec in w["sig"]["ak"].items():
        tool = next(tc["name"] for u in units for x in u for tc in (x.get("tool_calls") or []) if tc["id"] == c)
        ours = sorted({sp for ids, sp, _ in w["sig"]["ours"] if c in ids})
        rows.append({"pair": p["flags"] + ">" + p["clears"], "tool": tool, "ours": ",".join(ours) or "-",
                     "ak": dec.split(":")[0] + ": " + dec.split(":", 1)[1].strip()[:90] if ":" in dec else dec[:90],
                     "reddy": w["sig"]["reddy"][c][1] or "allow"})
json.dump(rows, open(sys.argv[2], "w"), indent=0)
c = collections.Counter((r["pair"], r["tool"], r["ours"], r["ak"][:60], r["reddy"]) for r in rows)
for k, n in sorted(c.items()):
    print(n, " | ".join(k))
