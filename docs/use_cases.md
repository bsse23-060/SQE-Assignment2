# Part A — Task 1: use cases and quality goals

System under test: Edenrobe's public storefront, or an explicitly authorized staging equivalent. Scope is functional UI behavior in fresh Selenium browser sessions. An observed sign-in route is not proof that public self-registration exists. No flow may place an order, submit payment, confirm COD, bypass a challenge, or send repeated OTPs.

For **each of UC01–UC05**, the required goal is at least **90% successful behavior at a one-sided 95% confidence level**. Both its valid and negative main test must independently have an exact Clopper–Pearson lower bound of at least 0.90. Correct rejection is success for a negative test. BLOCKED is neither PASS nor FAIL and contributes no statistical trial. The results are conditional on the documented fixtures, browser, time, and environment.

## UC01 — User registration

**User story:** As a new customer, I want to register an authorized identity so that I can use account-specific shopping features.

**Preconditions:** A verified registration or first-time account route exists; the owner permits the operation; a disposable, test-owned identity is available; all required fields and the legitimate verification mechanism are understood. A new browser profile has no authenticated state. Bulk public registration is excluded.

**Main steps:**

1. Open the storefront and its verified account entry.
2. Choose the current registration/first-time-account route.
3. Enter the authorized email and every other required valid field.
4. Submit once only when that action is permitted and verified safe.
5. Complete only legitimate approved verification if supported, then inspect an explicit newly registered/authenticated account indicator.
6. Record the actual outcome and redacted screenshot/log evidence.

**Alternative flows:** A malformed email must receive specific validation without account creation (TC01-I). Blank email, duplicate identity, missing required name/password, expired verification, and CAPTCHA are supplementary classes. Missing registration UI or unavailable legitimate OTP completion is BLOCKED; an existing-customer login alone cannot satisfy registration.

**Postconditions:** The permitted new identity is demonstrably created/activated, or the exact rejection/blocker is recorded. No repeated verification messages are sent.

**Expected outcome:** TC01-V observes genuine registration success. TC01-I observes correct rejection of malformed email and no authenticated transition. Goal: both tests meet the stated 90%/95% criterion.

## UC02 — Logged-in customer checkout, stop before payment

**User story:** As an existing customer, I want to sign in, select an available item, and reach the prepayment checkout checkpoint with the correct cart.

**Preconditions:** A legitimately usable authorized test account, approved synthetic address/contact fixture, and verified in-stock product/variant exist. The safe prepayment checkpoint and permitted nonfinal controls have been inspected. The trial starts in a fresh profile.

**Main steps:**

1. Sign in through the verified UI using the authorized fixture; establish an explicit authenticated identity indicator.
2. Open the fixture product, select its available variant and permitted quantity, and add it to the cart.
3. Compare the cart identity, variant, quantity, and displayed price with the selection.
4. Open checkout; enter only approved required contact/shipping information.
5. Assert the verified prepayment checkpoint and authenticated state.
6. Capture redacted evidence and stop before any payment, Place Order, or COD confirmation control.

**Alternative flows:** With no authenticated session, the registered-specific path must demand sign-in or expose an unauthenticated/guest path without falsely identifying the visitor as the customer (TC02-I). A guest checkout being available is not a security defect. If the site has no distinct registered-only checkout restriction, the negative requirement is BLOCKED for lack of an observable oracle. Expired sessions, unavailable variants, challenges, and changed checkout structure are separately recorded.

**Postconditions:** No order exists. A correct authenticated prepayment state is evidenced, or a failure/blocker is recorded.

**Expected outcome:** TC02-V reaches the checkpoint as the approved customer. TC02-I demonstrates the registered-only access restriction where the current UI supports one. Goal: both tests meet 90%/95%.

## UC03 — Guest checkout, stop before payment

**User story:** As a visitor without an account, I want to reach the prepayment checkpoint using approved guest details.

**Preconditions:** Guest checkout is supported and inspected; no authenticated state exists; an available product/variant and owner-approved synthetic contact/address fixtures exist; the safe checkpoint is known.

**Main steps:**

1. Select the available fixture product, variant, and permitted quantity.
2. Add it and verify the cart selection.
3. Enter checkout without authenticating.
4. Fill the guest fields with approved valid values and use only a verified nonfinal advance control, if one exists.
5. Assert the safe prepayment checkpoint with correct cart and guest state.
6. Capture redacted evidence and stop without submitting an order.

**Alternative flows:** A malformed guest email with all other fields valid must be rejected before reaching the checkpoint (TC03-I). Blank email is an additional invalid class, distinct from the ten main cases. If email is optional or checkout is phone-only, the selected email class is unsupported and BLOCKED pending a documented design revision. Required authentication, OTP, CAPTCHA, or a control that could finalize an order also blocks execution.

**Postconditions:** No account/order/payment is created. A valid guest checkpoint or precise validation/blocker is documented.

**Expected outcome:** TC03-V reaches prepayment as a guest. TC03-I observes email-specific rejection, not an unrelated missing-field error. Goal: both tests meet 90%/95%.

## UC04 — Extract the shopping cart and its items

**User story:** As a shopper, I want to see all selected items with accurate names, variants, quantities, unit prices, line totals, and subtotal.

**Preconditions:** A clean profile; two distinct approved, available product/variant lines; known quantities and captured product prices. No stale cart, login, or personal data is reused.

**Main steps:**

1. Add each of two distinct verified product/variant selections with its fixture quantity.
2. Open the cart and wait for the visible line items.
3. Extract every visible line's name, product/variant identity, quantity, unit price, and line total, plus subtotal.
4. Compare selections and line count, then reconcile line arithmetic and subtotal using the visible currency and discount rules.
5. Save the extraction and redacted screenshot/log evidence.

**Alternative flows:** With no items added, verify a visible empty-state message and zero actual line rows (TC04-I). Shipping/tax/discount differences must be explained from visible UI; they cannot be ignored to force a pass. A product becoming unavailable is a fixture/environment blocker rather than a fabricated successful extraction.

**Postconditions:** Cart contents are unchanged by extraction; evidence contains only synthetic/nonpersonal data.

**Expected outcome:** TC04-V correctly extracts and reconciles all fields for the populated cart. TC04-I detects an actually empty cart. Goal: both tests meet 90%/95%.

## UC05 — Continue Shopping after adding an item

**User story:** As a shopper with an item in my cart, I want to resume browsing and retain my selections.

**Preconditions:** The actual Continue Shopping control and browsing destination have been verified. An available approved product/variant exists; the initial profile is clean.

**Main steps:**

1. Add a verified item and record the cart snapshot, including identity, variant, quantity, and prices.
2. Activate the observed Continue Shopping control on the supported cart view.
3. Assert a usable product/category browsing view, not just a successful page load.
4. Return to the cart and compare the full meaningful snapshot.
5. Capture screenshot/log evidence and leave the order unsubmitted.

**Alternative flows:** From an empty cart, activate the available Continue Shopping control, observe browsing, return, and verify the empty message plus zero rows (TC05-I). Do not require that a Continue Shopping control disappear when the cart is empty. A missing supported control is BLOCKED unless a confirmed product requirement makes it a defect.

**Postconditions:** Browsing is resumed; the original populated cart or initial empty state is preserved.

**Expected outcome:** TC05-V preserves the original selection; TC05-I preserves emptiness without adding an item. The empty cart is a singleton negative state, so repeated representatives vary the executed valid viewport context. Goal: both tests meet 90%/95%.
