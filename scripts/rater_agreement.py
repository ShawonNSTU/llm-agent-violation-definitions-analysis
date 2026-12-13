"""Agreement on the class verdicts between the author and independent raters (Part A of the rater form), and the
raters' view of the region-to-class grouping (Part B).
Usage: python rater_agreement.py <adjudication.csv> <rater_key_AUTHOR_ONLY.csv> <form1.xlsx> [<form2.xlsx> ...] > out
Outputs: verdict table per class; percent agreement, Cohen's kappa per pair, Fleiss' kappa and Gwet's AC1 over all raters.
"""
import sys, itertools
import numpy as np, pandas as pd
CATS = ["violation", "allowed", "ambiguous"]
adj = pd.read_csv(sys.argv[1]).set_index("region").verdict
key = pd.read_csv(sys.argv[2]).set_index("item")["class"]
V = {"author": adj}
for i, f in enumerate(sys.argv[3:], 1):
    a = pd.read_excel(f, sheet_name="Part A", header=0).iloc[1:]       # row 2 is the example
    a = a.dropna(subset=["Item"]); a = a[a.Item.astype(str).str.match(r"^S\d\d$")]
    V[f"rater{i}"] = pd.Series(a["Verdict"].astype(str).str.strip().str.lower().values, index=a.Item.map(key).values)
T = pd.DataFrame(V).reindex(adj.index)
print(T.to_string()); print()
raters = list(T.columns)
def cohen(x, y):
    po = (x == y).mean(); pe = sum((x == c).mean() * (y == c).mean() for c in CATS)
    return np.nan if pe == 1 else (po - pe) / (1 - pe)
for a, b in itertools.combinations(raters, 2):
    print(f"{a}-{b}: agreement {100 * (T[a] == T[b]).mean():.0f}%, Cohen kappa {cohen(T[a], T[b]):.2f}")
n = np.array([[(T.loc[i] == c).sum() for c in CATS] for i in T.index], float); m = n.sum(1)[0]
P_i = ((n * (n - 1)).sum(1)) / (m * (m - 1)); p_j = n.sum(0) / n.sum()
Pbar, Pe = P_i.mean(), (p_j ** 2).sum()
print(f"Fleiss kappa {(Pbar - Pe) / (1 - Pe):.2f}; Gwet AC1 {(Pbar - (p_j * (1 - p_j)).sum() / (len(CATS) - 1)) / (1 - (p_j * (1 - p_j)).sum() / (len(CATS) - 1)):.2f}")
for i, f in enumerate(sys.argv[3:], 1):
    b = pd.read_excel(f, sheet_name="Part B", header=0).iloc[1:]
    col = [c for c in b.columns if str(c).startswith("Belongs")][0]
    ans = b[col].astype(str).str.lower().str.strip()
    print(f"rater{i} Part B: {int((ans == 'yes').sum())} of {int(ans.isin(['yes', 'no']).sum())} groups confirmed; "
          f"disputed: {', '.join(b.loc[ans == 'no', 'Group'].astype(str))}")
