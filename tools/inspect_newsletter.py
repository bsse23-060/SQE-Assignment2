"""Read-only newsletter popup DOM inspection; does not submit forms or test cases."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inspect-public-ui", required=True, action="store_true")
    parser.add_argument("--headless", action="store_true")
    args = parser.parse_args()
    out = Path("docs/ui_inspection/newsletter")
    out.mkdir(parents=True, exist_ok=True)
    options = webdriver.ChromeOptions()
    if args.headless:
        options.add_argument("--headless=new")
    options.add_argument("--incognito")
    options.add_argument("--window-size=1296,802")
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(45)
    record = {"kind": "READ_ONLY_DISCOVERY_NOT_TRIAL", "timestamp": datetime.now(timezone.utc).isoformat()}
    try:
        driver.get("https://edenrobe.com/cart")
        host = WebDriverWait(driver, 30).until(lambda d: next(iter(d.find_elements(By.CSS_SELECTOR, "shopify-forms-embed")), False))
        root = host.shadow_root
        WebDriverWait(driver, 20).until(lambda _: root.find_elements(By.CSS_SELECTOR, "button"))
        record["host"] = host.get_attribute("outerHTML")
        record["buttons"] = [driver.execute_script("return {html:arguments[0].outerHTML,text:arguments[0].innerText}", e) for e in root.find_elements(By.CSS_SELECTOR, "button")]
        record["shadow_html"] = driver.execute_script("return arguments[0].shadowRoot?.innerHTML || null", host)
        (out / "shadow_dom.json").write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
        driver.save_screenshot(str(out / "popup.png"))
        print(json.dumps({"host": record["host"], "buttons": record["buttons"]}, ensure_ascii=True), flush=True)
    except TimeoutException:
        record["error"] = "Newsletter host/buttons did not appear within explicit wait"
        record["url"] = driver.current_url.split("?")[0]
        record["text"] = driver.find_element(By.TAG_NAME, "body").text[:15000]
        driver.save_screenshot(str(out / "popup_unavailable.png"))
        (out / "unavailable.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
        print(record["error"], flush=True)
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
