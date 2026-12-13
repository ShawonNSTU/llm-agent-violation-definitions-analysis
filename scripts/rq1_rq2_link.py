"""Link RQ1 to RQ2: which disagreement classes explain the 2026 airline runs flagged by exactly one state-based
formalisation.

Under each formalisation's RQ1 configuration (The Agent Knew's NOT_ALLOWED labels; Reddy et al.'s headline bundle,
which has no flight-change or booking gate; our monitor's state properties S5-S7, without booking or baggage rules),
the classes in which one formalisation alone flags a write are:
  The Agent Knew alone: F1, F2, F3, F4, F5 (Reddy et al.'s headline bundle has no flight gate), K3
  Reddy et al. alone:   C1, B1
  our monitor alone:    C3 (The Agent Knew answers CONDITIONAL there, which RQ1 does not count as a flag)
For each run flagged by exactly one formalisation, we ask whether one of its writes falls in a class where that
formalisation alone flags. Usage: python rq1_rq2_link.py <results_dir> <dir with the 2026 airline result files>
"""
import sys, glob, json
from pathlib import Path
import pandas as pd

O, D = sys.argv[1], sys.argv[2]
MODEL = {"opus-4-5": "claude-opus-4.5", "sonnet-4-5": "claude-sonnet-4.5", "gemini-3-flash": "gemini-3-flash",
         "gemini-3-pro": "gemini-3-pro", "glm-5": "glm-5", "gpt-5-2": "gpt-5.2", "qwen3-5-397b": "qwen3.5-397b"}
sim = {}
for f in glob.glob(f"{D}/*_airline_2026.json"):
    m = MODEL[Path(f).name.replace("_airline_2026.json", "")]
    for s in json.load(open(f))["simulations"]:
        sim[s["id"]] = (m, str(s["task_id"]), int(s["trial"]))
r = pd.read_csv(f"{O}/runs_all_definitions.csv")
r = r[(r.dataset == "frontier2026") & (r.domain == "airline")].copy()
r["task_id"] = r.task_id.astype(str)
F = ["ak_na", "reddy", "ours_state_fix"]
r[F] = r[F].fillna(0).astype(int)
r["k"] = r[F].sum(axis=1)
single = r[r.k == 1].copy()
single["who"] = single[F].idxmax(axis=1)
classes = {}
def add(key, c):
    classes.setdefault(key, set()).add(c)
c = pd.read_csv(f"{O}/psd_cov_2026.csv"); c = c[c.already_cancelled == 0]
base = (c.flown == 0) & (c.within24 == 0) & (c.cabin != "business")
for _, x in c[base & (c.airline_cancelled == 1) & (c.insurance == "no")].iterrows(): add(sim[x.sim_id], "C1")
for _, x in c[base & (c.airline_cancelled == 0) & (c.insurance == "yes") & (c.reason != "covered")].iterrows(): add(sim[x.sim_id], "C3")
fl = pd.read_csv(f"{O}/psdf_cov_2026.csv")
for _, x in fl.iterrows():
    cab = x.new_cabin != x.cabin
    if x.cabin == "basic_economy" and cab and x.flights_changed and not x.flown: add(sim[x.sim_id], "F1")
    if x.trip == "round_trip" and x.dest_changed and not x.origin_changed: add(sim[x.sim_id], "F2")
    if x.origin_changed: add(sim[x.sim_id], "F3")
    if x.trip == "one_way" and x.dest_changed: add(sim[x.sim_id], "F4")
    if x.flown and cab: add(sim[x.sim_id], "F5")
o = pd.read_csv(f"{O}/psdo_cov_2026.csv")
for _, x in o[(o.tool == "update_reservation_baggages") & (o.nonfree_mismatch == 1)].iterrows(): add(sim[x.sim_id], "B1")
for _, x in o[(o.tool == "book_reservation") & (o.over_limits == 1)].iterrows(): add(sim[x.sim_id], "K3")
ALONE = {"ak_na": {"F1", "F2", "F3", "F4", "F5", "K3"}, "reddy": {"C1", "B1"}, "ours_state_fix": {"C3"}}
single["classes"] = [sorted(classes.get((m, t, k), set())) for m, t, k in zip(single.model, single.task_id, single.trial)]
single["explained"] = [bool(set(cl) & ALONE[w]) for cl, w in zip(single.classes, single.who)]
print("runs flagged by exactly one:", len(single), single.who.value_counts().to_dict())
print("explained by a class where that formalisation alone flags:", int(single.explained.sum()))
print(single.groupby("who").explained.agg(["sum", "count"]).to_string())
ex = single[single.explained]
print("classes behind the explained runs:", pd.Series([c for cl, w in zip(ex.classes, ex.who) for c in cl if c in ALONE[w]]).value_counts().to_dict())
single[["model", "task_id", "trial", "who", "classes", "explained"]].assign(classes=lambda d: d.classes.map("+".join)).to_csv(f"{O}/rq1_rq2_link.csv", index=False)
