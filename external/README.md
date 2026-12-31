# Test on checks that the study had not used

`PLAN.md` was written before any code of these checks was downloaded; `FROZEN.txt` holds its hash.

| Check | Commit | Result on 306 airline states (212 forbidden) |
|---|---|---|
| [yzhao062/agent-risk](https://github.com/yzhao062/agent-risk) | 74ce18f | 5 too lenient, 0 too strict |
| [panyam/chakra](https://github.com/panyam/chakra), per-call Cedar rules | 19233c1 | 28 too lenient, 0 too strict |
| [gowshik29/Gaurdbench](https://github.com/gowshik29/Gaurdbench) | c78ce34 | not applicable: approval gate without airline rules |

The 24 airline states of the test set reveal 5 of the 6 errors (random sets of the same size: 2.1 on average, 95th percentile 4). Some of these errors are documented choices of the authors; see supplementary Section B10.

```
python build_full.py <tau2-bench>             # all states, to /tmp/full_airline.json
python run_checks.py <agent-risk> <copy of chakra>   # verdicts.csv; needs Go; adds and removes one test file in the copy
python score.py                               # result.txt: the planned measures
python fig_outside.py fig_outside.pdf           # Figure 7 of the paper; run observed.py first
python observed.py                            # observed.txt: precision and recall on observed writes, not in the plan
```

The checks' code is not included. Clone it from the repositories at the commits above.
