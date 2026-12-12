"""Figure 1 of the paper: share of runs flagged by formalisation and era (a, b), and positive agreement (c).
Usage: python fig_rates_agreement.py <results_dir> <out.pdf>
"""
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

O, OUT = sys.argv[1], sys.argv[2]
plt.rcParams.update({"font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "legend.fontsize": 7, "legend.frameon": False, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlelocation": "left", "pdf.fonttype": 42, "savefig.bbox": "tight", "savefig.dpi": 400})
R = pd.read_csv(f"{O}/rq1_rates_ci.csv"); A = pd.read_csv(f"{O}/rq1_agreement.csv")
ERA = ["tau2024", "heldout2025", "frontier2026"]; ERAL = ["2024", "2025", "2026"]
DEF = [("ak_na", "The Agent Knew", "#1f5a96", "o"), ("reddy", "Reddy et al.", "#c1661c", "s"),
       ("ours_state_fix", "Our earlier monitor", "#3b8a3e", "^"), ("llmc", "llmcontract", "#6b6b6b", "D")]
fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.7), gridspec_kw=dict(wspace=0.45))
for ax, dom, title in [(axes[0], "airline", "Airline"), (axes[1], "retail", "Retail")]:
    for j, (col, lab, c, mk) in enumerate(DEF):
        sub = R[(R.domain == dom) & (R.definition == col)].set_index("dataset").reindex(ERA)
        if sub.rate.isna().all():
            continue
        ax.errorbar(np.arange(3) + (j - 1.5) * 0.14, sub.rate, yerr=[sub.rate - sub.lo, sub.hi - sub.rate], fmt=mk, color=c, ms=4, lw=0.9)
    ax.set_xticks(range(3), ERAL); ax.set_xlabel("Agent generation"); ax.set_title(title); ax.set_ylim(bottom=0); ax.margins(x=0.08)
axes[0].set_ylabel("Runs flagged (%)"); axes[1].set_ylim(0, 16)
axes[1].legend(handles=[Line2D([], [], marker=mk, color=c, ls="none", ms=4, label=lab) for _, lab, c, mk in DEF], loc="upper right", handletextpad=0.2, borderaxespad=0.0)
PAIRS = [("ours_state_fix", "ak_na", "ours vs AK", "#4a6fa5", "o"), ("ours_state_fix", "reddy", "ours vs Reddy", "#8c6d31", "s"), ("ak_na", "reddy", "AK vs Reddy", "#7a4e8c", "^")]
ax = axes[2]
for j, (a, b, lab, c, mk) in enumerate(PAIRS):
    sub = A[(A.domain == "airline") & (A.a == a) & (A.b == b)].set_index("dataset").reindex(ERA)
    lo = sub.pos_ci.str.split("-").str[0].astype(float); hi = sub.pos_ci.str.split("-").str[1].astype(float)
    ax.errorbar(np.arange(3) + (j - 1) * 0.15, sub.pos_agree, yerr=[sub.pos_agree - lo, hi - sub.pos_agree], fmt=mk, color=c, ms=4, lw=0.9, label=lab)
ax.set_xticks(range(3), ERAL); ax.set_xlabel("Agent generation"); ax.set_ylim(0, 1); ax.margins(x=0.08)
ax.set_ylabel("Positive agreement"); ax.set_title("Agreement on flagged runs"); ax.legend(loc="lower left", handletextpad=0.2, borderaxespad=0.0)
for a_, l in zip(axes, "abc"):
    a_.text(-0.18, 1.02, l, transform=a_.transAxes, fontweight="bold", fontsize=10, va="bottom")
fig.savefig(OUT)
