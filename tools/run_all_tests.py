"""Run one unused representative per main case and capture each test's output.

Default is dry-run: no browser, child process, result or screenshot is created.
Real execution requires the existing explicit single-trial permissions. Each
case is a separate pytest invocation, so a case-specific blocker does not hide
the remaining cases. Output PNGs render captured redacted text; actual browser
screenshots remain separate and are copied without modification.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from edenrobe_qa.config import Blocked, Settings
from edenrobe_qa.evidence import redact
from edenrobe_qa.fixtures import CASE_IDS, Trial, load_trials
from edenrobe_qa.output_capture import capture_output_png
from edenrobe_qa.runner import _secret_values


@dataclass(frozen=True)
class PlannedCase:
    test_case: str
    trial: Trial | None
    start_index: int | None


def validate_smoke_cases(cases):
    """This wrapper is bounded to one trial for each of ten distinct cases."""
    expected = {f"TC{number:02d}-{kind}" for number in range(1, 6) for kind in ("V", "I")}
    if len(cases) != 10 or set(cases) != expected:
        raise ValueError("A smoke walkthrough must contain exactly the ten distinct main cases, once each")


def history(path: Path) -> list[dict]:
    if not path.exists() or path.stat().st_size == 0:
        return []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"run_id", "trial_id", "test_case", "representative_id", "outcome"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Existing results CSV has an incompatible header; preserve it and resolve the format")
        rows = list(reader)
    if any(row.get("outcome") not in {"PASS", "FAIL", "BLOCKED"} for row in rows):
        raise ValueError("Existing results contain an unknown outcome; refusing to ignore prior attempts")
    return rows


def plan_next(trials: list[Trial], rows: list[dict]) -> list[PlannedCase]:
    """Choose genuinely unused data, counting blocked attempts as already used."""
    used_ids = {row.get("trial_id") for row in rows}
    used_reps = {row.get("representative_id") for row in rows}
    used_fingerprints = {row.get("representative_fingerprint") for row in rows if row.get("representative_fingerprint")}
    plan = []
    for case in CASE_IDS:
        candidates = [trial for trial in trials if trial.test_case == case]
        available = next(((index, trial) for index, trial in enumerate(candidates, 1)
                          if trial.trial_id not in used_ids
                          and trial.representative_id not in used_reps
                          and trial.representative_fingerprint not in used_fingerprints), None)
        plan.append(PlannedCase(case, available[1], available[0]) if available else PlannedCase(case, None, None))
    return plan


def pytest_command(plan: PlannedCase, data_path: Path, settings_path: Path) -> list[str]:
    return [sys.executable, "-m", "pytest",
            f"tests/e2e/test_cases.py::test_main_case[{plan.test_case}]",
            "-v", "-s", "--tb=short", "--color=no", "--execute", "--permission", "--smoke",
            "--case", plan.test_case, "--start-index", str(plan.start_index),
            "--data", str(data_path), "--settings", str(settings_path)]


def copy_browser_evidence(row: dict, settings: Settings, destination: Path) -> list[str]:
    """Collect only existing evidence owned by the actual recorded UI trial."""
    screenshot = row.get("screenshot_path", "")
    if not screenshot:
        return []
    source_file = Path(screenshot)
    if not source_file.is_absolute():
        source_file = ROOT / source_file
    source_file = source_file.resolve()
    source = source_file.parent
    evidence_root = settings.evidence_dir.resolve()
    if not source.is_relative_to(evidence_root):
        raise ValueError("Recorded screenshot lies outside the configured evidence directory")
    if not source_file.is_file():
        raise FileNotFoundError(f"Recorded browser screenshot is missing: {source_file}")
    images = sorted(source.glob("*.png"))
    if not images:
        return []
    destination.mkdir(parents=True, exist_ok=True)
    copied = []
    for path in images:
        target = destination / path.name
        shutil.copy2(path, target)
        copied.append(str(target))
    if (source / "execution.log").is_file():
        shutil.copy2(source / "execution.log", destination / "execution.log")
    return copied


def run_suite(settings: Settings, data_path: Path, settings_path: Path, output_root: Path,
              *, permission: bool, run_process=None, render_output=None, sleep=None, jitter=None) -> Path:
    """Attempt all ten independently, without weakening any individual gate."""
    # This wrapper has no repetition/limit option and launches one --smoke
    # trial per distinct case. Statistical --batch execution retains its
    # separate documented-owner-permission gate in the normal runner.
    validate_smoke_cases(CASE_IDS)
    settings.enforce_permissions(explicit_permission=permission, count=1, batch=False)
    trials = load_trials(data_path)
    run_process = run_process or subprocess.run
    render_output = render_output or capture_output_png
    sleep, jitter = sleep or time.sleep, jitter or random.uniform
    suite_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    output = output_root / suite_id
    output.mkdir(parents=True, exist_ok=False)
    settings.results_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = settings.results_path.parent / ".all_tests.lock"
    try:
        lock = lock_path.open("x", encoding="utf-8")
    except FileExistsError as exc:
        raise Blocked("Another all-tests executor holds .all_tests.lock; run only one executor at a time") from exc
    lock.write(f"pid={os.getpid()}\nsuite={suite_id}\n")
    lock.close()
    summaries = []
    columns = ["test_case", "trial_id", "representative_id", "outcome", "actual_result",
               "pytest_exit_code", "pytest_log_path", "output_png_paths", "browser_png_paths",
               "original_screenshot_path", "original_log_path", "output_sha256", "capture_error"]

    def save_summary():
        with (output / "suite_summary.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns)
            writer.writeheader()
            writer.writerows(summaries)
        (output / "suite_summary.json").write_text(json.dumps({
            "suite_id": suite_id, "scope": "One unused representative per each of ten main cases",
            "output_images": "Rendered snapshots of captured redacted pytest text, not desktop terminal screenshots",
            "website_results": str(settings.results_path), "cases": summaries,
            "counts": {kind: sum(row["outcome"] == kind for row in summaries) for kind in ("PASS", "FAIL", "BLOCKED", "NOT_EXECUTED")},
        }, indent=2), encoding="utf-8")

    try:
        for number, case in enumerate(CASE_IDS):
            if number:
                sleep(jitter(3.0, 10.0))  # Traffic pacing between independent fresh sessions.
            # Re-read after every process so no newly attempted row can be reused.
            before = history(settings.results_path)
            plan = next(item for item in plan_next(trials, before) if item.test_case == case)
            folder = output / case
            folder.mkdir()
            result = dict.fromkeys(columns, "")
            result.update(test_case=case, outcome="NOT_EXECUTED", output_png_paths="[]", browser_png_paths="[]")
            secrets = _secret_values(settings, plan.trial) if plan.trial else ()
            if plan.trial is None:
                captured = f"NOT EXECUTED: {case} has no unused representative. Add a genuinely different approved fixture row; previous evidence was preserved.\n"
                result["actual_result"] = captured.strip()
            else:
                result.update(trial_id=plan.trial.trial_id, representative_id=plan.trial.representative_id)
                command = pytest_command(plan, data_path, settings_path)
                (folder / "command.json").write_text(json.dumps(command, indent=2), encoding="utf-8")
                print(f"\n[{number + 1}/10] Running {case}, {plan.trial.trial_id} ...", flush=True)
                env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
                env["PYTHONPATH"] = str(ROOT / "src") + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
                try:
                    completed = run_process(command, cwd=ROOT, env=env, capture_output=True, text=True,
                                            encoding="utf-8", errors="replace", check=False)
                    captured = completed.stdout or ""
                    if completed.stderr:
                        captured += "\n--- captured stderr ---\n" + completed.stderr
                    result["pytest_exit_code"] = completed.returncode
                except OSError as exc:
                    captured = f"Executor could not launch pytest: {type(exc).__name__}: {exc}\n"
                old_keys = {(row["run_id"], row["trial_id"]) for row in before}
                after = history(settings.results_path)
                fresh = [row for row in after if (row["run_id"], row["trial_id"]) not in old_keys
                         and row["trial_id"] == plan.trial.trial_id
                         and row["representative_id"] == plan.trial.representative_id
                         and row["test_case"] == case]
                if len(fresh) == 1:
                    row = fresh[0]
                    result.update(outcome=row["outcome"], actual_result=redact(row["actual_result"], secrets),
                                  original_screenshot_path=row.get("screenshot_path", ""), original_log_path=row.get("log_path", ""))
                    try:
                        result["browser_png_paths"] = json.dumps(copy_browser_evidence(row, settings, folder / "browser"))
                    except (ValueError, OSError) as exc:
                        result["capture_error"] = redact(f"Browser evidence copy failed: {exc}", secrets)
                else:
                    result["actual_result"] = "Pytest did not produce exactly one new matching raw observation; inspect the captured output. No website outcome was inferred."
            captured = redact(captured, secrets)
            log = folder / "pytest_output.txt"
            log.write_text(captured, encoding="utf-8", newline="\n")
            result["pytest_log_path"] = str(log)
            result["output_sha256"] = hashlib.sha256(log.read_bytes()).hexdigest()
            try:
                title = f"{case} | {result['trial_id'] or 'NOT EXECUTED: no unused trial'} | captured output"
                images = render_output(captured, folder / "pytest_output.png", title=title, outcome=result["outcome"])
                result["output_png_paths"] = json.dumps([str(path) for path in images])
            except Exception as exc:
                note = redact(f"Output image capture failed: {type(exc).__name__}: {exc}", secrets)
                result["capture_error"] = "; ".join(filter(None, [result["capture_error"], note]))
            summaries.append(result)
            save_summary()  # Keep completed cases reviewable even if a later case is interrupted.
            print(captured, end="" if captured.endswith("\n") else "\n", flush=True)
            print(f"Recorded: {case} {result['outcome']}; output: {folder}", flush=True)
        counts = {kind: sum(row["outcome"] == kind for row in summaries) for kind in ("PASS", "FAIL", "BLOCKED", "NOT_EXECUTED")}
        print("\nSuite results: " + ", ".join(f"{kind}={count}" for kind, count in counts.items()), flush=True)
        print(f"All ten cases considered. Summary and screenshots: {output}", flush=True)
        return output
    finally:
        lock_path.unlink(missing_ok=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--execute", action="store_true")
    parser.add_argument("--permission", action="store_true", help="Confirm actual authorization for the complete suite scope")
    parser.add_argument("--settings", type=Path, default=ROOT / "config/settings.env")
    parser.add_argument("--data", type=Path, default=ROOT / "data/representative_29_runs.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/all_tests")
    args = parser.parse_args(argv)
    try:
        settings = Settings.load(args.settings.resolve())
        data = args.data.resolve()
        trials = load_trials(data)
        if not args.execute:
            plan = plan_next(trials, history(settings.results_path))
            print(json.dumps({"mode": "DRY_RUN", "browser_started": False, "results_written": False,
                              "cases": [{"test_case": item.test_case, "trial_id": item.trial.trial_id if item.trial else None,
                                         "start_index": item.start_index} for item in plan],
                              "note": "Plans only. No website execution or output screenshots were manufactured."}, indent=2))
            return 0
        output = run_suite(settings, data, args.settings.resolve(), args.output.resolve(), permission=args.permission)
        rows = json.loads((output / "suite_summary.json").read_text(encoding="utf-8"))["cases"]
        if any(row["capture_error"] or row["outcome"] == "FAIL" or row["pytest_exit_code"] not in {0, ""} for row in rows):
            return 1
        return 2 if any(row["outcome"] != "PASS" for row in rows) else 0
    except (Blocked, ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"PRE-FLIGHT BLOCKED: {redact(exc)}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
