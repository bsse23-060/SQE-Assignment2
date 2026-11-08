"""Suite orchestration checks; every child/render is mocked and files are temporary.

Synthetic outcomes below exercise bookkeeping only and never enter actual project
results. No browser, website, account, or network is used by this module.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from edenrobe_qa.config import ROOT, Blocked, Settings
from edenrobe_qa.fixtures import CASE_IDS, Trial, load_trials
from edenrobe_qa.runner import RESULT_COLUMNS, append_result


@pytest.fixture(scope="module")
def suite():
    name = "unit_run_all_tests_module"
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools/run_all_tests.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    yield module
    sys.modules.pop(name, None)


@pytest.fixture
def configured(tmp_path):
    return Settings(
        permission_granted=True, terms_reviewed=True, allow_repeated_trials=False,
        site_owner_permission="", results_path=tmp_path / "results.csv",
        evidence_dir=tmp_path / "evidence",
    )


def render_stub(captured, destination, *, title, outcome):
    # Only a stub marker in a temporary directory, never actual evidence.
    destination.write_text("Unit render stub only", encoding="utf-8")
    return [destination]


def make_process(settings, *, outcomes=None, no_record=(), output=None, exit_codes=None):
    trials = load_trials(ROOT / "data/representative_29_runs.csv")
    calls = []

    def process(command, **kwargs):
        case = command[command.index("--case") + 1]
        index = int(command[command.index("--start-index") + 1])
        trial = [trial for trial in trials if trial.test_case == case][index - 1]
        calls.append((command, kwargs))
        if case not in no_record:
            row = dict.fromkeys(RESULT_COLUMNS, "")
            row.update(
                timestamp="2026-11-08T12:00:00+00:00", run_id=f"unit-only-{case}",
                trial_id=trial.trial_id, test_case=case,
                representative_id=trial.representative_id,
                representative_fingerprint=trial.representative_fingerprint,
                expected_result="Synthetic unit-test expectation",
                actual_result="Synthetic unit-test observation",
                outcome=(outcomes or {}).get(case, "PASS"), duration_seconds="0.001",
            )
            append_result(settings.results_path, row)
        return SimpleNamespace(
            stdout=output if output is not None else f"Synthetic pytest output for {case}\n",
            stderr="", returncode=(exit_codes or {}).get(case, 0),
        )

    return process, calls


def execute(suite, configured, tmp_path, process, *, render=render_stub, sleep=None, jitter=None):
    output = suite.run_suite(
        configured, ROOT / "data/representative_29_runs.csv",
        tmp_path / "private settings.env", tmp_path / "suite output", permission=True,
        run_process=process, render_output=render,
        sleep=sleep if sleep is not None else Mock(),
        jitter=jitter if jitter is not None else lambda low, high: 4.0,
    )
    summary = json.loads((output / "suite_summary.json").read_text(encoding="utf-8"))
    return output, summary["cases"]


def test_plan_skips_pass_blocked_ids_and_relabelled_fingerprints(suite):
    originals = [Trial(f"t{i}", "TC04-I", f"r{i}", viewport_width=1280 + i) for i in range(1, 5)]
    rows = [
        {"trial_id": originals[0].trial_id, "outcome": "PASS"},
        {"representative_id": originals[1].representative_id, "outcome": "BLOCKED"},
        {"trial_id": "renamed", "representative_id": "renamed", "outcome": "FAIL",
         "representative_fingerprint": originals[2].representative_fingerprint},
    ]
    plan = {item.test_case: item for item in suite.plan_next(originals, rows)}
    assert len(plan) == 10
    assert plan["TC04-I"].trial == originals[3]
    assert plan["TC04-I"].start_index == 4
    assert plan["TC01-V"].trial is None


def test_dry_run_does_not_launch_render_or_write_results(suite, tmp_path, monkeypatch, capsys):
    settings = Settings(results_path=tmp_path / "absent-results.csv")
    monkeypatch.setattr(suite.Settings, "load", lambda *_: settings)
    monkeypatch.setattr(suite.subprocess, "run", Mock(side_effect=AssertionError("No child in dry-run")))
    monkeypatch.setattr(suite, "capture_output_png", Mock(side_effect=AssertionError("No browser in dry-run")))
    output = tmp_path / "absent-output"
    assert suite.main(["--dry-run", "--output", str(output)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["browser_started"] is False and result["results_written"] is False
    assert len(result["cases"]) == 10
    assert not output.exists() and not settings.results_path.exists()


@pytest.mark.parametrize("missing", ["flag", "config", "terms"])
def test_scope_permission_is_checked_before_child_or_output(suite, configured, tmp_path, missing):
    permission = missing != "flag"
    if missing == "config":
        configured.permission_granted = False
    elif missing == "terms":
        configured.terms_reviewed = False
    process, render = Mock(), Mock()
    output = tmp_path / "must-not-exist"
    with pytest.raises(Blocked):
        suite.run_suite(configured, ROOT / "data/representative_29_runs.csv", tmp_path / "settings.env",
                        output, permission=permission, run_process=process, render_output=render)
    process.assert_not_called()
    render.assert_not_called()
    assert not output.exists() and not configured.results_path.exists()


def test_single_smoke_walkthrough_works_without_repeated_batch_approval(suite, configured, tmp_path):
    configured.allow_repeated_trials = False
    configured.site_owner_permission = ""
    process, calls = make_process(configured)
    _, cases = execute(suite, configured, tmp_path, process)
    assert len(calls) == len(cases) == 10
    assert len({row["test_case"] for row in cases}) == 10
    assert all(command.count("--smoke") == 1 for command, _ in calls)
    assert all(command.count("--case") == 1 for command, _ in calls)
    assert all("--batch" not in command and "--limit" not in command for command, _ in calls)


@pytest.mark.parametrize("missing", ["repeated_flag", "owner_record"])
def test_repeated_29_trial_batch_keeps_documented_permission_guard(configured, missing):
    if missing == "repeated_flag":
        configured.allow_repeated_trials = False
        message = "ALLOW_REPEATED_TRIALS"
    else:
        configured.allow_repeated_trials = True
        configured.site_owner_permission = ""
        message = "documented SITE_OWNER_PERMISSION"
    with pytest.raises(Blocked, match=message):
        configured.enforce_permissions(explicit_permission=True, count=29, batch=True)


@pytest.mark.parametrize("extra", [["--limit", "29"], ["--batch"]])
def test_smoke_wrapper_rejects_repeated_batch_arguments(suite, extra):
    with pytest.raises(SystemExit) as error:
        suite.main(["--execute", "--permission", *extra])
    assert error.value.code == 2


@pytest.mark.parametrize("cases", [
    (*CASE_IDS[:-1], CASE_IDS[0]),
    CASE_IDS[:-1],
    (*CASE_IDS, "TC06-V"),
])
def test_smoke_case_scope_rejects_duplicate_missing_or_extra_cases(suite, cases):
    with pytest.raises(ValueError):
        suite.validate_smoke_cases(cases)


def test_invalid_smoke_scope_is_rejected_before_any_execution(suite, configured, tmp_path, monkeypatch):
    monkeypatch.setattr(suite, "CASE_IDS", (*CASE_IDS[:-1], CASE_IDS[0]))
    process, render = Mock(), Mock()
    output = tmp_path / "must-not-exist"
    with pytest.raises(ValueError):
        suite.run_suite(configured, ROOT / "data/representative_29_runs.csv", tmp_path / "settings.env",
                        output, permission=True, run_process=process, render_output=render)
    process.assert_not_called()
    render.assert_not_called()
    assert not output.exists() and not configured.results_path.exists()


def test_all_ten_continue_after_recorded_blocker_with_outer_pacing(suite, configured, tmp_path):
    process, calls = make_process(configured, outcomes={"TC01-V": "BLOCKED"})
    sleeps = []
    jitter = Mock(return_value=6.25)
    output, cases = execute(suite, configured, tmp_path, process, sleep=sleeps.append, jitter=jitter)
    assert len(calls) == len(cases) == 10
    assert [row["test_case"] for row in cases] == list(CASE_IDS)
    assert cases[0]["outcome"] == "BLOCKED"
    assert all(row["outcome"] == "PASS" for row in cases[1:])
    assert sleeps == [6.25] * 9
    assert all(call.args == (3.0, 10.0) for call in jitter.call_args_list)
    assert all(Path(row["pytest_log_path"]).is_file() for row in cases)
    assert all(json.loads(row["output_png_paths"]) for row in cases)
    assert "not desktop terminal screenshots" in (output / "suite_summary.json").read_text(encoding="utf-8")
    assert not (configured.results_path.parent / ".all_tests.lock").exists()


def test_exit_zero_with_blocked_observation_does_not_become_pass(suite, configured, tmp_path):
    process, _ = make_process(configured, outcomes={"TC04-I": "BLOCKED"}, exit_codes={"TC04-I": 0})
    _, cases = execute(suite, configured, tmp_path, process)
    case = next(row for row in cases if row["test_case"] == "TC04-I")
    assert case["pytest_exit_code"] == 0 and case["outcome"] == "BLOCKED"


def test_exhausted_case_keeps_output_record_and_other_nine_still_run(suite, configured, tmp_path):
    used = [trial for trial in load_trials(ROOT / "data/representative_29_runs.csv") if trial.test_case == "TC01-V"]
    for trial in used:
        row = dict.fromkeys(RESULT_COLUMNS, "")
        row.update(run_id="unit-prior", trial_id=trial.trial_id, test_case=trial.test_case,
                   representative_id=trial.representative_id, outcome="BLOCKED",
                   representative_fingerprint=trial.representative_fingerprint)
        append_result(configured.results_path, row)
    process, calls = make_process(configured)
    _, cases = execute(suite, configured, tmp_path, process)
    assert len(calls) == 9 and len(cases) == 10
    assert cases[0]["outcome"] == "NOT_EXECUTED" and cases[0]["trial_id"] == ""
    assert "no unused representative" in Path(cases[0]["pytest_log_path"]).read_text(encoding="utf-8")
    assert json.loads(cases[0]["output_png_paths"])
    assert len(suite.history(configured.results_path)) == len(used) + 9


def test_child_error_without_new_csv_is_not_a_website_failure(suite, configured, tmp_path):
    process, _ = make_process(configured, no_record={"TC03-V"}, exit_codes={"TC03-V": 4})
    _, cases = execute(suite, configured, tmp_path, process)
    case = next(row for row in cases if row["test_case"] == "TC03-V")
    assert case["outcome"] == "NOT_EXECUTED" and case["pytest_exit_code"] == 4
    assert "No website outcome was inferred" in case["actual_result"]
    assert len(list(csv.DictReader(configured.results_path.open(encoding="utf-8", newline="")))) == 9


def test_render_failure_preserves_actual_outcome_and_raw_evidence(suite, configured, tmp_path):
    process, _ = make_process(configured)
    renderer = Mock(side_effect=RuntimeError("Synthetic local renderer failure"))
    _, cases = execute(suite, configured, tmp_path, process, render=renderer)
    assert len(cases) == 10 and all(row["outcome"] == "PASS" for row in cases)
    assert all("Output image capture failed" in row["capture_error"] for row in cases)
    assert all(json.loads(row["output_png_paths"]) == [] for row in cases)
    assert all(row["outcome"] == "PASS" for row in suite.history(configured.results_path))


def test_captured_log_and_render_redact_nested_fixture_secrets(suite, configured, tmp_path, monkeypatch):
    monkeypatch.setenv("UNIT_ONLY_CONTACT", "Synthetic Unit Address Forty Two")
    configured.fixture_catalog = {
        "addresses": {"approved-address-001": {"fields": {"checkout_address1": "UNIT_ONLY_CONTACT"}}},
    }
    text = "email=tester@unit.example address=Synthetic Unit Address Forty Two password=unit-secret\n"
    process, _ = make_process(configured, output=text)
    rendered = []

    def renderer(captured, destination, **kwargs):
        rendered.append((kwargs["title"], captured))
        return render_stub(captured, destination, **kwargs)

    _, cases = execute(suite, configured, tmp_path, process, render=renderer)
    guest = next(row for row in cases if row["test_case"] == "TC03-V")
    log = Path(guest["pytest_log_path"])
    captured = log.read_text(encoding="utf-8")
    assert "tester@" not in captured and "Synthetic Unit Address Forty Two" not in captured and "unit-secret" not in captured
    assert "[REDACTED]" in captured and "[EMAIL_REDACTED]" in captured
    guest_render = next(value for title, value in rendered if title.startswith("TC03-V |"))
    assert guest_render == captured
    assert guest["output_sha256"] == hashlib.sha256(log.read_bytes()).hexdigest()


def test_pytest_command_keeps_paths_with_spaces_as_separate_literal_arguments(suite):
    trial = Trial("id", "TC04-I", "rep")
    plan = suite.PlannedCase("TC04-I", trial, 5)
    data = Path("C:/Synthetic Project Space/data/input plan.csv")
    settings = Path("C:/Synthetic Project Space/config/private settings.env")
    command = suite.pytest_command(plan, data, settings)
    assert command[0] == sys.executable
    assert command[command.index("--data") + 1] == str(data)
    assert command[command.index("--settings") + 1] == str(settings)
    assert command[command.index("--start-index") + 1] == "5"
    assert "tests/e2e/test_cases.py::test_main_case[TC04-I]" in command
    assert "--showlocals" not in command


def test_incompatible_or_unknown_history_cannot_be_silently_ignored(suite, tmp_path):
    path = tmp_path / "results.csv"
    path.write_text("trial_id,outcome\none,PASS\n", encoding="utf-8")
    with pytest.raises(ValueError, match="incompatible"):
        suite.history(path)
    path.write_text("run_id,trial_id,test_case,representative_id,outcome\nr,t,TC04-I,p,FAKE_PASS\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unknown outcome"):
        suite.history(path)


def test_existing_suite_lock_is_preserved_and_prevents_child_launch(suite, configured, tmp_path):
    lock = configured.results_path.parent / ".all_tests.lock"
    lock.write_text("unit-existing-owner", encoding="utf-8")
    process, render = Mock(), Mock()
    with pytest.raises(Blocked, match="Another all-tests executor"):
        execute(suite, configured, tmp_path, process, render=render)
    process.assert_not_called()
    render.assert_not_called()
    assert lock.read_text(encoding="utf-8") == "unit-existing-owner"
