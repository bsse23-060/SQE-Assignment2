# Part A — Task 2: exactly ten main test cases

Each case below corresponds to one pytest implementation and one result-summary row. Its trial-specific data comes from `data/representative_29_runs.csv`, resolved only against approved fixtures. Every trial starts in a new browser profile. Actual outcomes and verdicts come only from real execution in `artifacts/results.csv`. As of 8 November 2026, TC04-I has one completed PASS; TC05-I has two retained BLOCKED attempts followed by one completed PASS after the newsletter-popup fix. The other eight main cases are **NOT EXECUTED**. All case-level statistical decisions remain INCONCLUSIVE. Missing approval/fixtures/UI support produces BLOCKED only when an execution is actually attempted and logged. A planned row is not a blocked run.

Evidence for each actual trial: timestamp, run ID, trial ID, representative ID, expected and actual results, PASS/FAIL/BLOCKED, duration, screenshot path, and log path. The report joins by these identifiers. A dry-run validates data and authorization configuration without producing statistical observations.

## TC01-V — Valid registration

- **Class:** Valid new authorized identity and all currently required valid fields.
- **Preconditions:** Current self-registration UI and success indicator inspected; owner-approved disposable identity; legitimate verification available; registration permission explicitly enabled. No bulk live accounts.
- **Data:** Trial email/approved account reference; required valid fields from approved private fixture; viewport/context from CSV. Placeholder `example.invalid` values must be replaced before submission.
- **Procedure:** (1) Open verified account route. (2) Choose actual new-registration flow. (3) Fill all required values. (4) Submit once if permitted. (5) Complete genuine approved verification without bypass, if supported. (6) Assert explicit newly created/activated identity and authenticated indicator; capture evidence.
- **Expected:** A demonstrably new approved account is created/activated. Login of an already registered account does not satisfy this test.
- **Actual / status:** NOT EXECUTED / no verdict. Missing route, verification, permission, or oracle is BLOCKED when attempted.
- **Evidence:** Linked actual CSV row, redacted account-state screenshot, per-trial log; no credentials or OTP in evidence.

## TC01-I — Invalid email registration

- **Class:** Malformed email; all other required registration inputs valid.
- **Preconditions:** Verified registration email field and safe validation action; no active authenticated identity; approved unused disposable registration-context fixture and explicit account-creation permission in case the website unexpectedly accepts the invalid input. Login-only validation cannot be relabeled as registration validation.
- **Data:** Distinct CSV malformed email; `account_fixture` references valid approved other required fields through the fixture's `registration_fields` map; viewport. The planned `authorized-registration-context-NNN` references remain pending approval.
- **Procedure:** (1) Open new-registration route. (2) Fill other mandatory fields validly. (3) Enter malformed email. (4) Trigger inspected safe validation once. (5) Assert an email-specific browser or visible inline validation state. (6) Confirm no successful registration/authenticated transition; capture evidence.
- **Expected:** Intended email error rejects input. An unrelated required-field error, a challenge, or staying on the same page alone does not prove rejection.
- **Actual / status:** NOT EXECUTED / no verdict. Correct email rejection is PASS; accepted malformed email is FAIL; absent/unverifiable registration flow is BLOCKED.
- **Evidence:** Email validity/visible validation observation, redacted screenshot and log linked to the trial CSV.

## TC02-V — Logged-in checkout to prepayment

- **Class:** Legitimately authenticated customer with valid product/variant, permitted quantity, and approved shipping/contact data.
- **Preconditions:** Approved test account and legitimate login; verified authenticated indicator; inspected safe checkout checkpoint; available variant; no payment or order submission.
- **Data:** Account/address/product fixture references, quantity 1–3 where UI permits, viewport/context.
- **Procedure:** (1) Authenticate through UI and assert identity. (2) Select fixture product/variant and quantity. (3) Add and compare cart line. (4) Enter checkout and fill approved fields if required. (5) Use only reviewed nonfinal controls. (6) Assert authenticated prepayment checkpoint plus correct item/quantity and capture evidence; stop.
- **Expected:** Correct customer's cart reaches verified prepayment state with no order/payment/COD confirmation.
- **Actual / status:** NOT EXECUTED / no verdict. OTP/challenge, unavailable fixtures, unknown final-action semantics, or missing checkpoint is BLOCKED.
- **Evidence:** Redacted authenticated/prepayment screenshot, cart snapshot, trial log and CSV.

## TC02-I — Unauthenticated user cannot use logged-in checkout

- **Class:** No authenticated customer session, otherwise valid product/context.
- **Preconditions:** Fresh profile with no session; an observable registered-only checkout path/restriction exists; current product fixture available.
- **Data:** Product/variant/quantity and viewport/context; no account login fixture is used.
- **Procedure:** (1) Confirm fresh unauthenticated state. (2) Add valid item. (3) Attempt the verified registered-specific path. (4) Assert explicit authentication requirement or known restricted-state response. (5) Verify no authenticated customer identity and no order; capture evidence.
- **Expected:** Registered-only access requires login. An available guest checkout remains valid website behavior and is not treated as a defect.
- **Actual / status:** NOT EXECUTED / no verdict. If no registered-specific restriction is supported/observable, BLOCKED rather than PASS from merely seeing a login page.
- **Evidence:** Restricted-path state/identity observation, screenshot, log, and raw CSV.

## TC03-V — Guest checkout to prepayment

- **Class:** Unauthenticated guest with valid permitted email, address/contact, and available selection.
- **Preconditions:** Guest mode and safe checkout checkpoint inspected; approved synthetic contact/address; fresh profile; available variant.
- **Data:** Approved guest/address fixture, product reference, quantity, viewport.
- **Procedure:** (1) Select/add product and verify cart. (2) Enter guest checkout without authentication. (3) Fill only approved valid fields. (4) Advance only with an inspected nonfinal control if required. (5) Assert guest identity state, cart correctness, and prepayment checkpoint. (6) Capture evidence and stop.
- **Expected:** Guest reaches prepayment without creating an account or order.
- **Actual / status:** NOT EXECUTED / no verdict. Unavailable guest mode, challenge, unverified controls/checkpoint, or missing authorized fixture is BLOCKED.
- **Evidence:** Redacted guest/prepayment screenshot, cart values, log and raw result.

## TC03-I — Invalid guest email rejected

- **Class:** Syntactically malformed required guest email with all other required fields valid.
- **Preconditions:** Guest email is required and verified; safe nonfinal validation control exists; product and other approved data available.
- **Data:** Distinct malformed CSV email, valid address/contact fixture, available selection, viewport.
- **Procedure:** (1) Add product and enter guest checkout. (2) Fill other required fields validly. (3) Enter malformed email. (4) Trigger only inspected safe validation. (5) Assert email-specific rejection and lack of transition to the success checkpoint. (6) Capture evidence without order submission.
- **Expected:** Malformed email is specifically rejected. Missing-email testing is a supplementary class, as the user's main case explicitly requests invalid email.
- **Actual / status:** NOT EXECUTED / no verdict. Correct rejection PASS; unintended acceptance FAIL; phone-only/optional-email flow or unsafe validation BLOCKED.
- **Evidence:** Email-specific validation state, redacted screenshot, log and raw result.

## TC04-V — Cart contents correctly extracted

**8 November cart fix:** actual trial `TC04-V-FIX-001` passed using two observed products at quantity 1. The cart includes SKU suffixes in its names, displays line totals, and puts the current total inside the Checkout button. The saved extraction labels unit price as derived from line total / quantity, then compares it to the independently recorded product-page price. The Checkout button is read, never clicked in this case. See `docs/current_blockers.md`; later generated actual-result sections supersede older preparation statuses below.

- **Class:** Populated cart with two distinct valid product/variant lines and permitted positive quantities.
- **Preconditions:** Two verified available fixture selections, known visible prices, clean profile; prices/currency/discount treatment observable.
- **Data:** `product_fixture`, `second_product_fixture`, `quantity`, `second_quantity`; quantities 1–3 only when UI permits; viewport.
- **Procedure:** (1) Visit/select/add first selection. (2) Visit/select/add second distinct selection. (3) Open cart and wait for actual line rows. (4) Extract all names, identities, variants, quantities, unit prices, line totals and subtotal. (5) Compare line count and selections; reconcile arithmetic/discounts. (6) Save snapshot and screenshot.
- **Expected:** Every visible cart line matches the known inputs; no missing/extra line; quantities/prices/totals reconcile.
- **Actual / status:** NOT EXECUTED / no verdict. Unavailable approved second selection or unverified populated-cart selectors is BLOCKED; observed mismatches against valid known inputs are FAIL.
- **Evidence:** Per-trial extracted cart JSON/CSV, screenshot, log, raw result.

## TC04-I — Empty cart correctly detected

- **Class:** Empty cart (zero lines), negative state coverage.
- **Preconditions:** Fresh profile; no product added; verified empty-state region and header-count selectors.
- **Data:** Distinct actual viewport per CSV row. Empty cart itself has one value; context changes are documented.
- **Procedure:** (1) Open cart in fresh profile. (2) Wait for the verified empty message. (3) Assert header count zero and that the captured cart structure contains only the empty-state region, with no item container. (4) Save the empty item list and capture screenshot.
- **Expected:** Visible empty-cart message and zero actual items. A message alone is insufficient if populated rows exist.
- **Actual / status:** TC04-I-R001 — PASS on 8 November 2026. The visible empty message, count zero and empty-only cart DOM were confirmed. One completed observation is insufficient for the 90%/95% statistical goal; case decision remains INCONCLUSIVE. Future contradictory rows/state are FAIL; unavailable oracle/challenge is BLOCKED.
- **Evidence:** `artifacts/evidence/20261108T103656Z-2bc5210a/TC04-I-R001/pass.png`, its `execution.log`, and the matching raw CSV row. The next unused planned index is 2 at the time of this update.

## TC05-V — Continue Shopping preserves existing cart

**8 November cart fix:** actual trial `TC05-V-FIX-001` passed. The populated cart's observed Continue Shopping link goes to `/collections/all`; the collection browsing selector differs from the home-page selector. Before/after cart snapshots and before/browsing/after screenshots are preserved in its actual trial folder. See `docs/current_blockers.md`; later generated actual-result sections supersede older preparation statuses below.

- **Class:** Valid populated cart before Continue Shopping.
- **Preconditions:** Approved available selection; verified current Continue Shopping control, browsing oracle, and cart extraction fields.
- **Data:** Product/variant/quantity and viewport/context.
- **Procedure:** (1) Add selection. (2) Capture meaningful cart snapshot. (3) Activate verified Continue Shopping. (4) Assert a usable catalog/category view. (5) Return to cart. (6) Compare identities, variants, quantities and prices with prior snapshot; capture evidence.
- **Expected:** Browsing resumes and existing cart is preserved without duplicates or dropped lines.
- **Actual / status:** NOT EXECUTED / no verdict. Confirmed loss/change FAIL; missing supported control/unverified oracle BLOCKED.
- **Evidence:** Before/after snapshots, browsing and returned-cart screenshot/log, raw result.

## TC05-I — Continue Shopping from empty cart preserves empty state

- **Class:** Empty prior cart, negative state coverage.
- **Preconditions:** Fresh profile; verified empty-cart Continue Shopping control and browsing oracle.
- **Data:** Distinct actual viewport/context; no product/identity is consumed.
- **Procedure:** (1) Open cart and assert empty message plus zero rows. (2) Click observed Continue Shopping. (3) Assert catalog browsing is usable. (4) Return to cart. (5) Assert empty message and zero rows again; capture evidence.
- **Expected:** Browsing succeeds without adding any product; cart stays empty. A visible Continue Shopping link on an empty cart is expected, not a defect.
- **Actual / status:** TC05-I-R001/R002 — BLOCKED on 8 November 2026 because the optional newsletter modal intercepted Continue Shopping. After verified modal dismissal and explicit-wait fixes, TC05-I-R003 — PASS: browsing opened and the returned cart remained empty. The two earlier BLOCKED observations are retained and excluded from completed N. One completed PASS is insufficient for the statistical goal; case decision remains INCONCLUSIVE. See `docs/fix_2026_11_08_popup.md`.
- **Evidence:** `artifacts/evidence/20261108T104559Z-df65febe/TC05-I-R003/empty_before_continue.png`, `browsing_after_empty_continue.png`, `pass.png`, before/after JSON snapshots, `execution.log`, and the matching raw CSV row. R001/R002 blocker screenshots/logs remain in their original folders. The next unused planned index is 4 at the time of this update.
