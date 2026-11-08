"""Read-only public DOM inventory; never fills forms, adds items or clicks checkout.

Run: python tools/inspect_public_ui.py --inspect-public-ui
This is discovery evidence, not a test trial or statistical observation.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inspect-public-ui", action="store_true", required=True)
    parser.add_argument("--only", help="One named public page from the explicit allowlist")
    args = parser.parse_args()
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,1000")
    output = Path("docs/ui_inspection")
    output.mkdir(parents=True, exist_ok=True)
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(45)
    urls = {
        "home": "https://edenrobe.com/",
        "account": "https://edenrobe.com/account",
        "register": "https://edenrobe.com/account/register",
        "cart": "https://edenrobe.com/cart",
        "collection": "https://edenrobe.com/collections/all",
        "product_prime": "https://edenrobe.com/products/mens-perfume-100ml-ebmf-primeintense",
        "product_tuxedo": "https://edenrobe.com/products/tuxedo-100ml-ebmf-tuxedo100ml",
        "terms": "https://edenrobe.com/pages/terms-conditions",
        "privacy": "https://edenrobe.com/pages/privacy",
    }
    if args.only:
        if args.only not in urls:
            parser.error("--only must name a page in the public allowlist")
        urls = {args.only: urls[args.only]}
    try:
        for name, url in urls.items():
            record = {"requested_url": url, "timestamp": datetime.now(timezone.utc).isoformat(), "kind": "READ_ONLY_DISCOVERY_NOT_TRIAL"}
            try:
                driver.get(url)
                WebDriverWait(driver, 25).until(lambda d: d.execute_script("return document.readyState") == "complete")
                record.update(driver.execute_script("""
                    const attrs = e => Object.fromEntries([...e.attributes].map(a=>[a.name,a.value]));
                    return {url:location.href,title:document.title,
                      text:document.body.innerText.slice(0,45000),
                      forms:[...document.forms].map(e=>({attributes:attrs(e),text:e.innerText})),
                      inputs:[...document.querySelectorAll('input,select,textarea')].map(e=>({tag:e.tagName,attributes:attrs(e)})),
                      controls:[...document.querySelectorAll('button,a')].filter(e=>e.getClientRects().length && /account|log.?in|sign.?up|register|cart|checkout|continue|add to|size|sold out/i.test(e.innerText+' '+e.getAttribute('aria-label'))).map(e=>({tag:e.tagName,text:e.innerText,attributes:attrs(e)})),
                      headings:[...document.querySelectorAll('h1,h2')].map(e=>({tag:e.tagName,text:e.innerText,attributes:attrs(e)}))};
                """))
                parts = urlsplit(record["url"])
                record["url"] = urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))
                driver.save_screenshot(str(output / f"{name}.png"))
                # Public DOM only; no credentials, addresses or customer data entered.
                source = driver.page_source
                if name in {"account", "register"}:
                    # Account HTML contains transient OAuth state; retain the
                    # public forms/controls inventory and screenshot instead.
                    source = "<!-- Authentication body only; transient scripts and URL query omitted -->\n" + driver.execute_script("return document.querySelector('form')?.outerHTML || ''")
                (output / f"{name}.html").write_text(source, encoding="utf-8")
                print(name, record["url"], record["title"], flush=True)
            except Exception as exc:
                record["error"] = type(exc).__name__ + ": " + str(exc)[:300]
                print(name, record["error"], flush=True)
            (output / f"{name}.json").write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
