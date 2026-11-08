"""Page objects with a verified-locator contract and a final-order click barrier.

Public inventory is in config/locators.example.json. Unknown controls are deliberately
null: an owner-approved UI inspection must verify them before those flows execute.
No HTTP/cart mutation shortcuts, OTP automation, or fallback guessed selectors exist.
"""
from __future__ import annotations

import json
import os
import re
from decimal import Decimal
from urllib.parse import urljoin, urlparse

from selenium.common.exceptions import (
    ElementClickInterceptedException,
    ElementNotInteractableException,
    DetachedShadowRootException,
    NoSuchShadowRootException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from .config import Blocked


FORBIDDEN_ACTION = re.compile(r"\bpay\b|place\s*(?:an?\s*)?order|submit\s*(?:an?\s*)?order|confirm|complete\s*(?:(?:an?\s*)?order|checkout|purchase)|\bcod\b|cash.on.delivery|buy\s*(?:it\s*)?now|make\s*(?:a\s*)?payment", re.I)
CLICK_KEYS = {"product_add", "cart_continue_empty", "cart_continue_populated", "cart_checkout", "account_submit", "registration_submit", "checkout_next", "registered_checkout_entry"}


def money(text: str) -> Decimal:
    """Parse the observed PKR format, preserving decimal arithmetic."""
    values = re.findall(r"\d[\d,]*(?:\.\d{1,2})?", text)
    if len(values) != 1:
        raise Blocked("Ambiguous displayed price; verify currency/discount locator before comparison")
    return Decimal(values[0].replace(",", ""))


class BasePage:
    def __init__(self, driver, settings, evidence):
        self.driver, self.settings, self.evidence = driver, settings, evidence
        self.wait = WebDriverWait(driver, settings.timeout)
        self.inventory = json.loads(settings.locators_path.read_text(encoding="utf-8-sig"))
        self.locators = self.inventory["locators"]

    def locator(self, key):
        entry = self.locators.get(key, {})
        if not entry.get("verified") or not entry.get("value") or not entry.get("evidence"):
            raise Blocked(f"Locator '{key}' is unverified; inspect this UI and record evidence before execution")
        if entry.get("by", "css selector") not in {By.CSS_SELECTOR, By.ID, By.XPATH, By.NAME, By.LINK_TEXT}:
            raise Blocked(f"Unsupported locator strategy for {key}")
        return (entry.get("by", "css selector"), entry["value"])

    def require(self, *keys):
        for key in keys:
            self.locator(key)

    def open(self, path):
        url = urljoin(self.settings.base_url + "/", path)
        target = urlparse(url)
        base = urlparse(self.settings.base_url)
        if (target.scheme != base.scheme or target.port != base.port or target.username or target.password
                or target.hostname not in {base.hostname, (base.hostname or "").removeprefix("www."), "www." + (base.hostname or "").removeprefix("www.")}):
            raise Blocked("Fixture navigation must stay on the configured store origin")
        self.driver.get(url)
        self.wait.until(lambda d: d.execute_script("return document.readyState") == "complete")
        self.evidence.log(f"Opened {target.path or '/'} (URL query omitted)")

    def visible(self, key, root=None):
        locator = self.locator(key)
        if root is not None:
            return self.wait.until(lambda _: next((e for e in root.find_elements(*locator) if e.is_displayed()), False))
        return self.wait.until(EC.visibility_of_element_located(locator))

    def present(self, key):
        return any(e.is_displayed() for e in self.driver.find_elements(*self.locator(key)))

    def require_action(self, key):
        if key not in CLICK_KEYS:
            raise Blocked(f"Action {key} is outside the explicit safe navigation allowlist")
        self.locator(key)
        entry = self.locators[key]
        if not entry.get("safe_navigation"):
            raise Blocked(f"Action {key} lacks a reviewed safe-navigation designation")

    def click(self, key):
        self.require_action(key)
        locator = self.locator(key)

        def normal_click(_):
            # Visibility/enabled alone does not mean a delayed modal has stopped
            # intercepting the click. Dismiss only inspected optional overlays,
            # reacquire the target, then use the real WebDriver click.
            try:
                self.dismiss_overlays()
                element = EC.element_to_be_clickable(locator)(self.driver)
                if not element:
                    return False
                self.safe_click_element(element)
                return True
            except (ElementClickInterceptedException, ElementNotInteractableException, StaleElementReferenceException):
                return False

        try:
            self.wait.until(normal_click)
        except TimeoutException as exc:
            raise Blocked(f"Control '{key}' remains obscured or unavailable after explicit wait; only verified optional popup dismissal was attempted") from exc
        self.evidence.log(f"Clicked reviewed control {key}")

    def dismiss_overlays(self):
        """Close inspected optional newsletter UI through its visible close control.

        Never removes DOM, forces a JavaScript click, submits a form, or touches
        an unknown modal or authentication/CAPTCHA challenge. Absence is normal.
        """
        dismissed = False
        for popup in self.inventory.get("dismissible_overlays", []):
            if not popup.get("verified") or not popup.get("evidence"):
                continue
            if popup.get("name") != "newsletter" or not popup.get("host") or not popup.get("close_selector"):
                continue
            for host in self.driver.find_elements(By.CSS_SELECTOR, popup["host"]):
                try:
                    scope = host.shadow_root if popup.get("shadow") else host
                    controls = scope.find_elements(By.CSS_SELECTOR, popup["close_selector"])
                    for control in controls:
                        if not control.is_displayed() or not control.is_enabled():
                            continue
                        label = (control.get_attribute("aria-label") or "").strip().casefold()
                        role = control.get_attribute("role")
                        tag = control.tag_name.lower()
                        if not label.startswith("close") or not (
                            (tag in {"span", "div"} and role == "button")
                            or (tag == "button" and control.get_attribute("type") == "button")
                        ):
                            raise Blocked("Newsletter dismissal selector is not an inspected non-submit close control")
                        self.safe_click_element(control)
                        def no_longer_visible(_):
                            try:
                                current_scope = host.shadow_root if popup.get("shadow") else host
                                return not any(e.is_displayed() for e in current_scope.find_elements(By.CSS_SELECTOR, popup["close_selector"]))
                            except (NoSuchShadowRootException, DetachedShadowRootException, StaleElementReferenceException):
                                return True
                        self.wait.until(no_longer_visible)
                        self.evidence.log("Dismissed optional newsletter popup through its verified Close modal control")
                        dismissed = True
                except (NoSuchShadowRootException, DetachedShadowRootException, StaleElementReferenceException):
                    # A delayed render may not have attached a shadow root yet.
                    continue
        return dismissed

    def safe_click_element(self, element):
        """Check the current control identity immediately before every UI click."""
        label = " ".join([element.text] + [element.get_attribute(a) or "" for a in ("aria-label", "value", "title")]).strip()
        if not label:
            raise Blocked("Unlabelled actionable control refused; verify its visible/accessibility label")
        identity = " ".join([element.text] + [element.get_attribute(a) or "" for a in ("aria-label", "value", "title", "id", "name", "formaction", "href")])
        if FORBIDDEN_ACTION.search(identity):
            raise Blocked("Final order/payment/COD or unknown confirmation control refused")
        element.click()
        self.last_clicked_element = element

    def fill(self, key, value):
        element = self.visible(key)
        if element.tag_name.lower() == "select":
            Select(element).select_by_visible_text(value)
        else:
            element.clear()
            element.send_keys(value)
        self.evidence.log(f"Filled {key}; value omitted")


class CatalogPage(BasePage):
    def assert_browsing(self):
        path = urlparse(self.driver.current_url).path.rstrip("/")
        key = "catalog_collection_browsing" if path.startswith("/collections/") else "catalog_browsing"
        product = self.visible(key)
        assert path != "/cart", "Continue shopping did not leave cart"
        self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", product)


class ProductPage(BasePage):
    def preflight(self, fixture_id, quantity):
        fixture = self.settings.fixture_catalog.get("products", {}).get(fixture_id, {})
        if not fixture.get("verified") or not fixture.get("url"):
            raise Blocked(f"Product fixture {fixture_id} is unverified")
        if quantity not in fixture.get("permitted_quantities", [1]):
            raise Blocked("Requested quantity not verified as permitted for this product")
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
            raise Blocked("Product quantity must be a positive integer")
        if quantity > 1 and self.inventory.get("product_add_opens_drawer", True):
            raise Blocked("Repeated adds need verified drawer dismissal; use a quantity-1 fixture")
        for control in fixture.get("variant_controls", []):
            if not control.get("verified") or not control.get("evidence") or not control.get("value"):
                raise Blocked("Product variant control is unverified")
            if control.get("by", "css selector") not in {By.CSS_SELECTOR, By.ID}:
                raise Blocked("Unsupported variant locator")
        self.require("product_title", "product_price", "product_add")
        if self.inventory.get("product_add_confirmation") == "cart_drawer":
            self.require("cart_drawer_rows", "cart_drawer_title", "cart_drawer_quantity")
        else:
            self.require("cart_count")
        self.require_action("product_add")
        return fixture

    def add(self, fixture_id, quantity):
        fixture = self.preflight(fixture_id, quantity)
        self.open(fixture["url"])
        title = self.visible("product_title").text.strip()
        assert title == fixture["title"], "Verified product identity changed"
        for control in fixture.get("variant_controls", []):
            # Only evidence-backed fixture controls; no generic guessed size selectors.
            if not control.get("verified") or not control.get("evidence"):
                raise Blocked("Product variant control is unverified")
            if control.get("by", "css selector") not in {By.CSS_SELECTOR, By.ID}:
                raise Blocked("Unsupported variant locator")
            element = self.wait.until(EC.presence_of_element_located((control.get("by", "css selector"), control["value"])))
            if element.tag_name.lower() == "select":
                Select(element).select_by_visible_text(control["option"])
            elif not element.is_selected():
                # Observed radio labels may be needed for a hidden radio.
                label = control.get("label_selector")
                if not label:
                    raise Blocked("Variant is not preselected; a verified visible label selector is required")
                self.safe_click_element(self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, label))))
            assert element.is_selected() if element.tag_name.lower() != "select" else True, "Variant selection failed"
        unit_price = money(self.visible("product_price").text)
        for _ in range(quantity):
            drawer_mode = self.inventory.get("product_add_confirmation") == "cart_drawer"
            count = None if drawer_mode else int(self.visible("cart_count").text.strip())
            self.click("product_add")
            if drawer_mode:
                expected_title = fixture.get("cart_title", title)
                def added(_):
                    try:
                        self.dismiss_overlays()
                    except (ElementClickInterceptedException, ElementNotInteractableException, StaleElementReferenceException):
                        return False
                    for row in self.driver.find_elements(*self.locator("cart_drawer_rows")):
                        try:
                            label = row.find_element(*self.locator("cart_drawer_title"))
                            actual_title = " ".join((label.get_attribute("textContent") or label.text).split())
                            if (row.is_displayed() and label.is_displayed() and actual_title == " ".join(expected_title.split())
                                    and int(row.find_element(*self.locator("cart_drawer_quantity")).get_attribute("value")) == quantity):
                                return True
                        except StaleElementReferenceException:
                            return False
                    return False
                try:
                    self.wait.until(added)
                except TimeoutException as exc:
                    raise Blocked(f"Add-to-cart drawer did not confirm '{expected_title}' at quantity {quantity} after popup handling") from exc
            else:
                self.wait.until(lambda _: int(self.visible("cart_count").text.strip()) == count + 1)
        return {"title": title, "cart_title": fixture.get("cart_title", title), "variant": fixture.get("variant_label", ""), "quantity": quantity, "unit_price": str(unit_price)}


class CartPage(BasePage):
    POPULATED_KEYS = ("cart_rows", "cart_item_title", "cart_item_variant", "cart_item_quantity", "cart_item_line_total", "cart_subtotal")

    def open_cart(self):
        self.open("/cart")
        self.visible("cart_root")

    def assert_empty(self):
        # The cart can be visible behind the optional marketing modal. Capture
        # evidence only after dismissing any currently displayed known popup.
        self.wait.until(lambda _: self._empty_cart_unobscured())
        heading = self.visible("cart_empty")
        assert heading.text.strip().lower() == "your cart is empty", "Empty-cart message changed"
        assert int(self.visible("cart_count").text.strip()) == 0, "Header contradicts empty cart"
        root, empty = self.visible("cart_root"), self.visible("cart_empty_region")
        # The inspected empty cart contains exactly this child, with no row container.
        assert self.driver.execute_script("return arguments[0].children.length === 1 && arguments[0].firstElementChild === arguments[1]", root, empty), "Unexpected nonempty cart DOM content"
        self.evidence.save_json("cart_snapshot", {"items": [], "count": 0, "state": "empty"})

    def _empty_cart_unobscured(self):
        try:
            self.dismiss_overlays()
            return True
        except (ElementClickInterceptedException, ElementNotInteractableException, StaleElementReferenceException):
            return False

    def snapshot(self):
        self.require(*self.POPULATED_KEYS)
        rows = self.wait.until(lambda d: [e for e in d.find_elements(*self.locator("cart_rows")) if e.is_displayed()])
        items = []
        for row in rows:
            qty = self.visible("cart_item_quantity", row)
            quantity = int(qty.get_attribute("value") or qty.text)
            assert quantity > 0, "Populated cart line has a nonpositive quantity"
            line_total = money(self.visible("cart_item_line_total", row).text)
            if self.inventory.get("cart_unit_price_mode") == "derived_from_line_total":
                unit_price = line_total / quantity
                price_source = "Derived from displayed cart line total / quantity; compared to independently captured product-page unit price"
            else:
                unit_price = money(self.visible("cart_item_price", row).text)
                price_source = "Displayed cart unit price"
            items.append({
                "title": self.visible("cart_item_title", row).text.strip(),
                "variant": self.visible("cart_item_variant", row).text.strip(),
                "quantity": quantity,
                "unit_price": str(unit_price),
                "unit_price_source": price_source,
                "line_total": str(line_total),
            })
        subtotal = money(self.visible("cart_subtotal").text)
        self.evidence.save_json("cart_snapshot", {"items": items, "subtotal": str(subtotal),
                                                "subtotal_source": self.inventory.get("cart_total_source", "Displayed cart subtotal")})
        return items, subtotal

    def assert_matches(self, expected):
        items, subtotal = self.snapshot()
        assert len(items) == len(expected), "Cart line count differs from selected items"
        for want in expected:
            matches = [item for item in items if item["title"] == want.get("cart_title", want["title"]) and (not want["variant"] or re.search(r"(?<!\w)" + re.escape(want["variant"]) + r"(?!\w)", item["variant"], re.I))]
            assert len(matches) == 1, "Expected product/variant missing or duplicated"
            item = matches[0]
            assert item["quantity"] == want["quantity"], "Cart quantity differs"
            assert Decimal(item["unit_price"]) == Decimal(want["unit_price"]), "Cart unit price differs"
            assert Decimal(item["line_total"]) == Decimal(want["unit_price"]) * want["quantity"], "Unexpected line discount/price; classify and review pricing oracle"
        assert sum(Decimal(item["line_total"]) for item in items) == subtotal, "Cart subtotal differs from line sum"
        return items, subtotal


class AccountPage(BasePage):
    def registration_ready(self):
        if not self.inventory.get("registration_supported", False):
            self.open("/account/register")
            raise Blocked("Inspected registration route redirects to Shopify Sign in; first-time account creation and verification are unverified")
        self.require("registration_email", "registration_submit", "authenticated_identity")
        self.require_action("registration_submit")

    def fixture(self, trial):
        fixture = self.settings.fixture_catalog.get("accounts", {}).get(trial.account_fixture, {})
        if not fixture.get("approved"):
            raise Blocked("Approved test-owned identity required")
        return fixture

    def authenticated(self):
        return self.present("authenticated_identity")

    def login(self, trial):
        fixture = self.fixture(trial)
        self.require("authenticated_identity")
        expected_identity = os.getenv(fixture.get("email_env", ""))
        if not expected_identity:
            raise Blocked("Approved account identity environment variable is missing")
        mode = self.inventory.get("auth_mode", "unverified")
        if mode == "manual":
            if self.settings.headless:
                raise Blocked("Manual legitimate authentication needs HEADLESS=false; OTP is never automated")
            self.open("/account")
            self.evidence.log("Waiting for legitimate manual authentication; no OTP requested by automation")
            try:
                self.wait.until(lambda _: self.authenticated())
            except TimeoutException as exc:
                raise Blocked("Legitimate manual authentication unavailable or timed out") from exc
        elif mode == "password":
            self.require("account_email", "account_password", "account_submit")
            self.require_action("account_submit")
            email, password = os.getenv(fixture.get("email_env", "")), os.getenv(fixture.get("password_env", ""))
            if not email or not password:
                raise Blocked("Approved account secret environment variables are missing")
            self.open("/account")
            self.fill("account_email", email)
            self.fill("account_password", password)
            self.click("account_submit")
            self.visible("authenticated_identity")
        else:
            raise Blocked("Current Shopify sign-in requires legitimate verification; authenticated-state locator/session unverified")
        assert expected_identity.casefold() in self.visible("authenticated_identity").text.casefold(), "Authenticated identity does not match approved test fixture"

    def registration_fields(self, trial, *, negative=False):
        fixture = self.fixture(trial)
        if not self.settings.allow_account_creation:
            raise Blocked("Registration submission requires ALLOW_ACCOUNT_CREATION even for malformed-email testing")
        if not negative:
            approved_email = os.getenv(fixture.get("email_env", ""))
            if not fixture.get("new_identity") or not approved_email or approved_email.casefold() != trial.email.casefold():
                raise Blocked("Registration email must match the approved unused identity fixture")
        fields = {}
        for key, env_name in fixture.get("registration_fields", {}).items():
            if key == "registration_email" or key in CLICK_KEYS:
                raise Blocked("Additional registration fields must not replace the email under test or action controls")
            self.locator(key)
            value = os.getenv(env_name)
            if not value:
                raise Blocked("Approved registration field value missing")
            fields[key] = value
        return fields

    def register(self, trial):
        self.registration_ready()
        fields = self.registration_fields(trial)
        self.open(self.inventory.get("registration_path", "/account/register"))
        self.fill("registration_email", trial.email)
        for key, value in fields.items():
            self.fill(key, value)
        self.click("registration_submit")
        self.visible("authenticated_identity")
        assert trial.email.casefold() in self.visible("authenticated_identity").text.casefold(), "New account not visibly authenticated as expected identity"

    def invalid_registration(self, trial):
        self.registration_ready()
        self.require("registration_email_error")
        fields = self.registration_fields(trial, negative=True)
        self.open(self.inventory.get("registration_path", "/account/register"))
        self.fill("registration_email", trial.email)
        for key, value in fields.items():
            self.fill(key, value)
        self.click("registration_submit")
        self.assert_email_rejected("registration_email", "registration_email_error")
        assert not self.authenticated(), "Invalid registration unexpectedly authenticated"

    def assert_email_rejected(self, field_key, error_key):
        def rejected(_):
            # Reacquire the field after a render. A generic validity message is
            # not proof of rejection on novalidate/formnovalidate forms.
            field = self.visible(field_key)
            if field.get_attribute("aria-invalid") == "true" and self.present(error_key):
                return True
            control = getattr(self, "last_clicked_element", None)
            if control is None:
                return False
            form = field.get_property("form")
            if (form is None or form.get_property("noValidate")
                    or control.get_property("form") != form
                    or control.get_property("formNoValidate")
                    or control.get_property("type") not in {"submit", "image"}):
                return False
            return self.driver.execute_script("""
                const field = arguments[0];
                return !!field.validity && field.validity.typeMismatch &&
                    !!field.validationMessage;
            """, field)
        try:
            self.wait.until(rejected)
        except TimeoutException as exc:
            raise AssertionError("Malformed email was not specifically rejected") from exc
        self.evidence.log("Malformed email rejected by field-specific browser/inline validation")


class CheckoutPage(AccountPage):
    def ready(self, negative=False, trial=None):
        self.require("cart_checkout", "checkout_email", "checkout_cart_title", "checkout_cart_quantity", "checkout_prepayment", "checkout_guest_indicator")
        if negative:
            self.require("checkout_next", "checkout_email_error")
        elif self.inventory.get("checkout_requires_safe_next", False):
            self.require("checkout_next")
        if not self.inventory.get("checkout_reviewed_safe", False):
            raise Blocked("Checkout stages/final-order boundary have not been inspected with an authorized fixture")
        self.require_action("cart_checkout")
        if negative or self.inventory.get("checkout_requires_safe_next", False):
            self.require_action("checkout_next")
        if trial is not None:
            self.contact_values(trial)

    def contact_values(self, trial):
        address = self.settings.fixture_catalog.get("addresses", {}).get(trial.address_fixture, {})
        fields = address.get("fields", {})
        if not address.get("approved") or not address.get("synthetic") or not self.settings.allow_contact_submission or not fields:
            raise Blocked("Approved shipping/contact fields and verified selectors required")
        approved_email = os.getenv(address.get("email_env", ""), "")
        email = trial.email or approved_email
        if not email or (trial.test_case != "TC03-I" and (not approved_email or email.casefold() != approved_email.casefold())):
            raise Blocked("Checkout email must match the approved synthetic contact fixture")
        values = {"checkout_email": email}
        for key, env_name in fields.items():
            if key == "checkout_email" or key in CLICK_KEYS:
                raise Blocked("Additional checkout fields must not replace the email under test or action controls")
            self.locator(key)
            value = os.getenv(env_name)
            if not value:
                raise Blocked("Approved shipping/contact value missing")
            values[key] = value
        return values

    def contact(self, trial):
        for key, value in self.contact_values(trial).items():
            self.fill(key, value)

    def checkpoint(self, trial, expected, logged_in=False):
        self.ready(trial=trial)
        self.click("cart_checkout")
        self.contact(trial)
        if self.inventory.get("checkout_requires_safe_next", False):
            self.click("checkout_next")
        self.visible("checkout_prepayment")
        assert expected["title"] in self.visible("checkout_cart_title").text, "Checkout product differs"
        assert int(self.visible("checkout_cart_quantity").get_attribute("value") or self.visible("checkout_cart_quantity").text) == expected["quantity"], "Checkout quantity differs"
        if logged_in:
            assert self.authenticated(), "Authenticated identity lost at checkout"
        else:
            self.visible("checkout_guest_indicator")
        self.evidence.log("Verified prepayment checkpoint reached; no final-order action performed")

    def invalid_guest(self, trial):
        self.ready(negative=True, trial=trial)
        self.click("cart_checkout")
        self.visible("checkout_guest_indicator")
        self.contact(trial)
        if self.present("checkout_prepayment"):
            raise Blocked("One-page payment section already visible; define a verified email-rejection transition oracle before testing")
        self.click("checkout_next")
        self.assert_email_rejected("checkout_email", "checkout_email_error")
        assert not self.present("checkout_prepayment"), "Malformed guest email advanced to prepayment"


def run_case(driver, settings, trial, evidence) -> str:
    """All ten main test implementations share the same explicit UI assertions."""
    cart = CartPage(driver, settings, evidence)
    account = AccountPage(driver, settings, evidence)
    checkout = CheckoutPage(driver, settings, evidence)
    product = ProductPage(driver, settings, evidence)
    case = trial.test_case
    if case == "TC01-V":
        account.register(trial)
        return "New approved identity visibly authenticated after registration"
    if case == "TC01-I":
        account.invalid_registration(trial)
        return "Malformed registration email specifically rejected; no authenticated account"
    if case in {"TC04-I", "TC05-I"}:
        cart.open_cart()
        cart.assert_empty()
        if case == "TC05-I":
            evidence.save_json("empty_before_continue", {"items": [], "count": 0})
            evidence.screenshot("empty_before_continue")
            cart.click("cart_continue_empty")
            CatalogPage(driver, settings, evidence).assert_browsing()
            evidence.screenshot("browsing_after_empty_continue")
            cart.open_cart()
            cart.assert_empty()
            evidence.save_json("empty_after_continue", {"items": [], "count": 0})
            return "Continue shopping opened browsing; cart remained empty with count zero"
        return "Visible empty-cart message, zero count, and empty-only cart DOM confirmed"
    # Preflight all unavailable controls BEFORE any cart mutation/contact submission.
    cart.require(*cart.POPULATED_KEYS)
    if case in {"TC02-V", "TC03-V", "TC03-I"}:
        checkout.ready(negative=case == "TC03-I", trial=trial)
    if case == "TC02-I":
        account.require("registered_checkout_entry", "registered_checkout_gate", "authenticated_identity")
        account.require_action("registered_checkout_entry")
    if case == "TC02-V":
        account.login(trial)
    if case == "TC05-V":
        cart.require("cart_continue_populated", "catalog_browsing")
        cart.require_action("cart_continue_populated")
    product.preflight(trial.product_fixture, trial.quantity)
    if case == "TC04-V":
        product.preflight(trial.second_product_fixture, trial.get("second_quantity", 1))
    first = product.add(trial.product_fixture, trial.quantity)
    expected = [first]
    if case == "TC04-V":
        expected.append(product.add(trial.second_product_fixture, trial.get("second_quantity", 1)))
    cart.open_cart()
    before = cart.assert_matches(expected)
    if case == "TC02-I":
        # A generic account page is insufficient evidence about checkout access.
        account.click("registered_checkout_entry")
        account.visible("registered_checkout_gate")
        assert not account.authenticated(), "Unauthenticated registered-checkout attempt exposes an authenticated identity"
        return "Registered-specific checkout entry requires authentication; no authenticated identity exposed"
    if case in {"TC02-V", "TC03-V"}:
        checkout.checkpoint(trial, first, logged_in=case == "TC02-V")
        return "Correct cart reached verified prepayment checkpoint under intended authentication state"
    if case == "TC03-I":
        checkout.invalid_guest(trial)
        return "Malformed guest email specifically rejected without payment-stage advancement"
    if case == "TC04-V":
        return "All two cart lines, variants, quantities, unit/line prices and subtotal match selected products"
    if case == "TC05-V":
        evidence.save_json("cart_before_continue", {"items": before[0], "subtotal": str(before[1])})
        evidence.screenshot("cart_before_continue")
        cart.click("cart_continue_populated")
        CatalogPage(driver, settings, evidence).assert_browsing()
        evidence.screenshot("browsing_after_continue")
        cart.open_cart()
        after = cart.assert_matches(expected)
        evidence.save_json("cart_after_continue", {"items": after[0], "subtotal": str(after[1])})
        assert after == before, "Continue shopping changed existing cart"
        return "Browsing resumed and exact populated cart snapshot preserved"
    raise ValueError(f"Unknown test case {case}")
