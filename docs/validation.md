# Local validation record — 8 November 2026

Environment: Windows, Python 3.14.6, Selenium 4.52.0, pytest 9.2.0, installed Chrome with Selenium Manager resolving ChromeDriver 156.0.8078.80. The exact installed dependency versions are in `requirements-lock.txt`.

| Command / activity | Actual result | Scope |
|---|---|---|
| `.venv\Scripts\python.exe -m pytest -q` | 83 PASS, 10 SKIPPED; 3.06 seconds | Local unit checks; all ten live cases skipped by default |
| `python -m edenrobe_qa.runner --dry-run` | 290 rows; 29 per case; 232 pending approval, 58 ready public-context plans | Syntax/class/consumed-representative validation; no browser and no result rows |
| `python -m edenrobe_qa.runner --dry-run --smoke --case TC04-I` | One selected planned row | No website trial |
| `python -m edenrobe_qa.runner --dry-run --case TC04-I --start-index 2 --limit 28` | 28 selected planned rows | Offset avoids previously used representative when extending a plan |
| `python -m compileall -q src tools tests` | Completed without errors | Python compilation |
| `python -m pip check` | No broken requirements found | Installed dependency consistency |
| Statistics analysis | Generated ten-test/five-UC summaries, graph, logs and manifest from header-only raw CSV | Zero actual attempts; all decisions INCONCLUSIVE |
| Public UI discovery | Eight saved public page records, screenshots and DOM | Read-only discovery, explicitly excluded from trial statistics |

The unit checks cover exact threshold boundaries and nearby failures, BLOCKED exclusion, use-case conjunction, empty data, malformed/duplicate CSV observations, representative reuse/fingerprints, fixture classes, smoke/extension selection, per-trial browser creation, permission gates, registration context, contact redaction, final-order click refusal, email-rejection oracles, and cart comparisons. Mocked outcomes and screenshots live only in pytest temporary directories and are not Edenrobe observations.

The final report and submission archive are generated from the current source and evidence. Re-run validation after changing code, selectors or approved fixtures. This record establishes local software validation, not website success or statistical acceptance.

## Later popup fix and verification — 8 November 2026

The table above is the initial historical validation record. After actual smoke execution, a newsletter modal was found to intercept Continue Shopping. The issue, retained observations, fix, rerun commands and screenshot locations are documented in `docs/fix_2026_11_08_popup.md`.

The fixed implementation closes the inspected newsletter through its genuine shadow-DOM Close modal control, waits explicitly for dismissal, and retries ordinary Selenium clicks when a late overlay or rerender prevents interaction. It does not force clicks, remove DOM, or bypass verification.

| Later command / activity | Actual result | Scope |
|---|---|---|
| Full local pytest run with `SQE_LOCAL_BROWSER_TESTS=1` | 90 PASS, 10 SKIPPED; 11.16 seconds | 85 unit checks and five synthetic data-URL Chrome checks passed; live cases skipped |
| Ordinary unit-run coverage | 85 unit checks, with five optional browser checks skipped unless enabled | No website observation is produced by those local fixtures |
| Dry-run fixture validation | 290 planned rows valid | No browser/trial result produced |
| Authorized live TC05-I-R003 | PASS; pytest reported 1 passed in 21.60 seconds | Newsletter dismissed; empty cart → browsing → returned empty cart actually verified |
| Current cumulative raw results | 4 attempts: 2 PASS, 0 FAIL, 2 BLOCKED | TC04-I has one completed PASS; TC05-I has one completed PASS; all statistical decisions remain INCONCLUSIVE |

Live retest evidence is in `artifacts/evidence/20261108T104559Z-df65febe/TC05-I-R003/`. The earlier TC05-I-R001/R002 blocked records and screenshots remain unchanged. The eight other main cases retain their separate approval/fixture/UI-verification prerequisites.

## Latest cart and smoke-scope fixes — 8 November 2026

All earlier counts above are historical snapshots. Current raw CSV and generated statistical artifacts are authoritative.

- Full local regression with optional local Chrome checks enabled: **128 passed, 10 live cases skipped**, in 19.37 seconds. The checks include single-smoke scope validation, duplicate/repeated-case refusal, preservation of the 29-trial batch authorization guard, cart drawer confirmation, SKU-aware title comparisons, explicit derived-price provenance, and quantity-preserving/contact-masking screenshots.
- Genuine TC04-V-FIX-001: PASS, 44.06 seconds.
- Genuine TC05-V-FIX-001: PASS, 41.38 seconds.
- Full wrapper verification: 3 PASS / 7 BLOCKED; the late-popup TC04-V timeout remains recorded.
- Corrected follow-up TC04-V-FIX-002: PASS, 42.50 seconds, with the actual late newsletter close logged.
- All ten real-case output snapshots were saved by the wrapper; no output capture errors occurred. Missing identity/contact flows had no fabricated store screenshots.
- Latest actual observations cover four passing cart/Continue Shopping cases and six blocked account/checkout-related cases. All statistical decisions remain INCONCLUSIVE.

The wrapper now strictly permits one `--smoke` trial per distinct main case and uses the existing execution opt-ins. It rejects `--limit 29`, `--batch`, duplicate cases and expanded case lists. Statistical repeated execution retains the separate documented owner-permission check. The user confirmed that account/contact data is unavailable and requested those flows remain blocked.
