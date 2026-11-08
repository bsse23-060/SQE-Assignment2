"""Integrity checks using synthetic local data, never live-result artifacts."""

import csv

import pytest

from edenrobe_qa.analyze import CASES, REQUIRED_COLUMNS, analyze, load_results, summarize_results


def row(trial="trial-1", representative="rep-1", outcome="PASS", case="TC04-I"):
    return dict(zip(REQUIRED_COLUMNS, [
        "2026-11-08T10:00:00+00:00", "unit-test-run", trial, case, representative,
        "empty cart", "empty cart confirmed", outcome, "1.2", "test.png", "test.log",
    ]))


def write_csv(path, records):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=REQUIRED_COLUMNS)
        writer.writeheader()
        writer.writerows(records)
    return path


def test_header_only_records_all_cases_as_unexecuted(tmp_path):
    source = write_csv(tmp_path / "empty.csv", [])
    summary, use_cases = summarize_results(load_results(source))
    assert tuple(summary.test_case) == CASES
    assert len(use_cases) == 5
    assert set(summary.evidence_state) == {"NOT EXECUTED"}
    assert set(summary.decision) == {"INCONCLUSIVE"}
    assert summary.completed.sum() == 0


def test_unknown_outcome_rejected(tmp_path):
    source = write_csv(tmp_path / "bad.csv", [row(outcome="SKIPPED")])
    with pytest.raises(ValueError, match="outcome"):
        load_results(source)


def test_duplicate_execution_rejected(tmp_path):
    source = write_csv(tmp_path / "dup.csv", [row(), row(representative="rep-2")])
    with pytest.raises(ValueError, match="Duplicate execution"):
        load_results(source)


def test_repeated_completed_representative_rejected(tmp_path):
    source = write_csv(tmp_path / "rep.csv", [row(), row(trial="trial-2")])
    with pytest.raises(ValueError, match="Repeated representative"):
        load_results(source)


def test_blocked_does_not_count_as_completed(tmp_path):
    source = write_csv(tmp_path / "blocked.csv", [row(outcome="BLOCKED")])
    summary, _ = summarize_results(load_results(source))
    case = summary.set_index("test_case").loc["TC04-I"]
    assert case.blocked == 1
    assert case.completed == case.passes == case.failures == 0
    assert case.evidence_state == "OBSERVED"


def test_actual_completed_evidence_requires_screenshot_and_log(tmp_path):
    record = row()
    record["screenshot_path"] = ""
    source = write_csv(tmp_path / "no-evidence.csv", [record])
    with pytest.raises(ValueError, match="evidence"):
        load_results(source)


@pytest.mark.parametrize("duration", ["-1", "nan", "inf", "text"])
def test_invalid_duration_rejected(tmp_path, duration):
    record = row()
    record["duration_seconds"] = duration
    source = write_csv(tmp_path / "bad-duration.csv", [record])
    with pytest.raises(ValueError, match="duration_seconds"):
        load_results(source)


def test_case_acceptance_is_not_pooled(tmp_path):
    records = [row(f"t-{i}", f"r-{i}") for i in range(29)]
    records.append(row("blocked", "blocked-rep", "BLOCKED", "TC04-V"))
    source = write_csv(tmp_path / "split.csv", records)
    summary, use_cases = summarize_results(load_results(source))
    assert summary.set_index("test_case").loc["TC04-I", "decision"] == "ACCEPTED"
    assert use_cases.set_index("use_case").loc["UC04", "decision"] == "INCONCLUSIVE"


def test_analysis_creates_zero_evidence_artifacts_without_fabrication(tmp_path):
    source = write_csv(tmp_path / "none.csv", [])
    paths = analyze(source, tmp_path / "output")
    assert all(path.is_file() for path in paths.values())
    text = paths["interpretation"].read_text(encoding="utf-8")
    assert "Completed (PASS + FAIL): 0" in text
    assert "optional stopping" in text
    assert paths["chart"].stat().st_size > 0


def test_renamed_representative_cannot_hide_reused_consumed_fixture(tmp_path):
    records = [row(), row(trial="new-trial", representative="new-label")]
    path = tmp_path / "fingerprints.csv"
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=[*REQUIRED_COLUMNS, "representative_fingerprint"])
        writer.writeheader()
        for record in records:
            writer.writerow({**record, "representative_fingerprint": "a" * 64})
    with pytest.raises(ValueError, match="Repeated representative_fingerprint"):
        load_results(path)
