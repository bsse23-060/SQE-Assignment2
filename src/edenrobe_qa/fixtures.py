"""Representative fixtures are plans, never execution observations."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from .config import Blocked, Settings

CASE_IDS = tuple(f"TC{i:02d}-{suffix}" for i in range(1, 6) for suffix in ("V", "I"))
REQUIRED_COLUMNS = {"trial_id", "test_case", "representative_id", "email", "product_fixture", "quantity", "account_fixture", "address_fixture", "context", "fixture_status"}
EMPTY_CASES = {"TC04-I", "TC05-I"}
EMAIL_CASES = {"TC01-V", "TC01-I", "TC03-V", "TC03-I"}
PRODUCT_CASES = set(CASE_IDS) - EMPTY_CASES - {"TC01-V", "TC01-I"}
EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+$")


@dataclass(frozen=True)
class Trial:
    trial_id: str
    test_case: str
    representative_id: str
    email: str = ""
    product_fixture: str = ""
    quantity: int = 1
    account_fixture: str = ""
    address_fixture: str = ""
    context: str = ""
    fixture_status: str = "PENDING"
    second_product_fixture: str = ""
    second_quantity: int = 1
    viewport_width: int = 1280
    viewport_height: int = 900

    def get(self, key: str, default=None):
        return getattr(self, key, default)

    @property
    def representative_fingerprint(self) -> str:
        """Hash only values consumed by the test, never just the row identifiers."""
        data: dict = {"case": self.test_case, "viewport": [self.viewport_width, self.viewport_height]}
        if self.test_case in EMAIL_CASES:
            data["email"] = self.email
        if self.test_case in PRODUCT_CASES:
            data.update(product=self.product_fixture, quantity=self.quantity)
        if self.test_case == "TC04-V":
            data["second_product"] = self.second_product_fixture
            data["second_quantity"] = self.second_quantity
        if self.test_case in {"TC01-V", "TC01-I", "TC02-V"}:
            data["account"] = self.account_fixture
        if self.test_case in {"TC02-V", "TC03-V", "TC03-I"}:
            data["address"] = self.address_fixture
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def load_trials(path: str | Path) -> list[Trial]:
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"Representative CSV missing columns: {', '.join(sorted(missing))}")
        trials = []
        for number, row in enumerate(reader, 2):
            try:
                values = {key: (row.get(key) or "").strip() for key in Trial.__dataclass_fields__}
                values["quantity"] = int(values["quantity"] or "1")
                values["second_quantity"] = int(values["second_quantity"] or "1")
                values["viewport_width"] = int(values["viewport_width"] or "1280")
                values["viewport_height"] = int(values["viewport_height"] or "900")
                trials.append(Trial(**values))
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid representative CSV row {number}: {exc}") from exc
    validate_trials(trials)
    return trials


def validate_trials(trials: list[Trial]) -> None:
    if not trials:
        raise ValueError("Representative CSV contains no trials")
    trial_ids, representative_ids, signatures = set(), set(), set()
    for trial in trials:
        if trial.test_case not in CASE_IDS:
            raise ValueError(f"Unknown test case {trial.test_case}")
        if not trial.trial_id or not trial.representative_id:
            raise ValueError("Trial and representative IDs must not be empty")
        if trial.trial_id in trial_ids or trial.representative_id in representative_ids:
            raise ValueError("Duplicate trial or representative identifier")
        trial_ids.add(trial.trial_id)
        representative_ids.add(trial.representative_id)
        if trial.representative_fingerprint in signatures:
            raise ValueError(f"{trial.test_case}: repeated consumed representative values; changing IDs/context labels alone is insufficient")
        signatures.add(trial.representative_fingerprint)
        if not 1 <= trial.quantity <= 3 or not 1 <= trial.second_quantity <= 3:
            raise ValueError("Only conservatively permitted quantities 1..3 are supported")
        if not 1000 <= trial.viewport_width <= 2200 or not 700 <= trial.viewport_height <= 1600:
            raise ValueError("Viewport must remain a usable desktop size (1000..2200 by 700..1600)")
        if trial.test_case in {"TC01-I", "TC03-I"} and (not trial.email or EMAIL_RE.fullmatch(trial.email)):
            raise ValueError(f"{trial.test_case}: requires a nonempty malformed email representative")
        if trial.test_case in {"TC01-V", "TC03-V"} and not EMAIL_RE.fullmatch(trial.email):
            raise ValueError(f"{trial.test_case}: requires a syntactically valid email fixture")
        if trial.test_case in PRODUCT_CASES and not trial.product_fixture:
            raise ValueError(f"{trial.test_case}: product fixture is required")
        if trial.test_case == "TC04-V" and (not trial.second_product_fixture or trial.second_product_fixture == trial.product_fixture):
            raise ValueError("TC04-V requires two distinct product fixtures for complete cart extraction")


def ensure_not_reused(trials: list[Trial], results_path: Path) -> None:
    if not results_path.exists():
        return
    with results_path.open(encoding="utf-8-sig", newline="") as handle:
        existing = list(csv.DictReader(handle))
    for trial in trials:
        if any(row.get("trial_id") == trial.trial_id or row.get("representative_id") == trial.representative_id or row.get("representative_fingerprint") == trial.representative_fingerprint for row in existing):
            raise Blocked(f"Representative {trial.representative_id} was already attempted; add a genuinely different approved fixture row instead of replaying it")


def execution_fixture_gate(settings: Settings, trial: Trial) -> None:
    """Missing approval is a blocker, never a manufactured successful trial."""
    if trial.test_case in EMPTY_CASES:
        return
    catalog = settings.fixture_catalog
    unavailable = catalog.get("blocked_cases", {}).get(trial.test_case)
    if unavailable:
        reason = unavailable.get("reason", "Unavailable approved test prerequisites") if isinstance(unavailable, dict) else str(unavailable)
        raise Blocked(reason)
    def valid_authorized_email(value: str) -> None:
        if not value or not EMAIL_RE.fullmatch(value):
            raise Blocked("An approved syntactically valid test-controlled email is required")
        domain = value.rsplit("@", 1)[-1].lower()
        if domain in {"example.com", "example.org", "example.net"} or domain.endswith((".invalid", ".example", ".test", ".localhost")):
            raise Blocked("Reserved example email is a plan placeholder; replace with a distinct authorized test-controlled identity before submission")
    if trial.test_case in {"TC01-V", "TC03-V"}:
        valid_authorized_email(trial.email)
    if trial.test_case in PRODUCT_CASES:
        keys = [trial.product_fixture] + ([trial.second_product_fixture] if trial.test_case == "TC04-V" else [])
        for key in keys:
            product = catalog.get("products", {}).get(key, {})
            if not product.get("verified"):
                raise Blocked(f"Product fixture {key} has not been verified against the current UI")
    if trial.test_case in {"TC01-V", "TC01-I", "TC02-V"}:
        account = catalog.get("accounts", {}).get(trial.account_fixture, {})
        if not account.get("approved"):
            raise Blocked("An approved disposable account fixture is required")
        if trial.test_case in {"TC01-V", "TC01-I"} and not settings.allow_account_creation:
            raise Blocked("Registration submissions require per-action ALLOW_ACCOUNT_CREATION even for malformed-input tests")
        if trial.test_case == "TC01-V" and (not settings.allow_account_creation or not account.get("new_identity")):
            raise Blocked("Registration requires per-action ALLOW_ACCOUNT_CREATION and an approved unused identity; no bulk live signup")
        if trial.test_case in {"TC01-V", "TC02-V"}:
            account_email = os.getenv(account.get("email_env", ""), "")
            valid_authorized_email(account_email)
            if trial.test_case == "TC01-V" and account_email.casefold() != trial.email.casefold():
                raise Blocked("Registration representative email must match the approved fixture email environment variable")
        for env_name in account.get("registration_fields", {}).values():
            if not os.getenv(env_name):
                raise Blocked("An approved required registration field environment variable is missing")
    if trial.test_case in {"TC02-V", "TC03-V", "TC03-I"}:
        address = catalog.get("addresses", {}).get(trial.address_fixture, {})
        if not address.get("approved") or not address.get("synthetic"):
            raise Blocked("An approved synthetic contact/address fixture is required")
        if not settings.allow_contact_submission:
            raise Blocked("Checkout contact entry requires ALLOW_CONTACT_SUBMISSION=true")
        for env_name in address.get("fields", {}).values():
            if not os.getenv(env_name):
                raise Blocked("An approved required shipping/contact field environment variable is missing")
        if trial.test_case in {"TC02-V", "TC03-V"}:
            approved_email = os.getenv(address.get("email_env", ""), "")
            valid_authorized_email(approved_email)
            if trial.email and trial.email.casefold() != approved_email.casefold():
                raise Blocked("Checkout representative email must match the approved address/contact fixture email")

