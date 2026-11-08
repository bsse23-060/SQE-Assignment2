# Run all ten cases and save output images

`tools/run_all_tests.py` attempts **one unused representative per each of the ten main cases**. It selects the next unused trial automatically, including skipping previously BLOCKED representatives. Each case runs through the existing pytest/Selenium implementation in a separate process; case-specific blockers do not stop the remaining cases. Existing result rows and evidence are preserved.

From Windows PowerShell:

```powershell
Set-Location 'C:\Users\saram\Desktop\Github projects\SQE A2'

# Preview the ten chosen representatives: no browser, execution, or results.
.\.venv\Scripts\python.exe tools\run_all_tests.py --dry-run

# Execute only after the complete suite scope is authorized and configured.
.\.venv\Scripts\python.exe tools\run_all_tests.py --execute --permission
```

The optional PowerShell launcher forwards the same arguments:

```powershell
.\run_all_tests.ps1 --dry-run
.\run_all_tests.ps1 --execute --permission
```

If Windows blocks `.ps1` scripts, use the Python commands above directly; they work without changing PowerShell's execution policy.

This script performs one smoke trial per distinct case. Private `config/settings.env` needs `ALLOW_LIVE_EXECUTION=true` and `TERMS_REVIEWED=true`, plus the explicit command-line `--execute --permission`. It does not require a repeated-batch approval file for this bounded smoke walkthrough. Account creation/contact entry retain their per-action opt-ins and approved fixture requirements. There is no automatic change to those settings.

The wrapper rejects `--batch`, `--limit 29`, duplicate cases, and repeated cases within one invocation. Use the normal runner's `--batch` mode for statistical 29/46/61 execution; that mode still requires `ALLOW_REPEATED_TRIALS=true` and genuine documented `SITE_OWNER_PERMISSION`. Do not automate smoke-wrapper loops as a substitute for obtaining repeated-testing permission.

The user has confirmed that authorized accounts and synthetic contact/address fixtures are unavailable. Their six unavailable flows are recorded in the fixture catalog's `blocked_cases` map. Leave those cases BLOCKED. The four cart/Continue Shopping cases have usable public fixtures and verified controls. Only unused R002 inputs for TC04-V and TC05-V were adjusted to the observed quantity-1 products; previous attempted rows and evidence were preserved.

Each trial still starts in its own fresh browser. The script waits a randomized 3–10 seconds between case invocations. Run serially; do not run another executor against the same results CSV concurrently. A wrapper lock refuses another concurrent all-tests script. If an interrupted process leaves `.all_tests.lock`, remove it only after confirming that its recorded PID no longer runs.

## Files saved

```text
artifacts/all_tests/<suite_id>/
    suite_summary.csv
    suite_summary.json
    TC01-V/
        command.json
        pytest_output.txt
        pytest_output.png
        pytest_output_02.png       (only when output needs more pages)
        browser/
            pass.png              (or fail.png / blocked.png, when captured)
            execution.log
    ...one directory for each of the ten main cases...
    TC05-I/
        pytest_output.txt
        pytest_output.png
        browser/
            empty_before_continue.png
            browsing_after_empty_continue.png
            pass.png
            execution.log
```

`pytest_output.txt` contains the actual captured stdout/stderr after redaction. `pytest_output.png` is a **clearly labeled rendered snapshot of that saved text**, using a local Chrome page; it is not a photograph of the desktop terminal. Long output is paginated so it is not silently clipped. When no unused representative exists, an explicit NOT EXECUTED note is saved instead of inventing pytest observations.

Files inside `browser/` are copies of **actual Selenium UI screenshots** from the trial's original evidence directory. A fixture blocker before Chrome starts has no website screenshot; its captured pytest output still explains the blocker. Renderer/copy errors are recorded separately and never change the underlying website verdict.

The wrapper derives PASS/FAIL/BLOCKED from newly appended matching rows in `artifacts/results.csv`, not from pytest's exit code alone. Pytest can return success while displaying a recorded BLOCKED case as SKIPPED. If no raw observation is produced, the wrapper summary says NOT EXECUTED and retains the actual process output. It never adds a fake website result row for that situation. All ten cases appear in the wrapper summary, even when a case cannot run.

## Documentation

For each case in Part A Task 3, include its `pytest_output.png` alongside the appropriate `browser/` image(s), trial ID, representative ID, and actual verdict. For Continue Shopping, use before/browsing/after images. Keep the text log and original raw CSV with the submission. Review redaction before sharing. Existing fixture/authentication/checkout blockers remain valid blockers until resolved; this launcher cannot make unavailable flows pass.

Exit codes: 0 = all ten have actual PASS observations and output capture succeeded; 1 = a failure, subprocess error, or capture problem; 2 = permission/preflight unavailable, a BLOCKED case, or an unexecuted case. Dry-run success also returns 0, explicitly without any website observations.
