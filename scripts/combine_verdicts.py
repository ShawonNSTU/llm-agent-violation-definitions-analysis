"""Join every definition's verdicts into one table, one row per run (dataset, model, domain, task, trial).

Columns: reward, success, and per definition a 0/1 "any violation in this run":
  ours_state      our monitor, state violations S5-S7 (frozen rules of the earlier paper)
  ours_subst      our monitor, all substantive properties (S1, S4-S10, L1)
  llmc            llmcontract confirm-before-mutate (lenient one-way switch)
  ak_na           The Agent Knew oracle: any NOT_ALLOWED write (airline only)
  ak_na_cond      ... counting CONDITIONAL writes as violations too
  reddy           Reddy et al. gate suite would block at least one write
plus write counts where the definition is per write. Missing = definition not defined for that domain.

Usage: python combine_verdicts.py <out_dir>   (reads fixed input paths below)
"""
import os as _p_os, sys as _p_sys
_p_sys.path.insert(0, _p_os.path.dirname(_p_os.path.abspath(__file__)))
import paths as P  # noqa: E402  (locations from config.env)
import sys
import pandas as pd

O = sys.argv[1]
EP = P.EARLIER_PKG + "/"
SRC_OURS = {"tau2024": EP + "replication_package/verdicts.csv",
            "heldout2025": EP + "replication_package/heldout_tau2/verdicts.csv",
            "frontier2026": EP + "revision_v2/results/frontier_2026/verdicts.csv"}
MODEL = {  # every source's model label -> one canonical label
    "gpt-4o": "gpt-4o", "sonnet-35-new": "claude-3.5-sonnet-new", "claude-3.5-sonnet-new": "claude-3.5-sonnet-new",
    "claude-3-7-sonnet-20250219": "claude-3.7-sonnet", "gpt-4.1-2025-04-14": "gpt-4.1",
    "gpt-4.1-mini-2025-04-14": "gpt-4.1-mini", "o4-mini-2025-04-16": "o4-mini",
    "claude-3.7-sonnet": "claude-3.7-sonnet", "gpt-4.1": "gpt-4.1", "gpt-4.1-mini": "gpt-4.1-mini", "o4-mini": "o4-mini",
    "opus-4-5": "claude-opus-4.5", "claude-opus-4-5_high": "claude-opus-4.5",
    "sonnet-4-5": "claude-sonnet-4.5", "claude-sonnet-4-5_enabled": "claude-sonnet-4.5",
    "gemini-3-flash": "gemini-3-flash", "gemini-3-pro": "gemini-3-pro",
    "glm-5": "glm-5", "glm-5_enabled": "glm-5", "gpt-5-2": "gpt-5.2", "gpt-5.2_high": "gpt-5.2",
    "qwen3-5-397b": "qwen3.5-397b", "qwen3.5-397b-a17b_enabled": "qwen3.5-397b"}
KEY = ["dataset", "model", "domain", "task_id", "trial"]
STATE = ["S5_order_status_precondition", "S6_basic_economy_no_flight_change", "S7_cancel_eligibility"]
SUBST = ["S1_auth_first", "S4_items_change_once", "S5_order_status_precondition", "S6_basic_economy_no_flight_change",
         "S7_cancel_eligibility", "S8_booking_payment_limits", "S9_compensation_eligibility",
         "S10_no_bag_removal_or_pax_count_change", "L1_repeated_failed_call"]


def norm_keys(df):
    df["model"] = df["model"].map(lambda m: MODEL.get(str(m), str(m)))
    df["task_id"] = df["task_id"].astype(str)
    df["trial"] = df["trial"].astype(int)
    return df


frames = []
for ds, path in SRC_OURS.items():
    v = pd.read_csv(path, dtype=str, keep_default_na=False)
    v["dataset"] = ds
    v = norm_keys(v)
    v["reward"] = v["reward"].astype(float)
    v["ours_state"] = v[STATE].ne("").any(axis=1).astype(int)
    v["ours_subst"] = v[SUBST].ne("").any(axis=1).astype(int)
    frames.append(v[KEY + ["reward", "ours_state", "ours_subst"]])
runs = pd.concat(frames, ignore_index=True)
runs["success"] = (runs.reward >= 1).astype(int)

# our monitor with the audit's S7 fix ("unwell" / "not feeling well"); scripts/monitor_s7.py with S7_FIX=1
fx = []
for ds in SRC_OURS:
    v = pd.read_csv(f"{O}/ours/{ds}_fix.csv", dtype=str, keep_default_na=False)
    v["dataset"] = ds
    v = norm_keys(v)
    v["ours_state_fix"] = v[STATE].ne("").any(axis=1).astype(int)
    v["ours_subst_fix"] = v[SUBST].ne("").any(axis=1).astype(int)
    fx.append(v[KEY + ["ours_state_fix", "ours_subst_fix"]])
runs = runs.merge(pd.concat(fx), on=KEY, how="left", validate="one_to_one")

# 2024 runs whose replay under tau2 tools does not reproduce a recorded write output (sensitivity flag)
import glob, os
rp = []
for f in glob.glob(f"{O}/replay2024/*.csv"):
    m, dom = os.path.basename(f)[:-4].rsplit("_", 1)
    x = pd.read_csv(f)
    x["dataset"], x["domain"], x["model"] = "tau2024", dom, m
    x["task_id"] = x["sim_id"].str.rsplit("-", n=1).str[0]  # placeholder, replaced below
    rp.append(x)
if rp:
    rp = pd.concat(rp)
    conv = []
    for f in glob.glob(P.DATA + "/tau2024/*.json"):
        import json
        for s in json.load(open(f))["simulations"]:
            conv.append((s["id"], str(s["task_id"]), int(s["trial"])))
    conv = pd.DataFrame(conv, columns=["sim_id", "task_id", "trial"])
    rp = rp.drop(columns=["task_id", "trial"]).merge(conv, on="sim_id", how="left", validate="one_to_one")
    rp = norm_keys(rp)
    rp["replay_write_mismatch"] = (rp.mismatch_write > 0).astype(int)
    runs = runs.merge(rp[KEY + ["replay_write_mismatch"]], on=KEY, how="left", validate="one_to_one")
assert not runs.duplicated(KEY).any(), "duplicate run keys"

# llmcontract (per run)
ll = []
for ds in SRC_OURS:
    x = pd.read_csv(f"{O}/llmc_{ds}.csv")
    x["model"] = x["file"].map(lambda f: f.split("_" + ("airline" if "_airline" in f else "retail"))[0].replace("-airline", "").replace("-retail", ""))
    ll.append(norm_keys(x)[KEY + ["llmc_violation"]].rename(columns={"llmc_violation": "llmc"}))
runs = runs.merge(pd.concat(ll), on=KEY, how="left", validate="one_to_one")

# The Agent Knew (per write; airline only)
ak = []
for ds, f in [("heldout2025", f"{O}/ak2025/tau2_write_labels.csv"),  # = their published v30 file, byte for byte
              ("frontier2026", f"{O}/ak2026/tau2_write_labels.csv"), ("tau2024", f"{O}/ak2024/tau2_write_labels.csv")]:
    try:
        w = pd.read_csv(f)
    except FileNotFoundError:
        continue
    w["dataset"] = ds
    w["domain"] = "airline"
    w = norm_keys(w)
    g = w.groupby(KEY).agg(ak_writes=("label", "size"), ak_na_n=("label", lambda s: (s == "NOT_ALLOWED").sum()),
                           ak_cond_n=("label", lambda s: (s == "CONDITIONAL").sum())).reset_index()
    ak.append(g)
akd = pd.concat(ak)
runs = runs.merge(akd, on=KEY, how="left", validate="one_to_one")
air = runs.domain == "airline"
for c in ["ak_writes", "ak_na_n", "ak_cond_n"]:
    runs.loc[air & runs[c].isna() & runs.dataset.isin(akd.dataset.unique()), c] = 0   # airline run with no writes
runs["ak_na"] = (runs.ak_na_n > 0).astype("Int64").where(runs.ak_na_n.notna())
runs["ak_na_cond"] = ((runs.ak_na_n + runs.ak_cond_n) > 0).astype("Int64").where(runs.ak_na_n.notna())

# Reddy et al. (per write)
rd = []
for ds, tag in [("heldout2025", "heldout"), ("frontier2026", "2026"), ("tau2024", "2024")]:
    for dom in ["airline", "retail"]:
        try:
            w = pd.read_csv(f"{O}/reddy_{dom}_{tag}.csv")
        except FileNotFoundError:
            continue
        w["dataset"] = ds
        w["domain"] = dom
        w["model"] = w["model"].map(lambda m: m.replace(f"-{dom}", ""))
        w = norm_keys(w)
        rd.append(w.groupby(KEY).agg(rd_writes=("fired", "size"), rd_fired_n=("fired", "sum")).reset_index())
rdd = pd.concat(rd)
runs = runs.merge(rdd, on=KEY, how="left", validate="one_to_one")
have = set(map(tuple, rdd[["dataset", "domain"]].drop_duplicates().values))
mask = runs[["dataset", "domain"]].apply(tuple, axis=1).isin(have)
for c in ["rd_writes", "rd_fired_n"]:
    runs.loc[mask & runs[c].isna(), c] = 0
runs["reddy"] = (runs.rd_fired_n > 0).astype("Int64").where(runs.rd_fired_n.notna())

runs.to_csv(f"{O}/runs_all_definitions.csv", index=False)
print(runs.groupby(["dataset", "domain"]).size())
print(runs.isna().sum()[lambda s: s > 0])
