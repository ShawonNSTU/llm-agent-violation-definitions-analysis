# RQ5: what agent runs and policy states say about whether a policy check is right

    pip install -r requirements-analysis.txt
    python rq5/rq5_analysis.py          # precision, recall, exposed errors, 32-state set, figure 6
    python rq5/robustness.py [tau2-bench/data/tau2/domains]
    python rq5/verdict_check.py         # verdict on the state = what the check returned on the recorded call?

These read only released files (robustness.py needs the benchmark folder for its first check). The next four need the raw runs:

    python rq5/recheck_facts.py <tau2-bench> <tau-bench> <2026 runs> <AgentSuite jsonl folder>
    python rq5/single_user_gate.py <2026 runs>
    python rq5/simulator_control.py <tau2-bench> <tau-bench> <two further agents> <AgentSuite jsonl folder> <2026 runs> [reddy repo]
    TAU2=<tau2-bench> F2026=<2026 runs> python rq5/correct_coverage.py <tau-bench> <v1.0 results folder>

2026 runs: files `<model>_<domain>_2026.json` from the public bucket `sierra-tau-bench-public`; see the main README.

| File in `results/` | Content |
|---|---|
| `precision_recall.csv` | Table 8 of the paper and Table B5 of the supplementary material |
| `per_agent.csv` | Table B1; source of Table 9 |
| `seeded_faults.csv` | All 115 distinct faults |
| `state_test_set.csv` | The 32 states with the correct verdict: a test set for a new check |
| `golden_actions.csv` | The benchmark's expected actions under the reference rules |
| `cancellation_reasons_read.csv` | Keyword label and reading of the reason in 299 cancellations |
| `recheck_facts.txt`, `recheck_differences.csv` | Second extraction against the corrected files |
| `verdict_check.txt`, `single_user_gate.txt`, `robustness.txt`, `rq5_numbers.txt` | Numbers quoted in the text |

The analysis is exploratory. It was added on 31 December 2026, after the results of RQ1 to RQ4 were known.
