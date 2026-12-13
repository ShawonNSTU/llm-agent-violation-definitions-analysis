"""Generate the LaTeX rows of supplementary Table S3 (conclusions Q2-Q4; C2-C4 in the result files under each formalisation) from rq4_c2_c4.csv and
rq4_holm.csv, with one rounding rule (half away from zero, one decimal), so that the paper's Table 6 can quote the
same strings. Also checks every number of a given LaTeX file's Table 6 rows against these strings.
Usage: python tables_c2_c4.py <results_dir> <out.tex> [main_results.tex]
"""
import sys, re
from decimal import Decimal, ROUND_HALF_UP
import pandas as pd

O, OUT = sys.argv[1], sys.argv[2]
v = pd.read_csv(f"{O}/rq4_c2_c4.csv")
h = pd.read_csv(f"{O}/rq4_holm.csv")


def f1(x):
    if pd.isna(x):
        return None
    s = str(Decimal(str(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
    return s.replace("-", "$-$") if s != "-0.0" else "0.0"


def cell(row, star):
    e, lo, hi = f1(row.est), f1(row.lo), f1(row.hi)
    if e is None:
        return "--"
    return f"{e} [{lo}, {hi}]" + ("$^{\\ast}$" if star else "")


DEF = ["ours_state_fix", "ak_na", "reddy", "llmc"]
SETS = {"tau2024": "2024", "heldout2025": "2025", "frontier2026": "2026"}
lines = []
spec = [("C2", "2025->2026", "airline", "2025$\\to$2026"), ("C2", "2025->2026", "retail", "2025$\\to$2026")]
spec += [("C3", ds, dom, SETS[ds]) for ds in SETS for dom in ["airline", "retail"]]
spec += [("C4", ds, "both", SETS[ds]) for ds in SETS]
for c, ds, dom, label in spec:
    cells = []
    for d in DEF:
        q = v[(v.conclusion.str.startswith(c)) & (v.dataset == ds) & (v.domain == dom) & (v.definition == d)]
        if q.empty:
            cells.append("--"); continue
        test = f"{c} {dom}" if c != "C4" else "C4"
        fam = "2025->2026" if c == "C2" else ds
        hh = h[(h.family == fam) & (h.test == test) & (h.definition == d)]
        star = bool(hh.reject_05.iloc[0]) if len(hh) else False
        cells.append(cell(q.iloc[0], star))
    lines.append(f"{c.replace('C', 'Q')} & {label} & {dom} & " + " & ".join(cells) + " \\\\")
open(OUT, "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
if len(sys.argv) > 3:  # check Table 6: every "x [lo, hi]" there must occur among the generated strings
    gen = set(re.findall(r"[^&]*?\[[^\]]*\]", "\n".join(lines)))
    gen = {g.strip() for g in gen}
    tex = open(sys.argv[3]).read()
    t6 = tex[tex.index("\\label{tab:conclusions}"):tex.index("\\end{tabular}", tex.index("\\label{tab:conclusions}"))]
    bad = [m.strip() for m in re.findall(r"[^&{]*?\[[^\]]*\]", t6) if "$\\tau" not in m and m.strip() not in gen and re.match(r"^\$?-?\$?[\d.]", m.strip())]
    print("Table 6 strings not in S3:", bad)
