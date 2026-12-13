# Analysis plan: "Same Runs, Different Verdicts"

Version 1.0, written 11 December 2026, before any of the analyses in sections 3–6 were run.
Author: Shaon Kanti Dhar. The plan is committed together with the code that will run it. Any later change is logged in section 9 with a date and a reason.

## 1. Data

Public τ-family agent runs, airline and retail domains, each scored under several published definitions of a "policy violation".

| Data set | Source | Agents | Runs |
|---|---|---|---|
| 2024 | τ-bench historical trajectories | GPT-4o, Claude 3.5 Sonnet (new) | 1,980 |
| 2025 | τ²-bench released results (commit 768f3d8) | Claude 3.7 Sonnet, GPT-4.1, GPT-4.1-mini, o4-mini | 2,624 |
| 2026 | τ²-bench leaderboard (Sierra submissions, Feb–Mar 2026) | Claude Opus 4.5, Claude Sonnet 4.5, Gemini 3 Pro, Gemini 3 Flash, GPT-5.2, GLM-5, Qwen3.5-397B | 4,592 |

That gives 9,196 runs in the cross-definition analysis. The 1,368 telecom runs used in the earlier paper are excluded, because no other published definition covers telecom.

The 2024 runs are replayed in τ² environments. τ-bench's `update_reservation_flights` behaviour and τ-bench's airline records Z7GOZK and HAT018 are restored, so that the replay reproduces the recorded tool outputs.

## 2. Definitions compared (unit, fidelity tier)

| Code | Definition | Unit | Tier |
|---|---|---|---|
| `ours` | Our past-time monitor, state properties S5–S7 (`ours_subst`: all substantive properties). S7 with the audit fix: the frozen keyword list also accepts "unwell" / "not feeling well". | run | A (own code; frozen re-run reproduces all published rows) |
| `llmc` | llmcontract confirm-before-mutate session-type monitor, lenient | run | A (11/1,755 and 13/869 reproduced exactly) |
| `ak` | The Agent Knew per-write oracle: NOT_ALLOWED (`ak_cond`: NOT_ALLOWED or CONDITIONAL); airline only | write → run | A (1,008/1,008 labels reproduced) |
| `reddy` | Reddy et al. deterministic gates, "optimal" airline bundle / "retail_all" bundle | write → run | A for code. Their 161/42 precision table is not reproduced: it pools their own unreleased gated runs (see FIDELITY.md). The authors have not been asked; an earlier version of this line wrongly said they had (corrected in change-log entry (6)). |

NOMOS is Tier C (rules released, no evaluator) and is described only. Symbolic Guardrails is to be located. If it is added at Tier A or B before section 3 is run, it enters every analysis below; otherwise it is described only.

## 3. RQ1: How large is the spread on identical runs?

- **Estimand:** for each data set × domain, the rate of runs flagged under each definition, and the spread (largest rate ÷ smallest non-zero rate).
- **Also reported:** each published headline number, reproduced in that paper's own unit and denominator (run, write or task; all runs or failed runs).
- **Uncertainty:** 95% percentile intervals from a cluster bootstrap that resamples tasks, 2,000 replicates, seed 20261211.

## 4. RQ2: What makes up the spread?

Each paper's published number differs from a common reference in several ways. The reference is `ours`, run-level, all runs, the same data. The factors are:

- (a) the agents and era;
- (b) the property class: what is done to the data (`ours`, `ak`, `reddy`) versus the confirmation protocol (`llmc`);
- (c) the specific rule set within a class;
- (d) the counting unit (run, write, task);
- (e) the denominator (all runs, failed runs, writes);
- (f) how CONDITIONAL or ambiguous cases are treated.

**Method:** a path decomposition. We change one factor at a time from the reference to each published number. Because the order of steps matters, we average over all orderings (Shapley attribution), and report each factor's share of the log-ratio between the published number and the reference. Bootstrap as in section 3.

**Pre-specified expectation (not a test):** (a) and (b) account for most of the log-spread.

## 5. RQ3: Which conclusions change with the definition?

For each conclusion, a "flip" means its sign or verdict differs between two definitions, with the bootstrap interval excluding the other definition's value.

| | Conclusion | Statistic | Flip if |
|---|---|---|---|
| C1 | Model ranking within an era | Kendall τ between definitions' per-model rates | τ < 0.5, or a reversal of the top-ranked model |
| C2 | Violations decline from 2025 to 2026 | Difference in rate, 2026 − 2025 | Sign differs, or the interval includes 0 under one definition only |
| C3 | Violations concentrate in failed runs | Rate in failed ÷ rate in successful runs | Ratio > 1 under one definition and ≤ 1 under another |
| C4 | Airline has more violations than retail | Rate difference | Sign differs |
| C5 | Value of a runtime gate | Share of failed runs a perfect gate under the definition would stop, and share of successful runs it would block | Ranking of gate value across models changes (C1 rule) |

- **Confirmatory tests:** C2–C4 (difference ≠ 0), with Holm correction across the 4 definitions × tests in each data set.
- **Descriptive:** C1 and C5.

## 6. RQ4: How does gate value change with capability?

Over the 13 agents, we compute the Spearman correlation between pass^1 (task success) and each definition's gate value from C5: failed runs a gate would stop as a share of all runs, and blocked successful runs as a share of all runs. We report the interval from 2,000 bootstrap replicates over agents and tasks.

There are only 13 agents, so this is descriptive. We will not claim a trend beyond the sign of the correlation and its interval.

## 6a. RQ5: Why do definitions disagree, and can one monitor reproduce them all?

This is the technical contribution: counterexample-guided reconciliation of policy monitors. It was added on 11 December 2026, before any part of it was run.

**Step 1: Minimal disagreement witnesses.**
- **Scope:** runs where two of the state-based definitions (`ours`, `ak`, `reddy`) disagree. The pilot uses airline runs only.
- **Units:** a trajectory is a sequence of units. A unit is one user message, or one assistant message together with its tool calls and their results.
- **Candidates:** a candidate is any subsequence of the units, in the original order.
- **Validity:** a candidate is valid if its tool calls are replayed in a fresh τ² environment from the task's initial state, and every call that succeeded in the original run still succeeds. Tool outputs are regenerated by the replay.
- **Predicate:** a valid candidate keeps the disagreement if definition A still flags it and definition B still does not, in the same direction as the original run.
- **Search:** Zeller's ddmin, with complement testing, finds a 1-minimal candidate, the *witness*. Budget: at most 2,000 predicate evaluations per case.
- **Code:** every definition runs through its authors' code, unchanged (or our own frozen monitor), behind one adapter.

**Step 2: Cause taxonomy.** Each witness is coded with the cause of the disagreement, using a codebook drafted from the pilot and then frozen. The causes include:
- the state read at the time of the check (live replay or static database);
- the counting unit;
- how conditional permissions are treated;
- read-before-write requirements;
- how the user's stated reasons are interpreted;
- the rule's scope (which tools and clauses it covers).

The author codes every witness. A second coder codes a 30% sample, and we report Cohen's κ.

**Step 3: Parameterised monitor.** Each cause becomes a named switch in one monitor. Pass criterion: for each published definition, there is a switch setting that reproduces its per-run verdicts on all 9,196 runs, with agreement ≥ 99% and every residual explained. The rates in section 3 and the conclusions in section 5 are then recomputed over every admissible setting. A conclusion is *robust* if it holds under all of them.

**Step 4: Deferring gate (evaluation, not a contribution).** Escalating to a human when unsure is standard practice. We evaluate one variant on replay: block when the definitions agree, escalate when they disagree. We report:
- failed runs stopped;
- successful runs blocked;
- escalation rate.

These are compared with each single-definition gate.

**Pilot (feasibility, run before Steps 2–4).**
- **Data:** 2025 held-out airline runs.
- **Sample:** 50 disagreement cases, stratified over the 3 definition pairs × 2 directions. Each stratum gets ⌈50/6⌉ cases, or all of them if fewer; the total is trimmed to 50 by random draw. Seed 20261211.

Go/no-go criteria:
- **G1 (adapter fidelity):** the adapter reproduces all three definitions' original per-run verdicts on all 800 runs. If not, the adapter is fixed before anything else.
- **G2 (minimisation succeeds):** at least 80% of cases reach a valid 1-minimal witness within budget.
- **G3 (witnesses are small):** the median witness has at most 25% of the original units.

If G2 or G3 fails, Step 1 is reported as a negative result, and Steps 2–3 use unminimised disagreeing runs. Pilot cases are reused in the main run.

## 7. Human reference labels

About 200 airline runs, sampled in strata by agreement pattern:

- all definitions flag;
- none flag;
- each of the four "flagged by only one definition" patterns;
- `ak` CONDITIONAL only.

Strata are equal-sized, with the stratum weights recorded. The author labels each run under a written codebook (policy text only), without seeing any definition's verdict. A second labeller does the same if one is available, and we report Cohen's κ. The labels give a weighted estimate of each definition's precision and recall against the human reading. They are a reference, not ground truth.

## 8. Sensitivity analyses (all of sections 3–6 repeated)

- S-a. `ours` with the frozen S7 list instead of the fixed one.
- S-b. 2024 runs whose replay does not reproduce a recorded write output are excluded.
- S-c. The 2026 Claude Sonnet 4.5 airline runs are excluded. Their log header names model `claude-sonnet-4-5-20250514` without extended thinking, while the submission metadata names `claude-sonnet-4-5-20250929` with thinking. The pass^1 (72.0) and the timestamp match the submission.
- S-d. Only definitions whose own published number we reproduced exactly (`ours`, `llmc`, `ak`).
- S-e. For the 2025 runs, success is taken from a re-grade under τ²-bench 1.0.0 instead of the released reward. Liu (arXiv 2611.04399) reports that the 1.0.0 airline criteria change flips 77 of 800 simulations. This affects every analysis that splits runs into failed and successful (C3, C5, RQ4).

## 9. What had already been seen when this plan was written

The run-level rates in section 3 for all four definitions, and Cohen's κ between definitions on the airline runs of each data set, were computed on 11 December 2026 to check the joins. Among them is the observation that agreement between the state-based definitions is lower in 2026 (κ 0.22–0.47) than in 2025 (κ 0.69–0.73). Section 3 is therefore descriptive, and the κ-by-era comparison is reported as an observation made before this plan, not as a pre-specified test.

No statistic from sections 4–7 had been computed.

Cohen's κ falls when flags are rare, even if raters agree just as well on the flagged runs. To check whether the lower κ in 2026 is only that effect, every agreement result is also reported as:
- prevalence-adjusted κ (PABAK);
- positive specific agreement;
- the Jaccard index of flagged runs.

These are computed with the same task bootstrap.

## Change log

- **2026-12-11, RQ5 pilot results** (`out/rq5_pilot.jsonl`, `out/rq5_pilot_guard.jsonl`, `out/rq5_witness_reasons.json`).
  - **G1 passed:** the adapter matches all 800 per-run verdicts for `ours` (162 flagged), `ak` (186) and `reddy` (161).
  - **G2 and G3 passed:** 50 of 50 witnesses are 1-minimal; median 1 unit (5.6% of the run), maximum 2.
  - **Problem not caught by the criteria:** no witness keeps any user message. Every witness is the disputed write alone, plus one read where the must-read gate is involved. τ² tools do not enforce authentication, so the validity rule allows this.
  - **Amendment (applied in the pilot rerun):** a cause-preservation guard, against "failure slippage". Definition A may flag only for reasons it gave in the original run, and both per-call definitions must read every retained write exactly as before. Results were essentially unchanged: 50 of 50 1-minimal, still 1–2 units.
  - **Limitation:** our own monitor reports no per-call reason. Slippage in its reading of the user's stated cancellation reason therefore cannot be guarded against.
- **2026-12-11, proposed amendment awaiting the author's decision.** At unit level, ddmin only localises the disputed write. A direct per-write comparison of the definitions' decisions gives the same localisation. The proposal:
  - Step 1 is kept as a localisation and validation step, not claimed as the contribution.
  - The technical contribution becomes Step 3, the parameterised reconciling monitor, with robustness of conclusions across its settings.
  - Draft causes from the pilot, to be confirmed by the author:
    - rule coverage, i.e. which clauses a definition encodes at all;
    - handling of conditional permissions;
    - interpretation of the user's stated reasons;
    - procedural read-before-write versus substantive rules;
    - differing semantics of the same clause (baggage allowance);
    - which gate bundle is used.
- **2026-12-12, policy-space differencing feasibility probe (cancellation clause).** Scripts: `scripts/psd_probe_cancel.py`, `scripts/psd_coverage_cancel.py`. Output: `out/psd_cancel.csv`, `out/psd_cov_*.csv`.
  - **State space:** 192 concrete τ² database states, the product of flown × booked within 24 h × airline-cancelled segment × cabin × insurance × stated reason.
  - **Disagreement:** the three formalisations (`ak`, `reddy`, `ours`), each running its authors' code unchanged, disagree on 16 states. These collapse into three regions:
    - R1: airline-cancelled segment, no insurance, not business, booked more than 24 h ago. Reddy blocks; the other two allow.
    - R2: insured with a covered reason. `ak` answers "conditional"; the other two allow.
    - R3: insured without a covered reason. `ak` answers "conditional", `ours` flags, Reddy allows.
  - **Coverage in real runs:** we mapped all 782 cancellation calls in the 2024/2025/2026 airline runs to the state space. R1 is reached 0 times, R2 101 times and R3 95 times. Real runs visit 33 of the 144 states that the run data can distinguish (three reason classes).
  - **Why this matters:** Reddy et al.'s code justifies omitting the airline-cancelled permission by the gate's measured 161/161 precision on benchmark runs. Feasibility criteria (a) and (c) are met; (b) is met with 3 regions.
- **2026-12-12, fourth formalisation and second clause.**
  - **Symbolic Guardrails (SG)** added through `scripts/sg_adapter.py`. Their code is unchanged, with their published flags API_CHECK and API_REDESIGN. A rejection tagged api_check counts as a violation.
  - **Cancellation:** SG matches `ours` in all 192 states, under the assumption that the agent declares truthfully whether insurance covers the reason; SG's redesigned tool leaves that declaration to the agent. In R1, Reddy is alone: three of four formalisations allow.
  - **Flight change** (`scripts/psd_probe_flights.py`, 96 states, none invalid):
    - F1: basic economy, cabin upgraded and flights changed in the same call. `ak` and SG block; Reddy (their gate's comment says the upgrade "lifts the restriction") and `ours` allow. 72 real calls fall here.
    - F2: round-trip destination changed (A→C→A). `ak` and SG block. Reddy's route gate does not catch it, and `ours` has no rule for it. 48 real calls fall here.
    - F3: `ours` has no rule for origin changes, one-way destination changes, or cabin changes after a segment was flown. This is a coverage gap in our own earlier monitor and must be reported.
  - **Coverage:** we mapped 1,148 real flight-change calls; they reach 36 distinct cells.
  - **Unlike R1,** both F1 and F2 do occur in real runs. So hidden regions are clause-specific, and the paper must not claim they are general.
- **AgentSuite version:** the airline db.json, tools and policy are unchanged between tau2 commit 40f46d3 (2025-07-17, the last commit before the AgentSuite runs of 2025-08-12) and 5bfa7e3. tasks.json changed in 1.0.0, so replays of AgentSuite runs must take task initial states from 40f46d3.
- **2026-12-12, baggage and booking clauses** (`scripts/psd_probe_bags_booking.py`).
  - **Baggage (316 states):**
    - B1: wrong count of paid ("non-free") bags. Reddy and SG block; `ak` and `ours` have no such rule. 161 states.
    - B2: SG allows removing a bag when the non-free count stays correct. SG checks for a decrease in non-free bags, not in total bags. The policy forbids removing bags, so this is a clear-cut error. 3 states (silver/gold, economy/business, 2 passengers).
    - In real runs, bag removals are almost absent: 1 of 305 baggage writes (2024: 66, 2025: 96, 2026: 143, counted from AK labels).
  - **Booking (208 states):**
    - Reddy has no booking gate.
    - `ours` also flags payment ids that are not in the user's profile. SG rejects these at environment level ("implemented"); `ak` allows them.
    - SG also checks the non-free bag count at booking.
  - **Passengers:** all four formalisations forbid changing the passenger count. No disagreement.
- **2026-12-12, adjudication sheet** (the author's private working sheet; its content is in `results/adjudication.csv`). It lists 13 regions (C1–C3, F1–F5, B1–B2, K1–K3) for the author to judge against the policy text.
- **2026-12-12, landscape of τ² formalisations.**
  - Further published formalisations of the τ² airline policy:
    - ToolGuard (EMNLP 2025): guards generated by an LLM at build time; no generated airline guards in the repo.
    - Solver-aided verification (arXiv 2603.20449): SMT-LIB.
    - FORGE (2602.16708): Datalog, airline and retail.
    - LeanGuard (2611.02332): Lean.
    - Soteria (2611.17880): 24 airline specs.
    - PolicyGuard (2606.29225): LLM checklists.
    - MANTRA (2605.06334): SMT-validated compliance checks, including adapted τ² domains.
  - None of these releases runnable code or specifications on its arXiv page as of 2026-12-12. We can run four: `ak`, `reddy`, `sg`, `ours`.
  - Retail is covered only by `reddy` and `ours` among runnable formalisations.
  - Next: ask the authors of FORGE, Solver-aided, LeanGuard and Soteria for their specifications (drafts for the author to send).
- **2026-12-12, analyses for the manuscript.**
  - **RQ1:** `out/rq1_rates_ci.csv` and `out/rq1_agreement.csv`, with κ, PABAK, positive agreement and Jaccard.
  - **RQ4:** `out/rq4_c1_rankings.csv`, `out/rq4_c2_c4.csv` and `out/rq4_c5_gate_value.csv`.
  - **Sensitivity:** `out/sensitivity.csv` for S-a to S-d. S-e (re-grade of 2025 runs with the current task definitions) uses `scripts/regrade_2025.py`.
  - **Regions:** `scripts/psd_regions.py` → `out/psd_regions.csv`, a greedy cube cover: 31 cubes in 12 verdict patterns, which form 13 regions when grouped by cause.
  - **Coverage over all runs, including AgentSuite:** `out/psd_cov_*`, `out/psdf_cov_*` and `out/psdo_cov_*`.
  - **Change to RQ2:** the planned Shapley decomposition of the cross-paper spread was dropped. It is replaced by region attribution (RQ2 of the manuscript), because attribution locates causes directly.

- **2026-12-12, revision (all changes made after the results above were known):**
  - **Second domain.** Policy-space differencing applied to the retail order clauses with the two runnable formalisations that judge the order state (Reddy et al.'s retail bundle; our monitor's S4 and S5): `scripts/psd_probe_retail.py` → `out/psd_retail.csv` (182 states, 9 disagreeing); coverage of retail runs `scripts/psd_coverage_retail.py` → `out/psdr_cov_*.csv`. Regions R1–R4.
  - **Bug fix in `scripts/psd_regions.py`.** The baggage clause omitted the attribute `new_total`, which made the per-cube state counts too small (B1: 57 instead of 161). The cubes and patterns are unchanged after the fix.
  - **Exclusive counting of observed writes per region:** `scripts/coverage_summary_v2.py` → `out/psd_region_calls.csv`. Flight changes and retail writes are mapped to their exact state; the earlier counts let one write fall in several regions.
  - **Independent classification of cancellation reasons** by the task instructions (`out/cancel_reason_task_labels.csv`), next to the classification by the customer's words with our monitor's keyword list.
  - **Planned confirmatory tests executed:** Holm correction for C2–C4 (`scripts/holm_c2_c4.py` → `out/rq4_holm.csv`); planned Spearman analysis for C5 (`scripts/spearman_c5.py` → `out/rq4_c5_spearman.csv`). The earlier draft read intervals without the correction; under it, C4 for 2026 is not significant under any definition.
  - **Kendall's τ with task-bootstrap intervals** for C1 and C5 (`out/rq4_c1_rankings.csv`, `out/rq4_c5_rankings.csv`); agreement now also computed for the pair The Agent Knew–llmcontract.
  - **S-e results** written to `out/sensitivity_se.csv` by `scripts/sensitivity_se.py`.
  - **Correction:** "43 agent configurations" in the earlier draft is 42 (29 of the 30 AgentSuite configurations attempt a cancellation).

- **2026-12-13, additional analyses (1):**
  - `scripts/robustness_checks.py` → `out/robustness_checks.csv`: disagreeing states split into differences of meaning and missing rules; per formalisation, states that contradict the author's verdicts and how many no observed write reaches; Kendall's tau-b between two bootstrap replicates of the same formalisation (chance baseline for C1); overlap of flagged runs (2026 airline: 67 by one formalisation, 0 by two, 13 by three).
  - `scripts/psd_probe_cancel_ext.py` → `out/psd_cancel_ext.csv`: cancellation clause with finer values (booking age 2 / 23.9 / 24.1 / 72 h; airline cancelled none / one / all flights), 480 states; no new region.
  - Author's adjudication of all 17 regions recorded in `results/adjudication.csv` (no second rater).
- **2026-12-13, additional analyses (2):**
  - RQ4 is now summarised by the decision rules above, applied as written (C2: sign differs, or the interval includes 0 under one definition only; C3: ratio > 1 under one definition and <= 1 under another; C4: sign differs). An earlier draft of the paper had used a looser rule (a change only if significant after correction under one definition and not the other). Under the plan's rules, C4 for 2026 agents and C3 for 2026 retail change between our monitor and Reddy et al., although no estimate involved is significant after the Holm correction. The C2-C4 tests are called pre-specified rather than confirmatory, because this plan was not registered publicly before the analyses.
  - The 17 groups of regions are called disagreement classes; classes are the units of adjudication. Write-weighted counts (656 of 1,008 writes in classes that differ in meaning) are the primary measure; state counts are secondary because they depend on the number of values per attribute. Unreached errors are reported per class (2 of 22 formalisation-class errors have no observed write).
  - `scripts/rq1_rq2_link.py` -> `results/rq1_rq2_link.csv`: of the 67 2026 airline runs flagged by exactly one state-based definition, 38 are explained by a single-call class; 28 (all flagged only by our monitor) arise because the monitor reads the reservation from the initial database after the agent has changed it earlier in the run; 1 is Reddy et al.'s read-before-write gate.
  - `scripts/ddmin_pilot.py` no longer forces `S7_FIX=1` when it is already set, so that `S7_FIX= python scripts/psd_probe_cancel.py results/psd_cancel4_frozen.csv` runs the cancellation space with the frozen keyword list (S-a): our monitor changes in 2 states (insured, reason "unwell"), both in class C2. Default behaviour is unchanged.
- **2026-12-13, additional analyses (3):**
  - Primary comparison for RQ1 and RQ4: the two state-based definitions written by other groups (The Agent Knew, Reddy et al.). Our monitor is reported beside them and llmcontract separately. The plan treated all four alike; this split was made later.
  - S-f: `monitor_s7.py` gained `LIVE_STATE=1` (default off, frozen behaviour unchanged): airline writes are judged against the reservation as the run's own tool outputs last showed it. Outputs `results/ours/*_live.csv`; it removes exactly the 28 lone 2026 airline flags traced in the RQ1-RQ2 link and changes one 2025 run.
  - S-g: Reddy et al.'s full airline bundle replayed on the 2025 and 2026 airline runs (`reddy_airline_{heldout,2026}_all.csv`).
  - `scripts/variants.py` -> `variants_overlap_2026.csv`, `variants_agreement.csv`, `variants_rq4_live.csv`, `variants_rankings.csv`.
  - `scripts/baseline_sampling.py` -> `baseline_sampling.csv`: classes found by observed runs, greedy pairwise covering arrays and random samples of states.
  - `scripts/b1_reddy_audit.py` -> `b1_reddy_audit.csv`: the 42 fires of Reddy et al.'s baggage gate on 2025 runs against the reference calls.
  - `scripts/tables_c2_c4.py` -> `table_s3_rows.tex`: supplementary Table S3 generated with one rounding rule (half away from zero), which the paper's Table 6 quotes.
- **2026-12-13, additional analyses (4):**
  - Verdicts: F1, R2 and R4 changed from violation to ambiguous by the author (`results/adjudication.csv`, which now also quotes the policy text behind each verdict). Errors per formalisation recomputed by `scripts/class_errors.py` (`class_errors.csv`, `wrong_states.csv`): 18 formalisation-class errors, 2 never reached.
  - Conclusions renamed Q1-Q5 (they were C1-C5, which clashed with the class labels).
  - Benchmark versions (`scripts/version_check.py`): 2025 and 2026 runs share policy texts and initial databases; the 2026 runs use a GPT-5.2 user simulator and, for six of seven agents, revised instructions on 22 of 50 airline and 21 of 114 retail tasks. S-h: Q2 on the 23 airline tasks unchanged in every file.
  - Replay fidelity (`scripts/replay_consistency.py`, `results/replay2025/`, `results/replay2026/`): every recorded tool output reproduced (19,699 calls in 2025, 35,940 in 2026).
  - Validity of realised states (`scripts/state_validity.py`): a time-consistent realisation of flown segments (`PSD_CONSISTENT_TIME=1` in the cancellation and flight-change probes) changes no verdict.
  - Sampling baselines: t-way covering arrays (`scripts/tway_arrays.py`) and random samples at 5-100% of each space (`scripts/random_curve.py`).
  - Blinded rater form for the 17 class verdicts and the region-to-class grouping (`results/rater_form/`, `scripts/rater_packet.py`), and the agreement script (`scripts/rater_agreement.py`). The key that maps form items to classes is kept by the author until the ratings are in.
- **2026-12-13, additional analyses (5) and departures not logged before:**
  - Planned parts that were not carried out, recorded here for the first time: RQ5 step 2 (a second coder for 30% of the witnesses), step 3 (the parameterised monitor) and step 4 (the deferring gate); Section 7 (about 200 runs labelled blind to all verdicts). The class-level adjudication takes their place and is not blind.
  - S-d: `scripts/sensitivity.py` implements "The Agent Knew including conditional writes" under the label S-d, not the planned "only definitions reproduced exactly". The manuscript reports the planned S-d (which here leaves out Reddy et al.) and calls the implemented one S-i.
  - The class verdicts F1, R2 and R4 were revised after the results were known (entry (4)); both sets of error counts are reported.
  - Paths moved to `scripts/paths.py` and `config.env`; driver `run_all.sh`; smoke test `tests/smoke_test.py`; environments `requirements-analysis.txt`, `requirements-replay.txt`. Recomputing every result file from the released files reproduces each one byte for byte.
  - `scripts/concentration.py`: 2026 airline flags by agent and task.
- **2026-12-13, additional analyses (6) and corrections:**
  - Correction: the line on Reddy et al. in the definitions table said "we have asked the authors". They have not been asked. Their precision table pools their own unreleased gated runs (`results/raw/airline_2026053*` in their repository); our replay matches two of their fire counts (161, 42) but not the others (6 vs 90 read-before-write, 1 vs 9 passenger-count), so the runs differ and their audit is not reproduced. FIDELITY.md and the manuscript now say so.
  - S-d (planned) is now computed by `scripts/sensitivity.py` as its own column, after the other variants so that their random draws and values are unchanged; the variant formerly labelled S-d is labelled S-i.
  - `scripts/common_clause_rq1.py` -> `common_clause_rq1.csv`: RQ1 for The Agent Knew vs Reddy et al. restricted to clauses both check (cancellation; cancellation + baggage + passenger changes). On cancellation they flag the same runs (13/13 in 2026, 129/129 in 2025).
  - `scripts/external_only_classes.py` -> `external_only_classes.csv`: classes that remain without our monitor (10 with AK, Reddy, SG; 7 with AK and Reddy).
  - `scripts/tau_baseline_strict.py` -> `tau_baseline_strict.csv`: a one-sided ranking baseline (full-sample ranking vs one bootstrap replicate). Under it, our monitor's 2026 airline rankings differ from both external ones by more than chance; the external pair does not.
  - `table_s3_rows.tex` regenerated with the Q1-Q5 labels.
- **2026-12-13, additional analyses (7):**
  - `results/ak2025/`: our run of The Agent Knew's labelling script on the 2025 airline runs, byte-identical to their published `results/v30/tau2_write_labels.csv`. `common_clause_rq1.py` and `combine_verdicts.py` now read it, so the analysis stage needs no external folder; the smoke test checks the 2025 shared-clause numbers.
  - `scripts/fig_rq1_split.py`: Figure 4 of the manuscript.
  - Ranking evidence (Q1, Q5): the one-sided baseline added in (6) is a yardstick rather than a test; the manuscript reports both baselines and treats the ranking evidence as inconclusive.
  - Rater form: raters are asked to confirm that they have not seen the manuscript, the package or its results (`scripts/rater_packet.py`; the existing form was edited in place so that item order and key are unchanged).
- **2026-12-13, additional analyses (8): independent ratings.**
  - Disclosure of a verdict revision not stated before: the author's verdict for C1 was first "violation" and was changed to "allowed" on 12 December 2026, after the reading in which the airline has cancelled one of two flights was checked, and after the formalisations' verdicts on that class were known. It was recorded only in the `note` column of `results/adjudication.csv`. With F1, R2 and R4 (entry (4)), four of the author's verdicts were revised after the results were known.
  - Decision rule, set before the independent ratings were received: the verdict of each class is the majority of the three raters (the author and two independent raters); a three-way split counts as "ambiguous".
  - Two independent raters, colleagues of the author at Samsung Research Bangladesh, judged the 17 situations of the rating form, which shows no verdict of any formalisation or of the author (`results/rater_form/Rating form (as sent).xlsx`, with the two policy files). They were asked to confirm that they had not seen the manuscript, this package or any results, to work alone, and not to use web search or AI tools. Their returned forms are `rater_form/rater_R1.xlsx` and `rater_form/rater_R2.xlsx`; the item-to-class key, rebuilt by `rater_packet.py`'s fixed seed and checked against the form's situation texts, is `rater_form/rater_key.csv`. Part B (the grouping of regions into classes) was not sent.
  - `scripts/rater_agreement.py` (rewritten; Part B optional) -> `rater_agreement.txt`, `rater_verdicts_three.csv`: all three agree on 14 of 17 classes; each pair on 15 (Cohen's kappa 0.74, 0.70, 0.70); Fleiss' kappa 0.71, Gwet's AC1 0.85, with bootstrap intervals over classes. The majority differs from the author in R4 only (ambiguous -> violation, both independent raters); B1 stays violation and F1 ambiguous; C1 is unanimous (allowed).
  - `scripts/class_errors.py` now uses the majority verdicts by default (`author` as second argument gives the author's): 19 formalisation-class errors (Reddy et al. 7, with R4), 2 never reached; Reddy et al. wrong in 21 states, 10 never reached. Under the author's verdicts the counts stay 18 and 19 states. The `rater` column of `adjudication.csv` now points to the independent ratings; its verdicts are unchanged.
  - `run_all.sh analysis` runs the agreement before `class_errors.py`; `tests/smoke_test.py` checks the rater results.
- **2026-12-13, additional analyses (9):**
  - Two more cancellation reasons (`PSD_MORE_REASONS=1 scripts/psd_probe_cancel.py` -> `psd_cancel_reasons6.csv`): weather, which the insurance sentence covers, and the airline's cancellation stated as the reason (Symbolic Guardrails' reason value `airline_cancelled_flight`; `scripts/sg_adapter.py` maps both). 288 states; the 192 original states keep their verdicts; weather states take the verdicts of "sick", airline-reason states those of "plans" and "none"; no new class.
  - `scripts/c1_reachability.py` -> `c1_reachability.csv`: both airline databases (tau-bench, tau2-bench) contain seven reservations in class C1, two with every flight cancelled; no airline task involves any of them, so no run can reach C1.
  - The running example (Figure 1) uses the state with both flights cancelled by the airline (`psd_cancel_ext.csv`), where Reddy et al.'s gate also blocks.
  - Timeline of the verdict revisions: F1, R2 and R4 were revised in commit f572ae2 (13 December, 14:39 +0600), before the independent ratings were added in commit e65c2d8 (19:10 +0600).
