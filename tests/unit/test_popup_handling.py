"""Newsletter-overlay regression checks using a local synthetic shadow DOM.

No store access, test result logging, accounts or cart mutations occur here.
The optional browser checks use only data: URLs and Selenium's fresh temporary
profile. Opt in with SQE_LOCAL_BROWSER_TESTS=1; ordinary unit runs remain inert.
The local fixture selectors below are deliberately not Edenrobe locator claims.
"""
from __future__ import annotations

import json
import os
from types import SimpleNamespace
from unittest.mock import Mock
from urllib.parse import quote

import pytest
from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait

from edenrobe_qa.config import Blocked
from edenrobe_qa.pages import BasePage


BROWSER = pytest.mark.skipif(
    os.environ.get("SQE_LOCAL_BROWSER_TESTS") != "1",
    reason="Opt-in local Chrome regression: set SQE_LOCAL_BROWSER_TESTS=1 (data URLs only)",
)


def local_inventory():
    return {
        "locators": {
            "cart_continue_empty": {
                "by": "css selector", "value": "#continue-shopping", "verified": True,
                "evidence": "Local synthetic regression fixture, not store evidence",
                "safe_navigation": True,
            },
        },
        "dismissible_overlays": [{
            "name": "newsletter", "host": "shopify-forms-embed#app-embed-container-1092204", "shadow": True,
            "close_selector": 'section[role="dialog"][aria-label="Subscribe to Our Newsletter"] [role="button"][aria-label="Close modal"]', "verified": True,
            "evidence": "Local synthetic regression fixture, not store evidence",
        }],
    }


@pytest.fixture(scope="module")
def local_chrome():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1280,900")
    driver = webdriver.Chrome(options=options)
    driver.implicitly_wait(0)
    driver.set_page_load_timeout(10)
    try:
        yield driver
    finally:
        driver.quit()


def load_local_page(driver, tmp_path, *, overlay=None, close_delay_ms=0, label="Continue Shopping"):
    fixture = """<!doctype html><html><head><style>
      body { margin:0; font-family:sans-serif; }
      #continue-shopping { position:absolute; left:400px; top:300px; width:240px;
        padding:20px; background:#111; color:white; text-align:center; }
      shopify-forms-embed,unknown-overlay { position:fixed; inset:0; z-index:9999; }
    </style></head><body>
      <a id="continue-shopping" href="#browsing">TARGET_LABEL</a>
      <script>
        window.events = {target:[],close:[]};
        document.querySelector('#continue-shopping').addEventListener('click', event => {
          window.events.target.push(event.isTrusted);
        });
      </script>
    </body></html>""".replace("TARGET_LABEL", label)
    driver.get("data:text/html;charset=utf-8," + quote(fixture))
    if overlay:
        driver.execute_script("""
            const host = document.createElement(arguments[0]);
            if (arguments[0] === 'shopify-forms-embed') host.id = 'app-embed-container-1092204';
            const root = host.attachShadow({mode:'open'});
            root.innerHTML = '<section role="dialog" aria-label="Subscribe to Our Newsletter" style="position:fixed;inset:0;background:#dddddd">Newsletter dialog</section>';
            document.body.appendChild(host);
            setTimeout(() => {
              const close = document.createElement('span');
              close.setAttribute('role', 'button'); close.setAttribute('tabindex', '0');
              close.setAttribute('aria-label', 'Close modal');
              close.textContent = 'Close';
              close.style = 'position:fixed;right:30px;top:30px;z-index:2;padding:15px';
              close.addEventListener('click', event => {
                window.events.close.push(event.isTrusted);
                host.style.display = 'none';
              });
              root.querySelector('section').appendChild(close);
            }, arguments[1]);
        """, overlay, close_delay_ms)
        WebDriverWait(driver, 2).until(lambda d: d.execute_script("return !!document.querySelector(arguments[0])?.shadowRoot", overlay))
    path = tmp_path / "local-popup-locators.json"
    path.write_text(json.dumps(local_inventory()), encoding="utf-8")
    settings = SimpleNamespace(timeout=1.5, locators_path=path, base_url="https://local-fixture.invalid")
    return BasePage(driver, settings, Mock())


def test_missing_optional_overlay_configuration_performs_no_browser_operations():
    page = BasePage.__new__(BasePage)
    page.inventory, page.driver, page.evidence = {}, Mock(), Mock()
    assert page.dismiss_overlays() is False
    assert page.driver.mock_calls == []


def test_role_button_cannot_disguise_a_newsletter_submit_control():
    page = BasePage.__new__(BasePage)
    page.inventory, page.driver, page.evidence = local_inventory(), Mock(), Mock()
    control = Mock()
    control.tag_name = "button"
    control.is_displayed.return_value = True
    control.is_enabled.return_value = True
    control.get_attribute.side_effect = {
        "aria-label": "Close modal", "role": "button", "type": "submit",
    }.get
    host = Mock()
    host.shadow_root.find_elements.return_value = [control]
    page.driver.find_elements.return_value = [host]
    with pytest.raises(Blocked, match="non-submit close control"):
        page.dismiss_overlays()
    control.click.assert_not_called()


@BROWSER
def test_local_shadow_newsletter_is_closed_natively_before_continue(local_chrome, tmp_path):
    page = load_local_page(local_chrome, tmp_path, overlay="shopify-forms-embed")
    page.click("cart_continue_empty")
    assert local_chrome.execute_script("return window.events") == {"close": [True], "target": [True]}
    assert local_chrome.execute_script("return document.querySelector('shopify-forms-embed').style.display") == "none"


@BROWSER
def test_delayed_shadow_close_control_is_waited_for_without_fixed_sleep(local_chrome, tmp_path):
    page = load_local_page(local_chrome, tmp_path, overlay="shopify-forms-embed", close_delay_ms=250)
    page.click("cart_continue_empty")
    assert local_chrome.execute_script("return window.events") == {"close": [True], "target": [True]}


@BROWSER
def test_page_without_popup_uses_native_continue_click(local_chrome, tmp_path):
    page = load_local_page(local_chrome, tmp_path)
    page.click("cart_continue_empty")
    assert local_chrome.execute_script("return window.events") == {"close": [], "target": [True]}


@BROWSER
def test_unknown_overlay_is_not_removed_or_force_clicked(local_chrome, tmp_path):
    page = load_local_page(local_chrome, tmp_path, overlay="unknown-overlay")
    with pytest.raises(Blocked):
        page.click("cart_continue_empty")
    assert local_chrome.execute_script("return window.events") == {"close": [], "target": []}
    assert local_chrome.execute_script("return getComputedStyle(document.querySelector('unknown-overlay')).display") != "none"


@BROWSER
def test_final_order_control_stays_blocked_after_newsletter_handling(local_chrome, tmp_path):
    page = load_local_page(local_chrome, tmp_path, overlay="shopify-forms-embed", label="Place Order")
    with pytest.raises(Blocked):
        page.click("cart_continue_empty")
    assert local_chrome.execute_script("return window.events.target") == []
