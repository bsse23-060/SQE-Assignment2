"""Assemble a reviewable DOCX report from plans and genuine generated evidence.

This tool never executes website trials or manufactures missing observations.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from docx import Document
from docx.shared import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]


def clean_inline(text: str) -> str:
    return re.sub(r"\[([^]]+)\]\(([^)]+)\)", r"\1 (\2)", text.replace("**", "").replace("`", ""))


def add_table(document, rows):
    if not rows:
        return
    width = max(len(row) for row in rows)
    table = document.add_table(rows=1, cols=width)
    table.style = "Table Grid"
    for index, value in enumerate(rows[0]):
        table.rows[0].cells[index].text = clean_inline(str(value))
    for row in rows[1:]:
        cells = table.add_row().cells
        for index, value in enumerate(row):
            cells[index].text = clean_inline(str(value))
    document.add_paragraph()


def add_markdown(document, path: Path):
    if not path.exists():
        document.add_paragraph(f"Unavailable source: {path.relative_to(ROOT)}. No content inferred.")
        return
    lines = path.read_text(encoding="utf-8").splitlines()
    table_rows = []
    code = False
    for line in [*lines, ""]:
        if line.startswith("|"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if not all(re.fullmatch(r"[:\- ]+", cell or "-") for cell in cells):
                table_rows.append(cells)
            continue
        if table_rows:
            add_table(document, table_rows)
            table_rows = []
        if line.startswith("```"):
            code = not code
            continue
        if not line.strip():
            continue
        if line.startswith("#"):
            level = min(len(line) - len(line.lstrip("#")), 4)
            document.add_heading(clean_inline(line.lstrip("# ")), level=level)
        elif line.startswith("- "):
            document.add_paragraph(clean_inline(line[2:]), style="List Bullet")
        else:
            paragraph = document.add_paragraph(clean_inline(line))
            if code:
                for run in paragraph.runs:
                    run.font.name = "Consolas"
                    run.font.size = Pt(9)


def read_csv(path: Path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def add_csv(document, title: str, path: Path, columns: list[str] | None = None):
    document.add_heading(title, level=2)
    rows = read_csv(path)
    document.add_paragraph(f"Source: {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")
    if not rows:
        document.add_paragraph("No generated observations available. This is not evidence of a successful execution.")
        return
    keys = [key for key in (columns or list(rows[0])) if key in rows[0]]
    values = []
    for row in rows:
        display = []
        for key in keys:
            value = row.get(key, "")
            if key in ("observed_pass_rate", "lower_bound_95") and value:
                value = f"{float(value):.6f}"
            display.append(value)
        values.append(display)
    add_table(document, [keys, *values])


def add_actual_case_evidence(document, raw_path: Path):
    rows = read_csv(raw_path)
    document.add_heading("Current actual outcomes and evidence by main case", level=2)
    document.add_paragraph(
        "This section supersedes the dated initial-preparation table. It reads actual raw CSV rows only. "
        "The complete trial register remains in the CSV; screenshots/logs are linked by their recorded paths."
    )
    result = [["Case", "Actual outcome / evidence"]]
    for case in [f"TC{n:02d}-{kind}" for n in range(1, 6) for kind in ("V", "I")]:
        observations = [row for row in rows if row.get("test_case") == case]
        if not observations:
            actual = "NOT EXECUTED: no actual raw CSV rows; INCONCLUSIVE. No screenshot/log asserted."
        else:
            counts = {outcome: sum(row.get("outcome") == outcome for row in observations)
                      for outcome in ("PASS", "FAIL", "BLOCKED")}
            latest = observations[-1]
            actual = (
                f"{counts}; latest trial {latest.get('trial_id', '')}, representative "
                f"{latest.get('representative_id', '')}, timestamp {latest.get('timestamp', '')}. "
                f"Expected: {latest.get('expected_result', '')}. Actual: {latest.get('actual_result', '')}. "
                f"Screenshot: {latest.get('screenshot_path', '') or 'unavailable'}. "
                f"Log: {latest.get('log_path', '') or 'unavailable'}. "
                "See complete raw CSV for every execution."
            )
        result.append([case, actual])
    add_table(document, result)


def add_discovery_screenshots(document):
    document.add_page_break()
    document.add_heading("Public UI discovery screenshots — not functional trial evidence", level=1)
    document.add_paragraph(
        "These screenshots were captured during read-only inspection on 8 November 2026. "
        "No test verdict is assigned and none contributes to sample counts or confidence bounds. "
        "Exact capture times and URLs are in the paired JSON records."
    )
    captions = {
        "cart": "Empty-cart page and observed Continue Shopping control; no click/return test was performed.",
        "account": "Shared Shopify sign-in entry; no email was entered and no verification was requested.",
        "product_prime": "Observed product page, selected 100ml option and Add to Cart control; no addition was performed.",
    }
    for name, caption in captions.items():
        path = ROOT / "docs/ui_inspection" / f"{name}.png"
        if path.exists():
            document.add_picture(str(path), width=Inches(5.4))
            document.add_paragraph(f"{caption} Source: docs/ui_inspection/{name}.png + {name}.json.")
    add_csv(document, "Preparation constraints — excluded from execution outcomes",
            ROOT / "docs/preparation_blockers.csv",
            ["blocker_id", "scope", "description", "resolution"])


def add_trial_screenshots(document, raw_path):
    """Embed existing redacted images from each case's latest actual trial."""
    rows = read_csv(raw_path)
    if not rows:
        return
    document.add_heading("Actual Selenium trial screenshots", level=2)
    document.add_paragraph("Images below come from recorded execution folders. Latest evidence is shown per case; previous attempts and blockers remain in the raw CSV and original folders.")
    for case in dict.fromkeys(row["test_case"] for row in rows):
        row = [item for item in rows if item["test_case"] == case][-1]
        if not row.get("screenshot_path"):
            continue
        final_path = Path(row["screenshot_path"])
        if not final_path.is_absolute():
            final_path = ROOT / final_path
        if not final_path.resolve().is_relative_to((ROOT / "artifacts").resolve()):
            continue
        paths = []
        if case == "TC05-I":
            paths += [final_path.parent / name for name in ("empty_before_continue.png", "browsing_after_empty_continue.png")]
        elif case == "TC05-V":
            paths += [final_path.parent / name for name in ("cart_before_continue.png", "browsing_after_continue.png")]
        paths.append(final_path)
        document.add_heading(f"{case} — {row['trial_id']} — {row['outcome']}", level=3)
        for path in paths:
            if path.is_file():
                document.add_picture(str(path), width=Inches(5.4))
                document.add_paragraph(f"{row['trial_id']}; representative {row['representative_id']}; {row['timestamp']}. Screenshot: {path.name}. Source: {path.relative_to(ROOT)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "reports/Edenrobe_SQE_Assignment_2_Report.docx")
    parser.add_argument("--reports", type=Path, default=ROOT / "reports")
    parser.add_argument("--results", type=Path, default=ROOT / "artifacts/results.csv")
    parser.add_argument("--template", type=Path, default=ROOT / "docs/report_template.docx")
    args = parser.parse_args()
    manifest_path = args.reports / "analysis_manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if not args.results.exists() or hashlib.sha256(args.results.read_bytes()).hexdigest() != manifest.get("results_sha256"):
            parser.error("Analysis artifacts do not match current raw results. Regenerate statistical analysis before this report.")
    elif (args.reports / "test_case_summary.csv").exists():
        parser.error("Summary lacks analysis provenance. Regenerate statistical analysis before this report.")
    document = Document(args.template) if args.template.exists() else Document()
    # Retain template styles/page properties while replacing worksheet placeholders.
    for child in list(document._element.body):
        if not child.tag.endswith("}sectPr"):
            document._element.body.remove(child)
    normal = document.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10)
    document.add_heading("Edenrobe — Software Quality Engineering Assignment 2", 0)
    document.add_paragraph("Part A: test design and implementation | Part B: evidence and statistical decisions")
    try:
        timestamp = datetime.now(ZoneInfo("Asia/Karachi")).isoformat(timespec="seconds")
    except ZoneInfoNotFoundError:
        from datetime import timedelta, timezone
        timestamp = datetime.now(timezone(timedelta(hours=5))).isoformat(timespec="seconds")
    document.add_paragraph(f"Report generated: {timestamp} (Asia/Karachi)")
    document.add_paragraph("Student/group details: verify the supplied template's identifiers before submission.")
    for filename in ("qa_report.md", "use_cases.md", "equivalence_classes.md", "test_cases.md", "ui_inspection.md", "validation.md", "current_blockers.md", "fix_2026_11_08_popup.md"):
        if filename.startswith("fix_") and not (ROOT / "docs" / filename).exists():
            continue
        document.add_page_break()
        add_markdown(document, ROOT / "docs" / filename)
    add_discovery_screenshots(document)
    document.add_page_break()
    document.add_heading("Current generated results — actual observations only", level=1)
    add_actual_case_evidence(document, args.results)
    add_trial_screenshots(document, args.results)
    add_csv(document, "Per-test statistical summary", args.reports / "test_case_summary.csv",
            ["test_case", "completed", "passes", "failures", "blocked", "observed_pass_rate", "lower_bound_95", "decision"])
    add_csv(document, "Per-use-case acceptance", args.reports / "use_case_summary.csv",
            ["use_case", "valid_decision", "invalid_decision", "completed", "blocked", "decision"])
    add_csv(document, "Actual blocker observations", args.reports / "blocker_log.csv",
            ["test_case", "trial_id", "actual_result", "screenshot_path", "log_path"])
    add_csv(document, "Actual failure observations — triage before confirming defects", args.reports / "defect_log.csv",
            ["test_case", "trial_id", "actual_result", "screenshot_path", "log_path"])
    chart = args.reports / "pass_fail_chart.png"
    document.add_heading("PASS/FAIL count chart", level=2)
    if chart.exists():
        document.add_picture(str(chart), width=Inches(6.2))
        document.add_paragraph("Generated from raw results; BLOCKED is excluded from completed statistical trials. "
                               "Zero counts with no observations provide no acceptance evidence.")
    else:
        document.add_paragraph("Chart unavailable: no chart or observations were inferred.")
    for filename in ("interpretation.md", "statistical_interpretation.md"):
        path = args.reports / filename
        if path.exists():
            add_markdown(document, path)
    document.add_heading("Evidence files and reproducibility", level=2)
    document.add_paragraph("Read README.md for environment setup, local validation, guarded smoke/batch execution, "
                           "analysis, and report regeneration. Keep the raw CSV and all referenced redacted screenshots/logs "
                           "with the submission. The report does not convert plans into results.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    document.save(args.output)
    print(f"Wrote {args.output}. Review actual evidence and student details before submitting.")


if __name__ == "__main__":
    main()
