# Current UI inspection and verified-selector register

**Later update, 8 November:** authorized anonymous-cart discovery and two genuine smoke trials now verify populated cart extraction and populated Continue Shopping. Evidence is in `docs/ui_inspection/populated_cart/`, `collection.*`, and the recorded TC04-V-FIX-001 / TC05-V-FIX-001 trial folders. The initial read-only findings below describe the earlier snapshot; see `docs/current_blockers.md` for current scope. The user has confirmed no authorized account or synthetic checkout fixture, so the six dependent/unsupported flows remain blocked.

**Observed:** 8 November 2026, approximately 14:44–14:49 Asia/Karachi (09:44–09:49 UTC). The exact UTC time, requested/final URL, title, form/input/control attributes, and discovery classification are recorded in each JSON file. Screenshots and saved DOM accompany those records in `docs/ui_inspection/`.

**Method and scope:** A Selenium-driven read-only public UI discovery inspected navigation destinations and visible DOM. These are discovery artifacts marked `READ_ONLY_DISCOVERY_NOT_TRIAL`; they are not the ten functional test executions and are excluded from raw trial counts and confidence calculations. No email/contact/account form, OTP, Add to Cart, checkout, payment, order, or COD confirmation was submitted during this inspection. Do not treat a visible control as a successful completed flow.

## Observed navigation and account UI

The [storefront](https://edenrobe.com/) displayed product/category browsing and an empty header cart count. Both [account entry](https://edenrobe.com/account) and [registration entry](https://edenrobe.com/account/register) redirected to the observed Shopify authentication route `https://shopify.com/authentication/84137967889/login`. The page has a sign-in heading, first-time-account wording, a required email input, marketing-consent checkbox, and a submit control with accessible label Continue. It does not expose a separately verified new-registration completion path in the captured state.

Evidence: `home.json/html/png`, `account.json/html/png`, and `register.json/html/png`. The stable email ID is `customer-authentication-web-email`; the form has `novalidate`, so the existence of `type=email` alone does not prove that form submission rejects malformed input. No email was entered and no verification code was requested. Password fields, legitimate OTP completion, first-time identity creation, and explicit authenticated identity indicators remain unverified. Existing sign-in validation cannot be substituted for registration evidence.

## Empty cart and Continue Shopping

The [cart](https://edenrobe.com/cart) displayed its empty-state heading, no populated lines in the captured cart region, and a Continue Shopping anchor with `href="/"`. The header count was zero. The link's destination is known from the DOM; its click-and-return preservation behavior was not exercised as a functional trial during discovery.

Evidence: `cart.json/html/png` and independent `cart_http.html`. Verified cart-region selectors are `#Cart`, `#Cart .cart-empty`, `#Cart .cart-empty h1`, and `#Cart .cart-empty a`; header count is `#cart-drawer-toggle .thb-item-count`. Main-region product titles provide a storefront browsing oracle via `#main-content .frag-product-title`. Populated-cart rows, unit-price/line-total fields, subtotal, populated Continue Shopping, and Checkout controls were not present/verified in this read-only empty state and remain null in the inventory.

## Product and variant controls

Two actual product pages were inspected:

| Fixture reference | Public product / captured selection | Visible observation | Evidence |
|---|---|---|---|
| product-01 | [Prime Intense 100ML](https://edenrobe.com/products/mens-perfume-100ml-ebmf-primeintense), 100ml | PKR 3,000; Add to Cart visible; hidden selected variant ID 48825496109329 | `product_prime.json/html/png` |
| product-02 | [Tuxedo 100ML](https://edenrobe.com/products/tuxedo-100ml-ebmf-tuxedo100ml), 100ml | PKR 3,500; Add to Cart visible; hidden selected variant ID 54100720714001 | `product_tuxedo.json/html/png` |

Observed product-title selector: `h1.product-title`; displayed price selector: `.product-price-container .price ins .amount`; add control: `#AddToCart`. The Size radio selected 100ml in each captured page. These are observed selectable product fixtures, not a guarantee of current stock or successful addition. No garment M/L size was invented. Current inventory, multi-quantity handling, cart-drawer opening, and successful add behavior must be verified under authorized execution; a page's visible Add to Cart button alone is insufficient proof.

The representative CSV plans references product-01 through product-29. Only the first two have the public observations above; product-03 through product-29 are unresolved placeholders, not inspected products. Resolve them to genuinely distinct approved product/variant selections rather than mapping different IDs to identical data.

## Checkout and authentication restrictions

No populated cart or checkout state was opened. Guest support, required guest email/address/contact fields, a distinct registered-only checkout restriction, shipping progression, and a safe prepayment checkpoint remain **unverified**. Relevant selectors deliberately remain null with `verified=false`; `checkout_reviewed_safe=false`. Both checkout modes and the logged-in negative test must report BLOCKED until their particular flow and oracle are genuinely supported and verified. Guest checkout being available would not by itself establish a defect in logged-in checkout.

## Terms, privacy, and permission

The [terms page](https://edenrobe.com/pages/terms-conditions) and [privacy page](https://edenrobe.com/pages/privacy) were retrieved and archived as `terms.json/html/png` and `privacy.json/html/png`. Their availability is not documented owner permission for automated repeated trials, registration, or form submission. No such permission or approved private fixture was supplied. The execution settings therefore remain opt-in and must only be enabled by a person with actual authority after reviewing the approved scope and terms.

## Selector and limitation policy

`config/locators.example.json` is the machine-readable inventory. `verified=true` means observed in the saved public DOM for the stated page; it does not prove action semantics, authentication success, cart mutation, or checkout success. `safe_navigation` must be reviewed against the current action and the POM's allowlist. No guessed populated-cart/checkout selector is used to manufacture a pass.

`docs/preparation_blockers.csv` tracks known preparation constraints separately from actual trial outcomes. The initial statistical dataset contains no website trial observations. Revalidate selectors, availability, environment origin, and action boundaries before approved execution. If the current UI differs, preserve the actual blocker/failure evidence and update the inventory only from inspection.
