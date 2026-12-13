"""Agreement on the class verdicts between the author and the independent raters, and the majority verdict per class.

The independent raters filled in Part A of the rating form (17 situations, one per class, in random order, with no
verdict of any formalisation or of the author). The key maps the form's items (S01-S17) to classes.

Usage: python rater_agreement.py <results_dir> <rater_key.csv> <rater1.xlsx> [<rater2.xlsx> ...] > rater_agreement.txt
Reads <results_dir>/adjudication.csv (the author's verdicts, column `verdict`).
Writes <results_dir>/rater_verdicts_three.csv: class, author, R1, R2, ..., majority.
Prints the verdict table, percent agreement and Cohen's kappa per pair, Fleiss' kappa and Gwet's AC1 over all raters
with percentile intervals from a bootstrap over classes (5,000 replicates, seed 20261213), and, where a form has a
Part B sheet, the rater's view of the region-to-class grouping.

Majority rule (set before the independent ratings were received; ANALYSIS_PLAN.md, change log (8)): the verdict of a
class is the one given by at least two of the three raters; a three-way split counts as 'ambiguous'.
"""
import itertools
import sys

import numpy as np
import pandas as pd

CATS = ["violation", "allowed", "ambiguous"]
O, KEY, FORMS = sys.argv[1], sys.argv[2], sys.argv[3:]
adj = pd.read_csv(f"{O}/adjudication.csv").set_index("region").verdict
key = pd.read_csv(KEY).set_index("item")["class"]

V = {"author": adj}
for i, f in enumerate(FORMS, 1):
    a = pd.read_excel(f, sheet_name="Part A", header=0)
    a = a[a.Item.astype(str).str.match(r"^S\d\d$")]                      # drops the worked example S00
    V[f"R{i}"] = pd.Series(a["Verdict"].astype(str).str.strip().str.lower().values, index=a.Item.map(key).values)
T = pd.DataFrame(V).reindex(adj.index)
assert T.notna().all().all() and T.isin(CATS).all().all(), "missing or unknown verdicts"
raters = list(T.columns)


def majority(row):
    for c in CATS:
        if (row == c).sum() >= 2:
            return c
    return "ambiguous"


T["majority"] = T[raters].apply(majority, axis=1)
T.rename_axis("class").reset_index().to_csv(f"{O}/rater_verdicts_three.csv", index=False)
print(T.to_string()); print()


def cohen(x, y):
    po = (x == y).mean(); pe = sum((x == c).mean() * (y == c).mean() for c in CATS)
    return np.nan if pe == 1 else (po - pe) / (1 - pe)


def fleiss_ac1(M):
    n = np.array([[(row == c).sum() for c in CATS] for row in M], float); m = n.sum(1)[0]
    p_i = ((n * (n - 1)).sum(1)) / (m * (m - 1)); p_j = n.sum(0) / n.sum(); pbar = p_i.mean()
    pe_f = (p_j ** 2).sum(); pe_g = (p_j * (1 - p_j)).sum() / (len(CATS) - 1)
    return (np.nan if pe_f == 1 else (pbar - pe_f) / (1 - pe_f)), (pbar - pe_g) / (1 - pe_g)


for a, b in itertools.combinations(raters, 2):
    print(f"{a}-{b}: agreement {100 * (T[a] == T[b]).mean():.0f}% ({int((T[a] == T[b]).sum())} of {len(T)}), "
          f"Cohen kappa {cohen(T[a], T[b]):.2f}")
M = T[raters].values
fk, ac1 = fleiss_ac1(M)
rng = np.random.default_rng(20261213)
bs = np.array([fleiss_ac1(M[rng.integers(0, len(M), len(M))]) for _ in range(5000)])
lo_f, hi_f = np.nanpercentile(bs[:, 0], [2.5, 97.5]); lo_g, hi_g = np.percentile(bs[:, 1], [2.5, 97.5])
print(f"Fleiss kappa {fk:.2f} [{lo_f:.2f}, {hi_f:.2f}]; Gwet AC1 {ac1:.2f} [{lo_g:.2f}, {hi_g:.2f}]")
print(f"unanimous: {int((T[raters].nunique(axis=1) == 1).sum())} of {len(T)}")
diff = T[T.majority != T.author]
print("majority differs from the author in:", ", ".join(f"{c} ({r.author} -> {r.majority})" for c, r in diff.iterrows()) or "none")

for i, f in enumerate(FORMS, 1):
    if "Part B" not in pd.ExcelFile(f).sheet_names:
        continue
    b = pd.read_excel(f, sheet_name="Part B", header=0).iloc[1:]
    col = [c for c in b.columns if str(c).startswith("Belongs")][0]
    ans = b[col].astype(str).str.lower().str.strip()
    print(f"R{i} Part B: {int((ans == 'yes').sum())} of {int(ans.isin(['yes', 'no']).sum())} groups confirmed; "
          f"disputed: {', '.join(b.loc[ans == 'no', 'Group'].astype(str))}")
