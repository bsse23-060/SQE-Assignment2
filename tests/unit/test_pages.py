"""Local mocked UI oracles and safety barriers; no browser or network access."""

import json
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest
from selenium.common.exceptions import TimeoutException

from edenrobe_qa.config import Blocked
from edenrobe_qa.fixtures import Trial
from edenrobe_qa.pages import AccountPage, BasePage, CartPage, CheckoutPage, ProductPage, run_case


class ImmediateWait:
    """A few synchronous polls make validation timing checks deterministic."""
    def until(self, predicate):
        for _ in range(3):
            value = predicate(None)
            if value:
                return value
        raise TimeoutException("Local mock condition did not become true")


def page(kind=BasePage, *, inventory=None, catalog=None):
    obj = kind.__new__(kind)
    obj.inventory = inventory or {}
    obj.locators = obj.inventory.get("locators", {})
    obj.settings = SimpleNamespace(
        fixture_catalog=catalog or {}, allow_account_creation=True,
        allow_contact_submission=True, base_url="https://store.example", headless=True,
    )
    obj.driver = Mock()
    obj.evidence = Mock()
    obj.wait = ImmediateWait()
    return obj


def verified(value="#local-unit-test", **extra):
    return {"verified": True, "value": value, "evidence": "Local mock only", **extra}


def element(text="Continue", **attrs):
    obj = Mock()
    obj.text = text
    obj.get_attribute.side_effect = lambda key: attrs.get(key, "")
    obj.get_property.side_effect = lambda key: attrs.get(key)
    return obj


@pytest.mark.parametrize("label", [
    "Pay now", "Place Order", "Submit order", "Confirm COD", "Complete checkout",
    "Complete Purchase", "Buy it now", "Make a payment", "Cash on delivery",
])
def test_final_order_controls_never_clicked(label):
    obj, control = page(), element(label)
    with pytest.raises(Blocked, match="Final order"):
        obj.safe_click_element(control)
    control.click.assert_not_called()


def test_dangerous_accessibility_label_cannot_hide_behind_generic_text():
    obj, control = page(), element("Continue", title="Pay now")
    with pytest.raises(Blocked):
        obj.safe_click_element(control)
    control.click.assert_not_called()


def test_unlabelled_action_is_blocked_even_with_reviewed_looking_id():
    obj, control = page(), element("", id="checkout-next")
    with pytest.raises(Blocked, match="Unlabelled"):
        obj.safe_click_element(control)
    control.click.assert_not_called()


def test_safe_label_can_be_clicked():
    obj, control = page(), element("Continue Shopping")
    obj.safe_click_element(control)
    control.click.assert_called_once()


def test_action_needs_verification_and_safe_navigation_designation():
    obj = page(inventory={"locators": {"checkout_next": verified()}})
    with pytest.raises(Blocked, match="safe-navigation"):
        obj.require_action("checkout_next")
    with pytest.raises(Blocked, match="allowlist"):
        obj.require_action("pay_now")


def test_repeated_add_with_unverified_drawer_is_blocked_before_navigation_or_cart_mutation():
    obj = page(ProductPage, inventory={"product_add_opens_drawer": True}, catalog={
        "products": {"approved-product": {
            "verified": True, "url": "/products/example", "permitted_quantities": [1, 2],
        }},
    })
    obj.open, obj.click = Mock(), Mock()
    with pytest.raises(Blocked, match="drawer dismissal"):
        obj.add("approved-product", 2)
    obj.open.assert_not_called()
    obj.click.assert_not_called()


@pytest.mark.parametrize("url", [
    "http://store.example/products/item", "https://store.example:8443/products/item",
    "https://user:secret@store.example/products/item", "https://elsewhere.example/",
])
def test_fixture_navigation_cannot_change_configured_origin_or_embed_credentials(url):
    obj = page()
    with pytest.raises(Blocked, match="origin"):
        obj.open(url)
    obj.driver.get.assert_not_called()


def registration_page(monkeypatch):
    monkeypatch.setenv("UNIT_TEST_PASSWORD", "synthetic-local-password")
    obj = page(AccountPage, catalog={"accounts": {"account-context": {
        "approved": True, "registration_fields": {"registration_password": "UNIT_TEST_PASSWORD"},
    }}})
    obj.registration_ready = Mock()
    obj.require = Mock()
    obj.locator = Mock()
    obj.open, obj.fill, obj.click = Mock(), Mock(), Mock()
    obj.assert_email_rejected = Mock()
    obj.authenticated = lambda: False
    return obj


def test_invalid_registration_keeps_other_required_fields_valid(monkeypatch):
    obj = registration_page(monkeypatch)
    trial = Trial("negative-1", "TC01-I", "representative-1", email="not-an-email", account_fixture="account-context")
    obj.invalid_registration(trial)
    assert obj.fill.call_args_list == [
        call("registration_email", "not-an-email"),
        call("registration_password", "synthetic-local-password"),
    ]
    obj.assert_email_rejected.assert_called_once_with("registration_email", "registration_email_error")


def test_missing_valid_context_blocks_before_registration_navigation(monkeypatch):
    obj = registration_page(monkeypatch)
    monkeypatch.delenv("UNIT_TEST_PASSWORD")
    trial = Trial("negative-1", "TC01-I", "representative-1", email="not-an-email", account_fixture="account-context")
    with pytest.raises(Blocked, match="field value missing"):
        obj.invalid_registration(trial)
    obj.open.assert_not_called()
    obj.click.assert_not_called()


def test_negative_registration_submission_still_requires_action_permission(monkeypatch):
    obj = registration_page(monkeypatch)
    obj.settings.allow_account_creation = False
    trial = Trial("negative-1", "TC01-I", "representative-1", email="not-an-email", account_fixture="account-context")
    with pytest.raises(Blocked, match="ALLOW_ACCOUNT_CREATION"):
        obj.invalid_registration(trial)
    obj.click.assert_not_called()


def test_additional_registration_fields_cannot_replace_invalid_email(monkeypatch):
    obj = registration_page(monkeypatch)
    obj.settings.fixture_catalog["accounts"]["account-context"]["registration_fields"] = {"registration_email": "UNIT_TEST_PASSWORD"}
    trial = Trial("negative-1", "TC01-I", "representative-1", email="not-an-email", account_fixture="account-context")
    with pytest.raises(Blocked, match="replace the email"):
        obj.invalid_registration(trial)
    obj.fill.assert_not_called()


def test_browser_email_rejection_is_repolled_instead_of_using_stale_initial_value():
    obj = page(AccountPage)
    form = element(noValidate=False)
    field = element(form=form)
    obj.visible = Mock(return_value=field)
    obj.present = Mock(return_value=False)
    obj.last_clicked_element = element("Submit", form=form, type="submit", formNoValidate=False)
    obj.driver.execute_script.side_effect = [False, True]
    obj.assert_email_rejected("email", "email_error")
    assert obj.driver.execute_script.call_count == 2


def test_unrelated_visible_validation_error_does_not_pass_email_rejection():
    obj = page(AccountPage)
    obj.visible = Mock(return_value=element(**{"aria-invalid": "false"}))
    obj.present = Mock(return_value=True)
    obj.last_clicked_element = element("Submit")
    obj.driver.execute_script.return_value = False
    with pytest.raises(AssertionError, match="not specifically rejected"):
        obj.assert_email_rejected("email", "email_error")


def test_inline_email_rejection_needs_field_invalid_and_visible_specific_error():
    obj = page(AccountPage)
    obj.visible = Mock(return_value=element(**{"aria-invalid": "true"}))
    obj.present = Mock(return_value=True)
    obj.driver.execute_script.return_value = False
    obj.assert_email_rejected("email", "email_error")
    obj.present.assert_called_with("email_error")


@pytest.mark.parametrize("no_validate,submit_no_validate,associated,control_type", [
    (True, False, True, "submit"),
    (False, True, True, "submit"),
    (False, False, False, "submit"),
    (False, False, True, "button"),
])
def test_native_invalid_field_without_browser_enforcement_does_not_pass(
    no_validate, submit_no_validate, associated, control_type
):
    obj = page(AccountPage)
    form = element(noValidate=no_validate)
    obj.visible = Mock(return_value=element(form=form, **{"aria-invalid": "false"}))
    obj.present = Mock(return_value=False)
    obj.last_clicked_element = element(
        "Submit", form=form if associated else element(),
        type=control_type, formNoValidate=submit_no_validate,
    )
    # Even if the browser would report malformed syntax, it has not enforced
    # rejection under any of these four conditions.
    obj.driver.execute_script.return_value = True
    with pytest.raises(AssertionError, match="not specifically rejected"):
        obj.assert_email_rejected("email", "email_error")
    obj.driver.execute_script.assert_not_called()


def test_native_validity_without_observed_submit_action_cannot_pass():
    obj = page(AccountPage)
    obj.visible = Mock(return_value=element(**{"aria-invalid": "false"}))
    obj.present = Mock(return_value=False)
    with pytest.raises(AssertionError, match="not specifically rejected"):
        obj.assert_email_rejected("email", "email_error")
    obj.driver.execute_script.assert_not_called()


def test_checkout_safe_next_is_preflighted_before_cart_checkout():
    keys = ("cart_checkout", "checkout_email", "checkout_cart_title", "checkout_cart_quantity", "checkout_prepayment", "checkout_guest_indicator")
    obj = page(CheckoutPage, inventory={
        "checkout_requires_safe_next": True, "checkout_reviewed_safe": True,
        "locators": {key: verified(safe_navigation=True) for key in keys},
    })
    obj.click = Mock()
    with pytest.raises(Blocked, match="checkout_next"):
        obj.ready()
    obj.click.assert_not_called()


def test_registered_checkout_restriction_requires_specific_gate_before_product_add(tmp_path, monkeypatch):
    keys = CartPage.POPULATED_KEYS
    inventory = {"locators": {key: verified() for key in keys}}
    locator_path = tmp_path / "unit-locators.json"
    locator_path.write_text(json.dumps(inventory), encoding="utf-8")
    settings = SimpleNamespace(timeout=1, locators_path=locator_path)
    add = Mock(side_effect=AssertionError("Product add must not be attempted"))
    monkeypatch.setattr(ProductPage, "add", add)
    trial = Trial("registered-negative", "TC02-I", "rep", product_fixture="p1")
    with pytest.raises(Blocked, match="registered_checkout_entry"):
        run_case(Mock(), settings, trial, Mock())
    add.assert_not_called()


def test_cart_size_oracle_does_not_match_m_to_small():
    obj = page(CartPage)
    obj.snapshot = Mock(return_value=([
        {"title": "Synthetic shirt", "variant": "Small", "quantity": 1, "unit_price": "100", "line_total": "100"},
    ], Decimal("100")))
    with pytest.raises(AssertionError, match="variant missing"):
        obj.assert_matches([{"title": "Synthetic shirt", "variant": "M", "quantity": 1, "unit_price": "100"}])


def test_cart_subtotal_must_match_line_totals():
    obj = page(CartPage)
    obj.snapshot = Mock(return_value=([
        {"title": "Synthetic shirt", "variant": "Size: M", "quantity": 1, "unit_price": "100", "line_total": "100"},
    ], Decimal("200")))
    with pytest.raises(AssertionError, match="subtotal"):
        obj.assert_matches([{"title": "Synthetic shirt", "variant": "M", "quantity": 1, "unit_price": "100"}])
