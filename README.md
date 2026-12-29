# Edenrobe — SQE Assignment 2

**[Open the statistical QA browser demo](https://bsse23-060.github.io/SQE-Assignment2/)** · Explore hypothetical PASS/FAIL/BLOCKED counts with the same one-sided Clopper–Pearson acceptance rule. The static calculator does not run tests against any website and never fabricates observed evidence. Source in `site/`; verify with `node --test site/model.test.mjs`. The Python runner remains separately permission-gated. Config loading now keeps per-file permissions isolated and rejects non-finite wait values; prior coursework evidence remains unaltered.


Python 3 / Selenium 4 / pytest / Page Object Model / pandas / SciPy / Matplotlib.

**Latest completed-run update (8 November 2026):** 38 actual logged attempts: 14 PASS, 0 FAIL, 24 BLOCKED. Latest suite `20261108T121043Z-b52bba38` completed with 3 PASS / 0 FAIL / 7 BLOCKED. Six blocked flows lack confirmed prerequisites; TC04-V-R002 additionally timed out during drawer confirmation with the newsletter visible. Earlier passing cart observations remain preserved. All statistical decisions remain **INCONCLUSIVE**. Current CSV-derived tables and screenshots are authoritative.

The original project folder was empty; the requested existing README, implementation prompt, settings, matrix, representative CSV, and locator files were absent. This project implements the explicit request and retains the extracted assignment/template text. The user's malformed-email TC03-I takes precedence over the template's missing-email example. Exactly ten main cases are implemented; supplementary invalid classes are documentation only.

## Setup in Windows PowerShell

```powershell
Set-Location 'C:\Users\saram\Desktop\Github projects\SQE A2'
py -m venv .venv
$python = Join-Path (Get-Location) '.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
& $python -m pip install -e .
```

Chrome must be installed. Selenium Manager resolves ChromeDriver on first browser use; internet access may be needed. No driver binary or personal browser profile is bundled. Python 3.11+ is supported; the local validation environment used Python 3.14.6. `requirements-lock.txt` records the installed environment; it is specific to that Python/platform. The commands use the virtual-environment executable directly and do not require activation or execution-policy changes.

## Safe local validation

```powershell
& $python -m pytest -q
& $python -m edenrobe_qa.runner --dry-run
& $python -m edenrobe_qa.runner --dry-run --smoke --case TC04-I
```

With no execution flags, pytest skips all ten live cases. Dry-run validates CSV structure, the ten case IDs, malformed versus valid email classes, two distinct cart fixture references, usable desktop viewport sizes, and uniqueness of data/context actually consumed by each test. It never creates a browser or execution result. Pending identity/address fixtures are permitted as **plans**, and are rejected at execution until approved and resolved.

`data/representative_29_runs.csv` has 290 planned rows, 29 per main case. Product-consuming cases reference 29 distinct planned products; only product-01 and product-02 have public DOM evidence, and the other 27 require real approved selections. Every row varies consumed input or actual viewport context. Empty cart/logged-out states cannot have different values themselves: valid context varies while the expected state is preserved. Do not claim that viewport diversity means 29 different empty-cart values. Product examples have only the preselected 100ml size verified; sizes and quantities must not be invented to achieve diversity. Quantities 2/3 in planned rows still require actual UI verification and configuration before execution.

## Inspect and resolve blockers

Read [the inspection record](docs/ui_inspection.md), [preparation blockers](docs/preparation_blockers.csv), and `config/locators.example.json`. Read-only discovery screenshots/DOM are in `docs/ui_inspection/`; they are **not trial evidence**.

```powershell
# Optional, explicit read-only reinspection; no form fills or cart actions:
& $python tools/inspect_public_ui.py --inspect-public-ui --only cart
Copy-Item config/settings.example.env config/settings.env
Copy-Item config/fixtures.example.json config/fixtures.json
Copy-Item config/locators.example.json config/locators.json
```

Point `FIXTURES_PATH` and `LOCATORS_PATH` in `config/settings.env` at the local copies. Do not regenerate the example inventory over your reviewed private configuration. Public selectors have local DOM/screenshot provenance. Populated-cart selectors and the quantity-1 drawer confirmation are now verified. Registration, authenticated-identity, registered-checkout, and checkout checkpoints remain unverified and stop with BLOCKED before contact submissions. A verified email sign-in gate alone does not prove new registration or a registered-only checkout restriction.

For each unavailable flow, inspect it using an approved test fixture and record actual selector provenance. Set `verified=true` only after matching the current DOM; add `safe_navigation=true` only for reviewed controls that cannot submit an order. Set `checkout_reviewed_safe=true` only after identifying the prepayment checkpoint and final-order boundary. `registration_supported`, `auth_mode`, and checkout stage settings describe observed behavior, not a way to override unknowns. `auth_mode=manual` allows legitimate manual login in a visible browser while waiting for the verified identity; no code requests or enters OTPs. Password mode is available only if a real approved environment exposes that workflow. CAPTCHA and other challenges remain blockers.

Resolve planned account/address IDs to authorized synthetic fixtures. Account secrets and contact values are referenced through environment-variable names; never put private values in committed CSV/config. Address `fields` maps verified checkout locator keys to environment-variable names. Registration `registration_fields` does the same. Negative registration also needs valid contextual fields and authorization, because a faulty site might accept invalid input. Replace reserved valid-email placeholders before execution; the gate rejects `.invalid`, `.test`, and example domains for real valid-contact submissions. Use staging whenever possible.

## One real smoke trial, after authorization

Review the site terms and your permitted scope. Set `ALLOW_LIVE_EXECUTION=true` and `TERMS_REVIEWED=true` in your private settings **only when true**. Leave repeated/account/contact submission opt-ins disabled for an empty-cart smoke trial.

```powershell
& $python -m edenrobe_qa.runner --execute --permission --smoke --case TC04-I
# Equivalent pytest entry point (choose one; do not replay a used row):
# & $python -m pytest tests/e2e -q --execute --permission --smoke --case TC04-I
```

The runner opens one fresh Chrome session, applies that representative's viewport, checks the visible empty message, count zero, and empty-only cart content, then captures a redacted screenshot and log. This smoke trial becomes an actual raw CSV observation. To run a later smoke, choose a genuinely unused representative, for example `--start-index 2`. Reusing a trial ID, representative ID, or consumed-data fingerprint is refused, including previously blocked attempts. Do not delete unfavorable rows to enable replay; append a new approved representative and retain the history.

Exit codes: 0 = local validation or all selected trials PASS; 1 = at least one FAIL; 2 = blocked/preflight unavailable. A real preflight stop before a trial creates no result; a started trial that encounters an unavailable prerequisite is recorded BLOCKED. Screenshot failure makes a completed claim BLOCKED. Infrastructure problems are not asserted as website defects. Batches halt on the first blocker, leaving remaining planned rows unexecuted.

## Run every main case and capture its output

Use `tools/run_all_tests.py` for one unused representative per each of the ten distinct cases, or the `run_all_tests.ps1` launcher. It captures actual pytest text, renders clearly labeled PNG views of that text, and collects actual browser screenshots in `artifacts/all_tests/<suite_id>/`. This is a bounded smoke walkthrough requiring the existing single-trial opt-ins. Statistical repeated batches retain their separate owner-permission checks. Case-specific blockers are retained while later cases are considered. See [the complete guide](docs/run_all_tests.md).

```powershell
& $python tools/run_all_tests.py --dry-run
& $python tools/run_all_tests.py --execute --permission
```

## Approved repeated execution

Obtain documented site-owner permission covering the actual target, actions, accounts, volume, and dates. Set `SITE_OWNER_PERMISSION` to the approval record's path and `ALLOW_REPEATED_TRIALS=true`; the software checks presence, not the authenticity or legal scope of permission. Provide reviewed selectors and approved fixtures. Account/contact flows need their separate per-action opt-ins. Bulk registration on the public Edenrobe host is disabled; use owner-authorized staging.

```powershell
# Example: one approved case, up to its first 29 unused planned representatives.
& $python -m edenrobe_qa.runner --execute --permission --batch --case TC04-I --limit 29

# Run all ten ONLY when the entire scope is approved and every prerequisite verified:
# & $python -m edenrobe_qa.runner --execute --permission --batch --limit 29
```

Omit already attempted rows. If a smoke used row1, run the remaining 28 with `--start-index 2 --limit 28`. The runner waits a randomized 3–10 seconds between actual trials within a session. Start a fresh session only after at least the same spacing. Every trial uses a new browser profile; none reuses cookies or stored login state. Explicit WebDriverWait handles UI synchronization; the sole randomized sleep is traffic pacing. Run serially; do not use pytest-xdist or two executors writing the same CSV concurrently.

Pre-specify a completed sample size and sampling conditions. For the assignment's extension examples, first build a larger **plan**, resolve its new fixtures, and execute only appended representatives:

```powershell
& $python tools/build_representatives.py --count 46 --output data/representative_46_runs.csv
& $python -m edenrobe_qa.runner --dry-run --data data/representative_46_runs.csv
# Only after approval and fixture resolution; assumes indices1..29 already attempted:
& $python -m edenrobe_qa.runner --execute --permission --batch --case TC04-I --data data/representative_46_runs.csv --start-index 30 --limit 17

& $python tools/build_representatives.py --count 61 --output data/representative_61_runs.csv
# Assumes indices1..46 already attempted; inspect/approve new rows first:
& $python -m edenrobe_qa.runner --execute --permission --batch --case TC04-I --data data/representative_61_runs.csv --start-index 47 --limit 15
```

The generator recreates the earlier planned IDs, so do not replay them or overwrite an edited approved fixture CSV. Blocked rows do not contribute to completed N: add new distinct approved representatives as needed rather than silently replacing blocked inputs. Never execute repetitions merely to obtain a favorable result or hide failures. The course's adaptive 29/46/61 decisions require the optional-stopping caveat in the report; fixed-sample Clopper–Pearson bounds do not establish an anytime-valid 95% claim.

## Analysis, charts, and final report

```powershell
& $python -m edenrobe_qa.analyze --results artifacts/results.csv --output reports
& $python tools/generate_report.py
```

The raw log fields include UTC timestamp, run/trial IDs, case, representative identifier/fingerprint, expected/actual result, PASS/FAIL/BLOCKED, duration, screenshot, and log path. No synthetic outcomes are generated. `artifacts/evidence/<run>/<trial>/` holds logs, screenshots, and cart snapshots. Keep those files with the CSV; redaction masks contact values and configured secrets. Review redaction before sharing.

Outputs are `test_case_summary.csv`, `use_case_summary.csv`, `pass_fail_chart.png`, `blocker_log.csv`, `defect_log.csv`, `statistical_interpretation.md`, and a raw-CSV SHA256 manifest. Failure observations require triage before calling them confirmed store defects. The separate preparation-blocker register records unverified steps and permission gaps, without inventing actual BLOCKED trials.

For each case, completed N=PASS+FAIL; BLOCKED is separate. The lower bound is `beta.ppf(0.05, passes, failures+1)` when passes>0, else0. ACCEPTED requires lower≥.90; insufficient completed data is INCONCLUSIVE; at least29 completed with an insufficient bound is NOT ACCEPTED. Mathematical boundary checks are 29/29,45/46,59/61. UC acceptance requires **both** V and I accepted. These are per-case intervals, not simultaneous 95% assurance for all ten cases, and exclusion of blockers limits the claim to executable conditions.

The report generator reuses the supplied template's styles/page properties and assembles all five stories, ECP tables, ten detailed procedures, current results, public inspection evidence, blockers, and graph into `reports/Edenrobe_SQE_Assignment_2_Report.docx`. Its actual-outcome section supersedes the dated initial table. After genuine trials, regenerate it, verify group identifiers/course details, review every actual evidence reference, and export to PDF in Word/LibreOffice if required. The limited smoke evidence does not fulfill the assignment's repeated-live-execution evidence requirement.

The recorded local validation is in `docs/validation.md`. After the popup fix, 90 local checks passed with optional data-URL browser regression enabled: 85 unit checks plus five local Chrome checks; ten live cases were skipped in that local run. Ordinary runs skip those five browser checks unless `SQE_LOCAL_BROWSER_TESTS=1`. To package the current source, plans, report and evidence after review:

```powershell
& $python tools/package_submission.py
```

The ZIP is written to `dist/Edenrobe_SQE_Assignment_2.zip`. Private settings/fixture copies and `.venv` are excluded. Review any real evidence for personal information before sharing.

## Project map and academic basis

| Path | Purpose |
|---|---|
| `src/edenrobe_qa/pages.py` | Catalog, Product, Account, Cart and Checkout Page Objects; ten case dispatches; safe click barrier |
| `runner.py`, `fixtures.py`, `config.py`, `evidence.py` in that package | Permission-gated execution, data integrity, fresh sessions, redacted evidence |
| `statistics.py`, `analyze.py` | Exact bounds, per-case/UC decisions, pandas summaries, Matplotlib chart |
| `tests/e2e/` | Ten pytest main cases; disabled by default |
| `tests/unit/` | Statistical thresholds, safety gates, data integrity, UI oracles and reporting checks |
| `docs/use_cases.md`, `test_cases.md`, `equivalence_classes.md` | Part A design and additional invalid classes |
| `docs/qa_report.md`, `reports/` | Part B narrative and current generated report |

The verified mapping to Daniel Galin Chapters 9–10 covers equivalence partitions (§9.5.1), testing process/case design (§10.1–10.2), automation (§10.3), evidence and termination. The report cites the university-hosted primary textbook text inspected for the 2004 edition; verify the edition against your course copy. The assignment supplies the exact statistical rule; it is not attributed to Galin. Official technical references: [Selenium waits](https://www.selenium.dev/documentation/webdriver/waits/), [Selenium Manager](https://www.selenium.dev/documentation/selenium_manager/), and [SciPy beta](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.beta.html). Site sources and their limitations are in the inspection record.

Never click Place Order, Pay, final confirmation or COD controls. Never bypass verification, create bulk live accounts, submit real personal/payment data, or infer PASS from navigation or HTTP200.


The static calculator clears its previous verdict immediately when counts are edited, rejects invalid counts with an explicit error, and provides boundary-value and browser regression tests. No live retail execution or changes to observed evidence are involved.

The demo also shows how much of a hypothetical sample actually completed and what the pass rate across *all* attempts could have been if blockers had resolved. Try **29 passes + 71 blocked**: the fixed-sample rule accepts 29/29 completed, yet only 29% of attempts completed. The all-attempt pass rate could range from 29% to 100%. These extremes are sensitivity scenarios, not a confidence interval or certification of untested behavior; the original evidence is unchanged.

The static calculator includes a planning-only estimate of the minimum number of additional consecutive hypothetical PASS observations needed to meet the fixed-sample lower-bound criterion (assuming no further failures or blockers and respecting the 1,000-count limit). It does not prescribe adaptive stopping or modify any original trial records. The browser regression checks stale values, invalid counts, and planning limits.
