"""Figure 3 of the paper: (a) the cancellation clause's 192 states by disagreement class, with observed coverage;
(b) disagreement classes found against states examined, by t-way covering arrays and random samples of states,
with the classes that observed writes reach. Inputs: psd_cancel4.csv, psd_cov_*.csv, tway_arrays.csv, random_curve.csv.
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
tw = pd.read_csv(f"{O}/tway_arrays.csv"); rc = pd.read_csv(f"{O}/random_curve.csv")
tmax = tw.groupby("clause").t.max()
pts = []
for t in range(1, 7):
    sel = pd.concat([tw[(tw.clause == c) & (tw.t == min(t, tmax[c]))] for c in tmax.index])
    pts.append((t, int(sel.size_median.sum()), float(sel.found_mean.sum())))
COL = {"": "#E4E4E4", "C1": "#D55E00", "C2": "#0072B2", "C3": "#E69F00"}
fig = plt.figure(figsize=(5.4, 4.6))
ax = fig.add_axes([0.24, 0.475, 0.74, 0.405]); bx = fig.add_axes([0.13, 0.085, 0.66, 0.24])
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
bx.plot(rc.states, rc.classes_found_mean, color="#6B6B6B", lw=1.2)
bx.plot([p[1] for p in pts], [p[2] for p in pts], "o-", color="#0072B2", ms=4, lw=1.2)
for t, sz, f in pts[:5]:
    bx.text(sz - 12 if t <= 3 else sz, f + (0.6 if t <= 3 else 0.7), f"t={t}", fontsize=7, color="#0072B2", va="bottom", ha="right" if t <= 3 else "center")
bx.axhline(15, color="#D55E00", lw=0.9, ls="--")
bx.set_xlim(0, 1010); bx.set_ylim(0, 19); bx.set_yticks([0, 5, 10, 15])
bx.set_xlabel("States examined, five clauses (of 994)"); bx.set_ylabel("Classes found (of 17)")
bx.set_title("Sampling the space instead of enumerating it", loc="left", pad=5)
fig.text(0.015, 0.355, "b", fontsize=10, fontweight="bold", va="bottom")
bx.text(1025, 17.6, "benchmark runs", fontsize=7, color="#D55E00", va="center", ha="left")
bx.text(1025, 12.6, "t-way covering\narrays", fontsize=7, color="#0072B2", va="center", ha="left")
bx.text(1025, 8.0, "random\nsamples", fontsize=7, color="#6B6B6B", va="center", ha="left")
bx.annotate("", xy=(1012, 15), xytext=(1022, 17.2), arrowprops=dict(arrowstyle="-", color="#D55E00", lw=0.6), annotation_clip=False)
fig.savefig(OUT)
print("wrote", OUT)
