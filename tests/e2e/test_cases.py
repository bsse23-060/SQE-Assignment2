"""Exactly ten main ECP cases, sharing the same recorded executor as the CLI."""
import pytest

from edenrobe_qa.fixtures import CASE_IDS


@pytest.mark.live
@pytest.mark.parametrize("case_id", CASE_IDS, ids=CASE_IDS)
def test_main_case(case_id, execution_session):
    if execution_session.halted:
        pytest.skip("Batch stopped after an earlier BLOCKED trial; resolve before resuming")
    trials = [t for t in execution_session.trials if t.test_case == case_id]
    if not trials:
        pytest.skip("Case is outside the selected execution scope")
    rows = []
    for trial in trials:
        row = execution_session.run(trial)
        rows.append(row)
        print(f"\n{row['trial_id']}: {row['outcome']} — {row['actual_result'].splitlines()[0]}")
        print(f"Screenshot: {row['screenshot_path'] or 'unavailable before browser execution'}")
        print(f"Log: {row['log_path']}")
        if execution_session.halted:
            break
    failures = [row for row in rows if row["outcome"] == "FAIL"]
    assert not failures, "; ".join(row["actual_result"] for row in failures)
    blocked = [row for row in rows if row["outcome"] == "BLOCKED"]
    if blocked:
        reasons = "; ".join(f"{row['trial_id']}: {row['actual_result'].splitlines()[0]}" for row in blocked)
        pytest.skip(f"{len(blocked)} BLOCKED attempts recorded separately in raw CSV: {reasons}")
