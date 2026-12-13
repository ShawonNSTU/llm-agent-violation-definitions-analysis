"""RQ5 pilot: minimal disagreement witnesses between published policy-violation definitions (ANALYSIS_PLAN.md, 6a).

One adapter runs three definitions on a tau2-format airline simulation, in one replay of its tool calls:
  ours   our frozen monitor (scripts/monitor_s7.py, S7_FIX=1), state properties S5-S7, on the converted trajectory
  ak     The Agent Knew oracle (cape.tau2port.decide, unchanged): any write labelled NOT_ALLOWED
  reddy  Reddy et al. gates, "optimal" airline bundle (their classes and run_gates, unchanged): any write blocked
A candidate (subsequence of units) is valid when every tool call that succeeded in the original run still succeeds.

Usage:
  python ddmin_pilot.py fidelity <out.csv>                 # G1: verdicts of the adapter on all 800 runs
  python ddmin_pilot.py pilot <runs_all_definitions.csv> <out.jsonl> [n_cases=50] [budget=2000]
"""
import os as _p_os, sys as _p_sys
_p_sys.path.insert(0, _p_os.path.dirname(_p_os.path.abspath(__file__)))
import paths as P  # noqa: E402  (locations from config.env)
import os, sys, json, copy, random, importlib.util, glob, time
from pathlib import Path

os.environ.setdefault("S7_FIX", "1")  # S7_FIX="" runs the frozen keyword list
os.environ["AIR_DB"] = P.TAU2_REPO + "/data/tau2/domains/airline/db.json"
RES = P.TAU2_REPO + "/data/tau2/results/final"
REDDY = P.REDDY_REPO
HON = P.AK_REPO
TB = P.TAUBENCH_REPO

_argv = sys.argv
sys.argv = ["monitor_s7.py", TB, "/dev/null"]          # the monitor reads its paths at import time
_spec = importlib.util.spec_from_file_location("ours_monitor", P.SCRIPTS + "/monitor_s7.py")
OURS = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(OURS)
sys.argv = _argv
sys.path.insert(0, HON)
from cape import tau2port as TP  # noqa: E402
sys.path.insert(0, REDDY)
from src.gates.base import run_gates  # noqa: E402
from src.gates.policy import BaggageAllowanceGate, CancellationEligibilityGate, PassengerCountImmutabilityGate  # noqa: E402
from src.gates.state import MustReadBeforeWriteGate  # noqa: E402
from tau2.data_model.tasks import Task  # noqa: E402
from tau2.registry import registry  # noqa: E402

STATE = {"S5_order_status_precondition", "S6_basic_economy_no_flight_change", "S7_cancel_eligibility"}
MODEL = {"claude-3-7-sonnet-20250219": "claude-3.7-sonnet", "gpt-4.1-2025-04-14": "gpt-4.1",
         "gpt-4.1-mini-2025-04-14": "gpt-4.1-mini", "o4-mini-2025-04-16": "o4-mini"}


def load():
    sims, tasks = [], {}
    for f in sorted(glob.glob(f"{RES}/*_airline_*.json")):
        d = json.load(open(f))
        model = MODEL[Path(f).name.split("_airline_")[0]]
        for t in d["tasks"]:
            tasks[str(t["id"])] = Task.model_validate(t)
        for s in d["simulations"]:
            sims.append((model, s))
    return sims, tasks


def fresh_env(task):
    env = registry.get_env_constructor("airline")()
    st = task.initial_state
    env.set_state(initialization_data=st.initialization_data if st else None,
                  initialization_actions=st.initialization_actions if st else None, message_history=[])
    return env


def units_of(messages):
    """A unit is a user message, or an assistant message with the tool messages that answer it."""
    units = []
    for m in messages:
        if m["role"] == "tool" and units and units[-1][0]["role"] == "assistant":
            units[-1].append(m)
        else:
            units.append([m])
    return units


def evaluate(task, units, orig_ok=None):
    """Replay the candidate once; return verdicts of the three definitions and per-call success."""
    env = fresh_env(task)
    gates = [BaggageAllowanceGate(), PassengerCountImmutabilityGate(), CancellationEligibilityGate(), MustReadBeforeWriteGate()]
    ak = reddy = False
    ok, valid = {}, True
    traj, msg_calls = [], {}
    sig = {"ak": {}, "reddy": {}, "ours": set()}
    for u in units:
        m = u[0]
        if m["role"] != "assistant":
            traj.append({"role": m["role"], "content": m.get("content")})
            continue
        tcs = m.get("tool_calls") or []
        msg_calls[len(traj)] = tuple(tc["id"] for tc in tcs)
        traj.append({"role": "assistant", "content": m.get("content"),
                     **({"tool_calls": [{"id": tc["id"], "type": "function", "function": {
                         "name": tc["name"], "arguments": json.dumps(tc.get("arguments") or {})}} for tc in tcs]} if tcs else {})})
        for tc in tcs:
            name, args = tc["name"], dict(tc.get("arguments") or {})
            if name in TP.WRITE_TOOLS:
                try:
                    dec = TP.decide(env.tools, name, dict(args))
                except Exception as e:
                    dec = f"ERROR: {e}"
                ak |= dec.startswith("NOT ALLOWED")
                g = run_gates(gates, name, dict(args), env)
                reddy |= not g.allow
                sig["ak"][tc["id"]] = dec
                sig["reddy"][tc["id"]] = (g.allow, "" if g.allow else g.gate_name)
            else:
                run_gates(gates, name, dict(args), env)          # stateful must-read gate observes reads
            try:
                out = env.to_json_str(env.make_tool_call(tool_name=name, requestor=tc.get("requestor", "assistant"), **args))
                ok[tc["id"]] = True
            except Exception as e:
                out = f"Error: {e}"
                ok[tc["id"]] = False
                if orig_ok is not None and orig_ok.get(tc["id"]):
                    valid = False
            traj.append({"role": "tool", "content": out, "tool_call_id": tc["id"], "name": name})
    for i, spec, det in OURS.run("airline", traj):
        if spec in STATE:
            sig["ours"].add((msg_calls.get(i, ()), spec, str(det)))
    ours = bool(sig["ours"])
    return {"ours": ours, "ak": ak, "reddy": reddy, "valid": valid, "ok": ok, "sig": sig}


def flag_sigs(r, d):
    if d == "ours":
        return set(r["sig"]["ours"])
    if d == "ak":
        return {(c, x) for c, x in r["sig"]["ak"].items() if x.startswith("NOT ALLOWED")}
    return {(c, x) for c, x in r["sig"]["reddy"].items() if not x[0]}


def same_reasons(r, base, a, b):
    """Cause preservation: A flags only for reasons it had in the original run, and every retained write is
    read exactly as in the original run by both definitions that have per-call decisions."""
    if not flag_sigs(r, a) or not flag_sigs(r, a) <= flag_sigs(base, a):
        return False
    for d in ("ak", "reddy"):
        if d in (a, b) and any(base["sig"][d].get(c) != x for c, x in r["sig"][d].items()):
            return False
    return True


def ddmin(n_units, test, budget):
    """Zeller's ddmin with complements over unit indices. Returns (indices, 1-minimal?, evaluations)."""
    cache, calls = {}, [0]

    def t(c):
        key = tuple(c)
        if key not in cache:
            if calls[0] >= budget:
                raise TimeoutError
            calls[0] += 1
            cache[key] = test(list(c))
        return cache[key]

    cur, n = list(range(n_units)), 2
    try:
        while len(cur) >= 2:
            k = len(cur)
            chunks = [cur[i * k // n:(i + 1) * k // n] for i in range(n)]
            chunks = [c for c in chunks if c]
            done = False
            for c in chunks:
                if t(c):
                    cur, n, done = c, 2, True
                    break
            if not done:
                for i in range(len(chunks)):
                    comp = [x for j, c in enumerate(chunks) if j != i for x in c]
                    if comp and t(comp):
                        cur, n, done = comp, max(n - 1, 2), True
                        break
            if not done:
                if n >= len(cur):
                    return cur, True, calls[0]
                n = min(len(cur), 2 * n)
        return cur, True, calls[0]
    except TimeoutError:
        return cur, False, calls[0]


def run_case(args):
    case, budget = args
    sims, tasks = STATE_G["sims"], STATE_G["tasks"]
    model, s = sims[case["idx"]]
    task = tasks[str(s["task_id"])]
    units = units_of(s["messages"])
    base = evaluate(task, units)
    a, b = case["flags"], case["clears"]
    assert base[a] and not base[b], ("original disagreement not reproduced", case)

    guard = os.environ.get("GUARD", "1") == "1"

    def test(idx):
        r = evaluate(task, [units[i] for i in idx], base["ok"])
        return r["valid"] and r[a] and not r[b] and (not guard or same_reasons(r, base, a, b))

    t0 = time.time()
    idx, minimal, n_eval = ddmin(len(units), test, budget)
    wit = [units[i] for i in idx]
    return {**case, "model": model, "sim_id": s["id"], "task_id": str(s["task_id"]), "trial": s.get("trial"),
            "n_units": len(units), "witness_units": idx, "witness_size": len(idx), "one_minimal": minimal,
            "evaluations": n_eval, "seconds": round(time.time() - t0, 1), "guard": guard,
            "witness": [[{k: m.get(k) for k in ("role", "content", "tool_calls")} for m in u] for u in wit]}


STATE_G = {}


def main():
    mode = sys.argv[1]
    sims, tasks = load()
    STATE_G.update(sims=sims, tasks=tasks)
    if mode == "fidelity":
        import csv
        with open(sys.argv[2], "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["model", "task_id", "trial", "ours", "ak", "reddy"])
            for model, s in sims:
                r = evaluate(tasks[str(s["task_id"])], units_of(s["messages"]))
                w.writerow([model, s["task_id"], s.get("trial"), int(r["ours"]), int(r["ak"]), int(r["reddy"])])
        print("wrote", len(sims))
        return
    import pandas as pd
    from multiprocessing import Pool
    runs, out = sys.argv[2], sys.argv[3]
    n_cases = int(sys.argv[4]) if len(sys.argv) > 4 else 50
    budget = int(sys.argv[5]) if len(sys.argv) > 5 else 2000
    r = pd.read_csv(runs)
    r = r[(r.dataset == "heldout2025") & (r.domain == "airline")]
    col = {"ours": "ours_state_fix", "ak": "ak_na", "reddy": "reddy"}
    key = {(m, str(s["task_id"]), int(s.get("trial"))): i for i, (m, s) in enumerate(sims)}
    rng = random.Random(20261211)
    strata = []
    for a, b in [("ours", "ak"), ("ours", "reddy"), ("ak", "reddy")]:
        for fl, cl in [(a, b), (b, a)]:
            rows = r[(r[col[fl]] == 1) & (r[col[cl]] == 0)]
            ids = sorted(key[(x.model, str(x.task_id), int(x.trial))] for x in rows.itertuples())
            rng.shuffle(ids)
            strata.append([{"idx": i, "flags": fl, "clears": cl, "stratum_size": len(ids)} for i in ids[:-(-n_cases // 6)]])
            print(f"stratum {fl}+/{cl}-: {len(ids)} runs", flush=True)
    cases = [c for s in strata for c in s]
    if len(cases) > n_cases:
        cases = rng.sample(cases, n_cases)
    print("cases", len(cases), flush=True)
    with Pool(2) as p, open(out, "w") as fh:
        for res in p.imap_unordered(run_case, [(c, budget) for c in cases]):
            fh.write(json.dumps(res) + "\n"); fh.flush()
            print(res["flags"], res["clears"], res["task_id"], res["n_units"], "->", res["witness_size"],
                  "minimal" if res["one_minimal"] else "BUDGET", res["evaluations"], res["seconds"], "s", flush=True)


if __name__ == "__main__":
    main()
