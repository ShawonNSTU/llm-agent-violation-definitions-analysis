"""Figure 3 of the paper: (a) the cancellation clause's 192 states by disagreement class, with observed coverage;
(b) disagreement classes found by benchmark runs, pairwise covering arrays and random samples of states.
Inputs: psd_cancel4.csv, psd_cov_*.csv, baseline_sampling.csv in <results_dir>.
Usage: python fig_space_baseline.py <results_dir> <out.pdf>
"""
import sys, glob
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D

O, OUT = sys.argv[1], sys.argv[2]
plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "normal"})
can = pd.read_csv(f"{O}/psd_cancel4.csv")
pat = can.ak + "/" + can.reddy + "/" + can.ours + "/" + can.sg
can["cls"] = pat.map({"ok/violation/ok/ok": "C1", "conditional/ok/ok/ok": "C2", "conditional/ok/violation/violation": "C3"}).fillna("")
can["rc"] = can.reason.map({"sick": "covered", "unwell": "covered", "plans": "noncovered", "none": "none"})
obs = pd.concat([pd.read_csv(x) for x in glob.glob(f"{O}/psd_cov_*.csv")]); obs = obs[obs.already_cancelled == 0]
K = ["flown", "within24", "airline_cancelled", "cabin", "insurance"]
cnt = obs.groupby(K + ["reason"]).size()
can["writes"] = [cnt.get(tuple(r[K]) + (r.rc,), 0) for _, r in can.iterrows()]
cab = ["basic_economy", "economy", "business"]; reas = ["none", "plans", "sick", "unwell"]
cols = [(f, w, a, c) for f in (0, 1) for w in (0, 1) for a in (0, 1) for c in cab]
rows = [(i, r) for i in ("no", "yes") for r in reas]
b = pd.read_csv(f"{O}/baseline_sampling.csv").set_index("clause")
st = b.loc[["cancellation", "flight change", "baggage", "booking", "retail"], "states"].astype(int)
n25 = int(sum(round(0.25 * n) for n in st)); n50 = int(sum(round(0.5 * n) for n in st)); tot = b.loc["all"]
strat = [("Pairwise arrays", tot.pairwise_found_mean, f"{int(tot.pairwise_size)} states"),
         ("Random, same size", tot.random_found_mean, f"{int(tot.pairwise_size)} states"),
         ("Random, 25%", tot.random25_found_mean, f"{n25} states"),
         ("Benchmark runs", tot.observed_runs, "10,696 runs"),
         ("Random, 50%", tot.random50_found_mean, f"{n50} states"),
         ("Enumeration", tot.classes, f"all {int(tot.states)} states")]
COL = {"": "#E4E4E4", "C1": "#D55E00", "C2": "#0072B2", "C3": "#E69F00"}
fig = plt.figure(figsize=(5.4, 4.6))
ax = fig.add_axes([0.24, 0.475, 0.74, 0.405]); bx = fig.add_axes([0.40, 0.085, 0.50, 0.215])
for ri, (ins, rs) in enumerate(rows):
    for ci, (f, w, a, c) in enumerate(cols):
        r = can[(can.flown == f) & (can.within24 == w) & (can.airline_cancelled == a) & (can.cabin == c) & (can.insurance == ins) & (can.reason == rs)].iloc[0]
        y = len(rows) - 1 - ri
        ax.add_patch(Rectangle((ci, y), 0.92, 0.88, facecolor=COL[r.cls], edgecolor="white", lw=0.3))
        if r.writes > 0:
            ax.plot(ci + 0.46, y + 0.44, marker="o", ms=2.6, color="black", mec="white", mew=0.3)
ax.set_xlim(-0.1, len(cols)); ax.set_ylim(-3.3, len(rows)); ax.axis("off")
for ri, (ins, rs) in enumerate(rows):
    ax.text(-0.3, len(rows) - 1 - ri + 0.44, {"none": "no reason", "plans": "change of plans", "sick": "sick", "unwell": "unwell"}[rs], ha="right", va="center", fontsize=7)
for k, ins in enumerate(("not insured", "insured")):
    yc = len(rows) - 2 - 4 * k + 0.45
    ax.annotate("", xy=(-6.3, yc - 1.85), xytext=(-6.3, yc + 1.85), arrowprops=dict(arrowstyle="-", color="#6B6B6B", lw=0.6), annotation_clip=False)
    ax.text(-6.7, yc, ins, ha="right", va="center", fontsize=7, rotation=90)
for ci, (f, w, a, c) in enumerate(cols):
    ax.text(ci + 0.46, -0.25, {"basic_economy": "B", "economy": "E", "business": "Bu"}[c], ha="center", va="top", fontsize=7)
for span, y, labf in [(3, -1.15, lambda x: "yes" if x[2] else "no"), (6, -2.05, lambda x: "booked < 24 h" if x[1] else "booked > 24 h"),
                      (12, -2.95, lambda x: "segment flown" if x[0] else "nothing flown")]:
    for g in range(len(cols) // span):
        x0 = span * g
        ax.plot([x0 + 0.05, x0 + span - 0.13], [y + 0.12, y + 0.12], color="#6B6B6B", lw=0.6)
        ax.text(x0 + span / 2 - 0.04, y, labf(cols[x0]), ha="center", va="top", fontsize=7)
ax.text(-0.3, -0.25, "cabin", ha="right", va="top", fontsize=7); ax.text(-0.3, -1.15, "airline cancelled", ha="right", va="top", fontsize=7)
ax.set_title("Cancellation clause: all 192 states", loc="left", pad=6, x=-0.27)
h = [Rectangle((0, 0), 1, 1, fc=COL[c]) for c in ("C1", "C2", "C3", "")] + [Line2D([], [], marker="o", ls="", color="black", ms=2.6)]
fig.legend(h, ["class C1", "class C2", "class C3", "all agree", "reached by an observed write"], ncol=5, loc="upper left",
           bbox_to_anchor=(0.01, 0.998), fontsize=7, handlelength=0.9, columnspacing=0.8, handletextpad=0.4, frameon=False)
fig.text(0.015, 0.905, "a", fontsize=10, fontweight="bold", va="bottom")
for y, (lab, v, n) in zip(np.arange(len(strat)), strat):
    col = "#0072B2" if lab == "Enumeration" else ("#D55E00" if lab == "Benchmark runs" else "#6B6B6B")
    bx.plot([0, v], [y, y], color=col, lw=1.2, alpha=0.45); bx.plot(v, y, "o", color=col, ms=4.5)
    bx.text(v + 0.45, y, f"{v:.1f}" if v % 1 else f"{int(v)}", va="center", fontsize=7, color=col)
bx.set_ylim(-0.7, len(strat) - 0.4); bx.set_yticks(np.arange(len(strat))); bx.set_yticklabels([f"{l} ({n})" for l, _, n in strat])
bx.set_xlim(0, 19.5); bx.set_xticks([0, 5, 10, 15, 17]); bx.axvline(17, color="#6B6B6B", lw=0.6, ls=":")
bx.set_xlabel("Classes found of 17, five clauses (mean over samples)")
bx.set_title("What cheaper strategies find", loc="left", pad=5, x=-0.66)
fig.text(0.015, 0.315, "b", fontsize=10, fontweight="bold", va="bottom")
fig.savefig(OUT)
print("wrote", OUT)
