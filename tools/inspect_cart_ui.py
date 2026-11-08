"""Inspect an anonymous populated cart using two real products; never checkout.

This is authorized UI discovery, not a repeated/statistical case execution.
It creates no account and submits no contact, payment or order information.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from edenrobe_qa.config import ROOT, Settings
from edenrobe_qa.evidence import Evidence
from edenrobe_qa.pages import BasePage, CartPage, ProductPage
from edenrobe_qa.runner import create_driver


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", required=True)
    parser.add_argument("--permission", action="store_true", required=True)
    args = parser.parse_args()
    settings = Settings.load()
    settings.enforce_permissions(explicit_permission=args.permission, count=1, batch=False)
    output = ROOT / "docs/ui_inspection/populated_cart"
    output.mkdir(parents=True, exist_ok=True)
    driver = create_driver(settings)
    evidence = Evidence(driver, output)
    record = {"kind": "AUTHORIZED_ANONYMOUS_CART_UI_DISCOVERY_NOT_STATISTICAL_TRIAL", "timestamp": datetime.now(timezone.utc).isoformat()}
    try:
        product = ProductPage(driver, settings, evidence)
        selected = []
        driver.set_window_size(1600, 1000)
        for fixture_id in ("product-02", "product-01"):
            fixture = settings.fixture_catalog["products"][fixture_id]
            product.open(fixture["url"])
            title = product.visible("product_title").text.strip()
            assert title == fixture["title"]
            price = product.visible("product_price").text.strip()
            product.click("product_add")
            WebDriverWait(driver, settings.timeout).until(lambda d: any(title in e.text for e in d.find_elements(By.CSS_SELECTOR, "#Cart-Drawer")))
            selected.append({"title": title, "variant": fixture["variant_label"], "quantity": 1, "displayed_price": price})
        first, second = selected
        record["selected"] = [first, second]
        drawer = driver.find_elements(By.CSS_SELECTOR, "#Cart-Drawer")
        if drawer:
            (output / "drawer.html").write_text(drawer[0].get_attribute("outerHTML"), encoding="utf-8")
        cart = CartPage(driver, settings, evidence)
        cart.open_cart()
        cart.dismiss_overlays()
        root = cart.visible("cart_root")
        WebDriverWait(driver, settings.timeout).until(lambda _: all(item["title"] in root.text for item in record["selected"]))
        record.update(driver.execute_script("""
          const root=arguments[0];
          const attrs=e=>Object.fromEntries([...e.attributes].map(a=>[a.name,a.value]));
          return {url:location.href,text:root.innerText,
            controls:[...root.querySelectorAll('input,button,a,select')].map(e=>({tag:e.tagName,text:e.innerText,attributes:attrs(e),html:e.outerHTML})),
            headings:[...root.querySelectorAll('h1,h2,h3,h4')].map(e=>({text:e.innerText,html:e.outerHTML}))};
        """, root))
        (output / "cart.html").write_text(root.get_attribute("outerHTML"), encoding="utf-8")
        (output / "cart.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
        # Only anonymous products/quantities exist; preserve visible quantities.
        driver.save_screenshot(str(output / "cart.png"))
        print(json.dumps(record, indent=2, ensure_ascii=True), flush=True)
    except Exception as exc:
        record.update(error=f"{type(exc).__name__}: {str(exc).splitlines()[0]}", url=driver.current_url.split("?")[0], title=driver.title,
                      body=driver.find_element(By.TAG_NAME, "body").text[:20000])
        (output / "discovery_error.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
        (output / "discovery_error.html").write_text(driver.page_source, encoding="utf-8")
        driver.save_screenshot(str(output / "discovery_error.png"))
        print(json.dumps(record, ensure_ascii=True), flush=True)
        raise
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
