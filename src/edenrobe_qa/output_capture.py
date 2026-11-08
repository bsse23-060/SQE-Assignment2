"""PNG views of captured pytest logs, using local-only HTML in Chrome.

These images are explicitly labelled rendered log snapshots. They are neither
desktop-terminal screenshots nor screenshots of the store UI. Keep the source
text log and the real Selenium evidence beside them. The caller redacts the
captured text before passing it here.
"""
from __future__ import annotations

import html
from math import ceil
from pathlib import Path
import textwrap
from urllib.parse import quote

from selenium.webdriver.support.ui import WebDriverWait

WRAP_COLUMNS = 110
LINES_PER_PAGE = 45
CAPTURE_LABEL = "Captured execution output — rendered from saved log; not a desktop terminal screenshot"


def _lines(text: str) -> list[str]:
    """Wrap for readability without discarding whitespace or blank log lines."""
    wrapper = textwrap.TextWrapper(
        width=WRAP_COLUMNS, expand_tabs=True, replace_whitespace=False,
        drop_whitespace=False, break_long_words=True, break_on_hyphens=False,
    )
    result = []
    for line in text.split("\n"):
        result.extend(wrapper.wrap(line.removesuffix("\r")) or [""])
    return result


def _document(lines: list[str], *, title: str, outcome: str, page: int) -> str:
    # Every captured byte that could become markup is escaped. The restrictive
    # CSP is additional protection against a captured traceback loading assets.
    return """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'none'; img-src 'none'; frame-src 'none'">
<title>Captured execution output</title><style>
* { box-sizing:border-box; }
html,body { margin:0; padding:0; background:#141922; color:#e5eaf2; }
body { padding:24px; font-family:Consolas,'Courier New',monospace; }
header { padding-bottom:14px; border-bottom:1px solid #455267; }
h1 { margin:0 0 8px; font-size:20px; line-height:26px; overflow-wrap:anywhere; }
.notice { font-size:12px; line-height:18px; color:#b9c7db; }
.meta { margin-top:8px; font-size:14px; line-height:20px; color:#f2d88b; overflow-wrap:anywhere; }
pre { white-space:pre-wrap; overflow-wrap:anywhere; word-break:break-word;
      margin:18px 0 0; font-size:14px; line-height:20px; tab-size:4; }
</style></head><body><header><h1>""" + html.escape(title) + """</h1>
<div class="notice">""" + html.escape(CAPTURE_LABEL) + """</div>
<div class="meta">Recorded outcome: """ + html.escape(outcome) + f" | Output page {page}</div></header><pre>" + html.escape("\n".join(lines)) + "</pre></body></html>"


def _new_driver():
    from selenium import webdriver
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1280,1400")
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(20)
    return driver


def capture_output_png(
    text: str,
    destination: Path,
    *,
    title: str,
    outcome: str,
    driver=None,
) -> list[Path]:
    """Save every wrapped log line in one or more honestly labelled PNG pages.

    The first image uses ``destination``; later images use ``stem_02.png``, etc.
    Chrome visits only ``data:`` URLs. An injected driver is never closed here.
    The function refuses to overwrite an existing image or knowingly crop log
    content. Rendering failures propagate; they must not become a test PASS.
    """
    destination = Path(destination)
    if destination.suffix.lower() != ".png":
        raise ValueError("Captured output destination must end with .png")
    if len(title) > 200 or len(outcome) > 80:
        raise ValueError("Captured output title/outcome metadata exceeds display limits")
    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite captured output: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    lines = _lines(text)
    pending = [lines[index:index + LINES_PER_PAGE] for index in range(0, len(lines), LINES_PER_PAGE)]
    captured: list[Path] = []
    owns_driver = driver is None
    browser = driver if driver is not None else _new_driver()
    try:
        browser.set_window_size(1280, 1400)
        while pending:
            chunk = pending.pop(0)
            number = len(captured) + 1
            document = _document(chunk, title=title, outcome=outcome, page=number)
            browser.get("data:text/html;charset=utf-8," + quote(document))
            WebDriverWait(browser, 15).until(lambda d: d.execute_script("return document.readyState") == "complete")
            dimensions = browser.execute_script("""
                return {
                    contentHeight: Math.ceil(document.body.getBoundingClientRect().height),
                    frameHeight: Math.max(0, window.outerHeight - window.innerHeight)
                };
            """)
            # Resize the browser itself before taking its genuine screenshot.
            # Body height is content-sized, unlike document scrollHeight, which
            # is at least the current viewport height and would preserve a large
            # blank area on short logs. Account for Chrome's outer/inner gap.
            desired_height = ceil(dimensions["contentHeight"] + dimensions["frameHeight"] + 2)
            browser.set_window_size(1280, min(1400, max(320, desired_height)))
            fits = browser.execute_script("""
                return document.documentElement.scrollHeight <= window.innerHeight + 1 &&
                       document.documentElement.scrollWidth <= window.innerWidth + 1;
            """)
            if not fits:
                # Font fallback or wide Unicode can produce extra visual rows.
                # Split based on real layout instead of clipping those rows.
                if len(chunk) <= 1:
                    raise RuntimeError("Captured output cannot fit the bounded screenshot viewport without cropping")
                split = len(chunk) // 2
                pending[0:0] = [chunk[:split], chunk[split:]]
                continue
            path = destination if number == 1 else destination.with_name(f"{destination.stem}_{number:02d}{destination.suffix}")
            if path.exists():
                raise FileExistsError(f"Refusing to overwrite captured output: {path}")
            if not browser.save_screenshot(str(path)) or not path.is_file():
                raise RuntimeError(f"Chrome did not save the captured output image: {path}")
            if not path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
                raise RuntimeError(f"Chrome output is not a PNG: {path}")
            captured.append(path)
        return captured
    finally:
        if owns_driver:
            browser.quit()
