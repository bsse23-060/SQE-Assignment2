# Current executable scope and user-supplied constraints

**Latest completed walkthrough:** `20261108T121043Z-b52bba38` recorded 3 PASS / 7 BLOCKED. The six declared unavailable flows remain blocked, and TC04-V-R002 encountered recurring newsletter interference during drawer confirmation. That latest blocker is retained alongside earlier successful cart trials; it has not been relabeled as PASS. See the current generated result tables and `reports/latest_case_status.csv`.

The user confirmed on 8 November 2026: **no authorized disposable account and no approved synthetic checkout/contact fixture are available; document the dependent flows as BLOCKED.** No account approval, valid contact fixture, identity, address, or authorization record was invented.

| Cases | Current constraint | Required only if enabling these flows later |
|---|---|---|
| TC01-V / TC01-I | No approved unused identity/valid registration-context fixture; current shared Shopify first-time account completion remains unverified | Approved test-owned identity/context; legitimate supported registration and verification; verified success/rejection UI |
| TC02-V | No approved account or synthetic checkout contact/address fixture | Legitimate test account and approved synthetic contact/address data; verified safe checkpoint |
| TC02-I | No distinct registered-only checkout restriction/authenticated-identity oracle has been established | Verify that such a path exists; do not substitute a generic sign-in page or treat guest access as a defect |
| TC03-V / TC03-I | No approved synthetic guest email/contact/address fixture | Approved controlled contact values, other required valid fields, and verified safe checkout validation |

These six cases remain represented in the suite and their actual inability to execute is logged as BLOCKED. `pytest_output.png` explains the reason; a pre-browser fixture block has no store UI screenshot.

## Fixed cart flows

TC04-V (two-line extraction) and TC05-V (preserve populated cart) were verified with genuine one-trial Selenium smoke executions, using separate `data/cart_fix_smoke.csv` representatives. TC04-I and TC05-I already have genuine passing empty-cart observations. A passing smoke trial does not establish the statistical 90%/95% requirement.

Observed cart markup is recorded in `docs/ui_inspection/populated_cart/cart.html`, `drawer.html`, `cart.json`, and `cart.png`. The collection destination is recorded in `docs/ui_inspection/collection.*`. The active inventory now includes actual cart rows, variants, quantities, line totals, Continue Shopping, and drawer confirmation controls.

The `/cart` page displays line totals, and its Checkout button displays the current cart amount. It does not show a separate per-unit price column. Snapshots explicitly label unit price as **derived from displayed line total / quantity**, and compare it to the independently captured product-page price. The Checkout button is read for its displayed amount; no checkout/order action is performed by the cart tests. SKU suffixes in cart names are matched against the observed fixture `cart_title`. Quantity fields remain visible in evidence images while contact inputs stay masked.

The add-to-cart wait confirms the visible drawer item and quantity. It no longer depends on the header count remaining visible behind the open drawer.

### Retained late-popup retest history

The complete wrapper verification at `artifacts/all_tests/20261108T115736Z-013f9e73/` actually produced **3 PASS and 7 BLOCKED**. Six were the declared unavailable flows; the seventh was a late newsletter popup during the second product's drawer confirmation in TC04-V. That timeout and its screenshot were retained.

The confirmation wait was then corrected to dismiss the inspected optional popup during polling and normalize the observed link text. Fresh trial **TC04-V-FIX-002 passed in 42.50 seconds**, and its log records the real Close modal action after Add to Cart. Its evidence is in `artifacts/evidence/20261108T120324Z-46d04a13/TC04-V-FIX-002/`. No old suite row was rewritten.

`reports/latest_case_status.csv` shows the latest observation for each case across actual trials: four PASS and six BLOCKED. This latest-status view is distinct from any individual historical suite result and from statistical acceptance. `data/cart_fix_smoke.csv` and `data/suite_fix_verification.csv` retain the already-used verification inputs; use the normal default data file for your next walkthrough.

## Run the next walkthrough

```powershell
Set-Location 'C:\Users\saram\Desktop\Github projects\SQE A2'
.\.venv\Scripts\python.exe tools\run_all_tests.py --dry-run
.\.venv\Scripts\python.exe tools\run_all_tests.py --execute --permission
```

The script automatically chooses unused representatives. For the next cart smoke, TC04-V-R002 and TC05-V-R002 use the observed quantity-1 products. Further rows for additional products/quantities remain plans requiring verification; do not use them as statistically completed executions. Repeated 29/46/61 batches still need genuine site-owner authorization and the appropriate approved environment/fixtures.

Screenshots and captured output are in `artifacts/all_tests/<suite_id>/<case_id>/`. Use `pytest_output.png` plus `browser/pass.png` and the Continue Shopping before/browsing/after images for Part A Task 3. Retain BLOCKED evidence and explain these constraints in Part B. No additional credentials or personal information are needed from the user for the four cart flows.
