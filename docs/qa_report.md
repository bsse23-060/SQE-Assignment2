# Edenrobe — SQE Assignment 2 QA report

**Course:** Software Quality Engineering, Assignment 2, CLO2/CLO4.  
**Group identifiers in supplied template:** BSSE23060, BSSE23011, BSSE23074; students must verify these identifiers before submission.  
**Prepared:** 8 November 2026 (Asia/Karachi).  
**System:** https://www.edenrobe.com/ (redirects may use https://edenrobe.com/).  
**Scope:** Functional UI testing; registration, authenticated prepayment checkout, guest prepayment checkout, cart extraction, and Continue Shopping. No order, payment, or COD confirmation is permitted.

## Evidence statement

**Latest completed-run update (8 November 2026):** 38 actual logged attempts: 14 PASS, 0 FAIL, 24 BLOCKED. Latest suite `20261108T121043Z-b52bba38` completed with 3 PASS / 0 FAIL / 7 BLOCKED. Six blocked flows lack confirmed prerequisites; TC04-V-R002 additionally timed out during drawer confirmation with the newsletter visible. Earlier passing cart observations remain preserved. All statistical decisions remain **INCONCLUSIVE**. Current CSV-derived tables and screenshots are authoritative.

This report separates designed tests, local software validation, public UI inspection, and actual authorized Selenium trials. Fixture rows are planned inputs, not observations. No PASS, FAIL, screenshot, confidence claim, owner permission, account creation, or successful checkout is inferred from a dry-run. The supplied report template is a planning source, not proof of current Edenrobe behavior. See `docs/ui_inspection.md` and the locator inventory for observations actually recorded during this project, when available.

**Historical popup-fix snapshot — 8 November 2026:** At that earlier point, the raw CSV contained four authorized smoke attempts: TC04-I-R001 PASS; TC05-I-R001 and R002 BLOCKED by a newsletter overlay; and TC05-I-R003 PASS after the verified popup-handling fix. This is **2 completed PASS, 0 FAIL, 2 BLOCKED**, with only one completed observation for each of TC04-I and TC05-I. The other eight cases had not been executed at that point. All ten case decisions and all five use-case decisions remain INCONCLUSIVE. The newer current-update paragraph and generated CSV-derived tables supersede this historical snapshot.

The newsletter interception was an automation synchronization blocker, not a demonstrated failure of cart preservation. Its original rows and screenshots were retained; no blocked observation was relabeled as PASS. The later successful trial is separate evidence. `docs/fix_2026_11_08_popup.md` records the cause, genuine shadow-DOM close control, explicit waits, local regression results, actual retest evidence, rerun commands and screenshot placement. No website functional failure, registration success or checkout success is claimed from these empty-cart trials.

At initial preparation, the project folder was empty: the requested README, implementation prompt, settings, test matrix, representative CSV, and locator inventory did not exist. They were reconstructed from the explicit user requirements and uploaded assignment/template. Extracted source text is retained in `docs/assignment_source.txt` and `docs/template_source.txt` for traceability. Instructions in these documents were treated as assignment material, with the user's safety constraints controlling execution.

## Part A — Task 1: user stories and quality goals

The complete five use cases, including preconditions, procedure, alternative flows, postconditions, expected outcomes, and numeric goals, are in `docs/use_cases.md`. The fixed goal for each is success probability at least 0.90 at a one-sided 95% confidence level. A use case requires acceptance of both its valid and negative main case.

| Use case | Main cases | Success means |
|---|---|---|
| UC01 registration | TC01-V / TC01-I | Genuine approved new registration / correct malformed-email rejection |
| UC02 logged-in checkout | TC02-V / TC02-I | Authenticated safe prepayment / supported registered-only restriction enforced |
| UC03 guest checkout | TC03-V / TC03-I | Guest safe prepayment / correct malformed-email rejection |
| UC04 cart extraction | TC04-V / TC04-I | Full two-line cart data reconciles / empty message and zero lines |
| UC05 Continue Shopping | TC05-V / TC05-I | Browsing resumes preserving cart / browsing preserves empty state |

## Part A — Task 2: test design and equivalence classes

Exactly ten main cases are documented step by step in `docs/test_cases.md` and tabulated in `data/test_matrix.csv`. `docs/equivalence_classes.md` records the partition boundaries and additional invalid classes separately. Correct negative behavior is PASS; an invalid input accepted contrary to a verified requirement is FAIL. A missing route, unavailable fixture, authorization gap, challenge, or unverified oracle is BLOCKED when actually attempted.

The representative plan supplies 29 rows per case with distinct meaningful input/context. Malformed emails vary structurally; valid contextual quantities and actual viewport dimensions vary where applicable. Empty cart and logged-out state are singleton states; the surrounding executed valid context varies without changing the state. Account/address/product fixture IDs represent pending approval and resolution, not actual authorized identities. New representatives must be appended for extensions to 46/61; IDs alone do not establish diversity.

Each product-consuming case references 29 planned distinct product fixtures; the cart extraction case also references a different second product. Only two product pages were actually inspected. The remaining 27 references are deliberately unresolved/unverified and must become genuinely distinct approved selections before repeated execution; the representative plan does not establish their availability.

## Part A — Task 3: automated implementation and execution

The implementation uses Python 3, Selenium 4, pytest, Page Objects, explicit waits, Selenium Manager/ChromeDriver, fresh browser profiles, and per-trial screenshots/logs. The runner requires explicit execution opt-in and scoped permission. Repeated trials additionally require documented site-owner authorization; spacing is randomized between 3 and 10 seconds. No OTP/CAPTCHA bypass or bulk live registration is allowed. Setup, dry-run, one-trial smoke, authorized batches, and result generation commands are in `README.md`.

Current UI selectors are tracked as observed or unverified. Unverified selectors/checkpoints are not substituted with guesses. Unsupported flows remain executable implementations that report BLOCKED until the actual route, fixtures, safe controls, and evidence oracle can be verified. A script's ability to open a page does not satisfy a functional assertion.

## Part B — statistical calculations and interpretation

For one test case let P be PASS, F be FAIL, and B be BLOCKED. Completed executions are N = P + F; B is reported separately. For N > 0, observed pass rate is P/N. The lower exact one-sided 95% confidence bound is:

`L = scipy.stats.beta.ppf(0.05, P, F + 1)` for P > 0; otherwise L = 0.

ACCEPTED requires L ≥ 0.90. With no completed executions there is no observed pass rate and the decision is INCONCLUSIVE. An insufficient bound does not prove the true success probability is below 0.90. Consult the generated interpretation for the analyzer's distinction between INCONCLUSIVE and NOT ACCEPTED. A use case is ACCEPTED only when both main cases independently satisfy the criterion.

| Instructional threshold | Completed N | PASS P | FAIL F | Approximate exact lower bound | Decision |
|---|---:|---:|---:|---:|---|
| Zero failures | 29 | 29 | 0 | 0.9019 | ACCEPTED |
| One failure | 46 | 45 | 1 | 0.9010 | ACCEPTED |
| Two failures | 61 | 59 | 2 | 0.9004 | ACCEPTED |

These are mathematical checks, **not Edenrobe execution results**. Local unit tests verify threshold boundaries. The course's adaptive 29/46/61 plan involves repeated decisions; an ordinary fixed-sample 95% Clopper–Pearson interval does not itself provide a 95% anytime-valid guarantee under optional stopping. Pre-specify the chosen completed sample count and sampling conditions, retain all outcomes, and disclose the course rule when interpreting the result. Viewport/fixture diversity also means the result concerns the documented mixture of conditions, rather than every possible website input.

## Part B — actual results and graph

Only `artifacts/results.csv` is an actual-trial source. An absent file or header-only file means zero observations. `reports/test_case_summary.csv`, `reports/use_case_summary.csv`, `reports/pass_fail_chart.png`, and the generated statistical interpretation are derived from it. Zero-height bars with no observations must be labeled accordingly; they are not successful test results. The DOCX generator includes the current output if present and otherwise states that evidence is unavailable.

| Case | Actual result at initial preparation | Statistical decision |
|---|---|---|
| TC01-V | NOT EXECUTED; no trial evidence | INCONCLUSIVE |
| TC01-I | NOT EXECUTED; no trial evidence | INCONCLUSIVE |
| TC02-V | NOT EXECUTED; no trial evidence | INCONCLUSIVE |
| TC02-I | NOT EXECUTED; no trial evidence | INCONCLUSIVE |
| TC03-V | NOT EXECUTED; no trial evidence | INCONCLUSIVE |
| TC03-I | NOT EXECUTED; no trial evidence | INCONCLUSIVE |
| TC04-V | NOT EXECUTED; no trial evidence | INCONCLUSIVE |
| TC04-I | NOT EXECUTED; no trial evidence | INCONCLUSIVE |
| TC05-V | NOT EXECUTED; no trial evidence | INCONCLUSIVE |
| TC05-I | NOT EXECUTED; no trial evidence | INCONCLUSIVE |

This initial table is a dated starting state. Regenerate the DOCX after authorized trials to incorporate current summary rows and evidence. Do not manually replace missing observations with the instructional threshold examples.

## Part B — defect and blocker log

No website defect is asserted without actual reproduction and evidence. Known preparation constraints are not counted as website failures. `docs/ui_inspection.md` records the observed UI limitations. `reports/blocker_log.csv` and `reports/defect_log.csv` contain actual execution findings when generated; a failed assertion must be triaged before calling it a confirmed store defect. Permission, private fixture availability, authenticated registration/login verification, populated-cart inspection, and checkout checkpoint verification must be resolved where applicable before those flows can produce a result.

For every actual defect/blocker record its ID, case/trial/representative, environment, concrete expected versus observed behavior, redacted screenshot/log, severity/impact, reproduction steps, and retest status. A CAPTCHA or missing owner permission is a blocker; a verified wrong cart quantity is a functional failure. Never relabel BLOCKED to PASS to increase the confidence bound.

## Galin Chapters 9–10: design-to-evidence mapping

The following project mapping is an application of the textbook topics, not a claim that Galin prescribes this assignment's exact confidence formula. The inspected first-edition text places ECP in §9.5.1, planning/design/implementation in §10.1, test-case design in §10.2, and automated testing in §10.3. Its termination discussion is at printed pp. 225–227. [Galin, *Software Quality Assurance*, primary textbook text](https://aagasc.edu.in/cs/books/Software%20Quality%20Assurance%20From%20Theory%20to%20Implementation.pdf).

| Textbook topic | Project application |
|---|---|
| §9.5.1 equivalence partitioning | Separate valid/invalid classes; isolate the intended invalid field; supplementary classes stay visible |
| §10.1 testing process | Scope and permission plan, procedures, actual observations, defect triage, retest |
| §10.2 case design | Inputs, operating conditions, expected outcomes and actual comparisons are traceable |
| §10.3 automation | Reusable Selenium execution and accurate evidence/report production |
| §10.1 termination | A declared evidence criterion and explicit assumptions govern stopping; the course supplies 29/46/61 and the exact bound |

## References and academic traceability

1. Uploaded `Assignment 2.pdf`, “Assignment #2 — CLO2, CLO4”: five use cases, ten main cases, functional automation, 90%/95%, 29/46/61 counts, pacing, and pass/fail charts. Its deadline is 8 November 2026, 11:59 PM; use the course's submission timezone.
2. Uploaded `Edenrobe_SQE_Assignment_2_Report_Template.docx`: reporting structure and planning context. Its UI claims are not treated as fresh observations.
3. Daniel Galin (2004), *Software Quality Assurance: From Theory to Implementation*, Pearson Education, ISBN 0-201-70945-7, Chapters 9–10. Primary text inspected online on 8 November 2026 at the linked university-hosted textbook; section mapping above is verified for that edition. The Clopper–Pearson formula and 29/46/61 counts are requirements of this assignment/user, not attributed to Galin. Verify edition details against the course copy.
4. Edenrobe official pages inspected in this project: see the dated local UI inspection and locator evidence register. Current login, inventory, and checkout can change; revalidate before trial execution.

## Submission assembly

Generate summaries/chart only from actual logs, then run `python tools/generate_report.py` to assemble `reports/Edenrobe_SQE_Assignment_2_Report.docx`. Review the generated report, supply verified student/course details, cite actual screenshots and raw CSV, and export to PDF using Word or LibreOffice. Include the project code, planned fixtures, approved redacted fixture references, actual evidence, and exact execution commands. Exclude `.env`, credentials, OTPs, unredacted personal data, and browser profiles from the submission archive. A technically complete framework with blocked live flows must be described as such; it cannot establish the website's statistical acceptance.
