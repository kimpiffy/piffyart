# Piffy.art — Testing

Testing combines isolated automated regression tests, scripted browser checks, manual functional tests and provider integrations. Historical results apply to the revision tested. External participants assess usability; technical verification remains my responsibility. Pending means evidence has not yet been recorded for the final release. Record date, revision, environment and device/browser for new sessions. Use fictional data and sandbox payments.

Assessment coverage: Unit 4 criteria 1.11 (functionality, usability, responsiveness and data management), 1.2 (accessibility and UX), 2.3–2.4 (validation and CRUD), 3.1–3.3 (authentication and permissions), 4.1–4.2 (payments and feedback), 5.1–5.3 (deployment, clean code, links and security), and M(iii) (TDD evidenced by Git commits). Distinction requires comprehensive testing with good coverage; the final results and limitations must be recorded.

## Contents

- [1. Automated Testing](#1-automated-testing)
- [2. Validation](#2-validation)
- [3. Lighthouse](#3-lighthouse)
- [4. Accessibility](#4-accessibility)
- [5. Manual Functional Testing](#5-manual-functional-testing)
- [6. Integration and Database Testing](#6-integration-and-database-testing)
- [7. Security and Deployment Testing](#7-security-and-deployment-testing)
- [8. External User Testing](#8-external-user-testing)
- [9. User Stories Testing](#9-user-stories-testing)
- [10. Bugs and Limitations](#10-bugs-and-limitations)
- [Detailed evidence archive](#detailed-evidence-archive)

## 1. Automated Testing

### Recorded results

| Date / stage | Environment | Result | Combined coverage |
|---|---|---|---|
| 27 Nov, Task 002 | SQLite | 17 passed | 52.4% |
| 14 Dec, Task 003 | SQLite | 43 passed | 58.9% |
| 20 Dec, Task 010 | SQLite | 184 passed; 2 skipped | 79.5% |
| 21 Dec, Task 011B | SQLite | 228 passed; 6 skipped | 80.9% |
| 21 Dec, Task 011B | PostgreSQL 18 | 234 passed | 81.1% |
| 30 Dec, Task 18A | SQLite | 396 passed; 9 skipped | Not measured here |
| 30 Dec, Visual Refinement 08 | SQLite | 405 passed; 9 skipped | Not measured here |

These are historical checkpoints from the supplied report, not a new test run. Coverage measures executed code, not percentage of functionality verified.

### Test-driven development

Early development has regression-test evidence but no confirmed test-first sequence. From Task 002, separate failing tests and passing implementations are documented. Representative examples:

| Requirement | Red evidence | Green evidence |
|---|---|---|
| Production configuration | `2c193b8`: four failures | `06a1bf4`: 17/17 passed |
| Obsolete Styles assets | `7698a18`: three failures, one error | `6b10dbf`: 21/21 passed |
| Staff mutations | `fd53108`: 16 failure reports, two errors | `55634da`: 43/43 passed |
| UK postage | `2a7723c`, `8458667`, `e3506e5`: test-first commits | Task 18A: 396 passed, nine skipped |

See [detailed TDD evidence](#what-the-git-history-shows) and the dated reports for test IDs, commits and limitations.

### Running tests

```bash
python -m pip install -r requirements-dev.txt
python manage.py test --settings=config.test_settings
python -m coverage run --rcfile=.coveragerc manage.py test --settings=config.test_settings
python -m coverage report --rcfile=.coveragerc
```

| ID | Action / check | Expected result | Actual result | Status / evidence |
| --- | --- | --- | --- | --- |
| AUTO-FINAL-01 | Run final SQLite suite | All applicable tests pass; skips explained | — | Pending |
| AUTO-FINAL-02 | Run final isolated PostgreSQL suite | Concurrency and database tests pass | — | Pending |
| AUTO-FINAL-03 | Measure current coverage | Statement, branch and combined coverage recorded | — | Pending |

## 2. Validation

| ID | Action / check | Expected result | Actual result | Status / evidence |
| --- | --- | --- | --- | --- |
| VAL-HTML-001 | W3C rendered HTML: representative public, shop, account, staff and error pages | No unresolved markup errors | — | Pending |
| VAL-CSS-001 | W3C authored CSS validation | Errors corrected; vendor exceptions documented | — | Pending |
| VAL-JS-001 | JS lint and browser console checks | No unresolved errors | — | Pending |
| VAL-LINK-001 | Check internal and external links | No broken internal links; external failures documented | — | Pending |
| CODE-PY-001 | Django system checks on final revision | No issues | — | Pending |
| CODE-PY-002 | Python syntax compilation | All project modules compile | — | Pending |
| CODE-PY-003 | PEP 8 lint; record tool/version | Violations fixed or justified | — | Pending |
| CODE-REVIEW-001 | Review comments, unused code, duplication and structure | Readable code; no obsolete commented-out code | — | Pending |

## 3. Lighthouse

| ID | Action / check | Expected result | Actual result | Status / evidence |
| --- | --- | --- | --- | --- |
| PERF-01 | Lighthouse mobile and desktop: home, portfolio and shop | Scores and actionable findings recorded | — | Pending |
| PERF-02 | Check loading, media optimization and network failures | No unintended asset failures; limitations recorded | — | Pending |
| SEO-01 | Inspect titles, metadata, sitemap and robots | Correct public indexing configuration | — | Pending |

## 4. Accessibility

Existing regression evidence includes [contact dialog focus and accessibility-tree checks](#2026-12-29-task-09-contact-success-dialog-accessibility), [conditional contact form](#2026-12-29-task-08-contact-form-conditional-validation), and [reduced-motion and zodiac checks](#2026-12-30-visual-refinement-08-transitions-and-zodiac-close). These do not establish full WCAG compliance.

| ID | Action / check | Expected result | Actual result | Status / evidence |
| --- | --- | --- | --- | --- |
| A11Y-01 | WAVE or axe on representative pages | Findings recorded and resolved or explained | — | Pending |
| A11Y-02 | Keyboard-only navigation, dialogs, focus and Escape | Visible focus; logical order and recovery | — | Pending |
| A11Y-03 | Contrast measurements for text and controls | Applicable WCAG thresholds met or findings logged | — | Pending |
| A11Y-04 | Zoom/reflow and reduced motion | Content usable without clipping or forced animation | — | Pending |
| A11Y-05 | Screen-reader spot checks, labels and errors | Meaningful names and announcements | — | Pending |

## 5. Manual Functional Testing

### Existing human-observed evidence

| Date | Action / environment | Observed result | Scope |
|---|---|---|---|
| 21 Dec | Operator followed registration email in isolated forwarded fixture | Verified account created; login confirmed after fixture CSRF corrections | Pass in fixture; [details](#2026-12-21-isolated-resend-integration) |
| 21 Dec | Operator followed fresh password-reset email | Password changed and login confirmed | Pass in fixture; same report |
| 27 Dec | Operator completed sandbox purchase and checked inbox | Confirmation received with correct order details | Pass in fixture; [details](#2026-12-27-isolated-sandbox-order-confirmation) |
| 30 Dec | Visual inspection of isolated mobile basket/login and earlier desktop policy | Layout reviewed; desktop reruns interrupted | Partial; [details](#2026-12-30-task-18a-uk-delivery-and-returns) |
| 31 Dec | Physical iPad Pro Chrome observation | Footer jump still observed | Issue open; [details](#2026-12-31-staff-footer-and-navigation) |

### Final manual test matrix

The following actions need a consolidated human-observed record. Existing scripted checks are linked in the archive; they do not automatically mark these rows passed. Split grouped actions into individual rows if results differ. Record session date, revision and device above the completed table.

| ID | Action / check | Expected result | Actual result | Status / evidence |
| --- | --- | --- | --- | --- |
| MAN-01 | Home: open burger, Work submenu and follow all main destinations | Correct destinations; menu opens/closes | — | Pending |
| MAN-02 | About: open bio, zodiac sections and dismiss | Correct content; controls respond | — | Pending |
| MAN-03 | Art: browse projects, open modal/detail, gallery and return | Correct artwork and navigation | — | Pending |
| MAN-04 | Digital: browse projects and follow project links | Correct project and destination | — | Pending |
| MAN-05 | Community: carousel, project detail and gallery | Correct project; controls work | — | Pending |
| MAN-06 | Contact: submit empty, invalid email and Other without explanation | Clear errors; values retained | — | Pending |
| MAN-07 | Contact: valid enquiry with/without newsletter opt-in | Success feedback; correct records | — | Pending |
| MAN-08 | Shop: browse products, enlarge images and choose variants | Correct images, availability and price | — | Pending |
| MAN-09 | Basket: add, update, remove and empty | Correct quantity and totals | — | Pending |
| MAN-10 | Basket: exceed stock or select sold-out variant | Unavailable purchase prevented | — | Pending |
| MAN-11 | Postage: small, hoodie, multiple same-type and mixed large goods | £3.50 / £4.50 / £5.50 as applicable; cap £5.50 | — | Pending |
| MAN-12 | Delivery & Returns: follow policy and return enquiry links | Policy accessible; order reference prefilled where applicable | — | Pending |
| MAN-13 | Guest checkout: cancel and return | No false paid confirmation | — | Pending |
| MAN-14 | Guest and member sandbox checkout | Correct payment, order and feedback | — | Pending |
| MAN-15 | Register: valid, invalid and duplicate email; follow verification | Correct validation and verified account | — | Pending |
| MAN-16 | Login/logout and password reset; invalid/expired links | Correct access and recovery feedback | — | Pending |
| MAN-17 | Customer history: empty/populated, order detail | Only owned orders visible | — | Pending |
| MAN-18 | Staff login and dashboard navigation | Correct staff access and destinations | — | Pending |
| MAN-19 | Staff product create/edit/delete with disposable data | Changes persist; cancel preserves record | — | Pending |
| MAN-20 | Staff categories and variants: create/edit/delete; invalid inputs | Correct CRUD and validation | — | Pending |
| MAN-27 | While signed in, open registration and login URLs | Anonymous-only pages redirect appropriately | — | Pending |
| MAN-21 | Staff images: upload, reorder, delete | Correct media and ordering persist | — | Pending |
| MAN-22 | Staff orders: view and update status | Correct order and status persist | — | Pending |
| MAN-23 | Staff messages: open, select, cancel/delete | Only selected records changed | — | Pending |
| MAN-24 | Staff newsletter: view and delete test subscriber | Correct record removed | — | Pending |
| MAN-25 | Anonymous/customer access to staff and other orders | Access denied or correct login redirect | — | Pending |
| MAN-26 | Branded 403, CSRF, 404, 500 in safe fixture | Correct error and recovery link | — | Pending |

### Responsive and cross-browser testing

Recorded scripted checks include Chromium and WebKit, widths from 320 to 1440px, project hero proportions, staff table wrapping, navigation and footer bounds. The [31 December footer regression](#2026-12-31-staff-footer-and-navigation) passed in both engines; the physical iPad Pro Chrome transition issue remains open. WebKit emulation is not native Safari testing.

| ID | Action / check | Expected result | Actual result | Status / evidence |
| --- | --- | --- | --- | --- |
| RESP-01 | Review final screenshot set and record visual approval/defects | Layouts fit; artwork and controls readable | — | Pending |
| RESP-02 | Physical phone: portrait/landscape, touch and scrolling | All representative journeys usable | — | Pending |
| RESP-03 | Physical iPad/tablet: both orientations, transitions | Layouts usable; footer issue recorded | — | Pending |
| RESP-04 | Desktop Chrome, Firefox, Edge and Safari where available | Representative journeys work; unavailable browsers declared | — | Pending |
| RESP-05 | Check internal/external links, images, videos and console | No unintended broken links/media | — | Pending |

## 6. Integration and Database Testing

| Integration | Recorded result | Evidence / scope |
|---|---|---|
| Stripe sandbox, 21 Dec | Paid £1 test order, HTTP 200 webhook, stock reservation settled, cart cleared; duplicate event unchanged | [Sandbox report](#2026-12-21-stripe-sandbox-checkout-integration); local listener only |
| Resend, 21 Dec | Registration and reset messages received; account and login confirmed | [Email report](#2026-12-21-isolated-resend-integration) |
| Stripe + Resend, 27 Dec | Paid £1 order and correct confirmation received | [Combined report](#2026-12-27-isolated-sandbox-order-confirmation) |
| Postage-aware checkout | Mocked provider lifecycle tests cover all tiers, guest/member, duplicate events and expiry | [Task 18](#2026-12-30-task-18-checkout-lifecycle-regression); not real provider |
| PostgreSQL and reconciliation | Isolated locking, migration and reconciliation checks recorded | [Database compatibility](#task-011a-database-compatibility-verification), [reconciliation](#2026-12-27-isolated-checkout-reconciliation) |

| ID | Action / check | Expected result | Actual result | Status / evidence |
| --- | --- | --- | --- | --- |
| INT-STRIPE-001 | Repeat sandbox checkout after postage changes; success/cancel, duplicate webhook, stock and cart | Provider amount and stored order agree; no duplicate effects | — | Pending |
| INT-EMAIL-001 | Repeat verification, reset and order email with safe inbox | Correct messages received; links work | — | Pending |
| INT-MEDIA-001 | Safe remote media upload/reorder/delete and reseed | Media persists; protected assets unchanged | — | Pending |
| INT-DB-001 | Final PostgreSQL CRUD and reconciliation with fictional data | Transactions and recovery preserve records | — | Pending |

## 7. Security and Deployment Testing

Recorded evidence includes test-first configuration checks, staff authorization, CSRF and ownership regressions, dependency upgrades, two disposable PostgreSQL backup restores, production-style static collection and create-only seeding. The operator reported a successful Render reconciliation cron run on 27 December; its logs were not independently inspected. See [backup rehearsal](#2026-12-21-backup-restore-and-deployment-rehearsal), [description preservation](#2026-12-28-product-description-preservation) and [deployment preparation](#2026-12-30-final-deployment-preparation).

| ID | Action / check | Expected result | Actual result | Status / evidence |
| --- | --- | --- | --- | --- |
| DEPLOY-01 | Confirm deployed revision, migration status and current backup | Release matches tested code; data protected | — | Pending |
| DEPLOY-02 | Review DEBUG, secret configuration, HTTPS, cookies and CSRF | Production security settings correct; no secrets exposed | — | Pending |
| DEPLOY-03 | Final dependency audit and build/static checks | No unresolved known vulnerabilities or build errors | — | Pending |
| DEPLOY-04 | Live non-destructive smoke checks and postage classification | Public pages and totals correct | — | Pending |
| DEPLOY-05 | Review webhook and cron configuration/logs privately | Expected endpoints and reconciliation operate; limitations recorded | — | Pending |
| DEPLOY-06 | Verify trusted proxy configuration or document limitation | No unverified forwarded header trusted | — | Pending |

## 8. External User Testing

Participants explore the website on their own devices and report usability, navigation, presentation and difficulties. No live purchases or technical security tests are required. Record anonymised feedback and link any fixes and retests.

### Mobile

| Device / Browser | Screenshots | Notes (feedback, action and retest) |
|---|---|---|
| Pending | — | — |

### Tablet

| Device / Browser | Screenshots | Notes (feedback, action and retest) |
|---|---|---|
| Pending | — | — |

### Laptop / Desktop

| Device / Browser | Screenshots | Notes (feedback, action and retest) |
|---|---|---|
| Pending | — | — |

## 9. User Stories Testing

The stories below use the wording in [README2.md](README2.md#user-stories); the four full-stack stories remain drafts. Click a thumbnail to enlarge it. Desktop captures use Chromium at 1440 × 900 in an isolated local environment with fictional account, staff, product and order data. Most are from the visual audit at `8b49458`; the Clothing project was recaptured separately in an isolated local worktree on 31 December. Audit captures blocked external browser requests, disabled animation and used reduced motion; the paid confirmation is simulated. A fixed footer can appear partway down a full-page capture.

These images show interface states, not proof of smooth motion, usability, security or payment completion. Links in the notes identify **historical** functional evidence and remaining gaps. Final manual testing, accessibility and provider reruns remain pending as recorded above; no new tests or live transactions were performed for this table.

| User Story | Screenshots/Evidence | Notes |
|---|---|---|
| As a **recruiter** I want to see a clear, well-structured site with intuitive navigation, so I can easily assess Kim’s understanding of UX/UI principles and her approach to design. | [<img src="docs/testing/user-stories/home.webp" alt="Desktop homepage with portfolio links and footer" width="160">](docs/testing/user-stories/home.webp) [<img src="docs/testing/user-stories/navigation-work.webp" alt="Desktop expanded navigation with Work submenu" width="160">](docs/testing/user-stories/navigation-work.webp) | Homepage, Work submenu and footer are visible. Intuitiveness and understanding require user feedback; [final navigation testing](#5-manual-functional-testing) remains pending. |
| As a **prospective client** I want to view smooth and interactive web elements so I can get a clear idea of how Kim's technical skills and creativity fit together. | [<img src="docs/testing/user-stories/digital-portfolio.webp" alt="Desktop Digital portfolio carousel" width="160">](docs/testing/user-stories/digital-portfolio.webp) [<img src="docs/testing/user-stories/digital-project.webp" alt="Desktop Digital project modal" width="160">](docs/testing/user-stories/digital-project.webp) | The carousel and project preview are shown. Still images cannot demonstrate smooth motion; [browser checks](#2026-12-30-visual-refinement-08-transitions-and-zodiac-close) and final user feedback have separate scope. |
| As a **potential employer** I want to view Kim’s past credentials and get an in depth look at her professional profile so I can make an informed decision on whether or not to invite her to an interview. | [<img src="docs/testing/user-stories/bio.webp" alt="Desktop biography modal" width="160">](docs/testing/user-stories/bio.webp) [<img src="docs/testing/user-stories/art-project-clothing.webp" alt="Desktop Clothing project description and gallery" width="160">](docs/testing/user-stories/art-project-clothing.webp) | **Partial:** the bio and project descriptions provide context, but the bio does not contain a CV link or a full credentials summary. Whether the available information is sufficient requires employer feedback. |
| As a **potential collaborator** I want to find a contact form or email link easily, so I can reach out to discuss possible partnerships or freelance opportunities. | [<img src="docs/testing/user-stories/contact.webp" alt="Desktop contact form and footer email" width="160">](docs/testing/user-stories/contact.webp) [<img src="docs/testing/user-stories/bio.webp" alt="Desktop biography modal with contact link" width="160">](docs/testing/user-stories/bio.webp) | Contact form, footer email and bio contact link are shown. [Contact submission and success-dialog checks](#2026-12-29-task-09-contact-success-dialog-accessibility) used isolated synthetic data; ease of finding them awaits user feedback. |
| As an **art enthusiast** I want to browse through a gallery of Kim's work, so I can see her style and enjoy the creative content. | [<img src="docs/testing/user-stories/art-portfolio.webp" alt="Desktop Art portfolio carousel" width="160">](docs/testing/user-stories/art-portfolio.webp) [<img src="docs/testing/user-stories/art-project-clothing.webp" alt="Desktop Clothing project and artwork gallery" width="160">](docs/testing/user-stories/art-project-clothing.webp) | Portfolio and gallery are visible; [project hero and interaction regression](#2026-12-30-visual-refinement-07-project-heroes) covered all 12 Art projects in isolated browser checks. Enjoyment requires user feedback. |
| As a **first-time visitor** I want to see clear calls-to-action which will guide me through the site towards contacting Kim for appropriate web development or creative projects. | [<img src="docs/testing/user-stories/home.webp" alt="Desktop homepage and contact link in footer" width="160">](docs/testing/user-stories/home.webp) [<img src="docs/testing/user-stories/contact.webp" alt="Desktop contact form" width="160">](docs/testing/user-stories/contact.webp) | The homepage footer links to Contact and the form offers relevant enquiry categories. Whether these calls to action are clear to first-time visitors awaits [external user feedback](#8-external-user-testing). |
| As a **student** I want to research and gather information on Kim’s artistic career to get an in-depth look at her credentials, creative process and web development techniques so that I can learn from her experiences. | [<img src="docs/testing/user-stories/art-project-clothing.webp" alt="Desktop Clothing project process description" width="160">](docs/testing/user-stories/art-project-clothing.webp) [<img src="docs/testing/user-stories/digital-project.webp" alt="Desktop Digital project description" width="160">](docs/testing/user-stories/digital-project.webp) | **Partial:** project descriptions provide creative context and examples of digital work, but the screenshots do not establish an in-depth credentials or web-development-techniques resource. Student feedback and any additional material remain outstanding. |
| As a customer, I want to browse products, select available variants and complete checkout securely. | [<img src="docs/testing/user-stories/shop.webp" alt="Desktop shop catalogue" width="160">](docs/testing/user-stories/shop.webp) [<img src="docs/testing/user-stories/product-variant.webp" alt="Desktop fictional product with selected variant" width="160">](docs/testing/user-stories/product-variant.webp) [<img src="docs/testing/user-stories/basket.webp" alt="Desktop basket with fictional product and totals" width="160">](docs/testing/user-stories/basket.webp) | Catalogue, variant and basket are shown. A [historical Stripe sandbox purchase](#2026-12-21-stripe-sandbox-checkout-integration) completed with fictional data; a real-provider rerun after postage changes and final security verification remain pending. |
| As a customer, I want clear feedback about payment and order status. | [<img src="docs/testing/user-stories/payment-confirmation-simulated.webp" alt="Simulated desktop payment confirmation" width="160">](docs/testing/user-stories/payment-confirmation-simulated.webp) [<img src="docs/testing/user-stories/payment-pending.webp" alt="Desktop confirmation pending message" width="160">](docs/testing/user-stories/payment-pending.webp) [<img src="docs/testing/user-stories/payment-cancelled.webp" alt="Desktop payment cancelled page" width="160">](docs/testing/user-stories/payment-cancelled.webp) [<img src="docs/testing/user-stories/account-orders.webp" alt="Desktop fictional customer order history" width="160">](docs/testing/user-stories/account-orders.webp) | Simulated success, pending and cancellation states and an account order are shown. [Confirmation tests](#task-007-checkout-confirmation-modal-2026-12-20) and a [sandbox order](#2026-12-27-isolated-sandbox-order-confirmation) provide historical functional evidence; clarity and final provider behaviour need retesting. |
| As a returning customer, I want to register and sign in to my account. | [<img src="docs/testing/user-stories/register.webp" alt="Desktop customer registration form" width="160">](docs/testing/user-stories/register.webp) [<img src="docs/testing/user-stories/login.webp" alt="Desktop customer login form" width="160">](docs/testing/user-stories/login.webp) [<img src="docs/testing/user-stories/account-orders.webp" alt="Desktop fictional signed-in customer account" width="160">](docs/testing/user-stories/account-orders.webp) | Registration, login and account states are shown. [Authentication browser tests](#task-011b-authentication-security) and an [isolated email and login test](#2026-12-21-isolated-resend-integration) passed historically; final email and account reruns remain pending. |
| As a site administrator, I want to manage products and associated data securely. | [<img src="docs/testing/user-stories/staff-dashboard.webp" alt="Desktop staff dashboard" width="160">](docs/testing/user-stories/staff-dashboard.webp) [<img src="docs/testing/user-stories/staff-products.webp" alt="Desktop staff product management with fictional data" width="160">](docs/testing/user-stories/staff-products.webp) | Dashboard and management controls are shown. [Product management](#2026-12-29-task-04-product-management-and-staff-lists), [category CRUD](#2026-12-29-task-05-category-management-responsiveness) and [staff access](#2026-12-29-task-14-staff-access-control) checks are recorded; screenshots alone do not prove security. |

## 10. Bugs and Limitations

| Issue / limitation | Current recorded position |
|---|---|
| Physical iPad Pro Chrome footer jump | Reported, not reproduced in emulation; deferred |
| Contact spam | Trusted Render client-IP header unverified; email limit and honeypots cannot prevent all spam |
| Final payment/postage | Earlier real sandbox tests passed; post-postage real provider rerun pending |
| Final release evidence | Latest PostgreSQL suite, coverage, physical device review and live migration verification pending |
| Historical evidence | Some screenshots removed after review; do not claim they remain available |

See [BUGLOG.md](BUGLOG.md) for defects and fixes. Keep evidence redacted, record AI assistance under course requirements, and distinguish historical results from final release verification.

## Detailed evidence archive

Original technical reports retained for traceability. Expand a category to inspect test commands, red/green results, commit references and limitations. Historical proposals are not current results. The original acceptance planning tables are superseded by the matrices above.

<details>
<summary>3. Automated testing and TDD</summary>

### Historical test inventory and baseline

### Test identifiers

Each existing automated test has a stable ID below. Use these IDs when discussing test coverage, creating bug-log entries, and recording relevant Git commits. For example, put `AUTO-SHOP-SEED-003` in the Verification column of an ongoing [BUGLOG.md](BUGLOG.md) entry and in the commit body as `Tests: AUTO-SHOP-SEED-003`.

The ID maps to the existing test method, not to an additional test or source-code change. Keep an ID stable when the test is refactored; assign a new ID only for a new, distinct test behavior.

### Automated test inventory

| Test ID | Test module and method | Expected result | Actual result in recorded baseline | Status | Evidence |
|---|---|---|---|---|---|
| `AUTO-AUTH-001` | `accounts.tests.LoginFormRegressionTests.test_login_form_disables_autocapitalization` | Username field has the expected autocapitalization, autocorrect, spellcheck and autocomplete attributes. | All assertions passed. | PASS — 2026-11-27 baseline | `accounts/tests.py` |
| `AUTO-AUTH-002` | `accounts.tests.LoginFormRegressionTests.test_login_page_renders_custom_form_attributes` | Login page returns 200 and rendered HTML contains expected form attributes. | All assertions passed. | PASS — 2026-11-27 baseline | `accounts/tests.py` |
| `AUTO-PORT-001` | `portfolio.tests.CommunityProjectTests.test_digitalis_is_removed_from_community_projects` | Community listing omits the retired project and its detail route returns 404. | All assertions passed. | PASS — 2026-11-27 baseline | `portfolio/tests.py` |
| `AUTO-SHOP-AUTH-001` | `shop.tests.StaffAccessTests.test_non_staff_cannot_access_shop_management` | Authenticated non-staff user is redirected away from product management. | All assertions passed. | PASS — 2026-11-27 baseline | `shop/tests.py` |
| `AUTO-SHOP-AUTH-002` | `shop.tests.StaffAccessTests.test_staff_can_access_shop_management` | Staff user can open product management. | All assertions passed. | PASS — 2026-11-27 baseline | `shop/tests.py` |
| `AUTO-SHOP-SEED-001` | `shop.tests.SeedShopCommandTests.test_seed_command_is_idempotent` | Repeated seeding does not add duplicate products; expected product/category/image counts remain satisfied. | All assertions passed. | PASS — 2026-11-27 baseline | `shop/tests.py` |
| `AUTO-SHOP-SEED-002` | `shop.tests.SeedShopCommandTests.test_seed_keeps_products_outside_seed_catalogue` | Existing products outside the seed catalogue remain intact. | Passed after create-only seeding. | PASS — 2026-12-28 | `shop/tests.py` |
| `AUTO-SHOP-SEED-003` | `shop.tests.SeedShopCommandTests.test_seed_command_preserves_existing_placeholder_images` | Existing placeholder images remain intact. | Passed after create-only seeding. | PASS — 2026-12-28 | `shop/tests.py` |
| `AUTO-SHOP-SEED-004` | `shop.tests.SeedShopCommandTests.test_seed_command_populates_gallery_images_for_real_products` | Selected real products have multiple gallery images and no placeholder image. | All assertions passed. | PASS — 2026-11-27 baseline | `shop/tests.py` |
| `AUTO-SHOP-SEED-005` | `shop.tests.SeedShopCommandTests.test_seed_command_prefers_webp_gallery_files_over_png_duplicates` | Seeded gallery uses WebP image files rather than PNG duplicates. | All assertions passed. | PASS — 2026-11-27 baseline | `shop/tests.py` |
| `AUTO-SHOP-SEED-006` | `shop.tests.SeedShopCommandTests.test_seed_keeps_existing_mudra_postcard` | Repeated seeding preserves an existing Mudra postcard. | Passed after create-only seeding. | PASS — 2026-12-28 | `shop/tests.py` |
| `AUTO-SHOP-PAGE-002` | `shop.tests.SeedShopCommandTests.test_absolute_creatures_swaps_only_shop_card_images` | The Absolute Creatures shop card swaps its first two images without changing other cards or product detail order. | Failed before the change; passed afterward. | PASS — Task 003B | `shop/tests.py` |
| `AUTO-SHOP-PAGE-003` | `shop.tests.SeedShopCommandTests.test_absolute_creatures_single_image_remains_visible` | The shop card still shows its sole image without an alternate. | Passed before and after the change. | PASS — Task 003B | `shop/tests.py` |
| `AUTO-SHOP-PAGE-001` | `shop.tests.SeedShopCommandTests.test_shop_pages_render_with_local_placeholder_media` | Shop and detail pages render expected product/media elements and omit retired/placeholder content; staff product management renders. | All assertions passed. | PASS — 2026-11-27 baseline | `shop/tests.py` |
| `AUTO-SHOP-PAY-001` | `shop.tests.StripeCheckoutConfigurationTests.test_checkout_redirects_cleanly_when_stripe_is_unconfigured` | Unconfigured Stripe checkout returns to cart and displays a Stripe-related message. | All assertions passed. | PASS — 2026-11-27 baseline | `shop/tests.py` |
| `AUTO-SHOP-CONTACT-001` | `shop.tests.ContactMessageTests.test_contact_submission_renders_visible_success_banner` | Valid contact submission renders visible success feedback. | All assertions passed. | PASS — 2026-11-27 baseline | `shop/tests.py` |

The original inventory documents 13 tests; Task 002 adds four production-configuration tests, for 17 tests total. This does not claim coverage beyond the assertions described.

### Production configuration security tests

These configuration tests were added in Task 002; they run the settings module in isolated child processes and do not print secret values.

| Test ID | Test module and method | Purpose / assertions | Result |
|---|---|---|---|
| `AUTO-CONFIG-SEC-001` | `config.tests.ProductionSettingsTests.test_render_forces_debug_off_and_uses_django_secret_key` | Render settings force `DEBUG=False` even when the environment says true and load `DJANGO_SECRET_KEY`. | PASS — Task 002 |
| `AUTO-CONFIG-SEC-002` | `config.tests.ProductionSettingsTests.test_render_accepts_existing_secret_key_during_migration` | Existing Render `SECRET_KEY` remains accepted during the environment-variable rename. | PASS — Task 002 |
| `AUTO-CONFIG-SEC-003` | `config.tests.ProductionSettingsTests.test_production_without_a_secret_key_fails_to_start` | Production settings fail closed rather than using a development fallback when no secret is configured. | PASS — Task 002 |
| `AUTO-CONFIG-SEC-004` | `config.tests.ProductionSettingsTests.test_render_manifest_uses_secure_production_settings` | Render manifest declares `DJANGO_SECRET_KEY` and disables DEBUG. | PASS — Task 002 |

### Task 002A: Styles retirement regressions

| Test ID | Test module and method | Purpose / assertions | Result |
|---|---|---|---|
| `AUTO-STATIC-001` | `config.tests.ProductionStaticCollectionTests.test_collectstatic_succeeds_with_production_manifest_storage` | Runs `collectstatic` with production-equivalent compressed manifest storage and an isolated temporary static root. | PASS — Task 002A |
| `AUTO-HOME-NAV-001` | `pages.tests.HomepageNavigationTests.test_homepage_bio_modal_keeps_live_links_without_styles` | Keeps the Art, Digital, Community, Shop and Contact links, verifies their destinations return 200, and ensures no Styles route/CTA remains in the homepage data or desktop/mobile bio scripts. | PASS — 2026-12-09 |
| `AUTO-HOME-NAV-002` | `pages.tests.HomepageNavigationTests.test_footer_navigation_contains_requested_links` | Confirms footer navigation contains About, Shop, Contact and Login in order. | PASS — 2026-12-09 |
| `AUTO-PORT-002` | `portfolio.tests.RetiredStylesPublicationTests.test_styles_publication_route_is_removed` | Confirms both the retired publication route and its old PDF alias return 404. | PASS — Task 002A |
| `AUTO-PORT-003` | `portfolio.tests.RetiredStylesPublicationTests.test_industry_routes_are_removed_and_show_branded_404` | Confirms the retired Industry routes render the branded 404 and no longer reverse. | PASS — Task 15 |
| `AUTO-PORT-004` | `portfolio.tests.RetiredStylesPublicationTests.test_retired_assets_are_removed_without_removing_cv` | Confirms the retired viewer assets are absent and the separate CV PDF remains available. | PASS — Task 15 |

### Task 003: management mutation regressions

The following 19 tests passed on 14 December 2026. Shop methods are in `shop.tests.ManagementMutationSecurityTests`; dashboard methods are in `accounts.tests.DashboardMutationSecurityTests`.

| Test ID | Method | Behavior checked |
|---|---|---|
| `AUTO-MGMT-001` | `test_get_cannot_delete_product` | GET leaves product intact and returns 405. |
| `AUTO-MGMT-002` | `test_get_cannot_duplicate_product` | GET creates no copy and returns 405. |
| `AUTO-MGMT-003` | `test_get_cannot_delete_image` | GET leaves image intact and returns 405. |
| `AUTO-MGMT-004` | `test_get_cannot_delete_category` | GET leaves category and product intact and returns 405. |
| `AUTO-MGMT-005` | `test_get_cannot_delete_variant` | GET leaves variant intact and returns 405. |
| `AUTO-MGMT-006` | `test_bulk_delete_rejects_get` | Bulk delete rejects GET. |
| `AUTO-MGMT-007` | `test_image_order_rejects_get` | Reordering rejects GET without changing position. |
| `AUTO-MGMT-008` | `test_anonymous_and_nonstaff_posts_cannot_modify_management_data` | Anonymous and nonstaff POSTs across 15 management endpoints leave the checked records unchanged. |
| `AUTO-MGMT-009` | `test_management_posts_require_csrf` | Staff POSTs to those endpoints without a CSRF token are rejected without changing checked records. |
| `AUTO-MGMT-010` | `test_staff_can_delete_and_duplicate_with_valid_csrf` | Staff can duplicate and delete with a valid token and receive deletion feedback. |
| `AUTO-MGMT-011` | `test_bulk_delete_uses_selection_sent_by_form` | Selected products are deleted. |
| `AUTO-MGMT-012` | `test_image_order_accepts_existing_javascript_payload` | The existing JSON reorder payload changes image positions. |
| `AUTO-MGMT-013` | `test_management_buttons_submit_post_forms` | Product, category, image and variant actions use submit buttons rather than GET links. |
| `AUTO-MGMT-014` | `test_get_message_detail_does_not_mark_read` | Viewing message detail by GET does not change read status. |
| `AUTO-MGMT-015` | `test_opening_message_via_post_marks_read_without_erasing_notes` | Opening via POST marks read and retains notes. |
| `AUTO-MGMT-016` | `test_message_list_opens_with_post` | Message list opens details using POST. |
| `AUTO-MGMT-017` | `test_get_delete_confirmations_do_not_delete` | Dashboard delete confirmation GETs leave records intact. |
| `AUTO-MGMT-018` | `test_unauthorized_posts_do_not_change_messages_or_subscribers` | Anonymous and nonstaff POSTs cannot change or delete dashboard records. |
| `AUTO-MGMT-019` | `test_dashboard_posts_require_csrf_and_allow_valid_tokens` | Dashboard POSTs reject missing tokens; valid tokens permit opening and deletion. |

### Task 003A phase 2: media duplication regressions

The following 13 tests are in `shop.tests.MigrationMediaRegressionTests` and passed on 14 December 2026.

| Test ID | Method | Behavior checked |
|---|---|---|
| `AUTO-MEDIA-001` | `test_lineup_uses_canonical_numbered_images_without_copying` | Fixture migration retains five distinct canonical gallery images without copying suffix variants. |
| `AUTO-MEDIA-002` | `test_lineup_does_not_enumerate_media_directory` | Migration 0008 succeeds without enumerating media. |
| `AUTO-MEDIA-003` | `test_lineup_preserves_existing_custom_image_references` | Existing custom gallery references survive migration 0008. |
| `AUTO-MEDIA-004` | `test_later_gallery_migration_reuses_existing_files` | A later gallery migration reuses files on repeated invocation. |
| `AUTO-MEDIA-005` | `test_later_gallery_migration_preserves_existing_custom_references` | Migration 0020 preserves an existing custom gallery. |
| `AUTO-MEDIA-006` | `test_seed_does_not_delete_a_shared_suffixed_file` | Seeding does not delete a suffixed file shared by another image record. |
| `AUTO-MEDIA-007` | `test_seed_preserves_existing_custom_gallery_references` | Seeding preserves an existing custom gallery. |
| `AUTO-MEDIA-008` | `test_incremental_gallery_migrations_add_missing_numbered_images` | Migration 0019 adds a missing numbered image without removing an existing reference or duplicating on rerun. |
| `AUTO-MEDIA-009` | `test_incremental_migration_recognizes_cloudinary_public_ids` | Migration 0019 recognizes prefixed, extensionless Cloudinary IDs. |
| `AUTO-MEDIA-010` | `test_existing_remote_objects_are_reused_without_suffixed_uploads` | Simulated remote storage reuses existing canonical objects. |
| `AUTO-MEDIA-011` | `test_seed_records_storage_returned_name_for_remote_upload` | An extensionless storage-returned name is retained. |
| `AUTO-MEDIA-012` | `test_cloudinary_backend_reuses_objects_and_records_public_id` | The actual Cloudinary storage class, with network calls mocked and synthetic credentials, records its prefixed public ID and does not upload an existing object again. |
| `AUTO-MEDIA-013` | `test_fresh_database_and_repeated_seeding_do_not_create_copies` | A fresh SQLite migration chain and two seed runs leave fixture media unchanged and preserve five ordered image references. |

### Task 003A phase 3: local cleanup regressions

The following 14 tests are in `shop.tests.LocalMediaCleanupTests` and passed on 14 December 2026. All deletion tests use disposable fixture files.

| Test ID | Method | Behavior checked |
|---|---|---|
| `AUTO-CLEAN-001` | `test_dry_run_reports_only_verified_unreferenced_copies` | Dry run reports matching candidates, protects tracked and referenced files, excludes ambiguous files and changes no fixture media. |
| `AUTO-CLEAN-002` | `test_approved_manifest_deletes_only_confirmed_fixture_copies` | An approved fixture manifest removes only eligible copies. |
| `AUTO-CLEAN-003` | `test_apply_requires_matching_manifest_approval` | A wrong approval hash cannot delete. |
| `AUTO-CLEAN-004` | `test_apply_requires_quiescent_writer_confirmation` | Apply requires explicit stopped-writer confirmation. |
| `AUTO-CLEAN-005` | `test_apply_requires_verified_backup_confirmation` | Apply requires explicit backup confirmation. |
| `AUTO-CLEAN-006` | `test_apply_aborts_if_a_candidate_gains_a_database_reference` | New database references invalidate the manifest before any deletion. |
| `AUTO-CLEAN-007` | `test_extensionless_cloudinary_id_protects_local_file` | Extensionless database references protect matching local files. |
| `AUTO-CLEAN-008` | `test_extensionless_source_reference_protects_local_file` | Extensionless source references protect matching local files. |
| `AUTO-CLEAN-009` | `test_legacy_prune_script_cannot_delete_media` | The old filename-only script cannot delete fixture files. |
| `AUTO-CLEAN-010` | `test_apply_aborts_if_canonical_file_changes` | A changed canonical invalidates the manifest. |
| `AUTO-CLEAN-011` | `test_apply_aborts_if_candidate_gains_a_source_reference` | A new source reference invalidates the manifest before deletion. |
| `AUTO-CLEAN-012` | `test_report_does_not_write_through_symlink_into_media` | The report cannot be written into media through a symlink. |
| `AUTO-CLEAN-013` | `test_apply_aborts_if_candidate_becomes_a_symlink` | Replacing a candidate with a symlink invalidates the manifest. |
| `AUTO-CLEAN-014` | `test_changed_files_in_prior_inventory_are_excluded` | Files changed since the prior inventory are excluded. |

### Automated test baseline

### Latest recorded run

| Date | Revision | Expected result | Actual result | Status | Evidence |
|---|---|---|---|---|---|
| 2026-11-27 | [`86f3708`](https://github.com/kimpiffy/piffystudiorestore/commit/86f3708) | All 13 tests pass under the previously isolated local-development setup. | 13 tests passed in 26.730 seconds; Django system check reported no issues. The runner warned that `staticfiles/` did not exist. | PASS — historical baseline | Test-run output in the prior assessment session; this file records the result, not a contemporaneous CI artifact. |
| 2026-11-27 | [`7dfd648`](https://github.com/kimpiffy/piffystudiorestore/commit/7dfd6483ef3ee4e65b704a698f788e18faa87a47) | All 13 existing tests pass with dedicated test settings; migrations apply; no production service or repository media/database is used. | 13 tests passed in 24.663 seconds. Django system checks reported no issues; migrations applied; the missing-`staticfiles/` warning was resolved. | PASS — Task 001 | Local test-run output, 27 Nov 2026. |
| 2026-11-27 | [`cdbf618`](https://github.com/kimpiffy/piffystudiorestore/commit/cdbf618c840a720017e9c3d5c6e4361fffeb1a93) | The same 13 tests pass under coverage measurement. | 13 tests passed in 54.800 seconds. Coverage scope: 1,330 statements and 432 branches; 745 statements and 179 branches covered; statement coverage 56.0%, branch coverage 41.4%, combined coverage 52.4%. | PASS — measured baseline | Local `coverage.py` 7.6.1 run and JSON report, 27 Nov 2026. |
| 2026-11-27 | Task 002 security-test commit [`2c193b8`](https://github.com/kimpiffy/piffystudiorestore/commit/2c193b8199f273691d60d9479db30ab73876974f) | New production security tests should reject insecure Render DEBUG/key behavior and require the Render manifest to use the Django setting name. | **Red:** 4 new tests ran; all 4 failed against the pre-fix configuration: production accepted a missing key, Render left DEBUG enabled, the existing `SECRET_KEY` alias was ignored, and the manifest used `SECRET_KEY`. | FAIL — expected TDD red | Isolated test-run output, 27 Nov 2026. |
| 2026-11-27 | Task 002 implementation [`06a1bf4`](https://github.com/kimpiffy/piffystudiorestore/commit/06a1bf4000fdf99784bac646911b589ef5efcfb0) | All existing and new tests pass under dedicated settings. | 17 tests passed in 26.919 seconds; migrations applied; Django system checks reported no issues. | PASS — security fix verification | Local test-run output, 27 Nov 2026. |
| 2026-11-27 | Task 002 coverage run | The 17-test suite passes under branch coverage measurement. | 17 tests passed in 57.483 seconds. Configured scope: 1,338 statements and 438 branches; 750 statements and 181 branches covered; statement coverage 56.1%, branch coverage 41.3%, combined coverage 52.4%. | PASS — measured Task 002 baseline | Local `coverage.py` 7.6.1 run and JSON report, 27 Nov 2026. |
| 2026-11-27 | Task 002A regression-test commit [`7698a18`](https://github.com/kimpiffy/piffystudiorestore/commit/7698a18) | Before removing the publication, reproduce the static collection error and verify the retired routes, homepage link and Industry viewer behavior. | **Red:** 21 tests discovered; 3 failed and 1 errored. The four failures were the homepage's Styles data attribute, `/work/styles/` returning 200, Industry returning 301, and `collectstatic` raising `MissingFileError` for `styles/font/EBGaramondRoman-Regular.ttf`. | FAIL — expected TDD red | Isolated test-run output, 27 Nov 2026. |
| 2026-11-27 | Task 002A implementation [`6b10dbf`](https://github.com/kimpiffy/piffystudiorestore/commit/6b10dbf7aa77de3705e01770eca0153056f60136) | Complete suite with isolated test settings; independent collection using `config.settings`, `DEBUG=False`, WhiteNoise compressed manifest storage, a synthetic test key and a temporary static root. | 21 tests passed in 36.567 seconds; Django reported no system-check issues. Production-equivalent `collectstatic` copied 429 static files and post-processed 837; temporary output contained 1,267 files. `node --check scripts/optimize-media.js` passed. No deployment or external service was used. | PASS — Task 002A | Local test and collection output, 27 Nov 2026. |
| 2026-11-27 | Task 002A Industry PDF preservation [`0f73baa`](https://github.com/kimpiffy/piffystudiorestore/commit/0f73baac5a024702ed2cb2835cb1309b36a96733) / [`2e95c3d`](https://github.com/kimpiffy/piffystudiorestore/commit/2e95c3df5dd68e1dbc68f5ed2894e6e4158855b2) | Verify the Industry endpoint serves the original tracked guidelines PDF. | **Red:** the new test failed because `static/docs/brand-guidelines.pdf` was absent from the current tree. The asset was restored from its original Git history. Final suite: 22 tests passed in 64.170 seconds. Production-equivalent `collectstatic` copied 430 files and post-processed 840; temporary output contained 1,271 files. | PASS — regression test and asset preservation | Isolated test and temporary collection output, 27 Nov 2026. |

The historical `86f3708` run used an in-memory SQLite test database and local-development settings; it warned that `staticfiles/` was missing. The Task 001 runs use the dedicated `config.test_settings` module described below. These results do not verify production deployment, external services, payment collection or manual browser behavior.

No Task 002A coverage measurement was made. The active `.venv` did not have `coverage.py` installed, and installing dependencies was outside this task. The 52.4% combined figure above remains the measured Task 002 result; it is not a measured coverage result for the 22-test suite.

### Task 003 recorded results (2026-12-14)

- The initial `python manage.py test --settings=config.test_settings` failed to import Django because the default Python lacked it. The existing `.venv` had Django and coverage installed.
- A baseline run in the working tree was stopped during migrations: the historical image migration was copying from approximately 49,000 local media files. To avoid modifying shared media and repeatedly copying those files, subsequent runs used a clean `git archive` snapshot of the tracked tree in the session directory, with the relevant changed files copied into that snapshot. The same `config.test_settings`, existing `.venv` interpreter and test commands were used. This isolates the results from untracked local media.
- Baseline at `a9e2dc1`: **24 tests passed** in 40.805 s; system checks reported no issues.
- Test-first red, tests [`fd53108`](https://github.com/kimpiffy/piffyart/commit/fd53108): **19 tests run, 16 failure reports and 2 errors**, including subtest reports. GET deleted products, categories, images and variants or duplicated a product; message GET marked it read; bulk selection and image ordering did not match their callers; the old links were not POST forms. GET image reorder raised `ValueError`, and the dashboard CSRF test had no token cookie because the list had no POST form. These are failure reports, not 18 distinct test methods.
- Green, implementation [`55634da`](https://github.com/kimpiffy/piffyart/commit/55634da): focused **19/19 passed** in 0.527 s. The complete suite under coverage passed **43/43** in 38.010 s; system checks reported no issues.
- Coverage.py 7.6.1, configured scope: 842 of 1,352 statements (**62.3%**), 236 of 477 branches (**49.5%**), **58.9% combined**. Subprocess-only production settings paths remain outside the coverage report. This is not a manual browser or deployment test.

Scope is the management endpoints. Public cart GETs also currently create or modify cart records; they were not changed in Task 003 because customer shopping flows are outside its management scope. Payment processing was not changed.

### Task 003A phase 2 recorded results (2026-12-14)

- The read-only phase found 49,372 local media files, 9.66 GiB, and 49,293 extra files in exact SHA-256 duplicate groups. The inventory is not a deletion list. Migration 0008 scanned the checkout's media directory and copied matching files through storage. Fresh local databases sharing source and destination could generate suffixes, which later fresh migrations could match again. Subsequent gallery migrations also used storage saves that could create copies. This mechanism is confirmed by isolated fixture tests; the particular history of every local copy is not established.
- Baseline: **43/43 passed** in 41.596 s with `config.test_settings`, using a clean tracked-tree snapshot to avoid the large local media directory.
- Before implementation, the initial seven tests all failed; the expanded nine all failed; two additional gallery tests both failed; and a mocked Cloudinary backend test failed against the original seed code. Test commits: [`0e77ab0`](https://github.com/kimpiffy/piffyart/commit/0e77ab0), [`5063ac4`](https://github.com/kimpiffy/piffyart/commit/5063ac4), [`a6882e3`](https://github.com/kimpiffy/piffyart/commit/a6882e3), [`72081de`](https://github.com/kimpiffy/piffyart/commit/72081de). The Cloudinary test's expected public ID was subsequently corrected to include the backend's `media/` prefix.
- During implementation, a further test exposed an extensionless, prefixed Cloudinary ID being inserted twice; it failed before that particular fix and was committed in [`dc40bb8`](https://github.com/kimpiffy/piffyart/commit/dc40bb8). Thus 12 distinct new tests failed against the original code and the 13th exposed a defect in the initial implementation.
- After implementation [`5cf4ea8`](https://github.com/kimpiffy/piffyart/commit/5cf4ea8), **13/13 focused tests passed** in 1.433 s; **56/56 full-suite tests passed** under branch coverage in 43.798 s. Django system checks passed and `makemigrations --check --dry-run` reported no changes.
- Coverage.py 7.6.1: **844/1,352 statements (62.4%)**, **238/477 branches (49.9%)**, **59.2% combined**. The configured report excludes migrations; work done in subprocesses, including fresh database creation and the Cloudinary mock, is not included in coverage totals.

The runs used temporary fixture directories, synthetic image bytes, SQLite and mocked Cloudinary network calls. No production database, Cloudinary asset or existing checkout media file was changed. Live Cloudinary and Render behavior, including concurrent storage writes, remain unverified.

#### Historical migration and seeding implications

Django will not rerun modified historical migrations already recorded as applied; existing databases and their image references are not rewritten merely by upgrading the code. Fresh databases use the fixed manifest and reuse canonical storage objects. On partially migrated databases, pending historical gallery migrations now preserve existing galleries instead of replacing their image records; incremental image migrations can add a missing numbered image. This intentionally prioritizes preserving existing references over automatically applying historical gallery replacements. The migration helper must remain available for historical migrations.

`seed_shop` now preserves existing non-placeholder galleries locally as well as on Render, and no longer deletes suffixed storage files. It still updates catalogue data and retains its pre-existing retired-product behavior. To change an existing gallery, use the management interface rather than assuming a seed refresh will replace it. The fixed migration manifest contains the canonical catalogue known at this revision; subsequent catalogue additions belong in the seed workflow rather than automatic migration-time media discovery.

#### Original phase 3 cleanup proposal

1. Back up the relevant database and media storage; identify which database and storage backend are actually active.
2. Produce a reviewable candidate list using the existing SHA-256 inventory and the observed repeated `_` plus alphanumeric suffix pattern **only as a discovery clue**. Do not treat an underscore as proof of duplication.
3. For each candidate, verify byte-identical hashes, availability and integrity of the canonical file, Git tracking, all live database references, shared assets and any intentionally distinct numbered galleries or derivatives. Resolve missing or corrupt originals and ambiguous matches manually; exclude them from cleanup.
4. Revalidate the inventory and references immediately before any operation, account for concurrent uploads, and obtain explicit approval of the exact list. Start with a dry run and reversible, backed-up steps; separately assess production/Cloudinary. The original dry run did not authorize deletion.

### Task 004: product form validation (2026-12-14)

The isolated Python 3.12.3 / SQLite baseline passed **79/79** tests in 38.516 s. The test-first commit [`2cb18dc`](https://github.com/kimpiffy/piffyart/commit/2cb18dc) produced **16 failing subcases and one error**: invalid edits redirected instead of showing errors, negative prices were accepted, invalid or duplicate generated URLs caused invalid saves or a uniqueness exception, and a long title produced an overlong slug. Valid editing passed. Additional test-first checks in [`19b3857`](https://github.com/kimpiffy/piffyart/commit/19b3857) reproduced the duplicate-slug exception, including a simulated stale uniqueness check.

The implementation [`66deb96`](https://github.com/kimpiffy/piffyart/commit/66deb96) rejects negative prices and unusable or duplicate generated slugs, limits generated slugs to the model's length, and preserves bound forms and gallery context on invalid edits. Zero price and stock remain allowed. Existing product slugs are not changed when editing titles. A database uniqueness conflict during save is reported on the title field; unrelated integrity errors are re-raised.

The focused form, management and seed suite passed **33/33** tests. The complete isolated suite passed **84/84** in 42.528 s. The new tests cover required/whitespace fields, invalid category, negative and malformed numbers, price precision and length limits, slug conflicts, retained values and rendered errors, unchanged database records and images, and valid creation and editing while preserving retired status and order references. The simulated conflict does not establish real concurrent PostgreSQL behavior. `makemigrations --check --dry-run` found no changes; no production database or deployment was accessed.

Coverage was **1,184/1,667 statements (71.0%)**, **387/621 branches (62.3%)** and **68.7% combined**. Migrations and subprocesses are excluded. Browser-based visual/accessibility testing, PostgreSQL staging verification, broader CRUD and variant workflows remain outstanding. Render Blueprint schema errors are recorded in Task 003C above for final deployment review.

| Assessment area | Evidence from this task | Remaining limitation |
|---|---|---|
| CRUD functionality | Automated valid product create/edit and unchanged-record checks. | Does not establish complete CRUD coverage across all models. |
| Validation | Server-side field, price, stock and generated-slug regression cases. | Other forms and cart inputs require separate coverage. |
| Defensive programming | Invalid requests leave product and gallery records unchanged; slug uniqueness conflicts are handled. | Real concurrent PostgreSQL behavior was not tested. |
| Usability | Invalid edits retain values and render field errors without redirecting. | Manual browser and accessibility checks remain outstanding. |
| Test-driven development | Failing tests were committed before the implementation, then focused and full suites passed. | This is evidence for Task 004 only, not the entire project. |

### Task 005: product variant management (2026-12-15)

The isolated SQLite baseline passed **84/84** tests in 61.086 s. The first test-first run ([`d09e170`](https://github.com/kimpiffy/piffyart/commit/d09e170)) had **one failure and 23 errors**: add/edit templates were missing, duplicate names raised an integrity error, and an adjustment yielding a negative final price was accepted. Some subcase errors were consequences of earlier invalid submissions remaining in the same test. A further test-first run ([`cee2add`](https://github.com/kimpiffy/piffyart/commit/cee2add)) had **one failure and one error**: lowering a product price could make a variant's final price negative, and a duplicate detected at save raised an integrity error. Additional security and defensive checks are in [`ab503c5`](https://github.com/kimpiffy/piffyart/commit/ab503c5).

Implementation [`c563cd8`](https://github.com/kimpiffy/piffyart/commit/c563cd8) reuses the existing variant form template, validates names and nonnegative final prices, and reports duplicate names including a save-time uniqueness conflict. Negative adjustments are permitted when the resulting price is at least zero. Product price edits that would make an existing variant's final price negative are rejected. Django's form validation enforces required values, decimal precision and nonnegative whole-number stock. Invalid requests retain bound values and errors without saving. Deleting a variant leaves existing order product and quantity records intact.

The focused variant, product-form and management-security suite passed **27/27**; `makemigrations --check --dry-run` found no changes. The complete coverage run passed **92/92** in 47.568 s. Coverage: **1,231/1,687 statements (73.0%)**, **408/635 branches (64.3%)**, **70.6% combined**. Tests ran in a tracked-tree snapshot with `config.test_settings`, in-memory SQLite and temporary media, using the existing virtual environment; production data and Cloudinary were not accessed. Migrations and subprocesses are excluded from coverage.

| Assessment area | Evidence | Limitation |
|---|---|---|
| CRUD functionality | Staff tests create, view, edit and delete variants through management, including the product list of variants. | No manual browser or device testing. |
| Validation | Required and whitespace names, stock, price precision, duplicate names, negative final prices, and product price changes are checked; zero stock and zero final price work. | No database-level constraint enforces the final-price rule outside these management forms. |
| Defensive programming | Invalid submissions leave records unchanged; a simulated stale duplicate check is handled atomically and unrelated integrity errors propagate. | Actual concurrent PostgreSQL behavior and concurrent product/variant price edits were not tested. |
| Security | Anonymous and nonstaff access is rejected; missing CSRF tokens are rejected, a valid staff CSRF submission succeeds, and deletion requires POST. | No live deployment security testing. |
| Usability | Existing management styling/template is reused; bound input and field errors are displayed. | Visual and accessibility behavior was not manually verified. |
| Test-driven development | Red tests were committed before the implementation, followed by focused and full green runs. | Coverage is not a guarantee of all behaviors. |

**Historical order limitation:** `OrderItem` stores a product and quantity, not a variant, variant name or sale-price snapshot. Existing order records therefore survive deletion, but variant-specific history was never captured and cannot be reconstructed by this task; later product edits can also change the displayed product title. The cart and checkout do not persist variant selections, and Task 006 cart validation was not implemented. No deployment or push was performed.

### Task 006: cart validation, variants and security (2026-12-15)

The isolated SQLite baseline passed **92/92** tests in 43.662 s. The first test-first run ([`933e4f8`](https://github.com/kimpiffy/piffyart/commit/933e4f8)) produced **16 failure reports and 9 errors**, exposing GET mutations, missing variant form submission, ignored invalid quantities and variants, and session-supplied prices. Some subcase failures followed earlier cart mutations in the same test. Additional tests ([`3512394`](https://github.com/kimpiffy/piffyart/commit/3512394), [`ef49af6`](https://github.com/kimpiffy/piffyart/commit/ef49af6)) exposed, against the initial implementation, a deleted variant falling back to the product price and duplicate lines bypassing stock checks on update. A signed webhook GET also deleted a cart in the mocked regression ([`774e1eb`](https://github.com/kimpiffy/piffyart/commit/774e1eb)); [`8e6b0dd`](https://github.com/kimpiffy/piffyart/commit/8e6b0dd) checks that signed webhook POST remains CSRF-exempt. The existing-cart migration test is in [`c40ef98`](https://github.com/kimpiffy/piffyart/commit/c40ef98).

Implementation [`4867821`](https://github.com/kimpiffy/piffyart/commit/4867821) requires CSRF-protected POST for cart changes, retains variant selections for guests and signed-in users, and uses current database prices rather than guest session prices. It validates quantities, product/variant relationships, availability and stock again at checkout, including aggregate stock across duplicate lines. A deleted selected variant remains identifiable as unavailable instead of becoming a base-product purchase. Legacy guest cart entries remain readable and are repriced from the database. [`5234ea7`](https://github.com/kimpiffy/piffyart/commit/5234ea7) restricts the signature-verified Stripe webhook to POST; it remains CSRF-exempt because Stripe cannot supply a browser CSRF token. Migration 0023 adds the cart variant fields and a selection-marker constraint.

The focused cart, checkout, variant and management-security suite passed **42/42**. The complete coverage run passed **110/110** in 44.958 s. Coverage: **1,364/1,774 statements (76.9%)**, **479/696 branches (68.8%)**, **74.6% combined**. `makemigrations --check --dry-run` found no changes. The migration test upgraded an existing cart from 0022 to 0023 in a temporary SQLite database. Runs used a tracked-tree snapshot, `config.test_settings`, in-memory SQLite and temporary media; no production data or Cloudinary assets were modified. Migrations and subprocesses are excluded from coverage.

| Assessment area | Evidence | Limitation |
|---|---|---|
| Functionality | Guest and signed-in carts retain separate variants, support quantity updates/removal and pass current variant prices to mocked checkout. | Guest carts are not merged into database carts on login; this pre-existing behavior is unchanged. |
| Validation | Required variant, mismatched variant, malformed/negative/excessive quantity, stock, retirement, deletion and stale guest prices are tested. | Validation occurs at checkout initiation, not continuously during payment. |
| Security | Mutations require POST and CSRF; another user's cart items cannot be updated or removed. Webhook GET is rejected and POST checks the signature when a webhook secret is configured. | Live provider signatures and deployment security were not tested; an unconfigured webhook currently returns HTTP 200 without processing. |
| Defensive programming | Invalid entries show errors and block checkout; duplicate database lines are checked together and deleted variants cannot silently become base products. | Actual concurrent transactions and PostgreSQL were not tested. |
| Data integrity | A migration preserves existing cart rows; current database prices determine cart and Stripe line totals. | Inventory is not reserved or decremented by this task, so simultaneous checkouts can oversell. |
| TDD | Failing tests were committed before their corresponding fixes; focused and full suites then passed. | Coverage does not establish payment or browser behavior. |

**Task 010 dependencies:** Stripe line items carry the variant name as product description, but the webhook still resolves products by title and does not store a purchase-time product/variant identity, name or unit-price snapshot. Existing guest webhook order creation also supplies no user even though `Order.user` is non-nullable. Payment completion, webhook idempotency/reliability, guest order persistence, snapshots and inventory reservation/decrement require Task 010; a valid checkout session alone is not proof of a completed order or guaranteed stock. No live Stripe, PostgreSQL, manual browser/accessibility, deployment or production migration test was performed.

### Task 007: checkout confirmation modal (2026-12-20)

The isolated baseline passed **110/110** in 106.739 s. The first six regression tests ([`85a147e`](https://github.com/kimpiffy/piffyart/commit/85a147e)) produced **six failure reports and one error**: another browser could read an order using its checkout ID, no-session and missing-order states claimed success, and no modal or checkout-session ownership existed. Two further tests ([`fee78e5`](https://github.com/kimpiffy/piffyart/commit/fee78e5)) both failed for provider failure and cancelled-order cases. Implementation [`6e29793`](https://github.com/kimpiffy/piffyart/commit/6e29793) binds the last 20 created checkout IDs to the initiating Django session, checks Stripe's `payment_status` using the server-side API key, and renders order details only for a matching non-cancelled order after a `paid` response. Other states are pending. Responses are not cached and use `Referrer-Policy: no-referrer`. The modal uses the browser's native modal dialog, with Escape and close/continue actions leading to the shop.

The focused confirmation, checkout-configuration and cart suite passed **28/28** in 1.939 s. The complete isolated coverage run passed **118/118** in 62.129 s: **1,384/1,789 statements (77.4%)**, **486/702 branches (69.2%)**, **75.1% combined**. Test settings used in-memory SQLite, temporary media and mocked Stripe; migrations and subprocesses are excluded from coverage.

An isolated, temporary in-memory fixture server and headless Chromium 161 tested 1440×900, 375×667 and 320×568 viewports. External requests were blocked, Stripe verification was mocked, and the navigation's expanded class was set for the layering check. At each size the dialog was in the browser top layer above the navigation, remained within the viewport, initially focused its heading, allowed scrolling for eight long item names, and navigated to the shop on Escape, close and continue. The pending state showed no success, and another browser context could not see the fixture order. Screenshots were inspected at desktop and mobile sizes. Calculated foreground/background contrast was **16.23:1** for cream text, **6.04:1** for pink text, **16.55:1** for uranium text and **4.65:1** for the lilac button text. This was an automated headless browser check, not a physical-device or screen-reader audit; external Bootstrap and icon CDN assets were blocked.

| Assessment area | Evidence | Limitation |
|---|---|---|
| Functionality and usability | Verified order reference, available item titles and quantities, total and continue action; desktop/mobile modal and long-content scrolling checked. | Historical item titles may change; variants and sale-price snapshots are not stored. |
| Security and validation | A separate browser with the checkout ID receives no order; unpaid, cancelled, unavailable and missing orders do not show payment success. Session-bound responses are no-store. | A lost/new browser session, a checkout created before this change, or an ID displaced from the last 20 cannot retrieve its confirmation; live Stripe and deployment were not tested. |
| Accessibility | Native `dialog` has an accessible name/description; initial focus, keyboard Tab and Escape, and close/continue actions were checked in Chromium. Colour contrast ratios are calculated above. | No screen-reader, physical-device, other browser, or comprehensive accessibility audit. Without JavaScript/native dialog support, the visible fallback is not a focus-trapping modal. |
| Defensive programming | Provider errors are logged and render pending rather than falsely reporting success; absent orders remain pending. | No live provider outage or webhook race was exercised. |
| TDD and testing | Separate red commits preceded the implementation; focused and full isolated runs and browser checks passed. | Coverage is not proof of complete behavior. |

**Outstanding Task 010 dependencies:** Guest webhook order creation still attempts to save a null user to a non-nullable field, so a real guest purchase may remain pending even after payment; this task intentionally does not repair webhook reliability, cart clearance or email delivery. Existing order records do not snapshot variants, names or prices, and this modal does not claim an email was sent. No real payment, production data change, push or deployment was performed.

### Task 008: cart clearance following successful payment (2026-12-20)

The isolated baseline passed **118/118** in 45.338 s. The first 12 regression tests ([`0d41a4d`](https://github.com/kimpiffy/piffyart/commit/0d41a4d)) initially produced **seven failure reports** across eight tests: purchased quantities remained in guest and authenticated carts, later additions were not isolated from purchases, and the mocked webhook deleted the entire authenticated cart. A separate three-test red run produced **four failure reports**, covering incomplete-order retry, a second authenticated browser, and variants. Two additional tests and fixture corrections are in [`b3fb90c`](https://github.com/kimpiffy/piffyart/commit/b3fb90c).

Implementation [`b8a44a0`](https://github.com/kimpiffy/piffyart/commit/b8a44a0) stores checkout-time cart lines and quantity-removal counters, and stops the webhook from deleting carts. On the initiating browser's confirmation visit, clearance requires Stripe's `paid` status, a non-cancelled order for the same checkout, matching persisted product quantities, and the matching customer/cart snapshot. A transaction locks the snapshot and authenticated cart rows; a processed marker prevents repeat clearance. Later additions, other variants and removed/re-added lines are preserved. Guest cart changes and the processed marker are saved together using the configured database session backend. The existing modal and pending behavior remain.

The focused clearance, confirmation, cart and checkout suite passed **42/42** in 3.717 s. The complete isolated coverage run passed **132/132** in 81.123 s: **1,506/1,897 statements (79.4%)**, **556/771 branches (72.1%)**, **77.3% combined**. `makemigrations --check --dry-run` reported no changes; a temporary SQLite database was upgraded from migration 0023 to 0024 with its existing cart intact. Tests used `config.test_settings`, in-memory SQLite, temporary media and mocked Stripe; migrations and subprocesses are excluded from coverage.

Headless Chromium 161 exercised the real product, cart and confirmation routes at **1440×900** and **375×667**, for guest and authenticated sessions. The fixture server used an in-memory database, blocked external browser requests, simulated Stripe statuses and directly persisted fixture orders. In both guest sizes, an unpaid return retained the cart and badge; after adding another unit, the paid return removed the two purchased units and showed one. For authenticated customers the paid return emptied the cart and removed the badge. Reloading confirmation preserved the results, and continue-shopping led back to the shop and cart. The guest fixture order was artificially persisted under a fixture user solely to exercise clearance; it did not demonstrate working guest webhook order creation. No real payments, production data, provider/webhook integration, physical devices or other browsers were used.

| Assessment area | Evidence | Limitation |
|---|---|---|
| Functionality and usability | Guest and authenticated tests cover purchased quantities, later additions, variants, removed/re-added items, overlapping checkouts, repeated visits and the visible badge; isolated browser flows checked both cart types. | Clearance occurs on confirmation-page return, not in the webhook; without that visit the cart remains. |
| Validation and security | Unpaid, cancelled, missing, incomplete and unavailable confirmations preserve carts; another browser or user cannot clear them, and a mismatched authenticated order owner is rejected. | Live Stripe and webhook delivery were not tested. Matching uses the stored order's product quantities; historical order records have no variant or sale-price snapshots. |
| Defensive programming and integrity | Snapshot and authenticated rows are locked, guest session and processed state are saved transactionally, and the 0023→0024 migration preserved an existing cart in isolated SQLite. | Concurrent PostgreSQL behavior and simultaneous guest session writes were not tested; Django's session backend can lose concurrent session updates. Snapshots currently have no automatic retention cleanup. |
| TDD and testing | Separate test commits preceded the implementation; recorded red runs, focused tests and full branch-coverage run are above. | Coverage is not proof of correctness under every race or integration failure. |

**Task 010 dependency and rollout limits:** The existing webhook cannot persist a real guest order because `Order.user` is non-nullable; such a purchase remains pending and its cart is not cleared until guest persistence is fixed. Webhook reliability and email delivery are unchanged. Checkouts created before this change have no snapshot and are not cleared; lost browser sessions and IDs displaced from the last 20 cannot trigger clearance. Migration 0024 is required before deployment; no production migration, push or deployment was performed.

### Task 009: order confirmation email delivery (2026-12-20)

The isolated baseline passed **132/132** in 67.231 s. The first 12 test-first cases ([`567b180`](https://github.com/kimpiffy/piffyart/commit/567b180)) produced **eight failure reports and four errors**, exposing unpaid notifications creating orders, duplicate orders/emails, non-atomic persistence, guest order failure, silent delivery errors and inflexible SMTP configuration. Two further tests ([`1eb2857`](https://github.com/kimpiffy/piffyart/commit/1eb2857)) failed because an unconfigured signing secret was acknowledged and legacy Stripe shipping details were omitted; a staff-recipient display test ([`9da3385`](https://github.com/kimpiffy/piffyart/commit/9da3385)) also failed. Additional commit/guest/cart and recipient-safety tests are in [`7f587a7`](https://github.com/kimpiffy/piffyart/commit/7f587a7) and [`9203036`](https://github.com/kimpiffy/piffyart/commit/9203036).

Implementation [`a2df1e0`](https://github.com/kimpiffy/piffyart/commit/a2df1e0) verifies the signed event and retrieves the checkout from Stripe before accepting a `paid` payment. A locked checkout snapshot associates one order with each new checkout; guest orders allow a null user. The order and all snapshot product/quantity lines are persisted atomically, and multipart email is scheduled only after commit. Repeated notifications do not create another order or email attempt. Invalid/missing recipients and expected SMTP failures are logged and recorded without rolling back the order or reporting payment failure; the staff order page shows the actual recipient and email state. A missing signing secret or a paid event lacking the required snapshot returns HTTP 503 rather than silently acknowledging it. Existing orders without a linked delivery state are marked for manual review, not resent.

The focused email and real-commit suite passed **25/25** in 1.887 s; a broader email, webhook, guest, cart and confirmation run passed **65/65** in 4.832 s before the final two recipient tests. The complete isolated coverage run passed **157/157** in 70.632 s: **1,574/1,958 statements (80.4%)**, **583/795 branches (73.3%)**, **78.4% combined**. `makemigrations --check --dry-run` found no changes. A temporary SQLite upgrade from 0024 to 0025 preserved an existing order and allowed a guest order; a `TransactionTestCase` checked the mail callback after an actual database commit.

Tests used Django's in-memory email backend and mocked Stripe/session data; they verified recipient, sender, subject, plain-text and escaped HTML content, order reference, products, quantities, total, delivery address, paid/unpaid behavior, invalid signatures and recipients, duplicate notifications, SMTP exceptions and zero-delivery results. The guest fixture also exercised the existing confirmation modal and cart clearance. No real emails, payments, provider signatures or production data were used.

| Assessment area | Evidence | Limitation |
|---|---|---|
| Functionality and presentation | Guest and authenticated orders produced multipart Piffy-styled emails with the verified checkout recipient and order/delivery details. | HTML was not tested in real email clients; no live SMTP or inbox delivery was verified. |
| Validation and security | Only signed notifications with a verified paid Stripe session and matching snapshot create email-eligible orders; recipients and sender are validated, and HTML is escaped. | Stripe verification and signatures were mocked. Legacy checkouts without snapshots require investigation. |
| Data integrity and defensive programming | Orders and items are atomic; the email callback runs after commit. Failed sends leave the order intact and expose status in staff order details. | SMTP acceptance is not proof of delivery. A crash or timeout can leave an ambiguous `sending` or `failed` state; automatic retry is intentionally disabled to avoid duplicate messages. |
| Duplicate prevention | The checkout snapshot is locked and linked to one order before the email attempt; repeated notifications were tested. Existing unlinked orders are flagged for review rather than resent. | Concurrent PostgreSQL behavior, manual data changes and historical duplicates were not tested. |
| TDD and testing | Separate red-test commits preceded implementation; isolated focused and full runs are recorded above. | Coverage is not proof of full integration reliability. |

**Render configuration:** See [README.md](README.md#order-email-configuration-on-render) for private environment-variable setup, the free-plan SMTP port restriction, deployment/migration steps and safe failure review. No Render setting or deployment was changed.

**Task 010 dependencies:** Migration 0025 and the new webhook path address the known guest null-user persistence defect for new snapshot-backed checkouts, superseding the Task 008 limitation above. Live guest payments, provider delivery, legacy orders without snapshots, deleted or renamed products, purchase-time product/variant/price snapshots, historical duplicate reconciliation, inventory and durable retry/monitoring remain unverified or unfinished. A failed or uncertain email must be reconciled with the provider before any manual resend; it is not retried by replaying the notification. No push, deployment or production migration was performed.

### Task 010: checkout and order integrity

The isolated SQLite baseline passed **157/157**. The following separately committed tests recorded genuine failures before their fixes:

| Area | Red result and test commit | Implementation |
|---|---|---|
| Historical snapshots and payment totals | Three tests: one failure and two errors; a mismatched amount was accepted and purchase-time fields were absent. [`b3d66f0`](https://github.com/kimpiffy/piffyart/commit/b3d66f0) | [`1d7d2e6`](https://github.com/kimpiffy/piffyart/commit/1d7d2e6) |
| Stock reservation and provider recovery | Four tests: two failures and two errors; stock was not reserved and uncertain creation lacked recovery. [`ac43d63`](https://github.com/kimpiffy/piffyart/commit/ac43d63); the 30-minute-plus-one-second expiry also failed its allowance test [`635e685`](https://github.com/kimpiffy/piffyart/commit/635e685). | [`708a4dc`](https://github.com/kimpiffy/piffyart/commit/708a4dc) |
| Seed, account deletion and cart integration | Seeding restored zero stock [`56b50cf`](https://github.com/kimpiffy/piffyart/commit/56b50cf); customer deletion removed a paid order [`2fe5b3a`](https://github.com/kimpiffy/piffyart/commit/2fe5b3a); purchased cart items remained without a confirmation visit [`6f38b38`](https://github.com/kimpiffy/piffyart/commit/6f38b38), [`a0c7eb1`](https://github.com/kimpiffy/piffyart/commit/a0c7eb1). | [`27fd848`](https://github.com/kimpiffy/piffyart/commit/27fd848), [`f2cd4dd`](https://github.com/kimpiffy/piffyart/commit/f2cd4dd), [`06fe2a1`](https://github.com/kimpiffy/piffyart/commit/06fe2a1), [`0fb587a`](https://github.com/kimpiffy/piffyart/commit/0fb587a) |
| Recovery and ownership | An incorrect expired amount released stock [`75c90dd`](https://github.com/kimpiffy/piffyart/commit/75c90dd); manual session recovery was unavailable [`94c4ec8`](https://github.com/kimpiffy/piffyart/commit/94c4ec8); ambiguous order associations displayed incorrect information [`d8da51a`](https://github.com/kimpiffy/piffyart/commit/d8da51a). | [`5143fa0`](https://github.com/kimpiffy/piffyart/commit/5143fa0), [`0fb587a`](https://github.com/kimpiffy/piffyart/commit/0fb587a) |
| Inventory management | Four stale staff/admin forms overwrote reserved stock [`ef81f45`](https://github.com/kimpiffy/piffyart/commit/ef81f45); deleting a reserved variant raised `ProtectedError` and admin permitted moving it [`e445b5f`](https://github.com/kimpiffy/piffyart/commit/e445b5f). | [`c1a461d`](https://github.com/kimpiffy/piffyart/commit/c1a461d), [`8d294ea`](https://github.com/kimpiffy/piffyart/commit/8d294ea) |
| Locked variant association | A variant moved between cart validation and reservation was accepted under its former product [`48c422c`](https://github.com/kimpiffy/piffyart/commit/48c422c). | [`7258581`](https://github.com/kimpiffy/piffyart/commit/7258581) |

The final isolated SQLite suite ran **186 tests: 184 passed and two PostgreSQL-only tests were skipped** in 102.479 s. Branch coverage measured **1,843/2,264 statements (81.4%)**, **699/935 branches (74.8%)** and **79.5% combined**; migrations and subprocesses are excluded.

Final isolated PostgreSQL 18 validation passed **82/82** checkout, cart, reservation, email, variant and concurrency tests. Two actual concurrent transactions competed for the last item and processed duplicate notifications; transaction rollback and stock recovery were also tested. `makemigrations --check --dry-run` reported no changes. An isolated PostgreSQL migration chain through 0024, 0025 and 0026–0029 preserved legacy order/item data and a guest order; unavailable historic title and price fields stayed null. No production database was accessed.

Headless Chromium 161 with a disposable SQLite database, mocked Stripe and in-memory email passed guest and authenticated flows at **1440×900** and **375×667**, including a repeat after the variant-association fix. Each exercised checkout, verified webhook, later cart additions, confirmation, email and browser isolation. An unpaid mobile checkout stayed pending with stock reserved and no order. External browser requests were blocked; in the CSS-blocked mobile login fixture, Enter was used because the login button was obscured, and the fixture's placeholder image returned 404. This is not a real Stripe, SMTP, physical-device or screen-reader test.

| Assessment area | Evidence | Limitation |
|---|---|---|
| Functionality and UX | Mocked browser flows exercised guest/member checkout, modal, cart and email together at desktop and mobile sizes. | No real provider or real-device verification. |
| Validation, security and privacy | Tests cover signed notifications, authoritative payment status, amount/currency/session association, mismatches and another browser's confirmation access. | Provider API and signatures were mocked. |
| Data and transactional integrity | PostgreSQL tests cover rollback, last-item contention and concurrent replay; purchase-time snapshots and legacy migration fixtures are preserved. | Unmanaged inventory writes bypass application locks; missing legacy data cannot be recovered from mutable catalogue values. |
| Defensive programming and operations | Pending, failed, expired, repeated and uncertain sessions are handled conservatively; reconciliation and staff-facing email status support review. | Uncertain stock can remain reserved; failed/ambiguous email requires manual provider review. Exactly-once inbox delivery is not assured. |
| TDD and testing | Separate red and implementation commits above; isolated SQLite/PostgreSQL and mocked browser evidence. | Coverage is not a guarantee of production reliability or accessibility. |

Before approved deployment, follow [checkout operations and migration](README.md#checkout-operations-and-migration), including backup, draining legacy sessions, migrations, webhook events, reconciliation scheduling and staff inventory controls. The 31-minute expiry allows one minute for network/clock differences above the provider minimum. No production data, Cloudinary assets, real payments, customer emails, Render settings or deployment were changed.

### Task 011: customer accounts

**Starting baseline:** isolated SQLite discovered 186 tests, with **184 passing and two PostgreSQL-only skips** in 108.319 s. No original audits were repeated.

| Test-first stage | Genuine red result | Implementation and additional tests |
|---|---|---|
| Registration, authentication and history | Nine tests produced three failures and seven errors: missing account/reset/order routes, authenticated login remained visible, and the customer dashboard exposed staff links instead of order history. Tests: `e567ae5`. | `82b297f`; later no-cache/legacy tests `da063fe`. |
| Guest cart transfer | Four tests produced two failures and one error: guest cart quantities were not transferred and no transferred cart row existed for a pending checkout. Tests: `ea31927`. | `5d5b21a`; `da063fe` adds logout, invalid cart, legacy-history and cache checks. The no-cache check initially produced two errors for missing headers. |
| Concurrent login and guest settlement | Additional test `e54ed3c` observes PostgreSQL lock blocking in both lock orders and verifies only the purchased quantity clears, leaving the order unassociated with an account. | Both lock orders passed on PostgreSQL 18. |
| Staff dashboard redirect | Test `b3445b3` produced two failures because signed-in customers were redirected back through the anonymous-only login page. | `81371f1` returns 403 to customers while keeping the anonymous login redirect. |
| Empty registration | Test `fa0e332` failed because an empty POST rendered an unbound form without required-field errors. | `a390662` binds every POST, including an empty one. |

**Final SQLite:** 206 tests discovered, **203 passed and three PostgreSQL-only tests skipped** in 61.420 s, with in-memory SQLite, temporary media, mocked Stripe and in-memory email. The new skip is the PostgreSQL login/settlement concurrency test. Coverage with tests, migrations and subprocesses excluded: **1,958/2,394 statements (81.8%)**, **760/1,008 branches (75.4%)**, **79.9% combined**. `makemigrations --check --dry-run` reported no changes.

**PostgreSQL:** a disposable local PostgreSQL 18 container passed **129/129** selected account, permissions, cart, checkout, reservation, email, variant and concurrency tests. A broader run of all 203 tests before the additional concurrency and redirect tests produced **13 errors**, all in existing seed/media tests: `seed_shop` hit PostgreSQL's `FOR UPDATE cannot be applied to the nullable side of an outer join` at `shop/management/commands/seed_shop.py:181`. The baseline's previous 82-test PostgreSQL result did not include these seed tests. This was subsequently fixed and the complete PostgreSQL suite passed in Task 011A below.

**Browser:** isolated headless Chromium 161.0.8219.4 at **1440×900** and **375×667**, with disposable SQLite and all external browser requests blocked, exercised registration and mismatched-password feedback, guest cart transfer, login/logout, own order snapshots, another customer's 404, and the reset-request confirmation. Username-to-password keyboard Tab and page-width checks passed. Desktop and mobile account screenshots were inspected after the preloader closed. Password reset token use and checkout/provider behavior were exercised in automated tests, not in this browser fixture. This is not a physical-device, screen-reader, comprehensive accessibility, real SMTP or real Stripe test.

| Requested assessment mapping | Evidence | Limits |
|---|---|---|
| **3.1 — customer registration and authentication** | Validation, CSRF, invalid credentials, anonymous-only registration/login, POST logout and reset token use were tested; reset mail used an in-memory backend. | At Task 011, ownership verification and throttling were absent; see Task 011B for subsequent changes. Real mail delivery remains unverified. |
| **3.2 — customer account, access and guest compatibility** | Customer and staff access tests, no-store account pages, guest checkout regressions, cart transfer and two real PostgreSQL lock orders. | Database-backed sessions are required for transfer; malformed carts must be resolved. Mixed old/new worker rollout and rollback with pending checkouts require operational coordination. |
| **3.3 — owned order history** | Owned orders show stored sale title, variant, quantity and unit price; another customer's order is 404; guest email matches are not claimed. Missing legacy snapshots are labelled unavailable. | Historically absent details cannot be reconstructed, and guest orders are not automatically linked. |

No live email, live payments, production data or deployment were used. All changes remain local.

### Task 011A: database compatibility verification

The 13 Task 011 PostgreSQL errors were a genuine application defect, not an isolated-test configuration issue. An existing idempotency test reproduced the exception, and the original ORM query also failed inside a rolled-back transaction against an isolated PostgreSQL 18 database using synthetic Render-style settings. The seed command reused a `select_for_update()` queryset in an update involving nullable outer joins; PostgreSQL rejects the resulting SQL. `build.sh` runs migrations and then `seed_shop` under `set -e`, so the defect would stop that configured deployment build before `collectstatic`.

Tests `52ff6dc` were committed first: both the mixed historical-order/reservation test and the real concurrent-reservation test errored on PostgreSQL before the fix. `b209df4` locks retired product rows using a separate queryset inside the existing transaction; the later joined update and delete do not carry `FOR UPDATE`. The new concurrency test verifies seeding actually waits for a product lock and preserves a reservation committed while waiting. The focused seed/media suite passed **31/31 PostgreSQL** and **30 passed, one PostgreSQL-only skip on SQLite**.

Final complete suites, with isolated databases, temporary media and mocked external services:

| Database | Result | Statement coverage | Branch coverage | Combined coverage |
|---|---|---|---|---|
| SQLite | 204 passed, four PostgreSQL-only skips; 208 discovered in 184.246 s | 1,959/2,394 (81.8%) | 761/1,008 (75.5%) | 80.0% |
| PostgreSQL 18 | 208/208 passed in 184.641 s | 1,960/2,394 (81.9%) | 763/1,008 (75.7%) | 80.0% |

Coverage excludes tests, migrations and subprocesses. No existing test was weakened or removed.

An independent disposable PostgreSQL database applied every migration through `shop.0029`; `makemigrations --check --dry-run` found no changes. A separate PostgreSQL upgrade from `0023` through `0024`, `0025` and `0029` preserved a legacy order and cart, a guest order and a checkout snapshot; deleting the fixture customer retained the order. Missing historic title and price remained null. Under synthetic Render-style settings, two seed runs preserved the fixture order and reservation, and left **52 media-file hashes and 52 image rows unchanged**. Production-style `collectstatic` with compressed manifest storage copied **440 files and post-processed 858** into a temporary directory.

The production-style check used a local database without SSL, local filesystem media and synthetic credentials; it did not run the entire deployment build or contact Render, Cloudinary, SMTP or Stripe. The observed PostgreSQL seed/build blocker is resolved in isolated testing, but staging and actual deployment remain unverified. No production data was accessed or changed.

**Security considerations at Task 011A:** Email addresses were unverified and the application lacked login and reset-request throttling. Task 011B records the subsequent controls and remaining release considerations below.

### Task 011B: authentication security

**Baseline:** Before changes, isolated SQLite ran 208 tests: **204 passed, four PostgreSQL-only skips** in 79.717 s. A disposable PostgreSQL 18 instance passed **208/208** in 78.765 s. No production data or external email service was used.

| Test-first stage | Observed result and change |
|---|---|
| Verification, throttling and trusted origin | Test commit `681bd15` produced **12 failures in 25 tests** before implementation, including unthrottled customer/admin login, reset email flooding, absent verification and a reset link using an attacker-controlled allowed host. `ca223e8` implemented the first stage. |
| Expiry, recovery and concurrency | `317c5f5` exposed three failures: stale verified-email login, the longer default reset expiry and retained expired records. `0010330` exposed failed recovery after changing an address. `30a00cc` fixed these; `86b6231` corrected a test assertion because a current IP bucket can legitimately reuse the expired bucket's key. Two PostgreSQL concurrency tests passed, including simultaneous verification and atomic rate limits. |
| Browser CSRF | Chromium sent `Origin: null` when posting the confirmation form served with `Referrer-Policy: no-referrer`, causing CSRF rejection. Tests `bfe97b7` first failed for both tokenless confirmation pages; `d921cf5` keeps `no-referrer` on token URLs and uses `same-origin` after redirect. Both verification and reset POSTs then passed in Chromium. |
| Compatibility and abuse checks | `b6bf766` covers guest-cart transfer for newly verified customers, logged SMTP failure without response disclosure and refusal to trust an unsolicited forwarded-for header. Existing account, staff, checkout and cart tests remain in the full suites. |

Final complete suites after the browser fix, with in-memory SQLite or disposable local PostgreSQL, temporary media, mocked Stripe and in-memory email:

| Database | Result | Statement coverage | Branch coverage | Combined coverage |
|---|---|---|---|---|
| SQLite | 228 passed, six PostgreSQL-only skips; 234 discovered in 143.389 s | 2,161/2,608 (82.9%) | 822/1,078 (76.3%) | 80.9% |
| PostgreSQL 18 | 234/234 passed in 144.804 s | 2,163/2,608 (82.9%) | 826/1,078 (76.6%) | 81.1% |

Coverage excludes tests, migrations and subprocesses. `makemigrations --check --dry-run` found no changes. An independent PostgreSQL upgrade from a schema before the new account migrations through `accounts.0002` preserved a legacy session, customer and staff login, an owned order and a guest order; neither legacy address was marked verified.

**Browser:** Isolated headless Chromium 161.0.8219.4 at **1440×900** and **375×667**, with disposable SQLite, an in-memory email fixture and external browser requests blocked, passed email-first activation, mismatched-password feedback, guest-cart transfer, used-link rejection and recovery link, password reset, legacy login and another customer's order returning 404. Page-width checks passed. This is not a physical-device, screen-reader, real SMTP, real payment or deployment test.

| Assessment criterion | Evidence and limitation |
|---|---|
| **3.1 — registration and authentication** | New account creation requires email ownership before password selection. Invalid/expired/replayed verification links, reset expiry, CSRF, customer/admin throttling and generic responses are tested. Legacy emails remain unverified, and synchronous email delivery can still cause timing differences. |
| **3.2 — customer access and guest compatibility** | Existing sessions and customer/staff credentials survive migration; access controls, new-user cart transfer and guest checkout regressions pass. Trusted client-IP attribution and shared-network thresholds still need staging validation. |
| **3.3 — owned order history** | The complete suites and browser checks retain ownership restrictions; the upgrade test preserved an owned order and did not claim a matching guest order. Existing incomplete purchase snapshots remain unavailable. |

**Deployment blockers / release decisions:** Apply both new account migrations; configure an approved HTTPS `AUTH_EMAIL_BASE_URL`, reachable SMTP and verified sender; verify delivery in approved staging. Confirm that client IP attribution cannot be spoofed or collapse all users behind a proxy before setting `AUTH_CLIENT_IP_HEADER`. Audit legacy duplicate/outdated emails, protect logs containing token URLs, monitor SMTP/limiter activity and approve controls for targeted lockout, distributed abuse and residual synchronous-email timing leakage. Legacy accounts are intentionally not labelled verified. No production data, real email, live payments, push or deployment was used.

### TDD evidence

### What the Git history shows

- The initial commit, [`ccd2528`](https://github.com/kimpiffy/piffystudiorestore/commit/ccd2528), created app test modules as empty Django test stubs.
- The first substantive shop test suite is visible in [`a0b2297`](https://github.com/kimpiffy/piffystudiorestore/commit/a0b2297) on 18 August 2026, after the shop, checkout and staff workflows had already been developed.
- Further regression tests were added or revised alongside later shop-media and authentication changes, including [`7eba725`](https://github.com/kimpiffy/piffystudiorestore/commit/7eba725), [`9aaf403`](https://github.com/kimpiffy/piffystudiorestore/commit/9aaf403) and [`e33cd75`](https://github.com/kimpiffy/piffystudiorestore/commit/e33cd75).
- The 21 August 2026 commit titled “MANUAL TESTING AMENDMENTS” ([`4c44d72`](https://github.com/kimpiffy/piffystudiorestore/commit/4c44d72)) changes CSS only; it is not evidence that test code or test results were added.
- Before Task 002, the repository history did not show test-first commits, recorded red/green runs or contemporaneous CI results.

- Task 002 provides explicit red/green evidence: four configuration-security tests were committed separately in [`2c193b8`](https://github.com/kimpiffy/piffystudiorestore/commit/2c193b8199f273691d60d9479db30ab73876974f). **Red result:** all four failed against the old configuration: missing production key did not stop startup; Render retained `DEBUG=True`; legacy Render `SECRET_KEY` was ignored; and `render.yaml` used the mismatched key name. After the implementation commit [`06a1bf4`](https://github.com/kimpiffy/piffystudiorestore/commit/06a1bf4000fdf99784bac646911b589ef5efcfb0), all four passed as part of the complete 17-test suite.
- Task 002A provides a second test-first sequence. Four regression tests were committed in [`7698a18`](https://github.com/kimpiffy/piffystudiorestore/commit/7698a185bcd03c140fec6780cb3806c5ade89198) and produced three failures plus one error before implementation. After [`6b10dbf`](https://github.com/kimpiffy/piffystudiorestore/commit/6b10dbf7aa77de3705e01770eca0153056f60136), all 21 tests passed and production-equivalent static collection succeeded.
- The Industry PDF was separately protected by a test-first check in [`0f73baa`](https://github.com/kimpiffy/piffystudiorestore/commit/0f73baac5a024702ed2cb2835cb1309b36a96733), which failed because the original document was no longer tracked. It was restored from its historical Git version in [`2e95c3d`](https://github.com/kimpiffy/piffystudiorestore/commit/2e95c3df5dd68e1dbc68f5ed2894e6e4158855b2); the final 22-test suite, including a content-digest assertion for that PDF, passed.
- Task 003: tests [`fd53108`](https://github.com/kimpiffy/piffyart/commit/fd53108) produced the red results above before implementation [`55634da`](https://github.com/kimpiffy/piffyart/commit/55634da); all 43 tests passed after implementation.

**Conclusion:** The original tests are regression tests, but their history does not prove they were written test-first. Tasks 002, 002A and 003 have recorded test-first sequences.

### Continuing TDD record

For future work, add a test before implementation, record the failing result, implement the smallest change, and record the passing result. Include the relevant test ID in the test report and commit body.

| Test ID | Date | Requirement / behavior | Expected result | Actual result | Status | Red/green evidence and commit |
|---|---|---|---|---|---|---|
| TODO | TODO | TODO | TODO | TODO | TODO | TODO: Link the failing run, implementation commit and passing run. |

</details>

<details>
<summary>4. Functional and responsive regression evidence</summary>

These are recorded development-stage checks, including automated Django tests, browser scripts and visual reviews. They are not a substitute for the final manual acceptance matrix. Original dated headings are retained so existing BUGLOG links continue to resolve.

### Public portfolio, navigation and contact

### 2026-12-30: Visual Refinement 08 transitions and zodiac close

The incoming preloader used to be removed after loading, leaving no outgoing cover. In sampled real navigations the fixed footer stayed at the viewport bottom, so the intermittent reported jump was not reproduced. The preloader is now reused as an immediate opaque departure cover, with back-navigation and interrupted-navigation recovery. WebKit also showed the zodiac close button's keyboard focus outline after a pointer opened the dialog; pointer opening no longer shows that outline, while keyboard focus retains it. The shared close glyph explicitly has no text stroke.

The [browser regression](pages/test_visual_refinement_08_browser.js) sampled 335 animation frames across 24 actual footer-link and About-word navigations from short and long pages at 390×844, 768×1024, 1024×1366 and 1440×900 in Chromium and WebKit. The sampled footer stayed at the viewport bottom. The checks covered the departure cover, back navigation, interrupted-navigation recovery, all three zodiac sections, default and hover states, keyboard focus, Escape and reduced motion. The existing Bio, About close-control and Task 07 hero regressions passed. The full Django suite ran **414 tests: 405 passed and nine PostgreSQL row-locking tests skipped**. Temporary screenshots and frame traces were captured for review; physical devices and Safari itself were not tested.

### 2026-12-30: Visual Refinement 07 project heroes

The [hero browser regression](portfolio/test_project_hero_browser.js) checks all 12 Art and three Community projects at 390×844, 768×1024, 1024×1366 and 1440×900 in Chromium, and at 1024×1366 in WebKit. It checks intrinsic proportions, landscape widths against the gallery, portrait/square columns, rounded corners, the unrounded Piffy exception, image interactions and Piffy's keyboard focus. Lower-gallery dimensions and styles match a pre-change baseline at all four Chromium sizes. The Task 03 browser regression and Community carousel regression also passed. Sixty viewport and 60 full-page screenshots were captured for review; the fixed footer was hidden only in the full-page captures so it did not obscure the artwork. Temporary review screenshots were subsequently removed.

The full-width follow-up checks both normal and UV artwork against the available hero width, preserves intrinsic proportions and prevents overlap with the gallery. On mobile, heroes and text align with gallery items; on larger screens, portrait and square heroes fill their columns even when taller than the text. Chromium also passed at 320, 575, 576 and 767 pixels wide. All 15 projects passed the four capture sizes, WebKit passed the iPad Pro size, and the Task 03 browser regression passed again.

A subsequent spacing adjustment narrows only the two-column description by 0.5rem, leaving the hero, metadata, stacked landscape and mobile widths unchanged. The hero regression checks this spacing across all projects; the four capture sizes and additional mobile breakpoints passed in Chromium, as did iPad Pro in WebKit.

The focused Django run (`manage.py test portfolio pages --settings=config.test_settings --noinput`) ran **51 tests: 49 passed and two PostgreSQL-specific tests skipped**. One concurrent screenshot run crashed; separate per-viewport runs passed. The rounded image corners mask the extreme corners of the source artwork, except for Piffy. Landscape detection uses JavaScript after the image loads; physical devices and Safari itself were not tested.

### 2026-12-30: Task 15 Industry Guidelines retirement

The viewer was intentionally removed from scope. Regression commit `05252b5` produced eight expected failures before removal; the focused portfolio, navigation and production-manifest static collection checks then passed **10/10**. Former page and PDF URLs, including slash variants, return the branded 404 with `DEBUG=False`. The separate CV PDF remains available.

An isolated rendered-page check covered seven public pages, 21 unique local link paths and 20 referenced static assets: no broken links or missing assets were found in that scope. The production-equivalent manifest collection test also passed. Historical audit and prior restoration records remain unchanged.

The full suite ran **381 tests: 372 passed and nine skipped** using `config.test_settings`. Expected mocked checkout errors were logged. No deployment was performed.

### 2026-12-30: Visual refinement verification

**Community.** The [browser regression](portfolio/test_community_responsive_browser.js) passed at 390×844, 667×375, 1024×1366, 1032×1376, 1200×1600, 1366×1821, 1024×768, 956×430, 1440×900, 1200×1600 non-touch and 1366×1024 touch. It verifies blob geometry, title and footer alignment, and representative navigation and dialogs. At 1200×1600 the previous centre width was 1044px rather than the intended tablet proportion. The preloader was hidden, external requests blocked, reduced motion enabled and blob animation frames frozen after rendering to avoid Chromium resource exhaustion; continuous animation was not tested. Large-tablet layouts were visually inspected in addition to the automated geometry checks.

**Django.** The focused Community, carousel, staff-navigation, contact-success and checkout-confirmation regressions passed **20/20**. `.venv/bin/python manage.py test --settings=config.test_settings --noinput` ran **390 tests: 381 passed and nine skipped**. Expected mocked checkout errors were logged; no live payment or deployment was attempted.

The focused product-carousel and pricing Django tests passed **9/9**. The browser regression initially exposed the previous full-size tablet carousel, boxed focus state and three-dot limit. Headless Chromium with fictional images verified 60% carousel width at five tablet touch viewport sizes, unchanged phone and non-touch desktop widths, one dot per image for one, two, five and seven images, repeated colours, wrapping and direct selection, autoplay, image enlargement, keyboard focus and the uranium close glyph. The test included 320px mobile and tablet dot overflow checks. These are emulated checks; a physical iPad was not tested.

Existing price spacing was left unchanged.

### Bio glyph spacing and close-button case

The updated [bio browser check](pages/test_bio_browser.js) passed at **320, 390, 768 and 1440 pixels**, verifying the user's adjusted heading-to-glyph and glyph-to-copy spacing, existing glyph layout and zodiac dialog behavior. The zodiac close button was checked for lowercase on opening, uppercase on hover, uranium color and unchanged unadorned styling. Keyboard focus and Escape dismissal remain supported.

[Close-button checks](pages/test_close_buttons_browser.js) passed at **390 and 1440 pixels** for About, Art, Digital, Community, project and product viewers, checkout confirmation and contact success. They check lowercase at rest and uppercase on hover and active; keyboard focus also uppercases the glyph except on the product viewer, where it stays lowercase with a glow. The product close additionally has an outline in emulated forced-colors mode. The portfolio overlays were exposed for computed-style checks; the single- and multi-image product viewers were actually opened and closed, as was the contact success dialog. Tests used a synthetic database and product image reference, existing local browser assets and blocked external requests. The preloader, tessellated background and blob layer were hidden, and portfolio animation frames disabled, during these checks. These are Chromium checks, not physical-device or assistive-technology testing. Focused Django contact and checkout tests passed **24/24**.

### 2026-12-29: Task 09B contact form spam prevention

**Red/green.** The regression commit `851f2f6` exposed 19 failures and one error before implementation. Additional tests caught a stale success modal on rejected POSTs and IPv4-mapped IPv6 addresses bypassing the direct-client limit; both were fixed. The focused contact and authentication run executed **78 tests: 74 passed, four skipped**. An isolated PostgreSQL 18 run of contact spam and authentication concurrency tests passed **23/23**, including concurrent IP and email limits. SQLite skips PostgreSQL-specific concurrency cases.

**Browser.** [The isolated Chromium check](pages/test_contact_spam_browser.js) passed at **320 × 700, 768 × 1024 and 1440 × 900**: form bounds, hidden honeypot, IP limit, accessible feedback and preserved values. It also checked a JavaScript-disabled Other enquiry with newsletter opt-in and verified that synthetic HTML remained text and did not execute in the staff dashboard. The synthetic server used a test-only trusted header; this does not verify Render's proxy. Bootstrap was served locally, other external requests blocked, and the animated background, preloader, some glow effects and modal transitions suppressed to reduce Chromium crashes. No physical devices or assistive technology were tested. No new screenshots were captured for this task.

**Full suite.** `.venv/bin/python manage.py test --settings=config.test_settings --noinput` ran **343 tests: 335 passed and eight skipped** in the existing worktree, including unrelated pre-existing changes in `shop/tests.py`. Expected mocked checkout errors appeared in the output.

**Security limitations.** Render's trusted client-IP header remains unverified; proxy mode therefore uses the email limit only until an authenticated proxy's overwritten single-address header is configured. An attacker can rotate email addresses or avoid the honeypot. Configured malformed or missing addresses return 503. The tests do not establish protection from distributed or manually submitted spam. No live data was accessed or changed and no deployment was performed.

### 2026-12-29: Bio zodiac details

The updated [bio browser check](pages/test_bio_browser.js) passed at **320 × 700, 390 × 844, 768 × 1024 and 1440 × 900** in headless Chromium. It verified glyph and bio-link spacing, removal of the CV button, animation, reduced motion, hover without opening, touch and click activation, the requested text and icons, navy background, heading and icon styling, scrolling, X and Escape dismissal, and focus returning to the glyphs. This is automated browser testing, not assistive-technology testing. Font Awesome and Bootstrap were served locally; other external requests were blocked.

### 2026-12-29: Task 09 contact success dialog accessibility

**Reverification after later refinements.** The original `5611f77` regression failed for both newsletter choices before the fix; current focused contact, success-modal and customer-account tests passed **39/39**. The full current worktree suite ran **322 tests: 316 passed and six skipped**; it included the pre-existing unrelated changes in `shop/tests.py`. Expected mocked checkout errors appeared in the test log.

Fresh before-and-after checks covered **320 × 700, 390 × 844, 768 × 1024, 1024 × 768 and 1440 × 900**. The baseline is `5611f77`, before later copy and styling refinements as well as the accessibility fix. At each width it reproduced `aria-hidden="true"` and focus outside the active dialog; the current version had no `aria-hidden`, placed focus inside, made the form inert and kept the modal within the viewport. The animated background and preloader were hidden, and modal transitions and navigation glow disabled, for these checks to reduce Chromium renderer crashes. The modal's final styling was not intentionally changed.

The existing full browser workflow passed again at **320 pixels** with the animated background hidden, covering keyboard containment, Escape and Enter dismissal, focus restoration, invalid submission and the no-JavaScript fallback. A **390-pixel** run also passed with the background and preloader hidden and modal transitions disabled. Some larger-viewport full keyboard reruns crashed in Chromium; fresh five-viewport keyboard completion is therefore **not verified**. The earlier unmodified five-viewport results below remain historical evidence, not a new successful rerun. No assistive technology or physical device was tested, and no deployment was performed.

**Red/green.** The server regression tests in `5611f77` failed twice before the fix because the successful response lacked the dialog description and initially inert state. After `6376df7`, the focused contact, success-dialog and customer-account tests passed **39/39**. They verify success with and without newsletter opt-in, subscriber and message persistence, and absence of the modal and saved records for invalid submissions. The mobile copy-flow check failed against `6376df7` before the owner's requested adjustment and passed after `2e50136`.

**Automated browser and accessibility checks.** Headless Chromium exercised real contact submissions at **320 × 700, 390 × 844, 768 × 1024, 1024 × 768 and 1440 × 900**. Before correction, the visible dialog was hidden from the accessibility tree, focus did not enter or stay in it, focus was not restored, and mobile navigation could cover the overlay. Afterward, the checks verified its accessible name and description, Chromium's accessibility tree excluding inert background textboxes, initial visible focus, Tab and Shift+Tab wrapping, attempted focus escape, Escape and keyboard Close dismissal, restored form focus, hidden-dialog exclusion, overlay stacking, viewport bounds and no modal on invalid submission. A separate no-JavaScript submission showed the success banner with the modal hidden. The mobile messages flow together while desktop retains separate paragraphs.

[pages/test_contact_modal_browser.js](pages/test_contact_modal_browser.js) contains the browser checks. Tests used synthetic data in isolated SQLite and locally served Bootstrap and Font Awesome 6.5.2; other external requests were blocked. These are automated accessibility checks, **not screen-reader or other assistive-technology testing**. Physical devices, other browsers and production were not tested.

**Bio icon request.** [pages/test_bio_browser.js](pages/test_bio_browser.js) dispatched the bio selection and checked the Font Awesome 7.2 glyphs, accessible label, order, spacing beneath the heading and single-row bounds at 320, 390, 768 and 1440 pixels. Bootstrap and Font Awesome assets were served locally for the check.

**Modal follow-up.** The focused contact and success-dialog tests passed **9/9** after changing the wording to "I" and "my". The five-viewport browser checks also passed with more space above the heading, horizontal padding around the copy and an uppercase Close button on focus without an underline, outline or text stroke.

**Full suite.** `.venv/bin/python manage.py test --settings=config.test_settings --noinput` ran **322 tests: 316 passed and six skipped** in the worktree. A clean export of `2e50136`, excluding unrelated worktree changes, ran **320 tests: 314 passed and six skipped**. No deployment was performed.

### 2026-12-29: Task 08 contact form conditional validation

**Red/green.** The regression tests in `6602be9` produced two failures before the fix. After `e66150a`, `.venv/bin/python manage.py test pages.tests.ContactInputTests accounts.test_customer_accounts --settings=config.test_settings --noinput` passed **37/37**. These checks cover conditional server-side validation, retained submitted information, newsletter opt-in and return-enquiry prefill.

**Browser.** Headless Chromium checked the form at **320 × 700, 390 × 844, 768 × 1024, 1024 × 768 and 1440 × 900**, with JavaScript enabled and disabled. It verified Other visibility, retained values and accessible validation errors after invalid submissions, return prefill and newsletter selection. With JavaScript, switching away hides and disables Other, switching back restores its value, and the hidden field is omitted from submission. Valid submissions were checked at 320 pixels with and without JavaScript. Before the fix, selecting Other did not reveal the field and the no-JavaScript preloader blocked the form at every viewport.

To reproduce an invalid submission containing Other data on the broken baseline, the browser temporarily revealed the otherwise inaccessible field before entering it; the server response hid it again. The baseline no-JavaScript check showed the blocking preloader. Tests used synthetic data in isolated SQLite, locally served Bootstrap and blocked other external requests. Physical devices, other browsers and production were not tested.

**Full suite.** `.venv/bin/python manage.py test --settings=config.test_settings --noinput` ran **320 tests: 314 passed and six skipped** in the worktree. A clean export of `e66150a`, excluding unrelated worktree changes, ran **318 tests: 312 passed and six skipped**. The success modal was not changed. No deployment was performed.

### 2026-12-28: cart, biography, authentication background and 404

The shop cart quantity appears beneath the icon and remains included in the accessible cart link. The biography modal separates the two requested phrases onto different lines. Authentication pages reuse the Contact page's animated background; customer and staff dashboards retain their previous backgrounds. A branded 404 page provides a home link when Django runs with debug disabled.

The focused page, account and shop suite ran **220 tests: 217 passed and three PostgreSQL-only tests were skipped**; logged mocked checkout errors were expected test scenarios. With synthetic pages, headless Chromium checked **320, 768 and 1440 pixels**: cart alignment and accessible name, biography copy and line break, authentication and Contact backgrounds, login input interaction, background regeneration on resize, 404 heading and dashboard exclusion. Bootstrap was served locally and external requests were blocked. Physical devices and production were not tested.

Before committing these changes, the full isolated Django suite ran **278 tests: 272 passed and six PostgreSQL-only tests were skipped**. Mocked checkout failures in the output were expected test scenarios.

### Shop, basket and checkout

### 2026-12-30: Task 18 checkout lifecycle regression

The [lifecycle regression](shop/test_checkout_lifecycle.py) exercises guest and authenticated purchases at all three postage tiers, comparing basket totals, mocked Stripe payloads, persisted orders and multipart emails. It uses Stripe's signature verifier with locally signed fictional notifications and a mocked provider retrieval, checks duplicate notifications, stock and cart effects, tests cancellation followed by reconciliation, and verifies repeated expiry and failure for higher delivery tiers. The upgrade test migrates a disposable SQLite database from `shop.0029` to `shop.0030`, then runs seeding and checks historical order data, an edited description, price, stock, shipping classification, variant and image.

The focused SQLite checkout and seeding run passed **94 tests, one skipped** before the final additional expiry/failure case; the final lifecycle module passed **5/5**. An isolated PostgreSQL 16 cluster passed **8/8** checkout/seed concurrency and lifecycle tests before that final additional case. The PostgreSQL migration subprocess still uses SQLite. Django's migration consistency check reported no model changes.

The final full SQLite suite ran **410 tests: 401 passed and nine skipped**, using `.venv/bin/python manage.py test --settings=config.test_settings --noinput`.

All provider checkout creation and retrieval were mocked. No Stripe test key or webhook secret was configured, so actual Stripe sandbox payment, checkout UI, address enforcement and webhook delivery were **not tested**. Isolated fictional data and locally generated signing fixtures were used; no live payment, production record or deployment was touched. No application defect was found, so no defect-specific red/green commits were needed.

### 2026-12-30: Task 18A UK delivery and returns

**Basket link focus refinement.** The grey focus box was replaced with a thicker underline and colour change; forced-colors mode retains the browser focus outline. The [browser regression](shop/test_cart_delivery_focus_browser.js) passed at 390×844 and 1440×900 with a fictional product in isolated SQLite, in separate Chromium runs.

**Red/green.** Postage-tier tests were committed in `2a7723c`, basket/checkout tests in `8458667`, and policy/navigation tests in `e3506e5` before their corresponding implementations. Isolated tests cover all three tiers, the cap, small and mixed goods, two-unit diptychs, quantity updates and removals, guest and signed-in baskets, Stripe's GB-only address configuration and amount reconciliation, legacy snapshots, email content and customer return links. External payment calls were mocked. Migration consistency: `makemigrations --check --dry-run --settings=config.test_settings` reported no changes.

**Full suite.** `.venv/bin/python manage.py test --settings=config.test_settings --noinput`: **405 tests, 396 passed and nine skipped**. PostgreSQL-specific concurrency checks were skipped on SQLite. An earlier full run revealed a legacy fixture amount incorrectly changed during test updates; restoring the legacy amount fixed the failure.

**Browser and evidence.** Isolated headless Chromium with a fictional product, no external requests, animations disabled and the preloader hidden checked basket, policy and customer login at 390×844 and 768×1024, plus basket at 1440×900. It checked visible content, footer link bounds and overlap, horizontal bounds, and the basket link's font, size, underline and keyboard focus. A prior desktop policy check passed before the final basket/login and footer refinements. The mobile basket and login and the earlier desktop policy were visually inspected; the desktop policy check predates the footer label changing from DELIVERY to RETURNS. Desktop login and a repeat of desktop policy were interrupted by Chromium crashes; authenticated customer pages, physical devices, other browsers, screen readers and full accessibility/contrast testing remain outstanding. Visual checks used viewport captures, not full-page evidence.

**Policy and rollout.** Sources reviewed include [GOV.UK returns guidance](https://www.gov.uk/accepting-returns-and-giving-refunds), [distance selling guidance](https://www.gov.uk/online-and-distance-selling-for-businesses/distance-selling), and Consumer Contracts Regulations [28](https://www.legislation.gov.uk/uksi/2013/3134/regulation/28), [30](https://www.legislation.gov.uk/uksi/2013/3134/regulation/30), [34](https://www.legislation.gov.uk/uksi/2013/3134/regulation/34) and [35](https://www.legislation.gov.uk/uksi/2013/3134/regulation/35), and [Consumer Rights Act section 19](https://www.legislation.gov.uk/ukpga/2015/15/section/19). This is not a legal compliance assessment; independent review is recommended. Migration `shop.0030` and manual classification of existing larger products are required before rollout. Classification applies to a whole product, not individual variants. No production data, live payments or deployment were touched.

### 2026-12-29: Task 11 product variant pricing

**Red/green.** Regression commit `8b4d1a9` produced five Django failures across four tests and an initial browser failure before implementation. The focused variant pricing, product carousel, cart validation and checkout reservation tests passed **39/39**. Tests use fictional records in an isolated test database and cover first available selection, equal and differing prices, unavailable or invalid variants, standard products, cart quantity and subtotal, guest and signed-in carts, submitted price manipulation and mocked Stripe line items. Checkout continues to calculate prices and validate stock server-side; no live payment was attempted.

**Browser and evidence.** Chromium checks passed at **390×844, 768×1024 and 1440×900** for initial and changed prices, equal-price choices, unavailable options, cart submission, standard prices, image viewer preservation and horizontal overflow. A JavaScript-disabled submission also produced the correct cart price; without JavaScript the page cannot update its main price on selection and instead advises customers to check the cart. Before-and-after checks used fictional products and generated SVG responses in isolated SQLite, with locally served Bootstrap, other external requests blocked and the preloader hidden. Physical devices, other browsers, assistive technology and live Stripe were not tested.

**Full suite.** `.venv/bin/python manage.py test --settings=config.test_settings --noinput` ran **360 tests: 352 passed and eight skipped**, including unrelated pre-existing changes in `shop/tests.py`. Expected mocked checkout errors were logged. No production catalogue data was accessed or changed, and no deployment was performed.

### 2026-12-29: Task 10 product carousel and enlargement

**Red/green.** Regression commit `2c46375` failed before implementation: two Django presentation tests failed and the browser check found five indicators for five images. A subsequent close-button check failed on the existing `0.8px` stroke before its removal. The focused product, homepage and portfolio Django checks passed **12/12**.

**Browser verification.** Headless Chromium with synthetic products and locally generated SVG responses passed at **390×844, 844×390, 768×1024, 1024×768 and 1440×900**. Checks covered one, two, five and six images; three-dot cycling, automatic and manual navigation; current-image enlargement; pause and resume; portrait and landscape proportions and centering; hidden-dialog layout, focus containment and restoration; Escape, close and backdrop dismissal; viewport overflow and footer clearance. The Picnic close glyph was checked for lowercase at rest, uppercase on hover and active, no stroke and no underline. Homepage mobile bio navigation and Art, Digital and Community mobile next/previous navigation also passed. Product close-button case checks passed at 390 and 1440 pixels. External assets were blocked or replaced with existing local Bootstrap, the preloader was hidden, and no production data or artwork was copied.

**Evidence.** Before-and-after checks covered carousel and modal views at each viewport. Baselines used the product template and JavaScript from `e7d870b` with the current shared stylesheet and isolated fixtures, not the live site. The later checks used the final Task 10 implementation. Chromium emulation is not physical-device, screen-reader or cross-browser testing.

**Full suite.** `.venv/bin/python manage.py test --settings=config.test_settings --noinput` ran **354 tests: 346 passed and eight skipped** in the existing worktree, including unrelated pre-existing changes in `shop/tests.py`. Expected mocked checkout errors were logged. An initial run without the established test settings ran 354 tests with one password-reset error because its email URL was not `testserver`; the configured run passed. No deployment was performed.

### Customer authentication and accounts

### 2026-12-30: Customer navigation

The focused navigation, customer-account and staff access-matrix run passed **44/44**. It covers anonymous, customer and staff footer destinations, top-right visibility on shop and public pages including project details, and existing staff login and management restrictions. The full Django suite ran **390 tests: 381 passed and nine skipped**, with expected mocked checkout errors.

An isolated Chromium run at **320×700** passed anonymous and authenticated footer link visibility and hit testing, shop and cart controls, and public-page removal across About, Contact, Art, Digital, Community and two project details. The later additions for checkout confirmation and cancellation in [the browser check](pages/test_customer_navigation_browser.js) have not completed a browser run. Images and video were blocked, the preloader, background and blob layer hidden, and portfolio animation disabled. Subsequent 768, 1024 and 1440 pixel attempts crashed before completion; desktop and tablet visual verification and fresh screenshots are **outstanding**. Physical devices, other browsers and assistive technology were not tested. No deployment was performed.

### 2026-12-29: Account form focus styling

Before the fix, a Chromium regression check found an extra solid outline on focused account fields that was absent from the contact form. Afterward, [the browser check](accounts/test_account_focus_browser.js) passed at **320, 768 and 1440 pixels** for customer and staff login, registration, password-reset request and confirmation, account verification and existing-account verification request. It compared empty and focused field colors, border, shadow and outline with the contact form; checked existing blurred-field styling; and verified keyboard focus on links and a field outline in forced-colors mode. The animated background was hidden and field transitions disabled during these computed-style checks.

The browser used synthetic accounts and valid temporary verification and reset links in isolated SQLite, locally served Bootstrap and blocked other external requests. To rerun it, provide `TASK_FOCUS_PATHS` as JSON with `verify` and `reset` paths for valid synthetic links, `TASK_FOCUS_BASE` for the isolated server, and `NODE_PATH` for Playwright and Bootstrap. This is automated Chromium testing, not physical-device or assistive-technology testing. Focused customer-account and authentication-security tests passed **70/72, with two skipped**. No deployment was performed.

### 2026-12-28: reported login failure after password reset

An isolated SQLite reproduction found a concrete login defect: the custom login form stripped leading and trailing spaces from passwords, while registration and reset saved those spaces. A password set with surrounding spaces therefore could not be used to log in. Tests `dd2a2f8` failed for both customer reset/login and staff login before `c28be69` set `strip=False`; both passed afterward. Whether the reported production password contained such spaces is unknown, so this is not a confirmed explanation of that particular incident. No production account or credentials were inspected.

A mixed-case test email was also registered, verified, logged in, reset and logged in again through the HTTP forms. The existing active user retained its ID, received a different password hash, rejected the old and uppercased new passwords, and accepted the exact new password. Existing legacy-customer and staff login and throttle tests passed. The input stylesheet used uppercase presentation only, and no authentication JavaScript modifies values; the login form's Python whitespace stripping was a separate, real transformation. Mobile input correction could contribute to confusion, but was not established as the cause. Login attempts are limited to five per identifier per 15 minutes; the limit is not bypassed by password reset. The live user's throttle state, entered values, autofill behavior and production logs were not examined.

TDD evidence: `d05bd61` records the added tests. Before the fix, the credential widget test produced eight failing subcases and the contact email test failed; afterward both passed. The isolated account and contact-input run found 63 tests, passed with three PostgreSQL-only skips. These tests do not establish the production root cause or exercise a real mobile keyboard.

The standard Django backend authenticates usernames; the customer-email backend authenticates verified addresses with a stripped, case-folded email key and checks that the current address still matches. Passwords are checked against Django password hashes; the reset view saves a newly hashed password to the locked existing user. Inactive users are rejected. Registration does not create an account before email verification.

Account presentation: `6eac152` records the shared-styling regression test; eight page subcases failed before the account templates were updated. The final isolated SQLite suite ran 251 tests successfully, with six PostgreSQL-only skips. Headless Chromium checks with synthetic accounts and a locally served Bootstrap stylesheet covered account pages at 320, 375 and 1440 pixels; mixed-case password reset and subsequent login worked, and populated and empty order history rendered. At 375 pixels, a password with outer spaces also worked after reset, and a mixed-case contact email remained unchanged while its placeholder remained uppercase. Screenshot spot checks covered the password reset form at 375 and 1440 pixels and an order at 375 pixels. Chromium crashed during some combined repeated-navigation runs; separate viewport retries passed. These checks do not replace testing on physical mobile devices, real password managers, SMTP, PostgreSQL or production.

Navigation positioning follow-up: on the deployed registration confirmation page at 320 × 480, Chromium measured the nav at `y=0` in relative flow while the homepage nav was fixed at `y=25`. The deployed confirmation page lacked the `account-page` class; when its content overflowed, the navigation script switched it to in-flow mode. The local shared account template introduced in `35c8d22` provides that class for all account screens. Isolated Chromium checks at 320 × 480, 768 × 900, 1024 × 900 and 1440 × 900 found matching homepage/account nav, button and logo-glyph bounds within 0.5 CSS pixels across registration, verification, reset, login, staff login and populated/empty account states. The checks used synthetic accounts and a local Bootstrap stylesheet, not physical devices. The local changes were not deployed.

### 2026-12-28: legacy email login and staff order history

The owner supplied results from a read-only production diagnostic: one matching active staff account had a usable password, no verified-email record and a username different from the exact email entered. Four orders matched the email: three linked to that account and one unlinked. An unlinked order may have been a guest purchase or may have belonged to a deleted account; its original ownership is unknown. The diagnostic did not establish the result of the reported reset or the exact deployed code version.

In an isolated test, a legacy account could reset its password and log in using its existing username, but email login returned HTTP 200 instead of redirecting. The genuine failing test was committed as `a99a482` before implementation. `16c4217` adds an existing-account email-verification request and confirmation that preserve the existing password, username, staff status and account ID. It uses a purpose-separated, expiring Django token, generic request responses, existing rate limits, a CSRF-protected tokenless confirmation, and the existing verified-email model. A successful password reset also verifies a unique legacy email. Ambiguous addresses are not verified; an unverified legacy account can still reset its password and is advised to use its username or contact the studio. `3c64f66` ensures unexpected database integrity failures are not suppressed.

An existing account holder can visit `/accounts/verify-existing/`, enter the account email, and confirm the emailed link. The customer and staff login pages no longer display links to this form, but the form remains available directly. After verification, the account holder can use that email and their existing password to log in. The existing username remains valid. If no email arrives, they can use their username or contact the studio. The link does not itself change the password.

Staff order history tests initially produced two `NoReverseMatch` errors before `e3d7db7` added the history page and dashboard link. History and detail views filter by the authenticated account, excluding another user's and unlinked orders; staff retain the management dashboard. No order association is changed.

Validation used `.venv/bin/python manage.py test --settings=config.test_settings --noinput`: **262 tests run, 256 passed and six PostgreSQL-only tests skipped**, in 86.643 seconds. Focused authentication/customer tests ran 59 tests with two PostgreSQL-only skips; staff history/dashboard tests passed 30/30. Tests covered staff and customer reset, email and username login, password preservation, expired and changed-email links, duplicate addresses, CSRF, throttling, token purpose separation, and owned/other/unlinked orders. Mocked checkout failures in the full-suite output were expected test scenarios.

This run used in-memory SQLite, test accounts and an in-memory email backend. PostgreSQL concurrency, real SMTP delivery, physical devices, the deployed build and the live user's subsequent login were not tested. No production data was modified and no deployment was performed.

### 2026-12-28: staff customer-login journey

The customer-login route previously sent staff to the staff dashboard even when they intended to shop. Four initial regression tests produced three failures: the default staff customer-login destination and two unsafe-redirect fallback subcases went to the staff dashboard instead of customer history. Customer login now defaults staff to their own account history; staff login still defaults to the staff dashboard. The shop's Account link also leads staff to customer history, which links back to the staff dashboard. Existing non-staff destinations are unchanged. Django's validated local `next` redirect remains supported; external destinations are rejected.

The isolated account and shop staff-access run discovered **87 tests: 84 passed, three PostgreSQL-only skipped**. Four shared navigation tests passed. The full isolated SQLite suite ran **268 tests: 262 passed, six PostgreSQL-only skipped** in 111.941 seconds. Tests cover both login routes, verified-email requirements, username login, local and external `next` values, staff access to both pages and management, non-staff denial of direct management URLs, and exclusion of other users' and unlinked orders. Expected mocked checkout errors appeared in the full-suite output.

The tests used synthetic accounts and in-memory SQLite; PostgreSQL-only cases, real browser behavior and production were not tested. No accounts or historical orders were changed in production, and no deployment was performed.

### 2026-12-28: customer order return enquiries

The order detail page uses the existing pink brand colour for Delivery details and its navigation links. Request a return opens the existing contact form with an editable message containing the order number. It creates no enquiry until the customer submits the form and does not change order ownership or perform a refund. The number in the enquiry is user-editable and is not proof of ownership.

Before implementation, three focused tests produced six failures: the return link was absent and five invalid order-number inputs were not rejected. Afterward, `.venv/bin/python manage.py test accounts.test_customer_accounts pages.tests.ContactInputTests shop.tests.ContactMessageTests --settings=config.test_settings --noinput` passed **31/31** tests. The tests cover the link, prefill, edited-message submission, invalid input, unchanged normal contact behavior, and existing account/order ownership restrictions.

Headless Chromium checks with a synthetic account and locally served Bootstrap covered **320 × 700, 768 × 900 and 1440 × 900**. At each size, the heading and both links computed to `rgb(255, 75, 179)`, the heading used the existing Picnic font, navigation matched the customer account page, the footer did not overlap the content, no horizontal overflow was measured, and the return link populated the contact message. Screenshots were visually checked at all three sizes. External requests were blocked; this was not a physical-device or production check. No production data was modified or deployment performed.

### Staff management, permissions and error handling

### 2026-12-31: Staff footer and navigation

The staff-management footer now uses the main site's 14px type size between 992px and 1199.98px, avoiding the iPad Pro footer overlap. The Dashboard brand reserves space for its uppercase form so the adjacent navigation stays in place on hover and keyboard focus.

The [browser regression](accounts/test_staff_footer_navigation_browser.js) passed in Chromium and WebKit at widths from 320px to 1440px, including 992, 1024, 1032 and 1199px. It checks footer credit/link overlap, footer link bounds and staff navigation positions. The existing [transition regression](pages/test_visual_refinement_08_browser.js) also passed in both engines at 390, 768, 1024 and 1440px. The user still observes a footer jump on a physical iPad Pro using Chrome; it was not reproduced in emulation and investigation is deferred at the user's request. No transition fix or physical-device verification is claimed.

### 2026-12-30: Task 16 staff deletion confirmations

**Red/green.** Regression commit `ee67eb3` preceded implementation. A further fallback-style regression failed for both message and subscriber confirmations before their server-rendered pages were aligned. The focused deletion, authorization, navigation and management checks passed **57/57** on isolated SQLite. They cover confirmation, missing confirmation, CSRF, staff access, invalid and stale IDs, protected purchases and reservations, category dependencies, selected records and preserved order snapshots.

**Browser and evidence.** Headless Chromium exercised all seven dialogs at **320×700, 768×1024 and 1440×900**, including selection, Escape and Cancel, focus trapping and restoration, and viewport fit. It confirmed an individual product and bulk message deletion, and tested subscriber cancellation and deletion with JavaScript disabled. The other server-rendered fallbacks were tested through Django. Three representative dialogs were visually inspected. Tests used a fresh isolated SQLite database with fictional users and records, locally substituted Bootstrap and blocked external requests. The category list also includes categories inserted by migrations. No physical devices, other browsers or assistive technology were tested.

**Full suite.** `.venv/bin/python manage.py test --settings=config.test_settings --noinput` ran **390 tests: 381 passed and nine skipped**, in the existing worktree with unrelated uncommitted changes present. Expected mocked checkout errors were logged. PostgreSQL-specific concurrency checks were skipped on SQLite; no PostgreSQL server was available for this run. No production data was accessed or deleted, and no deployment was performed.

### 2026-12-29: Task 14 staff access control

**Red/green.** Regression commit `86ab999` produced 118 failing role/method subtests before the unified staff guard. The final focused run passed **97/97**. The [access matrix](docs/task14-access-matrix.md) records expected and actual responses for all 25 identified staff endpoints, anonymous and authenticated users, GET and POST, invalid identifiers, CSRF, unchanged records and customer-order ownership. A previous full-suite run identified seven older tests expecting redirects; those tests were updated to expect the intended branded 403.

**Evidence.** Isolated `DEBUG=False` Chromium checks covered anonymous staff-login redirection, customer denial and staff access at **390×844, 768×1024 and 1440×900**. The checks used fictional users and products; seed-generated catalogue records were removed from the isolated fixture database. External requests were blocked except locally substituted Bootstrap. Physical devices, other browsers and assistive technology were not tested.

**Full suite.** `.venv/bin/python manage.py test --settings=config.test_settings --noinput` ran **381 tests: 372 passed and nine skipped**. Expected mocked checkout errors were logged. No production data was accessed or changed, and no deployment was performed.

### 2026-12-29: Task 13 branded error pages

**Red/green.** Regression commit `422be5b` failed for all four error cases before implementation. Focused Django checks verify real `DEBUG=False` responses for permission denial, CSRF failure, 404 and 500, their status codes, home links and absence of exception details. The 500 test also disables database execution and makes both application context processors fail.

**Browser and evidence.** Isolated headless Chromium checks exercised all four errors at **320×700, 390×844, 768×1024, 1440×900 and 844×390**, verifying status, responsive layout, footer clearance, the un-underlined home link, keyboard access and visible focus. The 500 page also remained usable with JavaScript and static assets blocked. Local Bootstrap was substituted and other external requests blocked; no live errors were triggered. Physical devices, other browsers and assistive technology were not tested.

**Full suite.** `.venv/bin/python manage.py test --settings=config.test_settings --noinput` ran **373 tests: 364 passed and nine skipped**. Expected mocked checkout errors were logged. No deployment was performed.

### 2026-12-29: Task 12 Django admin product and variant creation

**Red/green.** Regression commit `274b466` reproduced HTTP 500 on the product and variant add forms before the fix. Final focused SQLite checks ran **38 tests: 37 passed and one PostgreSQL-only concurrency test skipped**. They exercise admin product and variant CRUD, category and image associations, invalid input, permissions, stale stock and existing staff management.

**Concurrency and evidence.** Isolated PostgreSQL 18 checks passed **13/13**, including real row-lock contention between a mocked checkout and admin edits of both products and variants. Browser checks observed the original HTTP 500 responses and corrected add forms; headless Chromium also created fictional products and variants. Browser checks used the isolated SQLite fixture and a 1440×900 viewport, not production data. Physical devices and other browsers were not tested.

**Full suite.** `.venv/bin/python manage.py test --settings=config.test_settings --noinput` ran **368 tests: 359 passed and nine skipped**. Expected mocked checkout errors were logged. No migration, reseeding, live checkout, production data change or deployment was performed.

### 2026-12-29: Task 09C bulk message selection and deletion

**Red/green.** Regression commit `5d96811` produced 16 failures across seven tests before implementation. An additional large-selection test failed before request serialization was added. The focused bulk, staff list and existing dashboard mutation tests passed **27/27** on SQLite. Bulk tests passed **8/8** on disposable PostgreSQL 18, including a selection of 1,003 records. Tests cover staff access, POST, CSRF, explicit selection, feedback, preservation of unselected messages and subscribers, and all-or-nothing rejection of malformed, duplicate and stale IDs.

**Browser.** [The browser check](accounts/test_bulk_messages_browser.js) passed at **320 × 700, 768 × 1024 and 1440 × 900**. It checked individual selection, displayed-only Select All, deselection and indeterminate state, clear selection, disabled buttons, the selected count, confirmation, Cancel and Escape, focus return and modal focus containment, successful deletion, retained unselected records, the empty state, horizontal bounds and footer clearance. With JavaScript disabled it checked the explanatory fallback and existing Open controls. The checks used fictional messages and a synthetic staff session in isolated SQLite; Bootstrap was served locally and other external requests blocked. No physical devices, other browsers or assistive technology were tested.

**Full suite.** `.venv/bin/python manage.py test --settings=config.test_settings --noinput` ran **351 tests: 343 passed and eight skipped** in the existing worktree, including unrelated pre-existing changes in `shop/tests.py`. Expected mocked checkout errors appeared in the output. No production messages were accessed or deleted, and no deployment was performed.

### 2026-12-29: Staff orders navigation verification

The local Orders list and Products page both extend the shared staff layout. The staff dashboard and customer account pages retain the site navigation. Focused staff-navigation and customer-account tests passed **34/34**, including the Orders dropdown controls and destinations. No live authenticated page or deployment was tested.

### 2026-12-29: Task 07 messages and newsletter management

**Red/green.** Before correction, the new wrapping test in `16974cb` failed for message detail and both confirmation pages. The later table test in `dc11c8d` and uranium-box test in `6c846ab` also failed before their respective changes. Focused staff presentation, navigation and account tests passed **28/28** afterward. They cover message read/reply state and notes, existing confirmation and deletion behavior, subscriber CSV contents, CSRF, Back destinations and rejection of anonymous and non-staff access.

**Browser.** Headless Chromium checked message and subscriber lists, message detail and both deletion confirmations at **320 × 700, 390 × 844, 768 × 1024, 1024 × 768 and 1440 × 900**, using long synthetic names, email addresses, subjects and message text. Before correction, the 390-pixel message detail expanded to 5626 pixels with that fixture; confirmation text overflowed too. At desktop widths the message table's date, status and Open text wrapped into multiple lines. After correction, no horizontal overflow or clipped controls were measured, and short table fields remained on one line. The checks verified preserved message line breaks, uranium containers, purple/navy Open buttons, keyboard Tab access, Back destinations and clearance above the fixed footer after scrolling. A browser round trip opened a message, saved a note and marked it replied.

The browser used an isolated SQLite database and locally served Bootstrap; other external requests were blocked. Physical devices, other browsers and production were not tested. Deletion behavior was not redesigned.

**Full suite.** `.venv/bin/python manage.py test --settings=config.test_settings --noinput` ran **316 tests: 310 passed and six skipped** in the worktree. A clean export of commit `1eac20a`, excluding unrelated worktree changes, ran **314 tests: 308 passed and six skipped**. No deployment was performed.

### 2026-12-29: Task 06 staff order management

**Red/green.** Before correction, the new tests in `d7202f5` produced one failure for missing card markup and two template errors for order items with no catalogue product. Browser measurements also showed Total and View on different lines and no individual rounded cards below 992 pixels. An intermediate maximum-total check exposed wrapping at 320 pixels; the final check confirmed the full £99999999.99 amount on one line beside View.

The focused order-presentation, customer-account, staff-navigation and management-mutation tests passed **54/54**, including status updates, non-staff/anonymous access, customer ownership, CSRF, purchase snapshots and missing-product fallbacks. Headless Chromium also opened View and changed a synthetic order's status to Shipped and back to Paid.

**Layout and styling.** At **320 × 700, 390 × 844, 768 × 1024, 1024 × 768 and 1440 × 900**, Chromium checked page overflow, heading/navigation clearance, keyboard focus, control bounds, centred Back links and their clearance above the fixed footer after scrolling. It checked the purple/navy View button, uranium cards, detail heading typography, uranium text and table, and the approved pink-on-uranium status controls. Long synthetic customer, shipping and product text was used. No horizontal overflow or clipped controls were measured. Final checks used a synthetic order item without a catalogue product; baseline detail checks used the same item linked to a product because the missing-product detail returned HTTP 500.

The browser used isolated SQLite data and locally served Bootstrap, with other external requests blocked. Physical devices, other browsers and production were not tested.

**Full suite.** `.venv/bin/python manage.py test --settings=config.test_settings --noinput` ran **311 tests: 305 passed and six skipped** in the worktree. A clean export of commit `ee5e0b1`, excluding unrelated worktree changes, ran **309 tests: 303 passed and six skipped**. No deployment was performed.

### 2026-12-29: Task 05 category management responsiveness

**Red/green.** The new tests in `bc94809` failed on the missing responsive listing labels before the fix; five other focused category/navigation tests passed. After the fix all **6/6** focused tests passed. They cover create, edit, duplicate-name validation, POST-only deletion, non-staff access and Back destinations. Existing tests also cover deletion of categories with protected order references.

**Browser.** Headless Chromium checked category listing, creation and editing at **320 × 700, 768 × 1024 and 1440 × 900**, with synthetic data, an isolated SQLite database and locally served Bootstrap; other external requests were blocked. A long unbroken description made the original table exceed its container by 3290, 2842 and 2460 pixels respectively. Afterward, the page and table fit, cell text and controls fit, and each control could be scrolled clear of the fixed footer. Back labels, contact styling and destinations were checked. A mobile browser round trip created, edited and deleted a category; GET on the deletion endpoint returned 405. There is no separate category deletion page.

Physical devices, other browsers and production were not tested.

**Full suite.** `.venv/bin/python manage.py test --settings=config.test_settings --noinput` ran **306 tests: 300 passed and six skipped** in the worktree. A clean export of commit `1de5ecc`, excluding unrelated worktree changes, ran **304 tests: 298 passed and six skipped**. No deployment was performed.

### 2026-12-29: Task 04 product management and staff lists

**Red.** The category filter tests (`71c7f8b`) produced five failures and one error before implementation. The tests for the requested restyle (`c6c5bab`) produced 20 failures. Browser assertions for the checkbox and variant buttons failed before their CSS fix (200-pixel checkbox at all three widths; two clipped buttons on mobile).

**Green.** The full suite, `.venv/bin/python manage.py test --settings=config.test_settings --noinput`, ran **303 tests: 297 passed and six skipped**.

**Browser.** Headless Chromium checked the product list, create and edit pages, Categories, Messages, Newsletter and Orders at **320 × 700, 768 × 1024 and 1440 × 900**, using synthetic data, an isolated SQLite database and locally served Bootstrap. Before the changes, the edit page overflowed at all three widths, and Categories and Messages overflowed on mobile. Afterwards no horizontal overflow was measured. On the product pages each visible control could be scrolled clear of the fixed footer, and category selection, the empty result and the All Categories reset behaved as expected.

The baseline used commit `eb93f8a`. Physical devices, other browsers and production were not tested.

### 2026-12-29: approved staff card and orders follow-up

The broad Task 03 restyling was undone at the owner's request. On an isolated staged snapshot, headless Chromium checked the Product Details card and orders table at **320 × 700, 390 × 844, 768 × 1024, 1024 × 768 and 1440 × 900**. The checks verified uranium backgrounds and no horizontal page overflow using synthetic data and locally served Bootstrap. The first staged snapshot overflowed on the product edit page at 320 pixels; product-specific field sizing and a scrollable variants table corrected it. Physical devices, Safari and production were not tested.

The staged snapshot's full in-memory SQLite suite ran **294 tests: 288 passed and six PostgreSQL-only tests skipped**. Mocked checkout failures in the output were expected.

### 2026-12-29: Task 02 staff back-navigation

The new tests in `16581a1` checked the named parent, label and single bottom link on 15 staff pages, confirmation-page cancellation and POST-only deletion redirects. Before implementation, three tests reported **17 failing subcases**. The image/variant/category deletion redirect test passed; these endpoints have no GET confirmation page.

The focused account, staff-order, access, mutation and variant tests passed **50/50** in the worktree. A separate snapshot of the staged changes, excluding unrelated worktree edits, passed **48/48** of the same selected tests; two tests existed only in the unstaged worktree. The full worktree suite, `.venv/bin/python manage.py test --settings=config.test_settings --noinput`, ran **296 tests: 290 passed and six PostgreSQL-only tests skipped**. Mocked checkout failures in its output were expected.

Headless Chromium checked all 15 page links in both the worktree and staged snapshot at **320 × 700, 390 × 844, 768 × 1024, 1024 × 768 and 1440 × 900**. For each page it checked a single centred link, viewport fit, fixed-footer clearance after scrolling and navigation to the expected URL. Separate checks at 390, 1024 and 1440 pixels exercised the retained original dashboard/order navigation and shared dropdowns, including touch or mouse and keyboard interaction.

The browser checks used synthetic data, an isolated SQLite database and locally served Bootstrap; other external requests were blocked. No physical devices, other browsers or production were tested. No deployment was performed.

### 2026-12-29: staff orders and responsive follow-up

The owner preferred the original header and heading on the dashboard and both order pages; `accounts.tests.StaffNavigationConsistencyTests` now tests that exception and shared navigation on the other 13 management pages. Staff login and customer pages remain excluded. The initial wider-navigation tests were committed in `c7a979c` before this clarification; the corrected tests reflect the final requested design.

The staff-order presentation tests were committed in `e4ce69c` before implementation. The customer presentation test was committed in `f8468d0` and failed before implementation. The focused run of `accounts.test_customer_accounts`, `accounts.tests` and `shop.test_staff_order_presentation` passed **50/50** tests. The full in-memory SQLite suite ran **293 tests: 287 passed and six PostgreSQL-only tests skipped**; logged mocked checkout errors were expected.

Headless Chromium using synthetic accounts and orders checked staff order list and detail at **320 × 900, 375 × 900, 390 × 844, 768 × 1024, 1024 × 768 and 1440 × 900**, including a long customer email, status update, back links and clearance above the fixed footer at the bottom of the page. Subsequent checks at **320 × 700, 390 × 844, 956 × 440, 1024 × 768 and 1440 × 900** checked history colours, centred back links, Total/View alignment, the mobile catalogue shadow, and portrait/landscape biography wording. Later browser checks compared the Velvelyne history-heading size with the order link and checked rounded tables and navy View buttons. At 956 × 440, an accelerated orbit sweep sampled 80 frames with no word-to-word or viewport/footer-boundary rectangle overlaps. Chromium emulation is not an iPhone or Safari test.

The checks used fictional data. Bootstrap was served locally for the main checks; other external requests were blocked. No physical devices, production or deployment were tested. An existing order-detail template issue with deleted products was not fixed or covered by these browser fixtures.

Community carousel checks used Chromium at **390 × 844, 667 × 375, 768 × 1024, 956 × 440, 1024 × 768, 1180 × 820 and 1440 × 900**. They measured tablet sizes and side positions, checked the unchanged mobile portrait and desktop centre sizing, tested carousel arrows, tablet side controls and project overlays, and confirmed the narrow-landscape rotate-phone restriction. At 956 × 440 the final checks measured the title at about 72.5% of its former font size and each side blob shifted inward by 75% of its visible width. The focused portfolio, account and order suite passed **54/54** tests; the previous committed snapshot passed **50/50** account and order tests without unrelated worktree changes. Physical iPads, Safari and production were not tested.

### 2026-12-28: shared staff management navigation

The starting worktree already contained uncommitted shared-navigation styling, font and URL changes. Before this correction, `.venv/bin/python manage.py test accounts.tests shop.tests.StaffAccessTests --settings=config.test_settings --noinput` passed **17/17** tests. Headless Chromium measured both dropdowns on product management and message management at 320, 390, 768 and 1440 pixels: each menu started 2 CSS pixels below its trigger; controls, header and content remained stationary in those measured states. The starting triggers were links with button roles; keyboard Space was not tested before the change.

Afterward, the focused account and management suite (`accounts.tests`, `accounts.test_customer_accounts`, `shop.tests.StaffAccessTests`, `shop.tests.ManagementMutationSecurityTests` and `shop.tests.VariantManagementTests`, using `config.test_settings`) passed **69/69** tests on isolated SQLite. A new Django regression checks the shared native dropdown buttons and their destinations on shop and contact management pages.

Headless Chromium checked the same two pages at **320, 390, 400, 420, 425, 480, 768 and 1440 × 900**. Both menus aligned with their parent controls without moving the brand, controls, header or content; all menu items were within the viewport and passed hit-testing. The checks verified loaded Picnic and Velvelyne fonts, brand colours, uppercase text, mouse clicks, touch emulation at 320 and 390 pixels, keyboard Enter/Space/ArrowDown/Escape, menu switching, outside dismissal and all five destinations. Tests used a synthetic staff account, a temporary SQLite database and locally served Bootstrap 5.3.2; other external requests were blocked. No physical devices, other browsers or production were tested; no deployment was performed.

The staged snapshot was tested separately without unrelated worktree changes: the same browser checks passed, and the same Django selectors passed **67/67** tests (two additional tests existed only in the unstaged worktree).

Task 01 route follow-up: the screenshot audit reported broken Messages and Newsletter paths. Commit `b1b0b11` included the existing worktree correction to the `dashboard_messages` and `dashboard_newsletter` named routes. The strengthened regression checks each menu label against its named route, HTTP 200 for all six destinations, and CSRF-protected logout. The baseline focused suite passed **15/15** tests; afterward `accounts.tests.DashboardMutationSecurityTests` and `shop.tests.StaffAccessTests` passed **17/17**.

Headless Chromium repeated the destination checks at **390 × 900** with touch emulation and **1440 × 900** with mouse input, starting from both product management and message management. Dashboard, Products, Categories, Orders, Messages and Newsletter all reached their expected URLs with HTTP 200; logout redirected to login and cleared the session at both widths. These checks used an isolated SQLite database, a synthetic staff account and locally served Bootstrap 5.3.2, with other external requests blocked. Physical devices, other browsers and production were not tested.

### 2026-12-28: staff dashboard presentation

The staff dashboard now uses the customer-account shell, with Shop and Contact in one column on mobile and two columns from 768 pixels. It retains its management and customer-history links and a CSRF-protected POST logout.

The focused account, login and staff-access suite ran **84 tests: 82 passed and two PostgreSQL-only tests skipped**. Headless Chromium checks with a synthetic staff account covered **320 × 700, 375 × 812, 768 × 900 and 1440 × 900**. They verified the navy background, pink subheadings, uranium links, responsive columns, centred logout and fixed footer. The heading and logout typography matched the Contact page; mobile and desktop screenshots were visually checked. External requests were blocked and Bootstrap was served locally. Physical devices and production were not tested.

### 2026-12-28: staff management colours

The staff dashboard heading now reads Dashboard. Staff shop, order, message and newsletter management pages use a scoped navy theme with white cards, uranium add/edit/save actions, pink delete actions and purple Duplicate actions. Django admin and customer pages do not use this theme.

The account and staff-management regression suite ran **100 tests: 98 passed and two PostgreSQL-only tests were skipped**. It included management mutation and CSRF tests. Headless Chromium checked rendered synthetic pages at **320, 768 and 1440 pixels**: 12 management pages had the navy background and their tested action buttons had the requested computed colours; product cards were white. The dashboard heading and theme isolation from customer and Django admin pages were also checked. Bootstrap was served locally and external requests were blocked. These colour checks do not replace physical-device testing. No deployment or production data changes were performed.

</details>

<details>
<summary>5. Integration testing</summary>

### 2026-12-21: fresh dependency check and provider-test preparation

Using the release manifests, an empty npm project, empty cache and home, and a new Python 3.12.3 virtual environment, online `npm install --include=dev` and `pip install -r requirements.txt` succeeded. `pip check` and imports of Django, Stripe, PostgreSQL, Cloudinary and Pillow passed. The installed ffmpeg and ffprobe binaries ran, and sharp converted an image. npm 11.19.1 warned that two packages had install scripts not covered by `allowScripts`; despite the warning, those functional checks passed. This checks fresh installation on this local platform, not a clean Render build or dependency audit. The earlier rehearsal's offline-dependency limitation still describes that rehearsal.

A separate, temporary snapshot of release `f56fb18` was initialized with a new SQLite database and seeded catalogue. It contained no users, orders or checkout snapshots, no provider credentials, and no production data. Its local-only configuration binds authentication links to `http://127.0.0.1:8000` and points SMTP at `127.0.0.1:9`. Stripe CLI 1.57.0 was downloaded to session storage, checked against its release checksum and started with `--version`, without authentication. The fixture is disposable, not production-equivalent PostgreSQL or HTTPS staging; session storage can expire. No provider API, real email or payment was exercised.

#### Read-only review of legacy payments

1. In the correct Stripe account, inspect the applicable test and live modes separately. Review Checkout Sessions and associated payments, including open, completed-but-unpaid, processing and paid cases across the relevant period. Record session/payment-intent identifiers privately, not in this file or chat.
2. Compare identifiers, status, amount and creation time with `stripe_session_id` and `stripe_payment_intent` on `shop_order` in a **read-only restored copy**, not the production database. Look for missing and duplicate matches; an amount or email alone is not a unique match. A backup only reflects its creation time, so later payments require a current approved comparison.
3. Keep paid-without-order, open/processing, duplicate, missing-identifier and uncertain cases for individual review. Recheck status before cutover. Do not replay events, run reconciliation, resend emails or change orders as part of this review.

#### Prepared provider tests — not yet run

1. Use a dedicated Stripe sandbox with no production or unrelated webhook destinations. Authenticate the prepared Stripe CLI privately using a private home and select that sandbox; use its test secret key only. Keep the existing production endpoint and signing secret untouched. Add the sandbox key privately as `STRIPE_SECRET_KEY` in the fixture's mode-600 `.env`; never put values in Git or chat.
2. From the fixture directory, run Django with a clean environment, the isolated virtual environment and a private home; substitute the actual local paths:

   ```sh
   env -i HOME=/path/to/private-home PATH=/path/to/venv/bin:/usr/bin:/bin \
     python manage.py runserver 127.0.0.1:8000 --noreload
   ```

   In a separate private terminal, start the sandbox listener using the same private CLI home (no `--live`):

   ```sh
   env -i HOME=/path/to/private-home PATH=/usr/bin:/bin STRIPE_NO_AUTO_UPDATE=1 \
     /path/to/stripe listen --events checkout.session.completed,checkout.session.async_payment_succeeded,checkout.session.async_payment_failed,checkout.session.expired --forward-to http://127.0.0.1:8000/shop/webhook/stripe/
   ```

   Privately add the listener's displayed signing secret to the fixture's `.env` as `STRIPE_WEBHOOK_SECRET`, then restart Django before testing. Create a checkout through the fixture with a Stripe test card, then verify the local order, reservation and stock. With SMTP still pointed to localhost port 9, confirmation delivery should fail locally rather than send email. Resend that **sandbox event** only to the CLI's local listener using `stripe events resend EVENT_ID` without `--live` or `--webhook-endpoint`; verify it does not create another order or decrement stock again. Test expiry with a separate unpaid fixture checkout and verify stock release. The app creates card-only sessions; generic `stripe trigger` events do not establish that a matching local snapshot exists and are not an end-to-end delayed-payment test.
3. Only after explicit authorization to send, privately configure `EMAIL_HOST=smtp.resend.com`, `EMAIL_PORT=2587`, `EMAIL_HOST_USER=resend`, `EMAIL_HOST_PASSWORD` with a sending-only Resend key, and a verified `DEFAULT_FROM_EMAIL`. Use only an explicitly approved test mailbox and synthetic fixture accounts/orders. Test registration verification, password reset and a new sandbox checkout confirmation; confirm provider acceptance **and** inbox delivery, and verify links target the isolated site. Resend's simulated addresses test provider events but do not establish delivery to the mailbox. Restore the blocked SMTP setting afterward.

At preparation time the CLI login, sandbox credentials, verified sender and authorized mailbox still needed private operator configuration, and neither provider integration had been tested. See the later sandbox results below. Pending legacy payments, Resend delivery, actual Render behavior and cutover decisions remain unverified. Provider references: [Stripe CLI listener](https://docs.stripe.com/cli/listen), [event resend](https://docs.stripe.com/cli/events/resend), [Stripe test cards](https://docs.stripe.com/testing), [Resend SMTP](https://resend.com/docs/send-with-smtp), and [Resend test addresses](https://resend.com/docs/dashboard/emails/send-test-emails).

### 2026-12-21: Stripe sandbox checkout integration

The operator privately authenticated Stripe CLI 1.57.0 and selected the existing Piffy sandbox. Before testing, read-only Stripe requests confirmed that both the fixture key and CLI were in test mode and matched the same sandbox. The sandbox webhook-endpoint API returned no configured endpoints, and the operator reported no destinations in the dashboard. No live-mode Stripe API or production database was accessed.

The local release fixture used a fresh SQLite database, loopback-only Django server, a sandbox-only CLI listener forwarding to the existing singular webhook path, blocked SMTP at `127.0.0.1:9`, and synthetic customer, address, product and test-card details. An isolated Chromium 161 browser blocked non-Stripe external hosts. No actual email was sent.

| Check | Observed result |
|---|---|
| Checkout and reservation | A synthetic £1.00 product started with stock 3. Creating one sandbox checkout reduced available stock to 2, created one open reservation line and created no order. |
| Payment, webhook and order | Stripe reported the test Checkout Session complete and paid; `checkout.session.completed` reached the local listener and received HTTP 200. One paid £1.00 order and its purchase-time item snapshot persisted. The reservation settled and its line was removed; stock remained 2. |
| Cart and confirmation | The persisted guest cart was cleared by the webhook before any success-page request. The subsequent local confirmation displayed the order and the browser cart was empty. |
| Duplicate delivery | Resending that same sandbox event to the CLI's local listener received a second HTTP 200. The order, item, stock, reservation, email status and stored guest cart remained unchanged. |
| Email isolation | The intentional SMTP connection failure left confirmation email status `failed`; no external email service was contacted. |

These are real Stripe **sandbox** results, not a live payment or Render deployment test. The listener is not the deployed webhook, and the fixture does not establish PostgreSQL concurrency behavior, asynchronous-payment or expiry handling, Resend delivery, or production configuration. The operator reported no pending payments in either account's transaction list; Checkout Session and existing-order matching remain unverified and must be reviewed before cutover. No production service was modified, and nothing was pushed or deployed.

### 2026-12-21: isolated Resend integration

The existing synthetic SQLite fixture used a private HTTPS forwarding endpoint and a recipient guard restricted to the operator-approved test inbox. One registration message was accepted by Resend SMTP and received by the operator. Following its link initially encountered a CSRF origin error; after adjusting the isolated fixture's forwarding configuration, the same link completed verification and account creation. A subsequent stale-CSRF login error was resolved by reloading the login form, and the operator confirmed successful login. The fixture database contained one verified account and no pending registration. No registration email was resent.

One password-reset message was accepted by SMTP, but its receipt, link use and reset completion were not confirmed before interruption. A later account login invalidated that reset link. On resumption, one fresh reset request redirected successfully and SMTP accepted one message. The operator confirmed receiving it, following the link, changing the test password and logging in successfully. The Stripe sandbox order above was created with SMTP blocked; its failed email is not evidence of Resend order-confirmation delivery. A new sandbox order-confirmation email test was outstanding at this point; see the later result below.

### 2026-12-27: isolated sandbox order confirmation

The existing synthetic SQLite fixture and private Stripe listener were restored. Read-only Stripe checks confirmed that the fixture's test key and CLI used the same sandbox and that the sandbox had no configured webhook endpoints. The fixture used a private forwarded port and restricted outgoing email to the operator-approved inbox. An initial cart request failed CSRF origin checking because the browser submitted from a localhost preview; a temporary fixture-only trusted-origin setting allowed that preview while keeping CSRF protection enabled.

The operator completed one new sandbox checkout for one synthetic £1.00 item. The `checkout.session.completed` event reached the local listener and received HTTP 200. The fixture recorded a paid £1.00 order, paid reservation and cleared cart. Resend SMTP accepted one confirmation for the approved inbox, and the fixture recorded the email as sent. The operator confirmed receiving it and that its order details were correct. Provider delivery-event records were not independently checked. No live payment or production service was used.

### 2026-12-27: read-only legacy payment review

The retained backup matched the checksum recorded above and was restored into a disposable PostgreSQL instance without network access. The backup directory was labelled 21 December 2026 10:32 UTC; it is not evidence of changes after that snapshot. The restored pre-migration database contained four paid orders totalling £17.50. All four had distinct live-mode Checkout Session IDs and distinct payment-intent IDs; neither identifier was missing or duplicated among those orders.

The operator compared the four live payments privately with the restored orders and confirmed matching payment-intent IDs, Checkout Session IDs and payment details, with no reported mismatches, refunds or disputes. The operator's checkout dashboard view showed four succeeded and two expired sessions, no open sessions, and no complete sessions with another status. The operator also reported no pending or processing transactions. The checkout view's coverage of every possible live integration or session was not independently established, and the screenshot's expired status alone does not establish payment status.

Read-only sandbox API listing found five historical succeeded payment intents before the backup's labelled time; each matched exactly one complete, paid sandbox Checkout Session by payment-intent ID, amount and currency. None of those five payment intents or sessions matched an order in the restored backup. Their test-mode identifiers differ from the four live-mode order identifiers, and the operator identified the payments as historical test purchases; do not create production orders for them. The sandbox also had two later succeeded integration-test payments, five expired unpaid sessions and no open or complete-unpaid sessions or processing payment intents at the time of review.

The reviewer did not directly query the live Stripe API or access the production database or configuration; live dashboard checks were performed by the operator. No event was replayed, and no order, refund or reconciliation was created. Before cutover, recheck live sessions and payments using a complete all-status view and compare any activity after the backup with a current approved read-only copy. Investigate any unmatched paid, processing, duplicate or uncertain record individually before taking separately approved action. The prior staging, actual Render deployment and production-configuration checks remain unverified; this review alone does not establish deployment readiness.

### 2026-12-27: deployment readiness review

The operator reported no live Stripe transactions since 21 December and no open sessions in the dashboard checkout view; that view's coverage of all integrations remains unverified. A fresh Render export labelled 27 December 10:25 UTC passed gzip verification and restored successfully alongside the earlier export in network-isolated PostgreSQL. No trusted external checksum was supplied. The fresh copy retained the same four paid orders and their existing column values and had no checkout snapshots or reservation lines. Comparing shared columns across both copies found six added contact messages and timestamp-only changes to 12 products; the remaining row changes were migration-related permissions and content types. The fresh copy also contained the nine shop and accounts migrations absent from the older backup. All locally present `accounts`, `shop` and `pages` migration files had matching records in the fresh copy. The fresh backup is a snapshot, not proof of later production state.

The Render dashboard showed commit `401f90a` live with automatic deployment off; the subsequent local commits change only `TESTING.md`. Dashboard settings showed the build uses `build.sh`, the pre-deploy command runs `migrate --noinput`, and the start command runs Gunicorn. The operator privately confirmed the intended database host and name, presence of the Django secret and live Stripe settings, matching webhook signing secrets, Resend settings and verified sender domain, HTTPS settings, and Cloudinary configuration. Saved dashboard settings and sandbox tests do not independently establish the running service's provider behavior.

The active live Stripe destination uses the supported singular webhook path but was subscribed only to `checkout.session.completed`; the expiry and asynchronous success and failure events were not subscribed. No reconciliation cron job was visible in the Render service list reviewed by the operator; another scheduler was not ruled out. Both gaps require an approved operational decision: expiry events and monitored reconciliation protect against stranded reservations, while asynchronous events cover supported delayed-payment outcomes. No destination, scheduler, production data or application setting was changed.

Later on 27 December, the operator reported updating that existing live destination to subscribe to all four checkout session events, without changing its URL or signing secret. This update was not independently inspected or tested; no event was replayed.

Render showed a rollback option for the previous `f56fb18` deploy, which contains the same application code as `401f90a`. A rollback restores a prior service artifact and selected configuration, not the database; the configured pre-deploy migration command may run again. Database recovery, post-backup writes, credentials and pending checkouts need a separately approved recovery plan. Do not treat rollback as an automatic reversal of migrations or payments.

### 2026-12-27: isolated checkout reconciliation

The deployed revision `401f90a` and the local test fixture have identical reconciliation command, reservation, checkout-processing, model, settings and dependency files. Tests used Python 3.12.3, a private copy of the synthetic SQLite fixture, a Stripe test key, and Django's file-based email backend. The test key and Stripe CLI identified the same sandbox; its webhook endpoint list was empty. No SMTP email was sent. The original fixture database and production were not changed.

- A previously paid £1 sandbox session was retrieved from Stripe after reconstructing its unreconciled reservation state in the database copy. The command created one order and one locally captured confirmation, marked the reservation paid and retained the correct stock level. A second run made no further database changes or email.
- A new synthetic sandbox checkout reserved the remaining item. An injected Stripe connection error caused reconciliation to report failure while retaining the open reservation and reserved stock. This was a simulated API failure, not a real Stripe outage.
- The new sandbox session was explicitly expired through Stripe. Reconciliation released the reserved item without creating an order or email; a subsequent run did not release it again.
- `--list` reported the unresolved reservation, produced no email and left the copied database's logical dump unchanged. Inspection of its early-return branch confirms it makes no Stripe request.

These are isolated SQLite and sandbox results, not a PostgreSQL concurrency test, real mail-delivery test, or production cron run. The paid test reconstructed a failure state rather than taking a new payment. File-backend `sent` status does not demonstrate Resend delivery. A successful cron exit alone also does not prove that every reservation or confirmation has been resolved: complete-but-unpaid sessions can remain open, and email failures or stuck `sending` states need separate review. Creating reservations older than 20 hours require manual Stripe review. At the conclusion of these isolated tests, no Render job had been created or scheduled, and no production data, live payment or deployment had been changed.

</details>

<details>
<summary>6. Deployment and data integrity</summary>

### 2026-12-30: Final deployment preparation

The full isolated SQLite suite ran **414 tests: 405 passed and nine PostgreSQL row-locking tests skipped**. Django system and migration consistency checks passed. A production-style configuration check and isolated WhiteNoise manifest collection passed with test credentials and SQLite; these do not verify Render's actual environment or database.

The build media optimizer previously overwrote existing optimization targets. Its [regression test](scripts/test-optimize-media.js) now verifies that existing image, SVG and video targets are preserved while missing targets can be created. An isolated run against a copy of the current media preserved all 236 original image and video files and reported no optimization warnings. Live migration status is unknown: the build runs `migrate` and create-only `seed_shop`, and older pending data migrations can modify existing catalogue records. Confirm the production migration plan and backup before deployment.

### 2026-12-28: product description preservation

The configured build invokes `seed_shop`, whose update defaults included `description` for existing catalogue products. Seven of the 12 bundled entries have an empty description. With isolated SQLite and `RENDER` set, a synthetic staff description on an existing product was replaced by the empty seed value. The new focused tests initially produced **one failure and one pass**.

The prior update also reset titles, prices, category assignments, featured and active status; it left existing stock and variants alone, skipped existing images on Render, and could replace placeholder galleries elsewhere. Its automatic retirement step could deactivate or delete existing products, with cascading image and variant deletion. A renamed category could also cause a duplicate-slug error. Before the create-only change, the new tests reported three errors across two tests: two preservation subcases encountered a deleted product, and category reuse hit a duplicate slug; the new-product test passed.

The corrected seeder creates missing products and their initial data and images only. It leaves existing products, including inactive and formerly retired items, and their descriptions, titles, prices, categories, flags, stock, variants and images unchanged on repeated local and Render-style runs. A renamed category is reused, and an image initialization failure rolls back the new product so it can be retried. Catalogue edits are explicit through staff management. Identity is by slug; changing a seeded product's slug can cause the original seed slug to be created again.

The focused description, seeding and media suite passed **34/34** tests on SQLite, including in an isolated staged snapshot without unrelated worktree edits. The same suite plus the row-lock concurrency test passed **35/35** on a disposable local PostgreSQL 18 database. The full isolated SQLite suite ran **287 tests: 281 passed and six PostgreSQL-only tests skipped**; logged mocked checkout errors were expected. Production was not tested. The user reports that all 12 descriptions were recovered to a CSV; it was not read or imported.

The build also runs migrations before seeding. Previously unapplied historical data migrations can modify catalogue records independently of this fix, so review migration status before deployment. This change cannot restore overwritten text; do not restore an entire production database over newer orders or other records. No deployment or production data change was performed.

### Task 003A phase 3: dry-run result (2026-12-14)

The command was run locally with `config.test_settings`, the existing SHA-256 inventory, repository media and an explicitly selected read-only SQLite file. The local configuration's SQLite path was checked against that file without displaying its URL. The command rehashed candidate files, verified canonical image decoding, inspected Git tracking, searched database text values and scanned literal filenames/public IDs in tracked and non-ignored application source files. It did **not** access Cloudinary or delete existing media.

| Measure | Result |
|---|---:|
| Current regular media files | 49,372 |
| Current logical size | 10,372,924,217 bytes (9.661 GiB) |
| SHA-256-matching, unreferenced candidates | 42,840 |
| Estimated logical space recovery | 9,213,643,321 bytes (8.581 GiB) |
| Expected remaining files if all candidates are approved and removed | 6,532 |
| Protected files | 80; all Git-tracked, including 55 with SQLite references and 79 with literal application references (categories overlap) |
| Ambiguous / manual review | 6,452: 6,451 filenames outside the strict suffix pattern and one invalid image |

The complete JSON manifest was supplied as a session artifact, not committed. Its SHA-256 is `1cafe68fd84c718bbf3040e6a72fe540616f3e7b5bc811fb8caf35954dfa7cb0`. It contains each candidate, its canonical file, hash and file identities, plus the protected and ambiguous lists. File counts, file identities, SQLite signature and literal-reference results were checked again after the report was generated. **This report is not approval to delete.**

The scan checks literal references in selected application text files and the selected local SQLite database. It cannot prove the absence of dynamically constructed references, references in ignored files, other databases or external services. Those require manual review before approval. The command only considers strict seven-character alphanumeric suffix chains paired with a Git-tracked canonical file of identical content; it does not delete based on underscores alone. The older `scripts/prune_product_media_duplicates.py` is disabled because it deleted solely by filename.

Baseline: **56/56 passed** in 50.979 s. The first eight new tests produced eight errors because the command did not yet exist; later focused tests exposed two extensionless-reference failures, unsafe legacy deletion, a report-path symlink failure and missing backup confirmation. Test commits: [`8c24376`](https://github.com/kimpiffy/piffyart/commit/8c24376), [`3a4efd6`](https://github.com/kimpiffy/piffyart/commit/3a4efd6), [`53ea950`](https://github.com/kimpiffy/piffyart/commit/53ea950), [`700b9cb`](https://github.com/kimpiffy/piffyart/commit/700b9cb), [`e95f51d`](https://github.com/kimpiffy/piffyart/commit/e95f51d), [`3f2676b`](https://github.com/kimpiffy/piffyart/commit/3f2676b). After implementation [`ed2eca4`](https://github.com/kimpiffy/piffyart/commit/ed2eca4), **14/14 focused tests passed** in 0.474 s and **70/70 full-suite tests passed** under branch coverage in 45.927 s. Django system checks passed.

Coverage.py 7.6.1 measured **1,072/1,616 statements (66.3%)**, **341/601 branches (56.7%)** and **63.7% combined**. Test settings isolate the database and storage; coverage excludes migrations and subprocess execution.

#### Recreating a local dry run

Use the isolated settings and explicit local paths. The optional inventory must be the earlier JSON inventory for the same media root. Output must be a new file outside media:

```bash
python manage.py audit_local_media --settings=config.test_settings \
  --project-root "$PWD" --media-root "$PWD/media" \
  --database-path "$PWD/db.sqlite3" \
  --inventory /path/to/previous-media-inventory.json \
  --output /path/outside/media/dry-run-manifest.json
```

Applying a manifest is a separate operation requiring its exact SHA-256 and explicit backup and quiescence confirmations. Before considering it, independently verify the current database, other references, canonical assets, backups and the complete list; obtain explicit approval. The confirmations are operator attestations, not automated proof. The command rechecks the full plan and hashes, but cannot make filesystem deletion atomic or prevent concurrent writers; an I/O failure during an approved apply can leave a partial result. Stop writers and retain a tested backup. No apply had been performed at the time of this dry run.

### Task 003A phase 3: approved local cleanup (2026-12-14)

After explicit approval, the existing manifest was revalidated against current candidate hashes, tracked and decodable canonical images, the original inventory, the local SQLite database and application references. A case-insensitive binary/text scan of repository files outside Git metadata and media, including ignored files, found no candidate first-suffix prefixes. A SQLite magic-header scan of 11,067 regular repository files outside Git metadata and media found only the selected application database. Three SQLite coverage databases in this session were also checked; none contained candidate prefixes. These checks do not prove the absence of dynamically constructed references, references hidden in compressed data, databases elsewhere or external references.

A content-addressed backup contains all 42,840 candidate paths and 65 verified content objects. The compressed archive is 38,702,550 bytes, SHA-256 `1dc36addef4465babe97835ae7360e1941766ae4d75323d2fb854e19553aba45`. All objects and the embedded manifest were verified; three distinct objects were restored in a temporary directory and checked for content, mode and modification time. The archive and `restore-local-media-backup.py` are session artifacts; a verified second archive copy is on the separate `/tmp` volume. Session storage and `/tmp` are not durable backups: copy the archive and restore script to durable independent storage before either expires. Restore into a new empty directory and review before copying any file back into media.

The approved command then deleted **42,840** files. Post-cleanup enumeration found **6,532** remaining files, occupying **1,159,280,896 logical bytes**, a reduction of **9,213,643,321 bytes (8.581 GiB)**. All 80 protected and 6,452 manual-review files were present with their original inventory device, inode, size and modification time; all Git-tracked media paths remained present. All 55 local Django `FileField` references resolved to existing files. No database records, Cloudinary assets or production data were changed.

After cleanup, `.venv/bin/python manage.py test --settings=config.test_settings --noinput` passed **70/70 tests** in 51.871 s; Django system checks passed. The previous branch-coverage result above was not remeasured for this cleanup.

#### Additional approved suffix cleanup

The user subsequently approved removing the remaining suffix-pattern duplicates. The original manual-review list was narrowed to files with a tracked canonical image, identical current SHA-256 content and unchanged inventory identity; ignored project files and four available SQLite databases were searched again for candidate references. A 2,134,489-byte content-addressed backup contains all 6,451 paths and 10 verified content objects, with SHA-256 `6d3e6339e5d8132b68a25bc826fa91c72226180d32ca078db8ec973f23fb000c`. A sample of every object was restored and checked. Both the session backup and restore script should be copied to durable independent storage; the second `/tmp` backup is temporary.

After revalidation, **6,451** files totaling **1,111,666,702 logical bytes** were removed. All 80 protected files and the one previously invalid image remained; all 55 local `FileField` references resolved. The full isolated suite passed **70/70 tests** in 49.820 s. The user then reported deleting the one remaining invalid image manually. A subsequent inventory found **80 files**, all protected and Git-tracked, totaling **47,548,658 bytes**. The local database identity was unchanged.

#### Final duplicate-prevention verification (2026-12-14)

The local media directory contained **80 files / 47,548,658 bytes** before and after the full isolated test suite and the practical checks below. Filenames, sizes and SHA-256 hashes were unchanged. The complete suite passed **70/70 tests** in 39.095 s; Django system checks passed.

A fresh temporary SQLite database and separate temporary filesystem media root started with zero files. Fresh migrations produced **55 files / 35,842,991 bytes**, matching canonical sources and 55 unique referenced image paths, with no missing or unreferenced files. Repeating migrations and running `seed_shop` three times each left exactly the same filenames and hashes.

In that same isolated database, three cycles across all 13 products performed 39 direct product saves, 165 existing image-record saves and 39 CSRF-protected product edit POSTs, without uploading images. Every edit was confirmed saved; image references and the 55-file media snapshot remained unchanged after each cycle. This verifies local filesystem behavior only; production and Cloudinary were not accessed.

### Task 003B: dependency security upgrades (2026-12-14)

The original `pip-audit -r requirements.txt` reported **143 advisory records across eight packages**, including duplicate records and overlapping identifiers. The audit found vulnerabilities including Django multipart denial of service (CVE-2026-33033), Pillow image parsing flaws (including CVE-2026-25990), urllib3 decompression denial of service (CVE-2025-66418), sqlparse denial of service (CVE-2026-71491), idna denial of service (CVE-2026-45409), python-dotenv symlink handling (CVE-2026-28684), requests temporary-file handling (CVE-2026-25645), and certifi's compromised-CA trust issue (GHSA-6q48-6c7w-9gw2). Applicability to a specific deployed request path was not established.

| Dependency | Original | Updated |
|---|---:|---:|
| Django | 4.2.26 | 5.2.20 |
| Pillow | 11.3.0 | 13.0.0 |
| certifi | 2025.11.12 | 2026.11.20 |
| idna | 3.11 | 3.22 |
| requests | 2.32.5 | 2.34.2 |
| urllib3 | 2.5.0 | 2.8.0 |
| python-dotenv | 1.2.1 | 1.2.4 |
| sqlparse | 0.5.3 | 0.6.1 |

Baseline: **70/70 passed** in 42.082 s on Python 3.12.3 with Django 4.2.26. Three product regression tests were added in [`1a4e28b`](https://github.com/kimpiffy/piffyart/commit/1a4e28b): the retirement and image-swap tests failed before [`2b785d1`](https://github.com/kimpiffy/piffyart/commit/2b785d1), while the single-image fallback passed. The focused product suite then passed **10/10**. The earlier approval of cascading order-item deletion was superseded by the order-protection work below; no production database was touched.

With Django 5.2.20 ([`aa6f846`](https://github.com/kimpiffy/piffyart/commit/aa6f846)), the complete **73/73** suite passed in 40.315 s with warnings enabled. No Django or Python `DeprecationWarning` was emitted; the temporary test directory produced a `ResourceWarning` during automatic cleanup. No upgrade-specific compatibility defect was observed. Pillow ([`dc87aa9`](https://github.com/kimpiffy/piffyart/commit/dc87aa9)) passed **23/23** media regressions; the HTTP/TLS group ([`8a08918`](https://github.com/kimpiffy/piffyart/commit/8a08918)) passed **13/13** integration/media regressions; and the SQL/dotenv group ([`3ce9296`](https://github.com/kimpiffy/piffyart/commit/3ce9296)) passed **18/18** configuration/media regressions.

Final validation used Python 3.12.3 in an isolated virtual environment and then the project virtual environment. The full suite passed **73/73** under branch coverage in 46.204 s, and **73/73** again in the project environment in 42.061 s. Coverage measured **1,072/1,616 statements (66.3%)**, **341/601 branches (56.7%)** and **63.7% combined**; migrations and subprocesses are excluded. Both environments passed `pip check`; the final `pip-audit -r requirements.txt` checked 25 resolved packages and reported **no known vulnerabilities**, with none skipped.

After resuming the interrupted task, the project virtual environment again passed **73/73** tests under branch coverage in 52.031 s, with **63.7% combined coverage**. `pip check` again reported no broken requirements, and a fresh `pip-audit -r requirements.txt` reported no known vulnerabilities.

Fresh migrations in a temporary SQLite database and media root produced **12 products and 52 canonical referenced files**; three seed runs and a repeated migration left filenames and SHA-256 hashes unchanged. Three further cycles performed **36 product saves, 156 image-record saves and 36 CSRF-protected edit POSTs** without changing the 52-file media snapshot or image references. The real local media remained **80 files / 47,548,658 bytes**, with names and hashes unchanged. Production-style WhiteNoise manifest collection copied **438** static files and post-processed **852** into a temporary directory.

Production-style `check --deploy` passed using synthetic settings. The configured Cloudinary storage backend loaded and a mocked upload/reuse check passed without network calls; live Cloudinary remains unverified. A user-provided Render build log states Python **3.13.4**, supported by Django 5.2 and Pillow 13, but the upgraded packages were not run on Render or Python 3.13 during this task. Pillow 13 requires Python 3.11 or newer. Django 4.2 is no longer supported. The configuration then referred to PostgreSQL 14; the subsequent owner confirmation is recorded below. PostgreSQL and production data were not changed.

### Task 003C: Render database version (2026-12-14)

The site owner manually confirmed that the live Render database runs **PostgreSQL 18**. The Blueprint was updated to use Render's documented `postgresMajorVersion: "18"` field instead of the obsolete `version: "14"` reference. This records the owner's confirmation; no independent database query, production change or deployment was performed. Render documents the major version as immutable after database creation. A staging PostgreSQL migration and read/write test remains TODO.

Local YAML parsing confirmed the new major-version field. Validation against Render's published schema still failed on pre-existing Blueprint fields: the database `engine` property and the web service's `env` declaration. The previous Blueprint also failed on those fields and the old `version` property. No Blueprint sync was attempted; those unrelated fields need separate review before relying on schema validation.

### Task 003B: pre-deployment order protection (2026-12-14)

Before the fix, `seed_shop` deleted every product in `RETIRED_PRODUCT_SLUGS`, and the `OrderItem.product` cascade deleted its order items. The Render build executes `migrate` then `seed_shop`, so a deployment of that code would invoke the seed deletion. Historical migration `0008` also deleted its old placeholder products and their order items if that migration was pending. The actual Render migration state and order data were not inspected; the owner reports that the Mudra postcard was never purchased.

The test-first commit [`ba25c7d`](https://github.com/kimpiffy/piffyart/commit/ba25c7d) was run against the original code: the unsold postcard test passed, while the seed and historical-migration tests each lost an order item, direct deletion did not raise `ProtectedError`, and a stale guest cart proceeded to mocked checkout. The fix [`dc5f077`](https://github.com/kimpiffy/piffyart/commit/dc5f077) protects purchased products, retains them as inactive during retirement, and blocks protected product/category deletions with a visible message. It also excludes inactive products from public listing, detail, sitemap, new carts and checkout. An edited historical migration preserves ordered placeholders before the new migration retires them.

The final isolated Python 3.12.3 / SQLite suite passed **79/79** tests in 41.316 s. Tests cover unsold deletion, repeated retirement with order/item/product references intact, direct and management deletion protection, stale guest and member carts, and successful mocked checkout for active products. A separate temporary SQLite database was migrated from shop `0007` through `0022` with both a purchased and an unsold historical placeholder; the order item and inactive purchased product survived, while the unsold placeholder was removed. Fresh migrations and repeated seeding are also covered by the suite. `makemigrations --check --dry-run` reported no changes.

Coverage was **1,144/1,638 statements (69.8%)**, **367/605 branches (60.7%)**, and **67.4% combined**. Migrations and subprocesses are excluded from the coverage measurement. No production database, orders, Cloudinary assets or deployment were changed. Previously lost order items cannot be reconstructed by this fix; existing order items do not store immutable purchase-time title or price snapshots.

### 2026-12-21: backup restore and deployment rehearsal

The uploaded production backup was tested locally against revision `f56fb1841dc4c218139c40a574cb4801e11b423c`. The 21,216-byte `PIFFYSTUDIODB.dir.tar.gz` passed `gzip -t` and tar listing; its SHA-256 was `8331258bd826f6f2decd1432a2e2f44694219644b5549427826e98b521071ee3`. The directory-format dump's table of contents was readable, and two independent restores completed with `pg_restore --exit-on-error --no-owner --no-acl`. No independently supplied checksum was available, so this does not authenticate the original or prove upload identity.

Both restores used a disposable PostgreSQL 18.7 container on an internal Docker network, with no published port; the local application connected using TLS. The application snapshots contained the tracked release files and isolated filesystem media, synthetic settings, and no production service credentials. The backup had migrations through the `shop.0022` branches and no `accounts` migrations. On both copies, migrations through `shop.0029` and `accounts.0002` succeeded. On the first copy, original order and order-item columns and existing product stock were unchanged by migration and seeding. Some legacy order-item title and price snapshots remain unavailable.

On the first copy, the build steps were run in order, with observations inserted around seeding. Three `seed_shop` runs each created no products and refreshed 12. Product fields other than `updated_at`, category and image rows, existing stock, orders, and order items remained unchanged; media filenames and hashes matched across the three runs. All 12 product timestamps changed on the third run. The backup did not exercise preservation of retired products with orders or reservations. Static collection copied 445 files and post-processed 863.

On the second copy, the unmodified `./build.sh` completed, including migration, seeding and static collection. The substantive product, category, image, order, item and variant data matched the first copy, excluding product `updated_at`; checkout-snapshot and reservation-line counts and isolated media hashes also matched. `manage.py check` reported no issues, `makemigrations --check --dry-run` found no changes, and no `shop` or `accounts` migrations remained pending.

**Limits:** npm and pip ran offline using copies of existing local dependencies, not fresh dependency provisioning; npm warned about install-script approvals. This was not a Render build or deployment, and Cloudinary, SMTP, Stripe and real HTTP traffic were not tested. The restored schema predated checkout snapshots, so their absence after migration does **not** establish that no Stripe payments are pending. Reconcile outstanding payments separately before release, verify provider integrations and the actual build environment, and compare the backup checksum with a trusted source if available. No production service or database was modified, and nothing was pushed or deployed.

### 2026-12-27: production reservation listing

The operator reported running `python manage.py reconcile_checkouts --list` in the live Render web service shell. It produced no output and exited with code 0; this result was not independently observed. The command at the previously identified deployed revision `401f90a` prints every snapshot with reservation status exactly `creating` or `open` and returns without contacting Stripe or modifying reservations. Assuming the shell used the intended production database and revision, the result indicates there were no such snapshots at the time of the query.

This is a point-in-time database check, not a Stripe session or payment audit. It does not cover legacy checkouts without snapshots, other reservation statuses, payment or order discrepancies, or failed or stuck confirmation emails; new reservations may appear immediately afterwards. The listing itself does not establish that a scheduled reconciliation job exists or that a production reconciliation has run.

### 2026-12-27: production reconciliation cron build and scheduled run

The operator reported that the production reconciliation cron build succeeded and that Render showed the first scheduled run completed successfully on 27 December 2026 at 11:45 GMT (UTC), with a duration of 51 seconds. The operator also reported that Render confirmed revision `401f90a` and a 15-minute schedule. The build and run logs and effective job configuration were not independently inspected.

Successful command execution does not verify individual payment reconciliation outcomes, resolve every reservation, or establish confirmation email delivery. Continue to review run logs, unresolved reservations and failed or stuck confirmation emails separately.

</details>

<details>
<summary>Original isolated settings and coverage instructions</summary>

### Dedicated isolated test configuration

Install the development dependencies once from the repository root:

```bash
python -m pip install -r requirements-dev.txt
```

Run the complete suite with:

```bash
python manage.py test --settings=config.test_settings
```

`config.test_settings` prevents base settings from reading `.env` or `.env.local` by setting `RENDER` during base-settings import, then removes it before the tests start so `seed_shop` follows local behavior. It forces an in-memory SQLite database, temporary media and static roots, filesystem media storage, Django's in-memory email backend and blank Stripe, Cloudinary, OpenAI and SMTP credentials. Its temporary directories are removed when the process exits. It also enables `DEBUG` and disables HTTPS-only redirects/cookies strictly for the test client; production settings are unchanged. These settings prevent the application's configured Stripe, Cloudinary, OpenAI and SMTP integrations from reaching their external services during this suite.

The static root is created within the temporary test directory, avoiding the previous WhiteNoise warning about a missing `staticfiles/` directory.

### Measuring code coverage

The report uses branch measurement. Coverage is configured in `.coveragerc` for the Django project packages; test modules, migrations, test settings, ASGI/WSGI entry points and `manage.py` are excluded. After installing `requirements-dev.txt`, run:

```bash
python -m coverage run --rcfile=.coveragerc manage.py test --settings=config.test_settings
python -m coverage report --rcfile=.coveragerc
```

The first command replaces the current coverage data with a fresh test run; the second prints the measured report. The Task 001 baseline was **56.0% statement coverage, 41.4% branch coverage, and 52.4% combined coverage** across 1,330 statements and 432 branches. After Task 002, coverage was **56.1% statement, 41.3% branch, and 52.4% combined** across 1,338 statements and 438 branches. Task 003 measured **62.3% statement, 49.5% branch, and 58.9% combined**; Task 003A phase 2 measured **62.4% statement, 49.9% branch, and 59.2% combined**, each across 1,352 statements and 477 branches. Subprocess execution is not included. Code coverage is not a measure of the percentage of functionality tested.

</details>
