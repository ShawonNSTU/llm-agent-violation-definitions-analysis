"""Figure: where the 41 airline runs of 2026 agents flagged by The Agent Knew or Reddy et al. come from.

One bar per group of runs (flagged by both, by The Agent Knew only, by Reddy et al. only), split by the
disagreement class that explains the lone flag (rq1_rq2_link.csv) and coloured by the kind of design choice.
Usage: python fig_rq1_split.py <results_dir> <out.pdf>
"""
import sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

O, OUT = sys.argv[1], sys.argv[2]
r = pd.read_csv(f"{O}/runs_all_definitions.csv")
g = r[(r.dataset == "frontier2026") & (r.domain == "airline")].copy()
g[["ak_na", "reddy"]] = g[["ak_na", "reddy"]].fillna(0).astype(int)
both = int((g.ak_na & g.reddy).sum())
cc = pd.read_csv(f"{O}/common_clause_rq1.csv")
both_cancel = int(cc[(cc.dataset == "frontier2026") & (cc.clauses == "cancel")].both.iloc[0])
assert both == both_cancel == 13, (both, both_cancel)  # every jointly flagged run has a jointly flagged cancellation

link = pd.read_csv(f"{O}/rq1_rq2_link.csv")
lone = link[link.who.isin(["ak_na", "reddy"])].copy()
lone["classes"] = lone["classes"].fillna("")
lone["cls"] = lone["classes"].map(lambda c: "F2" if c.startswith("F2") else (c or "other gate"))
counts = lone.groupby(["who", "cls"]).size()
assert int(counts.sum()) == int(((g.ak_na ^ g.reddy) == 1).sum()) == 28

KIND = {"cancellation": ("same flag", "#8C8C8C"), "F1": ("ambiguous sentence", "#E69F00"),
        "F2": ("difference in meaning", "#D55E00"), "K3": ("coverage gap", "#0072B2"),
        "B1": ("coverage gap", "#0072B2"), "other gate": ("rule outside the clauses studied", "#CFCFCF")}
rows = [("Both", [("cancellation", both)]),
        ("The Agent Knew only", [(c, int(counts.get(("ak_na", c), 0))) for c in ["F1", "F2", "K3"]]),
        ("Reddy et al. only", [(c, int(counts.get(("reddy", c), 0))) for c in ["B1", "other gate"]])]

plt.rcParams.update({"font.family": "sans-serif", "font.size": 8, "pdf.fonttype": 42})
fig, ax = plt.subplots(figsize=(7.2, 1.9))
for y, (name, segs) in enumerate(rows):
    left = 0
    for cls, n in segs:
        if n == 0:
            continue
        kind, col = KIND[cls]
        ax.barh(y, n, left=left, color=col, edgecolor="white", linewidth=1.2, height=0.62)
        label = f"{cls} {n}" if cls not in ("cancellation", "other gate") else (f"cancellation {n}" if cls == "cancellation" else str(n))
        dark = col in ("#D55E00", "#0072B2", "#8C8C8C")
        if n >= 3:
            ax.text(left + n / 2, y, label, ha="center", va="center", fontsize=8, color="white" if dark else "black")
        else:
            ax.text(left + n + 0.3, y, label, ha="left", va="center", fontsize=8)
        left += n
    ax.text(-0.6, y, f"{name} ({sum(n for _, n in segs)})", ha="right", va="center", fontsize=8)
ax.set_yticks([]); ax.invert_yaxis()
ax.set_xlim(0, 22); ax.set_xlabel("Airline runs of 2026 agents (41 flagged by either check)")
for s in ["top", "right", "left"]:
    ax.spines[s].set_visible(False)
seen = {}
for cls in ["cancellation", "F1", "F2", "K3", "other gate"]:
    k, c = KIND[cls]; seen.setdefault(k, c)
ax.legend(handles=[Patch(color=c, label=k) for k, c in seen.items()], loc="lower center", ncol=5, frameon=False,
          fontsize=7, bbox_to_anchor=(0.5, 1.0), handlelength=1.2, columnspacing=1.2)
ax.set_xticks(range(0, 21, 5))
fig.savefig(OUT, bbox_inches="tight")
print(counts.to_string())
