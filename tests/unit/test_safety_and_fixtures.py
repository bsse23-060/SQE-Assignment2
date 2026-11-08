import csv
import sys
import types
from dataclasses import replace

import pytest

from edenrobe_qa.config import Blocked, Settings
from edenrobe_qa.evidence import redact
from edenrobe_qa.fixtures import Trial, ensure_not_reused, execution_fixture_gate, load_trials, validate_trials
from edenrobe_qa.runner import ExecutionSession, RESULT_COLUMNS, append_result, main, select_trials


def empty_trial(**changes):
    return Trial("trial-01", "TC04-I", "rep-01", fixture_status="READY", **changes)


def enabled_settings(tmp_path):
    return Settings(permission_granted=True, terms_reviewed=True,
                    results_path=tmp_path / "results.csv", evidence_dir=tmp_path / "evidence")


def test_default_settings_cannot_launch_live_execution():
    with pytest.raises(Blocked, match="--permission"):
        Settings().enforce_permissions(explicit_permission=False, count=1, batch=False)


def test_flag_and_config_opt_in_both_required(tmp_path):
    settings = enabled_settings(tmp_path)
    with pytest.raises(Blocked):
        settings.enforce_permissions(explicit_permission=False, count=1, batch=False)
    settings.permission_granted = False
    with pytest.raises(Blocked):
        settings.enforce_permissions(explicit_permission=True, count=1, batch=False)


def test_batch_requires_documented_permission(tmp_path):
    settings = enabled_settings(tmp_path)
    with pytest.raises(Blocked, match="ALLOW_REPEATED_TRIALS"):
        settings.enforce_permissions(explicit_permission=True, count=29, batch=True)
    settings.allow_repeated_trials = True
    with pytest.raises(Blocked, match="documented"):
        settings.enforce_permissions(explicit_permission=True, count=29, batch=True)
    approval = tmp_path / "owner-approval.txt"
    approval.write_text("Unit-test fixture only, never actual authorization", encoding="utf-8")
    settings.site_owner_permission = str(approval)
    settings.enforce_permissions(explicit_permission=True, count=29, batch=True)


def test_environment_label_cannot_enable_bulk_registration_on_live_host(tmp_path):
    settings = enabled_settings(tmp_path)
    settings.environment = "staging"
    settings.base_url = "https://edenrobe.com"
    settings.allow_repeated_trials = True
    approval = tmp_path / "approval.txt"
    approval.write_text("Unit test only", encoding="utf-8")
    settings.site_owner_permission = str(approval)
    trial = Trial("reg-1", "TC01-V", "regrep-1", email="one@example.invalid")
    other = replace(trial, trial_id="reg-2", representative_id="regrep-2", email="two@example.invalid")
    with pytest.raises(Blocked, match="Bulk account registration"):
        ExecutionSession(settings, [trial, other], permission=True, batch=True)


def test_identifiers_alone_are_not_distinct_representatives():
    trial = empty_trial()
    copy = replace(trial, trial_id="trial-02", representative_id="rep-02", context="new label only")
    with pytest.raises(ValueError, match="repeated consumed"):
        validate_trials([trial, copy])
    validate_trials([trial, replace(copy, viewport_width=1440)])


def test_negative_email_class_cannot_drift_to_valid():
    trial = Trial("invalid-email-01", "TC01-I", "rep-invalid", email="valid@example.invalid")
    with pytest.raises(ValueError, match="malformed"):
        validate_trials([trial])
    validate_trials([replace(trial, email="no-at-sign")])


def test_reserved_email_remains_unexecutable_placeholder(tmp_path):
    trial = Trial("guest-01", "TC03-V", "guest-rep", email="plan@example.invalid", product_fixture="p1")
    with pytest.raises(Blocked, match="placeholder"):
        execution_fixture_gate(enabled_settings(tmp_path), trial)


def test_used_representative_cannot_be_replayed(tmp_path):
    trial = empty_trial()
    result = {key: "" for key in RESULT_COLUMNS}
    result.update(trial_id=trial.trial_id, representative_id=trial.representative_id,
                  representative_fingerprint=trial.representative_fingerprint)
    path = tmp_path / "results.csv"
    append_result(path, result)
    with pytest.raises(Blocked, match="already attempted"):
        ensure_not_reused([replace(trial, trial_id="renamed", representative_id="renamed")], path)


def test_smoke_selection_is_exactly_one():
    a, b = empty_trial(), replace(empty_trial(), trial_id="2", representative_id="2", viewport_width=1400)
    assert select_trials([a, b], case="TC04-I", smoke=True, limit=29) == [a]


def test_extension_offset_does_not_reselect_previous_trials():
    trials = [replace(empty_trial(), trial_id=str(i), representative_id=str(i), viewport_width=1280+i) for i in range(1, 47)]
    assert len(select_trials(trials, case=None, smoke=False, limit=29)) == 29
    extension = select_trials(trials, case="TC04-I", smoke=False, start_index=30, limit=17)
    assert [t.trial_id for t in extension] == [str(i) for i in range(30, 47)]


def test_negative_registration_requires_approved_other_fields_and_action_opt_in(tmp_path):
    settings = enabled_settings(tmp_path)
    trial = Trial("reg-invalid", "TC01-I", "rep-invalid", email="no-at", account_fixture="approved")
    with pytest.raises(Blocked, match="approved disposable"):
        execution_fixture_gate(settings, trial)
    settings.fixture_catalog = {"accounts": {"approved": {"approved": True}}}
    with pytest.raises(Blocked, match="ALLOW_ACCOUNT_CREATION"):
        execution_fixture_gate(settings, trial)
    settings.allow_account_creation = True
    execution_fixture_gate(settings, trial)


def test_each_trial_gets_a_new_driver_and_real_result_row(tmp_path, monkeypatch):
    settings = enabled_settings(tmp_path)
    approval = tmp_path / "permission.txt"
    approval.write_text("Unit test only", encoding="utf-8")
    settings.allow_repeated_trials, settings.site_owner_permission = True, str(approval)
    first = empty_trial()
    second = replace(first, trial_id="trial-02", representative_id="rep-02", viewport_width=1400)
    drivers, sleeps = [], []

    class Driver:
        capabilities = {"browserVersion": "unit-test-fake"}
        def __init__(self): self.quit_called = False
        def set_window_size(self, w, h): self.viewport = (w, h)
        def execute_script(self, *args): pass
        def save_screenshot(self, path):
            # Local mocked tests never write to the actual artifacts directory.
            from pathlib import Path
            Path(path).write_bytes(b"unit-test screenshot placeholder")
            return True
        def quit(self): self.quit_called = True

    def new_driver(_):
        driver = Driver()
        drivers.append(driver)
        return driver

    monkeypatch.setattr("edenrobe_qa.runner.create_driver", new_driver)
    monkeypatch.setattr("edenrobe_qa.runner.time.sleep", sleeps.append)
    monkeypatch.setitem(sys.modules, "edenrobe_qa.pages", types.SimpleNamespace(run_case=lambda *_: "Mock assertion for harness unit test"))
    session = ExecutionSession(settings, [first, second], permission=True, batch=True)
    rows = [session.run(first), session.run(second)]
    assert len(drivers) == 2 and drivers[0] is not drivers[1]
    assert all(driver.quit_called for driver in drivers)
    assert len(sleeps) == 1 and 3 <= sleeps[0] <= 10
    assert [r["outcome"] for r in rows] == ["PASS", "PASS"]
    assert len(list(csv.DictReader(settings.results_path.open(newline="", encoding="utf-8")))) == 2


def test_assertion_failure_is_not_mislabeled_blocked(tmp_path, monkeypatch):
    settings = enabled_settings(tmp_path)
    class Driver:
        capabilities = {}
        def set_window_size(self, *_): pass
        def execute_script(self, *_): pass
        def save_screenshot(self, *_): return True
        def quit(self): pass
    def fail(*_): raise AssertionError("Expected zero rows; actual one row")
    monkeypatch.setattr("edenrobe_qa.runner.create_driver", lambda _: Driver())
    monkeypatch.setitem(sys.modules, "edenrobe_qa.pages", types.SimpleNamespace(run_case=fail))
    row = ExecutionSession(settings, [empty_trial()], permission=True, batch=False).run(empty_trial())
    assert row["outcome"] == "FAIL"


def test_blocked_fixture_does_not_start_browser_or_count_as_pass(tmp_path, monkeypatch):
    settings = enabled_settings(tmp_path)
    trial = Trial("product-1", "TC05-V", "product-rep", product_fixture="unverified")
    monkeypatch.setattr("edenrobe_qa.runner.create_driver", lambda _: pytest.fail("Browser must not open for unavailable fixture"))
    row = ExecutionSession(settings, [trial], permission=True, batch=False).run(trial)
    assert row["outcome"] == "BLOCKED" and row["screenshot_path"] == ""
    assert "not been verified" in row["actual_result"]


def test_redaction_removes_contact_and_secret_values():
    result = redact("email=tester@owned.example password=secret123 phone=+92 300 1234567 owned secret", ("owned secret",))
    assert "tester@" not in result and "secret123" not in result and "1234567" not in result and "owned secret" not in result

