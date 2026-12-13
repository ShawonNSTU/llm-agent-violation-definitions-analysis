# Fidelity log: published violation definitions (updated 2026-12-11)

## Definitions

| Definition (paper) | Source checked | Tier | Published number | Our reproduction | Notes |
|---|---|---|---|---|---|
| Confirm-before-mutate, lenient one-way switch (llmcontract-tau2) | chrisbartoloburlo/llmcontract-tau2 @b45b970; llmcontract v0.2.2; tau2-bench results @768f3d8 | A | 11/1,755 passing (0.6%), 13/869 failing (1.5%); per-model tables | Exact match in every cell; 542/2,624 runs with an empty user turn also match | Adapter round trip on our converted held-out logs: identical output |
| Per-write policy oracle (The Agent Knew, Fayyazi, Kamal, Pedram) | AryaFayyazi/Honesty, scripts/77_tau2_label.py run unchanged in tau2-bench @5bfa7e3 | A | 227 NOT_ALLOWED of 894 labelled writes | Re-run gives all 1,008 write labels and decision texts identical to the released CSV | Headline excludes 113 CONDITIONAL writes and 1 ERROR; applied to 2026 runs through a wrapper that only sets the script's input and output folders |
| Four deterministic gates, "optimal" bundle; retail_all bundle (Reddy et al.) | cvikasreddy/reason-less-verify-more-code @3262f34, gate code unchanged, tau2-bench @5a8fce3d | A for the gate code; published effect not reproducible without re-running agents | 29.6% -> 42.0% (gpt-4o-mini); cancellation gate 161 fires, 100% precision | Offline replay over the published held-out runs: airline 210 of 1,008 writes blocked, retail 178 of 2,920 | Not reproducible: their precision table (`results/gate_precision_report.md`, from `scripts/gate_precision_analysis.py`) pools the gate rejections in their own gated runs (`results/raw/airline_2026053*`), which are not released. Our replay over the published 2025 runs also gives 161 cancellation fires (all NOT_ALLOWED by the Agent Knew oracle) and 42 baggage fires, but 6 read-before-write and 1 passenger-count fires against their 90 and 9, so the runs differ and the two equal counts are not evidence of reproduction. The authors have not been asked which runs the table covers. The planned variant S-d repeats the analyses without Reddy et al. |
| Hand-written reference rules, per call (NOMOS, Yu, Kim, Choi) | iamupd/NOMOS @ef05a32 | C (rules released; predicate evaluators and transcripts not) | arXiv v1 86.9% (359/413); repo README (Nov 2026) 66.3% airline, 30.8% retail; batch reading of confirmation 36.8% / 13.6% | Not yet | 60.6% of airline blocks are the user-confirmation rule; request transcripts from the author |
| LedgerAgent (Uddin et al.) | no released code found | C | +12 to +16 pass^1 | n/a | yzhong52/LedgerAgent is unrelated |
| Symbolic Guardrails (CMU) | code said to be on GitHub, not yet located | pending | GPT-4o 52%, GPT-5 20% of tasks | n/a | |

## Replay environment checks

| Check | Result |
|---|---|
| tau2 env replays a published tau2 run file (gpt-4.1 airline) | 1,531 of 1,531 recorded tool outputs reproduced |
| tau-bench (2024) vs tau2 database | identical except reservation Z7GOZK and flight HAT018 (restored to tau-bench values in each converted task) and formatting (int vs float amounts; extra user_id field) |
| tau-bench (2024) runs replayed in tau2 env, field-level (GPT-4o files; Sonnet files pending) | retail: 21 of 3,224 calls differ (0.7%): tau2 rejects modify_pending_order_items with an unchanged item id (8), modify_pending_order_address output (8), item price (5). airline: 66 of 1,072 calls differ; 57 trace to one fix in tau2's update_reservation_flights, which now sets the reservation cabin ("This was missing from original TauBench", tools.py), so the stored cabin diverges after a cabin change (48 update calls, then 6 baggage and 3 cancel outputs); 7 onestop-search seat counts; 2 list_all_airports |
| Consequence | 2024 airline replays in the tau2 env do not reproduce tau-bench's database after a cabin change. Options: (a) log-faithful replay that resets the reservation cabin to the value recorded in the tool output, (b) report 2024 airline under the tau2 semantics as a version factor. Benchmark version becomes an explicit factor in RQ2 with this concrete mechanism. |

## Data notes

- 2026 leaderboard log a2 (airline) reports model id claude-sonnet-4-5-20250514, the retail log 20250929; check which model produced the airline runs before using its numbers (it is the outlier: 20 of 200 runs with a NOT_ALLOWED write).

## Combined table (2026-12-11)
- `out/runs_all_definitions.csv`, built by `scripts/combine_verdicts.py`: one row per run, 10,564 rows.
- Joins are lossless: the per-write totals equal the source files (AK 1,008 / 1,236 writes; Reddy fired 210 / 178 / 21 / 120; llmcontract 24 / 25 / 8).
- `ours_state` still uses the frozen S7 keyword list, without the "unwell" fix from the audit. Report both versions.
- Pending: the 2024 AK labels and the 2024 Reddy gate fires (replayed with TAU1_SEMANTICS=1).
- 2024 added (TAU1_SEMANTICS=1). AK airline: 744 writes (NOT_ALLOWED 152, CONDITIONAL 79, ERROR 2). Reddy: airline 744 writes / 112 fired; retail 2,018 / 119. Joins are lossless.
- Still to do: flag the 2024 runs that have replay write mismatches (Sonnet airline book_reservation 4; retail modify_items etc.), as a sensitivity column.
- S7 fix: `scripts/monitor_s7.py` with S7_FIX=1. Without the flag it reproduces every published verdict row (1,980 / 2,624 / 4,592). With the flag it removes exactly the audit's false S7 flags in successful runs (7/28, 12/27, 20/29), and changes no other column.
- Sonnet 4.5 2026 airline: the log header says claude-sonnet-4-5-20250514, temperature 0. The leaderboard submission.json says claude-sonnet-4-5-20250929 with extended thinking. Same timestamp (2026-02-24T09:40:24), and mean reward 72.0 = submission pass^1 72.0. We conclude the header is wrong and the data are the submitted run; sensitivity S-c excludes it.
- Cross-definition scope is 9,196 runs (no telecom), not 10,564.
- 2024 replay flags (column `replay_write_mismatch`): 61 of 1,980 runs have at least one write whose recorded output the τ² replay does not reproduce. GPT-4o: airline 0/200, retail 20/460. Sonnet 3.5: airline 2/400, retail 39/920. These runs are excluded in sensitivity S-b.

## Hugging Face check (2026-12-12)
- Searched about 25 keyword queries on the Hub. No dataset holds several definitions' verdicts on the same runs, or a policy state-space analysis.
- Closest datasets:
  - policy-violation-benchmark/VIOLA: injected violations, CUGA/AppWorld.
  - Gautam-R-Patil/agentdojo-verdict-audit: audit of a security benchmark's verdicts.
  - annon124816/tau_bench: Rollout Cards export, about grader choice for task success.
- New data:
  - AgentSuite/tau2-bench-trajectories: 30 models × 278 tasks, 1 trial each, run Aug 2025, τ² message format.
  - AgentSuite/tau-bench-trajectories: 30 models × 165 tasks.
  - Neither card states a licence: analyse and cite, do not redistribute. The τ² version still needs to be confirmed.
- Fourth formalisation: Symbolic Guardrails (arXiv 2604.15579). Repository hyn0027/agent-symbolic-guardrails, `experiments/mcp-server/src/dataset_domains/tau2/airlines/tools.py`: guarded tool implementations, e.g. `_is_eligible_for_cancellation`. The tool interface is changed: the agent must state the reason and whether the insurance covers it.
