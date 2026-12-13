"""Smoke test: rebuild Table 1 (runs per data set) and the RQ1 headline numbers from the released result files,
and check them against the values printed in the paper. Needs only requirements-analysis.txt.
Usage: python tests/smoke_test.py [results_dir]
"""
import sys, pathlib
import pandas as pd
from decimal import Decimal, ROUND_HALF_UP


def r1(x):  # the paper rounds half away from zero
    return float(Decimal(str(x)).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP))

R = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent / "results")
r = pd.read_csv(R / "runs_all_definitions.csv")
ok = True


def check(name, got, want):
    global ok
    good = got == want
    ok &= good
    print(f"{'ok ' if good else 'FAIL'} {name}: {got} (paper: {want})")


n = r.groupby(["dataset", "domain"]).size()
check("2024 airline runs", int(n["tau2024", "airline"]), 600)
check("2025 airline runs", int(n["heldout2025", "airline"]), 800)
check("2026 airline runs", int(n["frontier2026", "airline"]), 1400)
check("2024 retail runs", int(n["tau2024", "retail"]), 1380)
check("2025 retail runs", int(n["heldout2025", "retail"]), 1824)
check("2026 retail runs", int(n["frontier2026", "retail"]), 3192)
check("runs in RQ1 and RQ4", len(r), 9196)
g = r[(r.dataset == "frontier2026") & (r.domain == "airline")][["ak_na", "reddy"]].fillna(0).astype(int)
both = int((g.ak_na & g.reddy).sum()); anyf = int((g.ak_na | g.reddy).sum())
check("2026 airline flagged by The Agent Knew", int(g.ak_na.sum()), 34)
check("2026 airline flagged by Reddy et al.", int(g.reddy.sum()), 20)
check("2026 airline flagged by either", anyf, 41)
check("2026 airline flagged by both", both, 13)
check("2026 airline positive agreement", round(2 * both / (both + anyf), 2), 0.48)
a = r[(r.dataset == "heldout2025") & (r.domain == "airline")]
check("2025 airline rate, The Agent Knew (%)", r1(100 * a.ak_na.mean()), 23.3)
check("2025 airline rate, Reddy et al. (%)", r1(100 * a.reddy.mean()), 20.1)
cc = pd.read_csv(R / "common_clause_rq1.csv")
c26 = cc[(cc.dataset == "frontier2026") & (cc.clauses == "cancel")].iloc[0]
check("2026 cancellation-only: flagged by both / either", (int(c26.both), int(c26.either)), (13, 13))
ex = pd.read_csv(R / "external_only_classes.csv").set_index("variant").classes
c25 = cc[(cc.dataset == "heldout2025") & (cc.clauses == "cancel")]
check("2025 cancellation-only: flagged by both / either", (int(c25.both.iloc[0]), int(c25.either.iloc[0])) if len(c25) else None, (129, 129))
check("classes without our monitor (AK, Reddy, SG)", int(ex["A: AK, Reddy, SG"]), 10)
check("classes with AK and Reddy only", int(ex["C: AK, Reddy"]), 7)
v = pd.read_csv(R / "rater_verdicts_three.csv").set_index("class")
check("classes where the majority differs from the author", ", ".join(v.index[v.majority != v.author]), "R4")
check("classes all three raters agree on", int((v[["author", "R1", "R2"]].nunique(axis=1) == 1).sum()), 14)
ce = pd.read_csv(R / "class_errors.csv")
check("formalisation-class errors under the majority verdicts", len(ce), 19)
ws = pd.read_csv(R / "wrong_states.csv"); ws = ws[(ws.clause == "all three") & (ws.formalisation == "reddy")].iloc[0]
c1 = pd.read_csv(R / "c1_reachability.csv")
check("C1-state reservations per benchmark, and how many a task involves",
      (c1.groupby("benchmark").size().to_dict(), int(c1.in_any_task.sum())), ({"tau-bench": 7, "tau2-bench": 7}, 0))
r6 = pd.read_csv(R / "psd_cancel_reasons6.csv")
check("cancellation space with two more reasons: states", len(r6), 288)
check("Reddy et al.: wrong states, never reached", (int(ws.wrong_states), int(ws.never_reached)), (21, 10))
print("all checks passed" if ok else "SOME CHECKS FAILED")
sys.exit(0 if ok else 1)
