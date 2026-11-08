# Statistical interpretation of actual execution evidence

Source: `artifacts/results.csv`. Planned fixture rows and dry runs are not observations.
Actual logged attempts: 38. Completed (PASS + FAIL): 14.
PASS: 14; FAIL: 0;
BLOCKED: 24, excluded from binomial counts. No outcomes have been inferred.

For each test, N = PASS + FAIL, observed rate = PASS / N, and the one-sided exact
95% Clopper–Pearson lower bound is L = beta.ppf(0.05, PASS, FAIL + 1).
L = 0 when PASS = 0; a zero completed sample has no observed pass rate.
ACCEPTED requires L >= 0.90. INCONCLUSIVE means fewer than 29 completed trials,
including no observations. Otherwise L < 0.90 is NOT ACCEPTED; that does not prove
the true success probability is below 90%.

| test_case | completed | passes | failures | blocked | observed_pass_rate | lower_bound_95 | decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TC01-V | 0 | 0 | 0 | 3 | N/A | 0.000000 | INCONCLUSIVE |
| TC01-I | 0 | 0 | 0 | 3 | N/A | 0.000000 | INCONCLUSIVE |
| TC02-V | 0 | 0 | 0 | 3 | N/A | 0.000000 | INCONCLUSIVE |
| TC02-I | 0 | 0 | 0 | 3 | N/A | 0.000000 | INCONCLUSIVE |
| TC03-V | 0 | 0 | 0 | 3 | N/A | 0.000000 | INCONCLUSIVE |
| TC03-I | 0 | 0 | 0 | 3 | N/A | 0.000000 | INCONCLUSIVE |
| TC04-V | 2 | 2 | 0 | 3 | 1.000000 | 0.223607 | INCONCLUSIVE |
| TC04-I | 4 | 4 | 0 | 0 | 1.000000 | 0.472871 | INCONCLUSIVE |
| TC05-V | 3 | 3 | 0 | 1 | 1.000000 | 0.368403 | INCONCLUSIVE |
| TC05-I | 5 | 5 | 0 | 2 | 1.000000 | 0.549280 | INCONCLUSIVE |

A use case is ACCEPTED only when its valid and negative main tests are both ACCEPTED.
There is no pooling of successes across tests.

| use_case | valid_decision | invalid_decision | decision |
| --- | --- | --- | --- |
| UC01 | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE |
| UC02 | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE |
| UC03 | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE |
| UC04 | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE |
| UC05 | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE |

The assignment's minimum examples are 29 PASS / 29 total (L = 0.901855),
45 PASS / 46 total (L = 0.900976), and 59 PASS / 61 total (L = 0.900365).
These are mathematical examples, not observed Edenrobe results.

Interpretation limits: exact binomial coverage assumes independent Bernoulli trials
with a stable underlying success probability and a prespecified sampling plan.
Distinct representatives broaden coverage but may differ in difficulty; results
describe the approved fixture distribution and environment, not every store input.
BLOCKED trials may be nonrandom, so acceptance of the completed subset must not be
generalized to blocked workflows or authorization contexts. A negative test PASS
means the particular invalid condition was correctly rejected, not a successful purchase.

The instructor's 29/46/61 rule is implemented through the exact bound, not by
substituting a high observed pass percentage. Repeatedly examining a fixed-sample
95% interval and extending until it passes (optional stopping) does not in general
preserve 95% coverage for the overall sequential procedure. Prespecify a fixed
authorized sample size before execution or describe the 29/46/61 classroom rule
as an educational stopping heuristic; do not claim a time-uniform guarantee.
Ten separate 95% statements also do not imply a simultaneous 95% guarantee for
all ten tests or all five use cases. Report each bound and its scope.

![Actual pass and fail counts](pass_fail_chart.png)

The blocker and defect CSVs contain actual logged rows only. A FAIL row records
an assertion discrepancy and requires triage before claiming a confirmed store defect.
