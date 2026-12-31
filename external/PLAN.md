# Outside test of the 32-state set: plan, written before any code of the three checks was downloaded

Checks: panyam/chakra (Cedar rules, tau2 airline), yzhao062/agent-risk (E3 airline harm checker), gowshik29/Gaurdbench (gate for tau2 airline).
Seen before this plan: search-result excerpts only. One excerpt says that chakra's rules allowed every insured booking to be cancelled and that a fix was proposed. That error (class C3) is not counted as a blind find.

1. **Selection.** All three are reported, including any that has no airline rules or cannot be run, with the reason. Newest commit on the default branch at download. Code is run unchanged; an adapter only passes the state. If an input is missing, the choice most favourable to the check is made and noted.
2. **Full space.** Every airline state of the reference rules (cancellation, flight change without F1, baggage, booking), built as in kit/build_cases.py. Retail is out of scope.
3. **Error.** A pair (direction, condition) per clause and check. Too lenient: the check allows a forbidden state; the condition is a violated condition, counted from states in which it is the only violated one. Too strict: the check blocks a permitted state; the condition is the only ground that permits it, or "any" if several do. A clause for which the check has no rule at all is listed as a gap, not as an error, and gaps are counted separately.
4. **Primary measure.** Share of the errors and gaps found in the full space that the airline part of the 32 states also shows (at least one wrong verdict on a state with that direction and condition). Success: at least 80% over all checks that run. Baseline: 2,000 random sets with the same number of states per clause; the set should lie above their 95th percentile.
5. **Secondary.** Errors shown by the histories H03 and the added state A01, reported apart. Number of wrong states per check.
6. **Reporting.** All results are reported, whatever they are. Verdict classes that raters judged ambiguous are left out. New kinds of error are described with the policy sentence and are marked as not rated by the three raters.
