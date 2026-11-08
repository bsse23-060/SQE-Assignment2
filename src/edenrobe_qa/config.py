"""Explicit execution permissions; importing this module never opens a browser."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from dotenv import dotenv_values, load_dotenv

ROOT = Path(__file__).resolve().parents[2]


class Blocked(RuntimeError):
    """A required flow, fixture or authorized operation is unavailable."""


def boolean(value: object) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class Settings:
    base_url: str = "https://www.edenrobe.com"
    environment: str = "live"
    permission_granted: bool = False
    site_owner_permission: str = ""
    allow_repeated_trials: bool = False
    allow_account_creation: bool = False
    allow_contact_submission: bool = False
    terms_reviewed: bool = False
    headless: bool = True
    timeout: float = 20.0
    locators_path: Path = field(default_factory=lambda: ROOT / "config/locators.example.json")
    fixtures_path: Path = field(default_factory=lambda: ROOT / "config/fixtures.example.json")
    results_path: Path = field(default_factory=lambda: ROOT / "artifacts/results.csv")
    evidence_dir: Path = field(default_factory=lambda: ROOT / "artifacts/evidence")
    fixture_catalog: dict = field(default_factory=dict)

    @classmethod
    def load(cls, env_file: str | Path | None = None) -> "Settings":
        path = Path(env_file) if env_file else ROOT / "config/settings.env"
        if path.exists():
            load_dotenv(path, override=False)
        values = {**(dotenv_values(path) if path.exists() else {}), **os.environ}
        def get(key: str, default: object = "") -> object:
            return values.get(key, default)
        def location(key: str, default: str) -> Path:
            p = Path(str(get(key, default))).expanduser()
            return p if p.is_absolute() else ROOT / p
        result = cls(
            base_url=str(get("BASE_URL", "https://www.edenrobe.com")).rstrip("/"),
            environment=str(get("ENVIRONMENT", "live")),
            permission_granted=boolean(get("ALLOW_LIVE_EXECUTION", False)),
            site_owner_permission=str(get("SITE_OWNER_PERMISSION", "")),
            allow_repeated_trials=boolean(get("ALLOW_REPEATED_TRIALS", False)),
            allow_account_creation=boolean(get("ALLOW_ACCOUNT_CREATION", False)),
            allow_contact_submission=boolean(get("ALLOW_CONTACT_SUBMISSION", False)),
            terms_reviewed=boolean(get("TERMS_REVIEWED", False)),
            headless=boolean(get("HEADLESS", True)),
            timeout=float(get("EXPLICIT_WAIT_SECONDS", 20)),
            locators_path=location("LOCATORS_PATH", "config/locators.example.json"),
            fixtures_path=location("FIXTURES_PATH", "config/fixtures.example.json"),
            results_path=location("RESULTS_PATH", "artifacts/results.csv"),
            evidence_dir=location("EVIDENCE_DIR", "artifacts/evidence"),
        )
        parsed = urlparse(result.base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.username or parsed.password:
            raise ValueError("BASE_URL must be an http(s) URL without embedded credentials")
        if result.timeout <= 0:
            raise ValueError("EXPLICIT_WAIT_SECONDS must be positive")
        if result.fixtures_path.exists():
            result.fixture_catalog = json.loads(result.fixtures_path.read_text(encoding="utf-8-sig"))
        return result

    def enforce_permissions(self, *, explicit_permission: bool, count: int, batch: bool) -> None:
        if not explicit_permission or not self.permission_granted:
            raise Blocked("Execution requires --permission and ALLOW_LIVE_EXECUTION=true; dry-run is safe by default")
        if not self.terms_reviewed:
            raise Blocked("Review site terms and scope, then set TERMS_REVIEWED=true before execution")
        if count < 1:
            raise ValueError("No trial selected")
        if count > 1 and not batch:
            raise Blocked("More than one trial requires explicit --batch")
        if batch:
            if not self.allow_repeated_trials:
                raise Blocked("Repeated trials require ALLOW_REPEATED_TRIALS=true")
            permission = Path(self.site_owner_permission) if self.site_owner_permission else None
            if permission and not permission.is_absolute():
                permission = ROOT / permission
            if not permission or not permission.is_file() or permission.stat().st_size == 0:
                raise Blocked("Repeated trials require a nonempty documented SITE_OWNER_PERMISSION file covering the selected environment and scope")

