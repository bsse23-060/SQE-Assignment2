"""Build the audited inventory from the public 2026-11-08 DOM inspection.

Does not discover or verify new controls. Null selectors are intentional blockers.
"""
import json
from pathlib import Path


def main():
    observed = {
        "cart_root": ("#Cart", "cart"),
        "cart_empty_region": ("#Cart .cart-empty", "cart"),
        "cart_empty": ("#Cart .cart-empty h1", "cart"),
        "cart_continue_empty": ("#Cart .cart-empty a", "cart"),
        "cart_count": ("#cart-drawer-toggle .thb-item-count", "cart"),
        "catalog_browsing": ("#main-content .frag-product-title", "home"),
        "catalog_collection_browsing": ("#main-content a.product-card-title", "collection"),
        "product_title": ("h1.product-title", "product_prime"),
        "product_price": (".product-price-container .price ins .amount", "product_prime"),
        "product_add": ("#AddToCart", "product_prime"),
        "account_email": ("#customer-authentication-web-email", "account"),
        "account_submit": ('button[aria-label="Continue"]', "account"),
        "cart_rows": ('#Cart tbody tr[id^="CartItem-"]', "populated_cart/cart"),
        "cart_item_title": ("a.cart-product-link", "populated_cart/cart"),
        "cart_item_variant": (".product-cart-item-options", "populated_cart/cart"),
        "cart_item_quantity": ('input[type="number"][name="updates[]"]', "populated_cart/cart"),
        "cart_item_line_total": ("td.product-subtotal .amount", "populated_cart/cart"),
        "cart_subtotal": ("#Cart .checkout-button", "populated_cart/cart"),
        "cart_continue_populated": ("#Cart a.back_to_shop", "populated_cart/cart"),
        "cart_drawer_rows": ('#Cart-Drawer [id^="CartDrawerItem-"]', "populated_cart/drawer"),
        "cart_drawer_title": ("a.cart-product-link", "populated_cart/drawer"),
        "cart_drawer_quantity": ('input[type="number"][name="updates[]"]', "populated_cart/drawer"),
    }
    unknown = ["cart_rows", "cart_item_title", "cart_item_variant", "cart_item_quantity", "cart_item_price", "cart_item_line_total", "cart_subtotal", "cart_continue_populated", "cart_checkout", "registered_checkout_entry", "registered_checkout_gate", "account_password", "authenticated_identity", "registration_email", "registration_submit", "registration_email_error", "checkout_email", "checkout_cart_title", "checkout_cart_quantity", "checkout_prepayment", "checkout_guest_indicator", "checkout_next", "checkout_email_error"]
    locators = {}
    for key, (value, page) in observed.items():
        evidence = f"docs/ui_inspection/{page}.html"
        if Path(f"docs/ui_inspection/{page}.png").exists():
            evidence += f" + docs/ui_inspection/{page}.png"
        locators[key] = {"by": "css selector", "value": value, "verified": True, "evidence": evidence, "safe_navigation": key in {"cart_continue_empty", "cart_continue_populated", "product_add"}}
    for key in unknown:
        if key not in locators:
            locators[key] = {"by": "css selector", "value": None, "verified": False, "evidence": "", "reason": "Not observed in public inspection; requires authorized fixture and boundary review", "safe_navigation": False}
    overlays = [{"name": "newsletter", "host": "shopify-forms-embed#app-embed-container-1092204", "shadow": True, "close_selector": 'section[role="dialog"][aria-label="Subscribe to Our Newsletter"] [role="button"][aria-label="Close modal"]', "verified": True, "evidence": "docs/ui_inspection/newsletter/shadow_dom.json + popup.png"}]
    inventory = {"schema_version": 1, "inspected_on": "2026-11-08", "scope": "Public/authorized anonymous-cart DOM inspection; discovery artifacts are not statistical trials", "registration_supported": False, "auth_mode": "unverified", "checkout_reviewed_safe": False, "checkout_requires_safe_next": False, "product_add_opens_drawer": True, "product_add_confirmation": "cart_drawer", "cart_unit_price_mode": "derived_from_line_total", "cart_total_source": "Displayed cart amount on Checkout button; taxes/shipping are calculated later", "dismissible_overlays": overlays, "locators": locators}
    Path("config/locators.example.json").write_text(json.dumps(inventory, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
