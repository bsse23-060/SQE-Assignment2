"""pytest UI entry point remains inert unless execution is explicitly enabled."""
from pathlib import Path

import pytest

from edenrobe_qa.config import ROOT, Blocked, Settings
from edenrobe_qa.fixtures import CASE_IDS, load_trials
from edenrobe_qa.runner import ExecutionSession, select_trials


def pytest_addoption(parser):
    group = parser.getgroup("edenrobe-safety")
    group.addoption("--execute", action="store_true", help="Enable real UI execution")
    group.addoption("--permission", action="store_true", help="Confirm configured authorization")
    group.addoption("--smoke", action="store_true", help="One representative only")
    group.addoption("--batch", action="store_true", help="Documented permission for repeated trials")
    group.addoption("--case", choices=CASE_IDS)
    group.addoption("--limit", type=int, default=29)
    group.addoption("--start-index", type=int, default=1)
    group.addoption("--data", default=str(ROOT / "data/representative_29_runs.csv"))
    group.addoption("--settings", default=None)


@pytest.fixture(scope="session")
def execution_session(request):
    options = request.config
    if not options.getoption("--execute"):
        pytest.skip("Live UI tests disabled; use the locally safe runner --dry-run")
    smoke, batch = options.getoption("--smoke"), options.getoption("--batch")
    if smoke == batch:
        pytest.fail("Select exactly one of --smoke or --batch")
    try:
        trials = load_trials(Path(options.getoption("--data")))
        selected = select_trials(trials, case=options.getoption("--case"), smoke=smoke, limit=options.getoption("--limit"), start_index=options.getoption("--start-index"))
        return ExecutionSession(Settings.load(options.getoption("--settings")), selected,
                                permission=options.getoption("--permission"), batch=batch)
    except (Blocked, ValueError, OSError) as exc:
        pytest.fail(f"Preflight blocked; no UI observations fabricated: {exc}")

