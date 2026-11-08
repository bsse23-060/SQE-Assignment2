# Part A — Task 2: equivalence class partitioning

Partition inputs and relevant states into classes with a common expected response. Use one representative at a time and keep other required inputs valid so that the validation oracle identifies the intended cause. The executable main suite contains exactly ten cases. Supplementary classes below are design coverage only and do not add main tests.

| Use case / input | Valid class | Main negative class | Main cases |
|---|---|---|---|
| UC01 registration/email | New permitted identity with acceptable email and all required fields | Syntactically malformed email, with other fields valid | TC01-V, TC01-I |
| UC02 checkout/authentication | Legitimately authenticated approved customer | Unauthenticated visitor attempting a supported registered-only path | TC02-V, TC02-I |
| UC03 checkout/contact email | Approved valid guest email and complete permitted shipping fields | Malformed guest email, with other fields valid | TC03-V, TC03-I |
| UC04 cart/state | Two distinct selected lines with positive permitted quantities | No lines, visible empty state | TC04-V, TC04-I |
| UC05 Continue Shopping/prior cart | Existing verified selection | Empty prior cart; emptiness must remain | TC05-V, TC05-I |

The UC04-I and UC05-I cases are negative **state** coverage; emptiness is not a malformed value and a correctly handled empty cart is expected behavior. UC02-I must establish a supported registered-only restriction. Merely opening a login page cannot prove checkout is protected.

## Additional invalid classes — documented separately

| Use case | Input/state | Additional class | Expected oracle / execution constraint |
|---|---|---|---|
| UC01 | Email | Blank required email | Required-field-specific error; no account |
| UC01 | Email | Existing identity used for new registration | Duplicate identity handling; never generate repeated OTPs |
| UC01 | Required name/password, where supported | Missing mandatory value / policy violation | Error belongs to the changed field; inspect current fields first |
| UC01 | Verification | Wrong or expired code | Legitimate rejection; no guessing or bypass |
| UC01 | Anti-automation | CAPTCHA/challenge | BLOCKED without attempting bypass |
| UC02 | Session | Expired authentic session | Re-authentication required; no false customer identity |
| UC02 | Product/size | Unselected required variant | Specific selection validation; no incorrect line |
| UC02 | Product/stock | Unavailable variant | UI prevents addition; no direct API manipulation |
| UC02 | Quantity | Zero, negative, noninteger, above displayed limit | UI rejects/clamps according to observed specification |
| UC03 | Email | Blank required email | Email-required error; other fields valid |
| UC03 | Address/city/phone | One missing or syntactically invalid mandatory field | That field's specific validation; approved staging fixtures only |
| UC03 | Shipping | Unsupported delivery area | Visible delivery restriction before payment |
| UC04 | Quantity | Unsupported value | Correct UI validation; no mutating hidden APIs |
| UC04 | State | Product becomes unavailable after addition | Visible warning and explained totals/state |
| UC05 | Navigation/state | Continue Shopping missing or cart unexpectedly changed | Capture observed deviation; defect only against confirmed requirement |

## Representative design and limits

`data/representative_29_runs.csv` is a **plan of 290 input rows**, not an execution log. It provides 29 distinct representatives per main case. Malformed email trials use several forms (missing `@`, missing local part, missing domain, duplicate `@`, embedded whitespace, multiple domain separators). Unique trial IDs alone do not count as differing representatives.

Every row also specifies an actual browser viewport and relevant quantity/context. The automation must apply those values. Empty state and unauthenticated state have no meaningful alternative malformed scalar value: they vary valid browser/product context while preserving the same initial state and expected result. This limitation is deliberate, visible, and traceable.

Product-consuming cases plan distinct references `product-01` through `product-29`, with a second distinct cyclic product reference for TC04-V. Only product-01 and product-02 currently resolve to publicly inspected product/variant pages; the other 27 are explicitly unresolved and unverified. They need real approved product/variant selections before execution. The plan supplies no invented URLs, products, or stock observations. A new ID alone is insufficient: resolve each reference to a genuinely different inspected selection, and recheck inventory and permitted quantity.

Account/address references are **not usable credentials or approved addresses**. All sensitive fixtures require owner-provided, disposable data and explicit authorization. Example-domain email strings are fixture design placeholders, never identities to submit to the live site. Product references must resolve to inspected in-stock variants; availability must be checked again at execution. The empty-state rows marked `READY` require no personal fixtures but still require the execution permission guard.

TC01-I also requires an approved unused registration-context account fixture supplying all other valid required fields. Explicit account-creation permission is required because incorrect acceptance of the malformed email could have a real side effect. The `authorized-registration-context-NNN` IDs are planned references only; they confer no authorization.

Do not reuse the initial 29 representatives when extending to 46 or 61 completed trials. Append new unique representatives, preserve the same equivalence class, and document any change to the sampling plan before executing. Do not change email invalidity, authenticate a negative-session row, or turn an empty-state row into a populated-cart trial to manufacture diversity.

The course PDF's ten-case simplification takes priority over creating one executable main test per supplementary invalid class. The user's explicit TC03-I requirement uses malformed email; the supplied template's blank-email example is retained as supplementary coverage instead.
