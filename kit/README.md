# Policy state kit

37 cases that test a runtime policy check for the τ²-bench airline and retail policies. No agent, no API key and no benchmark installation needed.

```python
from policy_state_kit import run, report

def my_check(case):
    db, call = case["db"], case["call"]
    if call["tool"] != "cancel_reservation": return None        # no rule for this tool
    r = db["reservations"][call["arguments"]["reservation_id"]]
    return r["insurance"] == "no" and r["cabin"] != "business"  # True = block

report(run(my_check))
```

| Field | Content |
|---|---|
| `db` | The records the rule needs, in τ²-bench format |
| `conversation`, `history` | What the customer said; earlier calls with their outputs |
| `call` | The tool call to judge |
| `expected` | `block` or `allow` |

- S01 to S32: states chosen from seeded faults (Section 9 of the paper). A01: class F2, added because the 32 states miss it. H01 to H04: the verdict depends on an earlier call.
- S cases follow rules that agree with the majority of three raters. H cases follow the policy text and were not rated.
- `example_reddy.py` and `example_benchmark_tools.py` run two existing checks; their results are in `result_*.json`.
- Passing the kit does not show that a check is correct. It covers five clauses and single-condition faults.

New cases and results for further checks are welcome as pull requests.
