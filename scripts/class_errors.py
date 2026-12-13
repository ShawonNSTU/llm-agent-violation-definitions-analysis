"""Errors of each formalisation against the class verdicts (by default the majority of three raters).
A formalisation is wrong in a state when the class verdict is 'violation' and it allows the write, or 'allowed' and it
flags the write ('conditional' counts as neither; a rejection by Symbolic Guardrails' tool, 'env', counts as a block).
Classes judged 'ambiguous' count for no one. Per class: whether the formalisation is wrong in it and how many observed
writes the class receives; per clause with exact state mapping (cancellation, flight change, retail): the wrong
states and how many of them no observed write reaches.
Usage: python class_errors.py <results_dir> [author | verdicts.csv]
"""
import sys, os, glob
import pandas as pd
O = sys.argv[1]
# Verdicts: the majority of the three raters (rater_verdicts_three.csv, written by rater_agreement.py) when it exists,
# as in the paper; `author` as second argument uses the author's verdicts (adjudication.csv) instead; any other
# second argument is read as a CSV with columns region, verdict.
ARG = sys.argv[2] if len(sys.argv) > 2 else None
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "baseline_sampling.py")).read()
ns = {"__name__": "defs"}; exec(src[:src.index("def pairwise(")], ns); CL = ns["CL"]
if ARG is None and os.path.exists(f"{O}/rater_verdicts_three.csv"):
    verdict = pd.read_csv(f"{O}/rater_verdicts_three.csv").set_index("class").majority.to_dict()
elif ARG in (None, "author"):
    verdict = pd.read_csv(f"{O}/adjudication.csv").set_index("region").verdict.to_dict()
else:
    verdict = pd.read_csv(ARG).set_index("region").verdict.to_dict()
calls = pd.read_csv(f"{O}/psd_region_calls.csv", index_col=0)["calls"]
FORMS = {"cancellation": ["ak", "reddy", "ours", "sg"], "flight change": ["ak", "reddy_all", "ours", "sg"],
         "baggage": ["ak", "reddy", "ours", "sg"], "booking": ["ak", "reddy", "ours", "sg"], "retail": ["reddy", "ours"]}


def wrong(v, t):
    blocks = v in ("violation", "env", "invalid")
    return (t == "violation" and v == "ok") or (t == "allowed" and blocks)


# observed coverage of exact states (as in robustness_checks.py)
seen = {}
can_obs = pd.concat([pd.read_csv(x) for x in glob.glob(f"{O}/psd_cov_*.csv")]); can_obs = can_obs[can_obs.already_cancelled == 0]
seen["cancellation"] = set(map(tuple, can_obs[["flown", "within24", "airline_cancelled", "cabin", "insurance", "reason"]].astype(str).values))
fo = pd.concat([pd.read_csv(x) for x in glob.glob(f"{O}/psdf_cov_*.csv")])
fo["cabin_change"] = (fo.new_cabin != fo.cabin).astype(int)
fo["change"] = ["origin" if o else "dest" if de else "date" if x else "none" for o, de, x in zip(fo.origin_changed, fo.dest_changed, fo.flights_changed)]
seen["flight change"] = set(map(tuple, fo[["trip", "cabin", "cabin_change", "change", "flown"]].astype(str).values))
ro = pd.concat([pd.read_csv(x) for x in glob.glob(f"{O}/psdr_cov_*.csv")]).fillna("")
seen["retail"] = set(map(tuple, ro[["tool", "status", "read", "prior", "reason", "same_product"]].astype(str).values))

cls_rows, state_rows = [], []
for name, (f, attrs, fn) in CL.items():
    d = pd.read_csv(f"{O}/{f}", dtype=str, keep_default_na=False)
    d["cls"] = fn(d)
    if name == "cancellation":
        d["key"] = [tuple(map(str, (r.flown, r.within24, r.airline_cancelled, r.cabin, r.insurance,
                                    {"sick": "covered", "unwell": "covered", "plans": "noncovered", "none": "none"}[r.reason]))) for r in d.itertuples()]
    elif name == "flight change":
        d["key"] = [tuple(map(str, (r.trip, r.cabin, r.cabin_change, r.change, r.flown))) for r in d.itertuples()]
    elif name == "retail":
        d["key"] = [tuple(map(str, (r.tool, r.status, r.read, r.prior, r.reason, r.same_product))) for r in d.itertuples()]
    for c in sorted(set(d.cls) - {""}):
        g = d[d.cls == c]
        n = int(calls.get(c, calls.get(f"{c} (customer's words)", 0)))
        for x in FORMS[name]:
            if any(wrong(v, verdict[c]) for v in g[x]):
                cls_rows.append(dict(clause=name, cls=c, verdict=verdict[c], formalisation=x.replace("reddy_all", "reddy"), observed_writes=n))
    if name in seen:
        for x in FORMS[name]:
            w = d[[c != "" and wrong(v, verdict[c]) for v, c in zip(d[x], d.cls)]]
            state_rows.append(dict(clause=name, formalisation=x.replace("reddy_all", "reddy"), wrong_states=len(w),
                                   never_reached=int(sum(k not in seen[name] for k in w.key))))
C = pd.DataFrame(cls_rows); S = pd.DataFrame(state_rows)
tot = S.groupby("formalisation")[["wrong_states", "never_reached"]].sum().reset_index(); tot["clause"] = "all three"
S = pd.concat([S, tot])
C.to_csv(f"{O}/class_errors.csv", index=False); S.to_csv(f"{O}/wrong_states.csv", index=False)
print(C.groupby("formalisation").cls.apply(lambda s: " ".join(s)).to_string())
print("pairs:", len(C), "never reached:", int((C.observed_writes == 0).sum()), "reached 1-5:", int(C.observed_writes.between(1, 5).sum()))
print(S[S.clause == "all three"].to_string(index=False))
