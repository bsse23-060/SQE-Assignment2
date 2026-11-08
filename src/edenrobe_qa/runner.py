"""Safe default dry-run and opt-in Selenium execution with persistent evidence."""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import time
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from .config import ROOT, Blocked, Settings
from .evidence import Evidence, redact
from .fixtures import CASE_IDS, Trial, ensure_not_reused, execution_fixture_gate, load_trials

RESULT_COLUMNS = ["timestamp", "run_id", "trial_id", "test_case", "representative_id", "expected_result", "actual_result", "outcome", "duration_seconds", "screenshot_path", "log_path", "representative_fingerprint"]


def select_trials(trials: list[Trial], *, case: str | None, smoke: bool, limit: int, start_index: int = 1) -> list[Trial]:
    if limit < 1:
        raise ValueError("--limit must be positive")
    if start_index < 1:
        raise ValueError("--start-index must be positive (one-based per case)")
    selected = [t for t in trials if not case or t.test_case == case]
    counts: Counter = Counter()
    result = []
    for trial in selected:
        counts[trial.test_case] += 1
        if counts[trial.test_case] < start_index:
            continue
        if counts[trial.test_case] >= start_index + limit:
            continue
        result.append(trial)
        if smoke:
            break
    return result


def expected_results(path: Path = ROOT / "data/test_matrix.csv") -> dict[str, str]:
    if not path.exists():
        return {case: "See docs/test_cases.md for the specified UI assertion" for case in CASE_IDS}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {row.get("test_case", row.get("test_case_id", row.get("id", ""))): row.get("expected_result", row.get("expected_outcome", "See docs/test_cases.md")) for row in csv.DictReader(handle)}


def create_driver(settings: Settings):
    # Selenium Manager resolves the installed Chrome/driver versions; no bundled
    # driver, downloaded extension, user profile or stored session is reused.
    from selenium import webdriver
    options = webdriver.ChromeOptions()
    if settings.headless:
        options.add_argument("--headless=new")
    options.add_argument("--incognito")
    options.add_argument("--disable-notifications")
    options.add_argument("--window-size=1280,900")
    driver = webdriver.Chrome(options=options)
    driver.implicitly_wait(0)
    driver.set_page_load_timeout(60)
    return driver


def _secret_values(settings: Settings, trial: Trial) -> tuple[str, ...]:
    values = [trial.email]
    def collect(mapping: dict, parent: str = "") -> None:
        for name, value in mapping.items():
            if isinstance(value, dict):
                collect(value, name)
            elif isinstance(value, str) and (name.endswith("_env") or parent in {"fields", "registration_fields"}) and os.getenv(value):
                values.append(os.environ[value])
    for group in ("accounts", "addresses"):
        key = trial.account_fixture if group == "accounts" else trial.address_fixture
        fixture = settings.fixture_catalog.get(group, {}).get(key, {})
        collect(fixture)
    return tuple(x for x in values if x)


def append_result(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.exists() and path.stat().st_size > 0
    if existing:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            columns = next(csv.reader(handle), [])
        if columns != RESULT_COLUMNS:
            raise ValueError("Existing results header is incompatible; use a separate results CSV without overwriting evidence")
    with path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=RESULT_COLUMNS)
        if not existing:
            writer.writeheader()
        writer.writerow(row)


class ExecutionSession:
    """Serial execution; each trial owns a new browser and unique evidence folder."""
    def __init__(self, settings: Settings, trials: list[Trial], *, permission: bool, batch: bool):
        settings.enforce_permissions(explicit_permission=permission, count=len(trials), batch=batch)
        live_store = urlparse(settings.base_url).hostname in {"edenrobe.com", "www.edenrobe.com"}
        if (settings.environment.lower() == "live" or live_store) and sum(t.test_case == "TC01-V" for t in trials) > 1:
            raise Blocked("Bulk account registration is disabled on the live store; use an authorized staging environment")
        ensure_not_reused(trials, settings.results_path)
        self.settings, self.trials = settings, trials
        self.run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
        self.completed = 0
        self.batch, self.halted = batch, False
        self.expectations = expected_results()

    def run(self, trial: Trial) -> dict:
        if self.halted:
            raise Blocked("Batch stopped after a blocked trial; resolve the blocker before any further execution")
        if trial not in self.trials:
            raise ValueError("Trial was not included in the authorized plan")
        ensure_not_reused([trial], self.settings.results_path)
        if self.completed:
            # This randomized sleep is traffic pacing, never DOM synchronization.
            time.sleep(random.uniform(3.0, 10.0))
        started, timer = datetime.now(timezone.utc).isoformat(), time.perf_counter()
        driver = None
        directory = self.settings.evidence_dir / self.run_id / Evidence._label(trial.trial_id)
        evidence = Evidence(None, directory, _secret_values(self.settings, trial))
        outcome, actual, screenshot = "BLOCKED", "Trial did not reach its UI assertion", ""
        evidence.log(f"Starting {trial.test_case}; trial={trial.trial_id}; representative={trial.representative_id}; fingerprint={trial.representative_fingerprint}")
        evidence.log(f"Environment={self.settings.environment}; origin={self.settings.base_url}; fresh Chrome per trial")
        try:
            execution_fixture_gate(self.settings, trial)
            driver = create_driver(self.settings)
            evidence.driver = driver
            driver.set_window_size(trial.viewport_width, trial.viewport_height)
            evidence.log(f"Viewport={trial.viewport_width}x{trial.viewport_height}; browser={driver.capabilities.get('browserVersion', 'unknown')}")
            from .pages import run_case
            actual = run_case(driver, self.settings, trial, evidence)
            if not isinstance(actual, str) or not actual.strip():
                raise Blocked("Page Object returned no actual observation")
            outcome = "PASS"
        except Blocked as exc:
            actual = f"BLOCKED: {exc}"
        except AssertionError as exc:
            outcome, actual = "FAIL", f"UI assertion failed: {exc}"
        except Exception as exc:
            # Browser/network/automation problems do not demonstrate a website
            # failure. They remain blockers requiring investigation.
            actual = f"BLOCKED: {type(exc).__name__}: {exc}"
        finally:
            evidence.log(f"Outcome={outcome}; {actual}")
            try:
                screenshot = evidence.screenshot(outcome.lower())
            except Exception as exc:
                evidence.log(f"Screenshot unavailable: {type(exc).__name__}")
                if outcome in {"PASS", "FAIL"}:
                    outcome, actual = "BLOCKED", f"UI observation was {outcome} ({actual}), but required screenshot could not be captured"
            if driver is not None:
                try:
                    driver.quit()
                except Exception as exc:
                    evidence.log(f"Browser cleanup issue: {type(exc).__name__}")
            evidence.log(f"Final recorded outcome={outcome}; {actual}")
            row = dict(timestamp=started, run_id=self.run_id, trial_id=trial.trial_id, test_case=trial.test_case,
                       representative_id=trial.representative_id,
                       expected_result=self.expectations.get(trial.test_case, "See docs/test_cases.md"),
                       actual_result=redact(actual, evidence.secrets), outcome=outcome,
                       duration_seconds=f"{time.perf_counter()-timer:.3f}", screenshot_path=screenshot,
                       log_path=str(evidence.log_path), representative_fingerprint=trial.representative_fingerprint)
            append_result(self.settings.results_path, row)
            self.completed += 1
            self.halted = self.batch and outcome == "BLOCKED"
        return row


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    action = p.add_mutually_exclusive_group()
    action.add_argument("--dry-run", action="store_true", help="Validate fixture plans locally; no browser or execution results")
    action.add_argument("--execute", action="store_true", help="Attempt real UI trials under configured permissions")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--smoke", action="store_true", help="One trial only")
    mode.add_argument("--batch", action="store_true", help="Explicit opt-in to repeated trials")
    p.add_argument("--permission", action="store_true", help="Confirm authorization for the selected scope")
    p.add_argument("--case", choices=CASE_IDS)
    p.add_argument("--limit", type=int, default=29, help="Maximum selected rows per case; never manufactures extra rows")
    p.add_argument("--start-index", type=int, default=1, help="One-based per-case row index, e.g.30 to extend an already attempted29")
    p.add_argument("--data", type=Path, default=ROOT / "data/representative_29_runs.csv")
    p.add_argument("--settings", type=Path)
    p.add_argument("--locators", type=Path)
    return p


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        settings = Settings.load(args.settings)
        if args.locators:
            settings.locators_path = args.locators
        trials = load_trials(args.data)
        selected = select_trials(trials, case=args.case, smoke=args.smoke, limit=args.limit, start_index=args.start_index)
        if not args.execute:
            print(json.dumps({"mode": "DRY_RUN", "browser_started": False, "results_written": False,
                              "fixture_rows": len(trials), "selected_rows": len(selected),
                              "per_case": dict(Counter(t.test_case for t in trials)),
                              "fixture_status": dict(Counter(t.fixture_status for t in trials)),
                              "note": "Fixture syntax and representative uniqueness validated. Approval, current stock, UI selectors, and workflow behavior remain separate execution prerequisites."}, indent=2))
            return 0
        if not args.smoke and not args.batch:
            raise Blocked("Choose --smoke for one trial or --batch for documented repeated execution")
        session = ExecutionSession(settings, selected, permission=args.permission, batch=args.batch)
        counts = Counter()
        for trial in selected:
            result = session.run(trial)
            counts[result["outcome"]] += 1
            print(f"{trial.trial_id} {trial.test_case}: {result['outcome']} ({result['actual_result']})")
            if session.halted:
                print("Batch stopped at first BLOCKED trial; remaining planned rows were not executed or logged")
                break
        print(json.dumps({"run_id": session.run_id, "outcomes": dict(counts), "results": str(settings.results_path)}))
        return 1 if counts["FAIL"] else (2 if counts["BLOCKED"] else 0)
    except (Blocked, ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"PRE-FLIGHT BLOCKED (no trial results fabricated): {redact(exc)}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

