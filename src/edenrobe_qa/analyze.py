"""Validate actual trial records, calculate statistics, and generate QA artifacts.

Usage: python -m edenrobe_qa.analyze --results artifacts/results.csv --output reports
The input may be an empty header-only CSV; absent evidence is never invented.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .statistics import summarize, use_case_decision

CASES = tuple(f"TC{i:02}-{kind}" for i in range(1, 6) for kind in ("V", "I"))
REQUIRED_COLUMNS = (
    "timestamp", "run_id", "trial_id", "test_case", "representative_id",
    "expected_result", "actual_result", "outcome", "duration_seconds",
    "screenshot_path", "log_path",
)
OUTCOMES = {"PASS", "FAIL", "BLOCKED"}


def load_results(path: str | Path) -> pd.DataFrame:
    """Reject malformed or duplicate observations instead of silently counting them."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"Actual-results CSV does not exist: {path}")
    try:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            fields = reader.fieldnames or []
            if len(fields) != len(set(fields)):
                raise ValueError("Results CSV has duplicate column names")
            missing = set(REQUIRED_COLUMNS) - set(fields)
            if missing:
                raise ValueError(f"Missing results columns: {', '.join(sorted(missing))}")
            records = []
            for number, row in enumerate(reader, start=2):
                if None in row or any(value is None for value in row.values()):
                    raise ValueError(f"Malformed CSV row {number}: inconsistent column count")
                if not any(str(value).strip() for value in row.values()):
                    continue
                records.append(row)
    except (OSError, UnicodeError, csv.Error) as exc:
        raise ValueError(f"Cannot read actual-results CSV: {exc}") from exc
    frame = pd.DataFrame(records, columns=fields)
    if frame.empty:
        return frame
    for field in (
        "timestamp", "run_id", "trial_id", "test_case", "representative_id",
        "expected_result", "actual_result", "outcome", "duration_seconds",
    ):
        if frame[field].str.strip().eq("").any():
            raise ValueError(f"Blank mandatory result value: {field}")
    if not frame["test_case"].isin(CASES).all():
        raise ValueError("Results include an unknown test_case; only the ten main cases are supported")
    if not frame["outcome"].isin(OUTCOMES).all():
        raise ValueError("Results contain an outcome other than PASS, FAIL, or BLOCKED")
    if frame.duplicated(["run_id", "trial_id"]).any():
        raise ValueError("Duplicate execution identity (run_id, trial_id); remove duplicated imports")
    completed = frame[frame["outcome"].isin(["PASS", "FAIL"])]
    if completed["representative_id"].duplicated().any():
        raise ValueError("Repeated representative_id among completed runs violates distinct representatives")
    if "representative_fingerprint" in frame.columns:
        fingerprints = frame["representative_fingerprint"]
        if not fingerprints.str.fullmatch(r"[0-9a-f]{64}").all():
            raise ValueError("Invalid representative_fingerprint; expected a SHA-256 fixture fingerprint")
        if fingerprints.duplicated().any():
            raise ValueError("Repeated representative_fingerprint violates distinct consumed representative values")
    timestamp = pd.to_datetime(frame["timestamp"], errors="coerce", utc=True, format="mixed")
    if timestamp.isna().any():
        raise ValueError("Invalid execution timestamp")
    duration = pd.to_numeric(frame["duration_seconds"], errors="coerce")
    if duration.isna().any() or (~duration.between(0, float("inf"), inclusive="left")).any():
        raise ValueError("duration_seconds must be finite and nonnegative")
    frame["duration_seconds"] = duration
    # A completed UI observation requires a screenshot and execution log reference.
    # Files may be archived separately, so this validates references, not existence.
    if (
        completed["screenshot_path"].str.strip().eq("").any()
        or completed["log_path"].str.strip().eq("").any()
    ):
        raise ValueError("Completed outcomes must reference screenshot and log evidence")
    return frame


def summarize_results(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows = []
    for case in CASES:
        selected = frame[frame["test_case"] == case]
        counts = selected["outcome"].value_counts()
        result = summarize(
            int(counts.get("PASS", 0)), int(counts.get("FAIL", 0)),
            int(counts.get("BLOCKED", 0)),
        )
        rows.append({
            "test_case": case,
            "use_case": f"UC{case[2:4]}",
            "attempted": len(selected),
            **result.to_dict(),
            "evidence_state": "OBSERVED" if len(selected) else "NOT EXECUTED",
            "expected_result": " | ".join(dict.fromkeys(selected["expected_result"].tolist())),
        })
    summary = pd.DataFrame(rows)
    cases = summary.set_index("test_case")
    use_cases = []
    for number in range(1, 6):
        valid = cases.loc[f"TC{number:02}-V"]
        invalid = cases.loc[f"TC{number:02}-I"]
        use_cases.append({
            "use_case": f"UC{number:02}",
            "valid_test": f"TC{number:02}-V", "valid_decision": valid["decision"],
            "invalid_test": f"TC{number:02}-I", "invalid_decision": invalid["decision"],
            "completed": int(valid["completed"] + invalid["completed"]),
            "blocked": int(valid["blocked"] + invalid["blocked"]),
            "decision": use_case_decision(valid["decision"], invalid["decision"]),
        })
    return summary, pd.DataFrame(use_cases)


def make_chart(summary: pd.DataFrame, destination: Path) -> None:
    fig, ax = plt.subplots(figsize=(12, 5.8))
    positions = list(range(len(summary)))
    ax.bar([i - 0.2 for i in positions], summary["passes"], width=0.4, color="#267850", label="PASS")
    ax.bar([i + 0.2 for i in positions], summary["failures"], width=0.4, color="#bb3838", label="FAIL")
    ax.set_xticks(positions, summary["test_case"], rotation=35, ha="right")
    ax.set_ylabel("Completed executions (count)")
    ax.set_title("Edenrobe SQE: actual PASS and FAIL counts by main test")
    ax.yaxis.get_major_locator().set_params(integer=True)
    ax.set_ylim(bottom=0, top=max(1, int(max(summary["passes"].max(), summary["failures"].max())) * 1.2))
    ax.legend()
    if summary["completed"].sum() == 0:
        ax.text(0.5, 0.55, "NO COMPLETED WEBSITE TRIALS\nZero bars represent absence of evidence",
                transform=ax.transAxes, ha="center", va="center", fontsize=12)
    fig.text(0.01, 0.01, f"BLOCKED: {int(summary['blocked'].sum())}; excluded from completed totals and pass rates.", fontsize=9)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(destination, dpi=160)
    plt.close(fig)


def _markdown_table(frame: pd.DataFrame, columns: list[str]) -> str:
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join("---" for _ in columns) + " |"]
    for _, row in frame.iterrows():
        values = []
        for column in columns:
            value = row[column]
            if pd.isna(value):
                text = "N/A"
            elif isinstance(value, float):
                text = f"{value:.6f}"
            else:
                text = str(value)
            values.append(text.replace("|", "\\|").replace("\n", " "))
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def analyze(results: str | Path, output: str | Path) -> dict[str, Path]:
    frame = load_results(results)
    summary, use_cases = summarize_results(frame)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    paths = {
        "summary": output / "test_case_summary.csv",
        "use_cases": output / "use_case_summary.csv",
        "chart": output / "pass_fail_chart.png",
        "blockers": output / "blocker_log.csv",
        "defects": output / "defect_log.csv",
        "interpretation": output / "statistical_interpretation.md",
        "manifest": output / "analysis_manifest.json",
    }
    summary.to_csv(paths["summary"], index=False, encoding="utf-8")
    use_cases.to_csv(paths["use_cases"], index=False, encoding="utf-8")
    frame[frame["outcome"] == "BLOCKED"].to_csv(paths["blockers"], index=False, encoding="utf-8")
    frame[frame["outcome"] == "FAIL"].to_csv(paths["defects"], index=False, encoding="utf-8")
    make_chart(summary, paths["chart"])
    interpretation = f"""# Statistical interpretation of actual execution evidence

Source: `{Path(results).as_posix()}`. Planned fixture rows and dry runs are not observations.
Actual logged attempts: {len(frame)}. Completed (PASS + FAIL): {int(summary['completed'].sum())}.
PASS: {int(summary['passes'].sum())}; FAIL: {int(summary['failures'].sum())};
BLOCKED: {int(summary['blocked'].sum())}, excluded from binomial counts. No outcomes have been inferred.

For each test, N = PASS + FAIL, observed rate = PASS / N, and the one-sided exact
95% Clopper–Pearson lower bound is L = beta.ppf(0.05, PASS, FAIL + 1).
L = 0 when PASS = 0; a zero completed sample has no observed pass rate.
ACCEPTED requires L >= 0.90. INCONCLUSIVE means fewer than 29 completed trials,
including no observations. Otherwise L < 0.90 is NOT ACCEPTED; that does not prove
the true success probability is below 90%.

{_markdown_table(summary, ['test_case', 'completed', 'passes', 'failures', 'blocked', 'observed_pass_rate', 'lower_bound_95', 'decision'])}

A use case is ACCEPTED only when its valid and negative main tests are both ACCEPTED.
There is no pooling of successes across tests.

{_markdown_table(use_cases, ['use_case', 'valid_decision', 'invalid_decision', 'decision'])}

The assignment's minimum examples are 29 PASS / 29 total (L = 0.901855),
45 PASS / 46 total (L = 0.900976), and 59 PASS / 61 total (L = 0.900365).
These are mathematical examples, not observed Edenrobe results.

Interpretation limits: exact binomial coverage assumes independent Bernoulli trials
with a stable underlying success probability and a prespecified sampling plan.
Distinct representatives broaden coverage but may differ in difficulty; results
describe the approved fixture distribution and environment, not every store input.
BLOCKED trials may be nonrandom, so acceptance of the completed subset must not be
generalized to blocked workflows or authorization contexts. A negative test PASS
means the particular invalid condition was correctly rejected, not a successful purchase.

The instructor's 29/46/61 rule is implemented through the exact bound, not by
substituting a high observed pass percentage. Repeatedly examining a fixed-sample
95% interval and extending until it passes (optional stopping) does not in general
preserve 95% coverage for the overall sequential procedure. Prespecify a fixed
authorized sample size before execution or describe the 29/46/61 classroom rule
as an educational stopping heuristic; do not claim a time-uniform guarantee.
Ten separate 95% statements also do not imply a simultaneous 95% guarantee for
all ten tests or all five use cases. Report each bound and its scope.

![Actual pass and fail counts](pass_fail_chart.png)

The blocker and defect CSVs contain actual logged rows only. A FAIL row records
an assertion discrepancy and requires triage before claiming a confirmed store defect.
"""
    paths["interpretation"].write_text(interpretation, encoding="utf-8")
    import hashlib

    manifest = {
        "results_file": str(Path(results).resolve()),
        "results_sha256": hashlib.sha256(Path(results).read_bytes()).hexdigest(),
        "attempts": len(frame),
        "completed": int(summary["completed"].sum()),
        "confidence": 0.95, "target": 0.90,
        "formula": "beta.ppf(0.05, passes, failures + 1); 0 if passes == 0",
        "artifacts": {name: str(path) for name, path in paths.items() if name != "manifest"},
    }
    paths["manifest"].write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return paths


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("artifacts/results.csv"))
    parser.add_argument("--output", type=Path, default=Path("reports"))
    args = parser.parse_args(argv)
    try:
        paths = analyze(args.results, args.output)
    except ValueError as exc:
        parser.exit(2, f"Analysis refused: {exc}\n")
    print("Analysis generated from actual logged observations:")
    for name, path in paths.items():
        print(f"  {name}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
