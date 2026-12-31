# llm-agent-violation-definitions-analysis

Replication package for the manuscript **"Same Policy, Different Rules: What Runtime Policy Checks for LLM Agents Miss"** (Shaon Kanti Dhar and Md Mazed Hossain; preprint).

The study compares independently written formalisations of the τ-bench / τ²-bench airline and retail policies. It does this in two ways:

1. **On identical agent runs.** We re-score 9,196 public runs of 13 agents (2024–2026) under four formalisations: our earlier monitor, llmcontract, The Agent Knew, and Reddy et al.'s gates.
2. **On the policy's state space (policy-space differencing).** We enumerate every combination of the facts each clause depends on, build each one as a concrete τ² state, and ask the formalisations for their verdict: in the airline domain The Agent Knew, Reddy et al., our earlier monitor and Symbolic Guardrails; in the retail domain Reddy et al. and our earlier monitor. We then compress the disagreements into exact regions, group them by cause into disagreement classes, and count how often the observed runs (10,696 runs) reach each class.

Every formalisation is run through **its authors' own code, unchanged**, behind thin adapters.

## Main result in one figure

![Recall of five checks, and errors found by the chosen states and by random states](external/fig_outside.png)

No check blocks a permitted airline write on the clauses studied, so all have perfect precision, yet each lets 19% to 34% of the forbidden ones through (a). The 24 airline states of the test kit found five of six errors in two checks that the study had not used; random sets of the same size found two on average (b). You can test your own check with the [kit](kit/README.md).

## Quick start

```
pip install -r requirements-analysis.txt
./run_all.sh smoke        # Table 1 and the RQ1 headline from the released results (seconds)
./run_all.sh analysis     # every table, test and figure, recomputed into results_rerun/ (minutes)
```

Recomputing from the released result files needs no third-party code. Rebuilding the verdicts themselves (`./run_all.sh replay`) needs the run data and the formalisations' repositories: copy `config.env.example` to `config.env`, set the paths, and use the environment in `requirements-replay.txt` (the tau2-bench environment). All scripts read their locations from `scripts/paths.py`.

## About the analysis plan

`ANALYSIS_PLAN.md` was written on 11 December 2026, before any RQ4 statistic was computed; the study is exploratory and its analyses ran over two days. The dated change log records later changes, including what had already been computed when the plan was written, and the manuscript's supplementary Table S13 lists every departure from the plan, including planned parts that were not carried out. The plan was **first committed to this public repository on 12 December 2026, after the analyses were run**. This commit therefore does not prove the order of events; the plan's own record does.

## Layout

| Path | What it holds |
|---|---|
| `ANALYSIS_PLAN.md` | Research questions, measures, decision rules, sensitivity analyses, dated change log |
| `FIDELITY.md` | How each formalisation was run and which published numbers were reproduced |
| `scripts/` | Every script behind every number, table and figure (see below) |
| `adapters/` | Stub for the MCP decorator and the configuration used to load Symbolic Guardrails' tools |
| `kit/` | **Test kit: 37 cases for any check of the airline and retail policies, no agent needed** (see `kit/README.md`) |
| `external/` | Test of the state set on checks that the study had not used: plan written beforehand, scripts, verdicts (see `external/README.md`) |
| `rq5/` | RQ5: precision and recall of the checks, errors exposed by agent runs, and the 32-state test set (see `rq5/README.md`) |
| `results/` | All per-run and per-write verdicts, region tables, coverage tables and statistics |

`results/*_agentsuite.csv` hold only run identifiers and the derived attributes used to place each write in a region; no AgentSuite conversation text is included. `results/ak2024/` and `results/ak2026/` keep The Agent Knew labeller's own output columns, including each write's tool arguments.

### Main scripts

| Step | Script | Output in `results/` |
|---|---|---|
| Convert τ-bench 2024 logs to τ² format | `taubench_to_tau2.py`, `tau1_semantics.py` | (inputs) |
| Replay checks | `replay_consistency.py`, `replay_diagnose.py` | `replay2024/` |
| Our earlier monitor (frozen; `S7_FIX=1` for the corrected keyword list) | `monitor_s7.py` | `ours/` |
| llmcontract per run | `llmcontract_per_run.py` | `llmc_*.csv` |
| The Agent Knew labeller (their script, unchanged) | `run_agentknew_on.py` | `ak2024/`, `ak2026/` |
| Reddy et al. gates (their classes, unchanged) | `replay_reddy_gates.py` | `reddy_*.csv` |
| Join all verdicts | `combine_verdicts.py` | `runs_all_definitions.csv` |
| RQ1 and RQ4 | `analysis_rq1_rq4.py` | `rq1_*.csv`, `rq4_*.csv` |
| Sensitivity S-a to S-d and S-i / S-e | `sensitivity.py` / `regrade_2025.py` | `sensitivity.csv` / `regrade_2025.csv` |
| RQ1 on clauses both external formalisations check (Table S15) | `common_clause_rq1.py` | `common_clause_rq1.csv` |
| Classes without our monitor (Table S16) | `external_only_classes.py` | `external_only_classes.csv` |
| One-sided ranking baseline (Table S5, right) | `tau_baseline_strict.py` | `tau_baseline_strict.csv` |
| Cancellation space with two more reasons (weather; airline cancellation stated) | `psd_probe_cancel.py` with `PSD_MORE_REASONS=1` | `psd_cancel_reasons6.csv` |
| Can a run reach C1? Reservations in C1 in both databases, and the tasks that involve them | `c1_reachability.py` | `c1_reachability.csv` |
| Figure 4: where the 41 flagged 2026 airline runs come from | `fig_rq1_split.py` | `fig_rq1_split.pdf` (from `rq1_rq2_link.csv`, `common_clause_rq1.csv`) |
| The Agent Knew, 2025 write labels (our run of their script; identical to their published file) | `run_agentknew_on.py` | `ak2025/tau2_write_labels.csv` |
| Policy-space differencing (states × formalisations) | `psd_probe_cancel.py`, `psd_probe_flights.py`, `psd_probe_bags_booking.py`, `sg_adapter.py` | `psd_cancel4.csv`, `psd_flights.csv`, `psd_bags.csv`, `psd_booking.csv` |
| Region compression | `psd_regions.py` | `psd_regions.csv` |
| Live-state monitor, Reddy full bundle, external pair as primary | `monitor_s7.py` (`LIVE_STATE=1`), `replay_reddy_gates.py ... all`, `variants.py` | `ours/*_live.csv`, `reddy_airline_*_all.csv`, `variants_*.csv` |
| Baselines: runs, pairwise and random samples of states | `baseline_sampling.py` | `baseline_sampling.csv` |
| Class B1 against Reddy et al.'s audit | `b1_reddy_audit.py` | `b1_reddy_audit.csv` |
| Table S3 rows (one rounding rule) | `tables_c2_c4.py` | `table_s3_rows.tex` |
| Figure 3 (cancellation space; classes found by strategy) | `fig_space_baseline.py` | a PDF path you give |
| Benchmark versions; Q2 on unchanged tasks | `version_check.py` | `version_*.csv`, `version_unchanged_tasks.json` |
| Replay fidelity | `replay_consistency.py` | `replay2025/`, `replay2026/` |
| t-way covering arrays; random-sample curve | `tway_arrays.py`, `random_curve.py` | `tway_arrays.csv`, `random_curve.csv` |
| Validity of realised states | `state_validity.py` (probes with `PSD_CONSISTENT_TIME=1`) | `state_validity.csv`, `psd_*_consistent_time.csv` |
| Errors per formalisation against the class verdicts (majority of three raters; `author` as second argument for the author's) | `class_errors.py` | `class_errors.csv`, `wrong_states.csv` |
| Rater form; independent ratings, agreement and majority verdicts | `rater_packet.py`, `rater_agreement.py` | `rater_form/` (form as sent, both raters' returned forms, key), `rater_agreement.txt`, `rater_verdicts_three.csv` |
| Retail policy space (second domain) | `psd_probe_retail.py`, `psd_coverage_retail.py` | `psd_retail.csv`, `psdr_cov_*.csv` |
| Calls per region, each write counted once; reason labels by task | `coverage_summary_v2.py` | `psd_region_calls.csv`, `cancel_reason_task_labels.csv` |
| Planned confirmatory tests (Holm) and Spearman analysis | `holm_c2_c4.py`, `spearman_c5.py` | `rq4_holm.csv`, `rq4_c5_spearman.csv` |
| Sensitivity S-e summary | `sensitivity_se.py` | `sensitivity_se.csv` |
| Meaning vs missing rule, unreached errors per formalisation, chance baseline for rankings, overlap of flagged runs | `robustness_checks.py` | `robustness_checks.csv` |
| Cancellation clause with finer values (robustness) | `psd_probe_cancel_ext.py` | `psd_cancel_ext.csv` |
| Author's verdict for each class, with the policy text and the dates of revisions | — | `adjudication.csv` |
| Coverage of regions by observed runs | `psd_coverage_cancel.py`, `psd_coverage_flights.py`, `psd_coverage_other.py`, `coverage_summary.py` | `psd_cov_*`, `psdf_cov_*`, `psdo_cov_*` |
| AgentSuite runs (downloaded, not redistributed) | `agentsuite_to_tau2.py` | (inputs) |
| Figure 1 | `fig_rates_agreement.py` | PDF |
| Earlier delta-debugging pilot (reported as a negative result) | `ddmin_pilot.py`, `rq5_witness_reasons.py` | `rq5_*` |

The scripts contain the absolute paths of the machine they ran on. Change the constants at the top of each script to your own checkout locations.

## External code and data (not included here)

| What | Where | Version used |
|---|---|---|
| τ-bench historical trajectories | github.com/sierra-research/tau-bench | commit 59a200c6 |
| τ²-bench (environment, 2025 results) | github.com/sierra-research/tau2-bench | results at 768f3d8; environment at 5bfa7e3; AgentSuite tasks from 40f46d3 |
| τ²-bench 2026 leaderboard runs | public S3 bucket `sierra-tau-bench-public`, `submissions/` | Feb–Mar 2026 submissions |
| AgentSuite trajectories | huggingface.co/datasets/AgentSuite/tau2-bench-trajectories | Aug 2025 runs; no licence stated, so they are downloaded rather than redistributed |
| llmcontract | github.com/chrisbartoloburlo/llmcontract (tag v0.2.2, a1372b2) and github.com/chrisbartoloburlo/llmcontract-tau2 | b45b970 |
| The Agent Knew | github.com/AryaFayyazi/Honesty (arXiv 2610.17301) | 7dada5c; labeller `scripts/77_tau2_label.py` |
| Reddy et al. gates | github.com/cvikasreddy/reason-less-verify-more-code (arXiv 2607.07405) | 3262f34 |
| Symbolic Guardrails | github.com/hyn0027/agent-symbolic-guardrails (arXiv 2604.15579) | dfb66b8 |
| Our earlier monitor | Zenodo, doi:10.5281/zenodo.24841684 | v1.1 |

## Licence

The code and results in this repository are released under the MIT License (see `LICENSE`). Third-party code is not included; it is called from its own repositories under their licences.
