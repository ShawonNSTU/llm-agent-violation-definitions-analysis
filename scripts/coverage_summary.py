"""RQ3: count observed writes in each disagreement region (Table of regions, column 'Calls').
Usage: python coverage_summary.py <results_dir>
"""
import sys, glob
import pandas as pd
O = sys.argv[1]
c = pd.concat([pd.read_csv(f) for f in glob.glob(f"{O}/psd_cov_*.csv")]); c = c[c.already_cancelled == 0]
base = (c.flown == 0) & (c.within24 == 0) & (c.cabin != "business")
f = pd.concat([pd.read_csv(x) for x in glob.glob(f"{O}/psdf_cov_*.csv")])
o = pd.concat([pd.read_csv(x) for x in glob.glob(f"{O}/psdo_cov_*.csv")]); b = o[o.tool == "update_reservation_baggages"]; k = o[o.tool == "book_reservation"]
R = {"C1": (base & (c.airline_cancelled == 1) & (c.insurance == "no")).sum(),
     "C2": (base & (c.airline_cancelled == 0) & (c.insurance == "yes") & (c.reason == "covered")).sum(),
     "C3": (base & (c.airline_cancelled == 0) & (c.insurance == "yes") & (c.reason != "covered")).sum(),
     "F1": ((f.cabin == "basic_economy") & (f.new_cabin != "basic_economy") & (f.flights_changed == 1)).sum(),
     "F2": ((f.trip == "round_trip") & (f.dest_changed == 1) & (f.origin_changed == 0)).sum(),
     "F3": (f.origin_changed == 1).sum(), "F4": ((f.trip == "one_way") & (f.dest_changed == 1)).sum(),
     "F5": ((f.flown == 1) & (f.new_cabin != f.cabin)).sum(),
     "B1": (b.nonfree_mismatch == 1).sum(), "B2 (upper bound)": (b.b2 == 1).sum(),
     "K1": (k.not_in_profile == 1).sum(), "K2": (k.nonfree_mismatch == 1).sum(), "K3": (k.over_limits == 1).sum()}
print("cancellation calls", len(c), "| flight-change calls", len(f), "| baggage writes", len(b), "| booking writes", len(k))
for key, v in R.items():
    print(key, int(v))
