"""Evidence from real attempts only; inputs and configured secrets are redacted."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path


def redact(text: object, secrets: tuple[str, ...] = ()) -> str:
    value = str(text)
    for secret in sorted((x for x in secrets if len(x) >= 3), key=len, reverse=True):
        value = value.replace(secret, "[REDACTED]")
    value = re.sub(r"[\w.!#$%&'*+/=?^`{|}~-]+@[\w.-]+", "[EMAIL_REDACTED]", value)
    value = re.sub(r"(?i)(password|token|authorization|otp|secret)(\s*[:=]\s*)[^\s,;]+", r"\1\2[REDACTED]", value)
    value = re.sub(r"(?<!\w)\+?\d[\d ()-]{8,}\d(?!\w)", "[CONTACT_REDACTED]", value)
    return value


class Evidence:
    def __init__(self, driver, directory: str | Path, secrets: tuple[str, ...] = ()):
        self.driver = driver
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.log_path = self.directory / "execution.log"
        self.secrets = secrets
        self.screenshots: list[str] = []

    def log(self, message: object) -> None:
        with self.log_path.open("a", encoding="utf-8") as handle:
            handle.write(f"{datetime.now(timezone.utc).isoformat()} {redact(message, self.secrets)}\n")

    @staticmethod
    def _label(value: str) -> str:
        return re.sub(r"[^A-Za-z0-9_.-]+", "_", value)[:100] or "evidence"

    def screenshot(self, label: str = "final") -> str:
        if self.driver is None:
            self.log("No screenshot: browser was unavailable before UI execution")
            return ""
        # Mask input and contact values in the DOM before the Selenium screenshot;
        # record that masking occurred, preserving validation/error text.
        self.driver.execute_script("""
            document.querySelectorAll('input,textarea').forEach(el => {
                const cartQuantity = el.matches('input[type="number"][name="updates[]"]') && !!el.closest('#Cart, #Cart-Drawer');
                if (!cartQuantity && !['button','submit','checkbox','radio','hidden'].includes(el.type)) {
                    el.style.setProperty('color','transparent','important');
                    el.style.setProperty('text-shadow','none','important');
                    el.style.setProperty('background','#d9d9d9','important');
                }
            });
            const secrets = arguments[0];
            const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
            let node;
            while (node = walker.nextNode()) {
                if (['SCRIPT','STYLE','NOSCRIPT'].includes(node.parentNode?.nodeName)) continue;
                let value = node.textContent;
                secrets.forEach(secret => { if (secret.length >= 3) value = value.split(secret).join('[REDACTED]'); });
                value = value.replace(/[A-Z0-9._%+\\-]+@[A-Z0-9.\\-]+\\.[A-Z]{2,}/gi, '[EMAIL_REDACTED]');
                if (value !== node.textContent) node.textContent = value;
            }
        """, list(self.secrets))
        path = self.directory / f"{self._label(label)}.png"
        if not self.driver.save_screenshot(str(path)):
            raise RuntimeError("WebDriver did not save requested screenshot")
        self.screenshots.append(str(path))
        self.log(f"Screenshot captured; form values/contact text masked: {path.name}")
        return str(path)

    def save_json(self, label: str, data) -> str:
        path = self.directory / f"{self._label(label)}.json"
        path.write_text(redact(json.dumps(data, ensure_ascii=False, indent=2, default=str), self.secrets), encoding="utf-8")
        self.log(f"Evidence JSON saved: {path.name}")
        return str(path)

