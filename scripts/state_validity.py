"""Validity of the realised states.
(1) Time-consistent realisation: psd_probe_cancel.py and psd_probe_flights.py with PSD_CONSISTENT_TIME=1 realise a
    flown segment by moving it to a past date with a landed record, instead of giving its future date a landed
    status. Compares every formalisation's verdict state by state with the main run.
(2) Per formalisation and clause, the verdicts that are not a policy verdict (implementation rejections, 'env' or
    'invalid'). Every realised state passes the benchmark database model's own validation (model_validate), and no
    formalisation raised an exception: the probes would have stopped.
Usage: python state_validity.py <results_dir>
"""
import sys
import pandas as pd
O = sys.argv[1]
rows = []
for name, main, ct, cols in [("cancellation", "psd_cancel4.csv", "psd_cancel_consistent_time.csv", ["ak", "reddy", "ours", "sg"]),
                             ("flight change", "psd_flights.csv", "psd_flights_consistent_time.csv", ["ak", "reddy_all", "ours", "sg"])]:
    a = pd.read_csv(f"{O}/{main}"); b = pd.read_csv(f"{O}/{ct}")
    rows.append(dict(check="time-consistent realisation", clause=name, states=len(a),
                     changed=int((a[cols].values != b[cols].values).any(axis=1).sum())))
for name, f, cols in [("cancellation", "psd_cancel4.csv", ["ak", "reddy", "ours", "sg"]), ("flight change", "psd_flights.csv", ["ak", "reddy_all", "ours", "sg"]),
                      ("baggage", "psd_bags.csv", ["ak", "reddy", "ours", "sg"]), ("booking", "psd_booking.csv", ["ak", "reddy", "ours", "sg"]),
                      ("retail", "psd_retail.csv", ["reddy", "ours"])]:
    d = pd.read_csv(f"{O}/{f}").fillna("")
    for c in cols:
        rows.append(dict(check="non-policy verdicts", clause=name, states=len(d), formalisation=c,
                         changed=int((~d[c].isin(["ok", "violation", "conditional"])).sum())))
r = pd.DataFrame(rows); r.to_csv(f"{O}/state_validity.csv", index=False); print(r.to_string(index=False))
