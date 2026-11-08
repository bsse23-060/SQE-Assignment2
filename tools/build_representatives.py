"""Build planned representatives; never labels fixtures authorized or creates results."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

CASES = [f"TC{number:02d}-{kind}" for number in range(1, 6) for kind in ("V", "I")]
FIELDS = ["trial_id", "test_case", "representative_id", "email", "product_fixture", "quantity",
          "second_product_fixture", "second_quantity", "account_fixture", "address_fixture",
          "viewport_width", "viewport_height", "context", "fixture_status"]


def malformed_email(index: int) -> str:
    forms = (
        f"missing-at-{index:03d}.example.invalid",
        f"@missing-local-{index:03d}.invalid",
        f"missing-domain-{index:03d}@",
        f"duplicate-{index:03d}@@example.invalid",
        f"space {index:03d}@example.invalid",
        f"domain-{index:03d}@example..invalid",
    )
    return forms[(index - 1) % len(forms)]


def rows(count: int):
    for case in CASES:
        for index in range(1, count + 1):
            empty = case in ("TC04-I", "TC05-I")
            row = dict.fromkeys(FIELDS, "")
            row.update(trial_id=f"{case}-R{index:03d}", test_case=case,
                       representative_id=f"{case}-REP-{index:03d}",
                       quantity="1" if empty else str(1 + (index - 1) % 3),
                       second_quantity="1", viewport_width=str(1280 + (index - 1) * 8),
                       viewport_height=str(800 + index - 1),
                       context=f"desktop-viewport-{1280 + (index - 1) * 8}x{800 + index - 1}",
                       fixture_status="READY" if empty else "PENDING_APPROVAL")
            if not empty:
                row["product_fixture"] = f"product-{index:02d}"
            if case == "TC04-V":
                row["second_product_fixture"] = f"product-{index % max(count, 2) + 1:02d}"
                row["second_quantity"] = str(1 + index % 3)
            if case in ("TC01-V", "TC02-V"):
                row["account_fixture"] = f"authorized-account-{index:03d}"
            if case == "TC01-I":
                row["account_fixture"] = f"authorized-registration-context-{index:03d}"
            if case in ("TC02-V", "TC03-V", "TC03-I"):
                row["address_fixture"] = f"approved-address-{index:03d}"
            if case in ("TC01-V", "TC03-V"):
                row["email"] = f"qa-{case.lower()}-{index:03d}@example.invalid"
            elif case in ("TC01-I", "TC03-I"):
                row["email"] = malformed_email(index)
            # Registration operates on identity context; no product is consumed.
            if case.startswith("TC01"):
                row["product_fixture"] = ""
            yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=29, help="Planned representatives per case, not completed executions")
    parser.add_argument("--output", type=Path, default=Path("data/representative_29_runs.csv"))
    args = parser.parse_args()
    if not 1 <= args.count <= 100:
        parser.error("count must be between 1 and 100; obtain scoped permission before repeated execution")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows(args.count))
    print(f"Wrote {args.count * len(CASES)} PLANNED rows to {args.output}; no trials executed.")


if __name__ == "__main__":
    main()
