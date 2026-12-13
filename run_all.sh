#!/usr/bin/env bash
# Driver for the replication package. Paths come from config.env (copy config.env.example).
#   ./run_all.sh smoke     check Table 1 and the RQ1 headline against the released results (seconds)
#   ./run_all.sh analysis  recompute every table, test and figure of the paper from the released result files
#                          into a fresh copy, results_rerun/ (a few minutes; requirements-analysis.txt)
#   ./run_all.sh replay    rebuild the per-run verdicts and the policy-space files from the run data and the
#                          formalisations' own code (hours; requirements-replay.txt and the repositories in config.env)
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}            # analysis interpreter
PYR=${PYR:-python3}          # interpreter of the tau2-bench environment (replay stage)
stage=${1:-smoke}
case "$stage" in
smoke)
  $PY tests/smoke_test.py results ;;
analysis)
  rm -rf results_rerun && cp -r results results_rerun
  R=results_rerun
  $PY scripts/rater_agreement.py $R $R/rater_form/rater_key.csv $R/rater_form/rater_R1.xlsx $R/rater_form/rater_R2.xlsx > $R/rater_agreement.txt
  for s in analysis_rq1_rq4 holm_c2_c4 sensitivity robustness_checks variants spearman_c5 coverage_summary_v2 concentration \
           baseline_sampling tway_arrays random_curve class_errors state_validity \
           common_clause_rq1 external_only_classes tau_baseline_strict; do
    echo "== $s"; $PY scripts/$s.py $R > $R/$s.log
  done
  $PY scripts/tables_c2_c4.py $R $R/table_s3_rows.tex > /dev/null
  $PY scripts/fig_rates_agreement.py $R $R/fig_rates_agreement.pdf
  $PY scripts/fig_space_baseline.py $R $R/fig_space_baseline.pdf
  $PY scripts/fig_rq1_split.py $R $R/fig_rq1_split.pdf > /dev/null
  $PY tests/smoke_test.py $R
  echo "Recomputed files are in $R; compare with results/ (for example: diff -r results $R)." ;;
replay)
  echo "This stage needs the run data and third-party repositories listed in config.env." >&2
  # 1. our earlier monitor (corrected keyword list; S-f with LIVE_STATE=1), per data set: see scripts/monitor_s7.py
  # 2. Reddy et al.'s gates, one call per data set and domain, for example:
  #    $PYR scripts/replay_reddy_gates.py <REDDY_REPO> <run dir> airline optimal results/reddy_airline_2026.csv
  # 3. The Agent Knew and llmcontract: scripts/run_agentknew_on.py, scripts/llmcontract_per_run.py
  # 4. join: $PY scripts/combine_verdicts.py results
  # 5. policy spaces (each a few minutes):
  $PYR -I scripts/psd_probe_cancel.py results/psd_cancel4.csv
  PSD_MORE_REASONS=1 $PYR -I scripts/psd_probe_cancel.py results/psd_cancel_reasons6.csv
  $PY -I scripts/c1_reachability.py results
  $PYR -I scripts/psd_probe_flights.py results/psd_flights.csv
  $PYR -I scripts/psd_probe_bags_booking.py results/psd_bags.csv results/psd_booking.csv
  $PYR -I scripts/psd_probe_retail.py results/psd_retail.csv
  $PYR scripts/psd_regions.py results/psd_regions.csv
  # 6. coverage of observed writes: ONLY=<data set> python scripts/psd_coverage_*.py (see each script), then
  $PY scripts/coverage_summary_v2.py results ;;
*) echo "usage: $0 smoke|analysis|replay" >&2; exit 2 ;;
esac
