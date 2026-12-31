# Changes in version 1.1

1. **2024 airline coverage.** `psd_coverage_cancel.py`, `psd_coverage_flights.py` and `psd_coverage_other.py` documented `TAU1_SEMANTICS=1` but did not apply it. Fixed. `psd_cov_2024.csv` (9 cabins, 2 added cancellations), `psdf_cov_2024.csv` (5 cabins) and `psdo_cov_2024.csv` (19 paid-bag comparisons) are corrected. B1: 105 to 112.
2. **Two customer reasons** in `psd_cov_2026.csv` (GPT-5.2, task 44) said "not health-related" and were labelled as covered. C2: 127 to 125; C3: 172 to 174.
3. **Reasons by task instructions** now use the revised texts of tasks 7 and 29 for the six 2026 files that contain them (`cancel_reason_task_labels_2026.csv`). C2/C3: 72/227 to 115/184.
4. **Malformed item changes** (88) moved from `psdr_cov_*.csv` to `psdr_malformed.csv`. R3: 76 to 6; R2: 116 to 102.
5. New folder `rq5/`.

No table of RQ1 or RQ4 changes.
6. New folder `kit/`: 37 test cases for new checks.
7. New folder `external/`: test of the 32-state set on public checks that the study had not used (plan, scripts, verdicts).
8. `rq5/labelling/`: labels of 30 recorded calls by a colleague of the first author who was not one of the raters, with the key; `one_modify_per_order.py`: sensitivity to the sentence 'can only be called once per order'.
