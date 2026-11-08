"""Regression checks for the cart DOM actually observed on 2026-11-08."""
import os
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from edenrobe_qa.config import Blocked, Settings
from edenrobe_qa.evidence import Evidence
from edenrobe_qa.fixtures import Trial, execution_fixture_gate
from edenrobe_qa.pages import CartPage, ProductPage


class ImmediateWait:
    def __init__(self, driver=None):
        self.driver = driver

    def until(self, predicate):
        result = predicate(self.driver)
        assert result, "Local fixture did not meet the expected condition"
        return result


def control(text="", value=None):
    result = Mock()
    result.text = text
    result.get_attribute.side_effect = lambda key: value if key == "value" else None
    return result


def test_added_product_is_confirmed_in_drawer_without_waiting_for_hidden_header():
    page = ProductPage.__new__(ProductPage)
    page.inventory = {"product_add_confirmation": "cart_drawer"}
    page.preflight = Mock(return_value={"url": "/products/local", "title": "Local perfume", "cart_title": "Local perfume - SKU", "variant_label": "100ml"})
    page.open, page.click = Mock(), Mock()
    page.wait, page.driver = ImmediateWait(), Mock()
    page.locator = lambda key: ("css selector", key)
    def visible(key):
        if key == "product_title": return control("Local perfume")
        if key == "product_price": return control("PKR 100")
        raise AssertionError("Hidden header count must not be used for add confirmation")
    page.visible = visible
    row = Mock()
    row.is_displayed.return_value = True
    row.find_element.side_effect = lambda *locator: control("Local perfume - SKU") if locator[1] == "cart_drawer_title" else control(value="1")
    page.driver.find_elements.return_value = [row]
    result = page.add("local", 1)
    assert result["cart_title"] == "Local perfume - SKU" and result["unit_price"] == "100"
    page.click.assert_called_once_with("product_add")


def test_drawer_confirmation_dismisses_popup_that_appears_after_add():
    page = ProductPage.__new__(ProductPage)
    page.inventory = {"product_add_confirmation": "cart_drawer"}
    page.preflight = Mock(return_value={"url": "/products/local", "title": "Local perfume", "cart_title": "Local perfume - SKU"})
    page.open, page.click, page.dismiss_overlays = Mock(), Mock(), Mock()
    page.wait, page.driver = ImmediateWait(), Mock()
    page.locator = lambda key: ("css selector", key)
    page.visible = lambda key: control("Local perfume" if key == "product_title" else "PKR 100")
    row, label = Mock(), control("Local perfume - SKU")
    row.is_displayed.return_value = label.is_displayed.return_value = True
    def find(*locator):
        assert page.dismiss_overlays.called, "Late popup must be handled during the confirmation wait"
        return label if locator[1] == "cart_drawer_title" else control(value="1")
    row.find_element.side_effect = find
    page.driver.find_elements.return_value = [row]
    page.add("local", 1)
    page.dismiss_overlays.assert_called_once()


def test_unit_price_derivation_is_labeled_and_compared_to_independent_product_price():
    page = CartPage.__new__(CartPage)
    page.inventory = {"cart_unit_price_mode": "derived_from_line_total"}
    page.require, page.evidence, page.driver = Mock(), Mock(), Mock()
    page.wait = ImmediateWait(page.driver)
    page.locator = lambda key: ("css selector", key)
    page.driver.find_elements.return_value = [Mock()]
    elements = {"cart_item_title": control("Local perfume - SKU"), "cart_item_variant": control("Size: 100ml"),
                "cart_item_quantity": control(value="2"), "cart_item_line_total": control("PKR 200"), "cart_subtotal": control("Checkout - PKR 200")}
    page.visible = lambda key, root=None: elements[key]
    items, subtotal = page.assert_matches([{"title": "Local perfume", "cart_title": "Local perfume - SKU", "variant": "100ml", "quantity": 2, "unit_price": "100"}])
    assert subtotal == Decimal("200") and items[0]["unit_price"] == "100"
    assert items[0]["unit_price_source"].startswith("Derived from displayed cart line total")
    assert "cart_item_price" not in elements


def test_confirmed_missing_fixtures_remain_blocked_before_placeholder_submission():
    settings = Settings(fixture_catalog={"blocked_cases": {"TC03-V": "User confirmed no approved contact fixture"}})
    trial = Trial("local", "TC03-V", "local-rep", email="plan@example.invalid")
    with pytest.raises(Blocked, match="User confirmed no approved contact fixture"):
        execution_fixture_gate(settings, trial)


@pytest.mark.skipif(os.environ.get("SQE_LOCAL_BROWSER_TESTS") != "1", reason="Opt-in local redaction DOM check; data URL only")
def test_cart_quantity_stays_visible_while_contact_number_is_masked(tmp_path):
    from selenium import webdriver
    from urllib.parse import quote
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    driver = webdriver.Chrome(options=options)
    try:
        driver.get("data:text/html," + quote('<div id="Cart"><input id="qty" type="number" name="updates[]" value="2"></div><input id="phone" type="number" name="phone" value="12345">'))
        Evidence(driver, tmp_path).screenshot("local_redaction")
        colors = driver.execute_script("return [document.querySelector('#qty').style.color, document.querySelector('#phone').style.color]")
        assert colors == ["", "transparent"]
    finally:
        driver.quit()
