"""Compress the states where formalisations disagree into regions (policy-space differencing, step 3).

For each verdict pattern (the vector of verdicts of all formalisations), the states that show it are covered by
cubes: conjunctions that restrict each attribute to a set of values, such that every state of the grid that matches
the cube shows the same pattern. A cube is grown greedily from the first uncovered state, widening one attribute at a
time (in a fixed order) to every value that keeps the cube inside the pattern; cubes are added until every state of
the pattern is covered. A region is one such cube; cubes of one pattern may overlap.
Usage: python psd_regions.py <out_regions.csv>
"""
import os as _p_os, sys as _p_sys
_p_sys.path.insert(0, _p_os.path.dirname(_p_os.path.abspath(__file__)))
import paths as P  # noqa: E402  (locations from config.env)
import sys, itertools
import pandas as pd

O = P.RESULTS + "/"
CLAUSES = {
    "cancellation": (O + "psd_cancel4.csv", ["flown", "within24", "airline_cancelled", "cabin", "insurance", "reason"], ["ak", "reddy", "ours", "sg"]),
    "flight_change": (O + "psd_flights.csv", ["trip", "cabin", "cabin_change", "change", "flown"], ["ak", "reddy_all", "ours", "sg"]),
    "baggage": (O + "psd_bags.csv", ["membership", "cabin", "passengers", "cur_total", "new_total", "removal", "nonfree"], ["ak", "reddy", "ours", "sg"]),
    "booking": (O + "psd_booking.csv", ["passengers", "certificates", "credit_cards", "gift_cards", "in_profile", "nonfree_bags"], ["ak", "reddy", "ours", "sg"]),
    "retail": (O + "psd_retail.csv", ["tool", "status", "read", "prior", "reason", "same_product"], ["reddy", "ours"]),
}
NORM = {"env": "env-reject", "conditional": "conditional", "violation": "violation", "ok": "ok"}


def regions(df, attrs, forms):
    df = df.copy()
    df["pattern"] = df[forms].apply(lambda r: "/".join(NORM.get(x, x) for x in r), axis=1)
    key = {tuple(r[a] for a in attrs): r["pattern"] for _, r in df.iterrows()}
    dom = {a: sorted(df[a].unique(), key=str) for a in attrs}
    out = []
    for pat, g in df.groupby("pattern"):
        if len(set(pat.split("/"))) == 1:
            continue
        todo = {tuple(r[a] for a in attrs) for _, r in g.iterrows()}
        while todo:
            s = min(todo, key=str)
            cube = {a: {v} for a, v in zip(attrs, s)}
            for a in attrs:  # widen attribute a to every value that keeps the whole cube inside the pattern
                keep = set(cube[a])
                for v in dom[a]:
                    if v in keep:
                        continue
                    trial = dict(cube); trial[a] = keep | {v}
                    cells = list(itertools.product(*[sorted(trial[x], key=str) for x in attrs]))
                    if all(key.get(c) == pat for c in cells if c in key):
                        keep = keep | {v}
                cube[a] = keep
            cells = {c for c in itertools.product(*[sorted(cube[x], key=str) for x in attrs]) if c in key}
            todo -= cells
            out.append({"pattern": pat, "states": len(cells),
                        "condition": "; ".join(f"{a}={'|'.join(map(str, sorted(v, key=str)))}" for a, v in cube.items() if len(v) < len(dom[a]))})
    return out


rows = []
for clause, (f, attrs, forms) in CLAUSES.items():
    df = pd.read_csv(f).fillna("-")
    n = len(df)
    dis = df[forms].nunique(axis=1).gt(1).sum()
    for r in regions(df, attrs, forms):
        rows.append({"clause": clause, "formalisations": "/".join(forms), "grid_states": n, "disagreeing_states": int(dis), **r})
R = pd.DataFrame(rows)
R.to_csv(sys.argv[1], index=False)
pd.set_option("display.width", 250, "display.max_colwidth", 120)
print(R.groupby("clause").agg(grid=("grid_states", "first"), disagree=("disagreeing_states", "first"), regions=("pattern", "size")))
print(R[["clause", "pattern", "states", "condition"]].to_string(index=False))
