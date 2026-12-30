# Piffy.art remaining views: capture and responsive review

**Historical report:** This records an isolated review of the revision and date below. Its findings may since have changed; it is not the forthcoming final screenshot audit.

## Scope and method

- Application revision: `9a8b7ccf7ab9a0f8463b079553e292e4026fc682`; review date: 28 December 2026.
- Playwright Chromium, desktop **1440 × 900** and mobile **390 × 844**, device scale factor 1. Captures are viewport images, not full-page composites; `-scrolled-` files show additional positions.
- 134 PNGs were captured: 65 desktop and 69 mobile. Their historical location was `remaining-captures/<area>/<device>/`; that collection is not present in the repository. Scrolled states were included only where useful or where the page exceeded the viewport.
- Audited root and app URL configurations, Django views/forms/templates/admin registrations, site JavaScript, and existing tests. The repository has Django tests but no checked-in Playwright, Selenium, or other browser test suite was found. Standard Django admin generates many model-specific variations of the same interface; representative pages and the registered model lists are captured, not every possible filter, validation message, or record.
- Used an isolated SQLite database with migrations and fictional users, messages, newsletter subscribers, orders, stock and shipping details. Existing migration-provided catalogue entries and repository media were used for visual context. No application or production database was used or changed. Email used Django's in-memory backend; no real messages were sent. The server used `DEBUG=False`, test-only settings and a local-only static/media route. No application code was changed.
- Third-party requests were blocked. Exact public Bootstrap, Font Awesome and PDF.js assets were cached locally for visual fidelity. This does not exercise live CDN availability or external services.

## Views already covered

The following user-supplied completed views were not recaptured as ordinary baseline screenshots:

- Homepage; About/biography modal; art portfolio, project modal and project details; digital portfolio and project modal; community portfolio, project modal and project details.
- Shop catalogue; standard and variant product details; populated and empty carts.
- Customer login and registration; registration email confirmation and password creation; successful email verification; password-reset request, email confirmation, choose-new-password and password-changed confirmation.
- Customer accounts with populated and empty order history, and customer order details.

Existing repository wireframes also include Stripe checkout and successful checkout confirmation. The request explicitly asks for fresh captures of those two, but a genuine test transaction could not be performed; see limitations below. A few new state screenshots necessarily show an already-covered page underneath a message or dialog.

## Newly captured and additional overlooked interfaces

The names below are filename stems. Each has desktop and mobile captures unless stated otherwise. The `-scrolled` variants are complementary positions, not separate pages.

### Main site

| Interface | Capture stem / behavior |
|---|---|
| Contact form and footer | `contact`; includes `contact-scrolled`. |
| Empty/invalid form | `contact-validation-errors`. |
| “Other” missing required detail | `contact-other-validation`; the server error and input are hidden after rerender, as described below. |
| Newsletter subscription | `newsletter-opt-in` is the contact form checkbox, not a standalone newsletter page. |
| Successful contact and subscription | `contact-newsletter-success`: one shared thank-you modal and banner, not a separate newsletter confirmation. |
| Return enquiry | `return-enquiry`: the same contact form with a prefilled order enquiry. No automated returns/refunds page was found. |
| Expanded primary navigation | `navigation-expanded` and `navigation-work-expanded`. |
| Industry brand-guidelines viewer | `industry-guidelines`; this additional public route is not linked in the primary work menu. The local PDF failed to render; the screenshot records the actual fallback. |

Home and About share `pages/about.html` with different context. The three community project pages and the art project detail use related project-detail templates. The portfolio pages also provide overlays, carousel/media controls and their empty/error states within those existing interfaces, not separate management pages. No privacy policy or terms page was found in the URL or template audit.

### Shop

| Interface | Capture stem / behavior |
|---|---|
| Added-to-cart feedback | `add-to-cart-confirmation`: a message on product details, **not** an add-to-cart modal. |
| Out of stock | `out-of-stock-before-add` and `out-of-stock-error`; submitting the still-enabled button returns an inline error. |
| Product image enlargement | `product-image-enlarged` records the state after clicking; `product-image-expanded-inline-scrolled` shows where the content actually appears because the overlay styling is absent on product detail. It is not a functioning modal in this run. |
| Payment cancelled | `payment-cancelled`, a standalone page. |
| Payment confirmation pending | `payment-confirmation-pending`, the same dialog template as paid confirmation with no verified order. It is not evidence of payment. |
| Checkout configuration error | `checkout-unavailable`: cart feedback after attempting checkout with Stripe unconfigured. Other cart validation, unavailable item, quantity, removal and update messages reuse the cart or product interface. |

No separate failed-payment page was found; Stripe handles payment-entry failures on its hosted page, and the app provides cancellation, pending confirmation and checkout error messages.

### Customer account

| Interface | Capture stem / behavior |
|---|---|
| Invalid/expired registration link | `verification-invalid`. |
| Invalid/expired password-reset link | `password-reset-invalid`. |
| Existing-account email verification | `existing-email-verification-request`, `existing-email-verification-sent`, `existing-email-verification-confirm`, and `existing-email-verification-invalid`. The valid confirmation uses an isolated generated test token; no token is shown in screenshots. |

The generic registration and reset confirmations intentionally share the account shell. Logout is a CSRF-protected POST and redirects to login; no logout confirmation interface is implemented. Staff order history reuses the customer order-history/detail templates. A return enquiry is the prefilled contact form listed above.

### Staff management

| Interface | Capture stem / behavior |
|---|---|
| Staff login and dashboard | `staff-login`, `dashboard`. |
| Product management | `products`, `product-create`, `product-edit`, `product-variant-and-stock-management`; the edit page also contains image upload, reorder/delete and variants. Stock is edited in product/variant forms, not a separate stock page. |
| Variant management | `variant-create`, `variant-edit`; listing and delete controls are embedded in product edit. |
| Category management | `categories`, `category-create`, `category-edit`. |
| Orders | `orders`, `order-detail`; status update is embedded in the detail view. |
| Messages | `messages`, `message-detail`, `message-delete-confirmation`. |
| Newsletter | `newsletter-subscribers`, `newsletter-delete-confirmation`; CSV export is a download, not a page. |
| Django admin | `django-admin-login`, `django-admin-dashboard`, `django-admin-products`, `django-admin-product-edit`, `django-admin-product-delete-confirmation`, `django-admin-product-history`, `django-admin-categories`, `django-admin-product-images`, `django-admin-product-variants`, `django-admin-variant-edit`, `django-admin-users`, and `django-admin-groups`. Django admin offers standard add/change/delete/history variants for the registered product, category, image, variant, user and group models. The admin add product and add variant forms returned 500 in this isolated run (below). |

The custom product delete uses the browser-native `confirm('Delete product?')`; Playwright observed and dismissed it on desktop, but browser-native chrome is not included in page screenshots. Bulk delete similarly uses browser confirm/alert. Custom category and variant delete controls POST immediately and have no dedicated confirmation. The message and subscriber delete-confirmation pages exist for direct GET requests, but their listing/detail delete buttons POST directly, bypassing those GET confirmation pages. No portfolio-content management interface was found.

### System and access

| Interface | Capture stem / behavior |
|---|---|
| Custom 404 | `not-found-404`, with `DEBUG=False`. |
| Authentication required | `authentication-required-redirect`, an ordinary customer login redirect. |
| Non-staff access to message management | `staff-access-denied-403`, plain-text “Staff access required.” |
| Non-staff access to shop management | `staff-shop-access-redirect`, redirects to customer login instead of a custom denial page. |
| CSRF denied | `csrf-forbidden-403`, Django's standard 403 page, generated by a local POST without a CSRF token. |
| Rate limiting | `login-throttled`, generated by repeated fictional failed logins. Verification throttling uses the same template. |
| Server error | `django-server-error-500`, Django's standard 500 page, safely reproduced using isolated Django admin add-product/add-variant routes. No custom 500 template exists. |

`robots.txt`, sitemap, portfolio PDF delivery, creative-prompt JSON, image-reorder JSON, like/cart mutation endpoints, Stripe webhook aliases and newsletter CSV are data/download/action endpoints, not distinct HTML pages. Standard admin change-list filters, bulk actions, confirmation pages and model forms are generated by Django; not every combination was individually captured.

## Findings

### Responsive and interaction defects observed

1. **Mobile management overflow.** At 390 px the measured document widths were 409 px on products, 394 px on product create, 413 px on product edit/variants, 462 px on categories and 536 px on messages. The category and message tables exceed the viewport. See their mobile screenshots. The measurements are document `scrollWidth`, not a comprehensive overflow audit of every nested scroller.
2. **Mobile staff order listing clips actions and overlaps navigation.** `orders-mobile` shows the order table extending past the right edge, with the View action outside the visible viewport and the site logo overlapping the heading. The body hides horizontal overflow on this page, so document `scrollWidth` alone did not reveal the clipping.
3. **Mobile product-list action obstruction.** Playwright's ordinary click on the fictional product's Delete button repeatedly failed because a card body or fixed footer intercepted pointer events after auto-scrolling. This is an observed interaction failure, not proof that every manual scroll position is unusable.
4. **“Other” contact validation becomes invisible**, desktop and mobile: select Other, supply all required fields except “Please specify”, and submit. The server returns the validation error but both the input and error are hidden after rerender (`contact-other-validation`). This blocks understanding and correcting the failure.
5. **Product image enlargement is not a visible overlay.** With two images, clicking changes `aria-hidden` to false, but the overlay computes as `position: static; display: block` and appears below the normal page. The product-detail template does not load the stylesheet containing its overlay rules. With only one image, the carousel script returns before binding the enlargement handler. Captures record both the click state and the actual scrolled position.
6. **Staff navigation links are broken.** On custom management pages, Contact → Messages points to `/accounts/messages/`, which returned 404; the real route is `/accounts/dashboard/messages/`. The adjacent Newsletter link likewise points outside the configured dashboard route. The main staff dashboard links use the correct paths.
7. **Product category filter has no category options.** The product listing displayed only “All Categories” despite seeded categories; its view does not pass categories to that template.
8. **Django admin add product and add variant return 500.** Both reproduced at desktop and mobile with a fictional superuser. A separate local Django test-client traceback identified a missing `stock_at_load` form field while rendering admin fieldsets. Edit forms did load. The default 500 capture contains no traceback or credentials.
9. **Guidelines PDF did not render in this checkout.** PDF.js reported `InvalidPDFException`; the shipped local PDF is 25,202,243 bytes while its linearized header declares 31,314,955 bytes. Chromium's headless iframe fallback was blank. This is evidence about the local asset/environment, not proof of the deployed document's state.
10. **Product detail initially shows the base price alongside a selected priced variant.** The example shows an A4 option at £20.00 while the base price reads £18.00; this can mislead customers about the selected option.
11. **Contact success modal accessibility state.** The visible thank-you modal remains marked `aria-hidden=\"true\"` in the rendered template/script; this was observed in the application markup and is not an accessibility audit.

No fixes were made. Screenshots are visual evidence, not an exhaustive accessibility, browser-compatibility or functional test.

## Uncaptured or limited

- **Stripe hosted checkout and verified paid success:** no explicitly provisioned Stripe test-mode keys or webhook delivery were available. No live credentials were read or used, and no fabricated provider screen or paid response was substituted. Pending, cancelled and configuration-error states are genuine local app responses. To complete: configure an approved isolated Stripe test account and webhook, run test-card checkout at both sizes, wait for the real webhook/order persistence, then capture hosted checkout and confirmed success.
- **Native product/bulk confirmation:** Playwright observed the desktop product confirmation and dismissed it, but a page screenshot cannot capture browser-native dialog chrome. The mobile attempt encountered the pointer interception above. Django admin's HTML delete confirmation is captured separately and is not a substitute for the custom product prompt.
- **Admin product/variant add forms:** the actual routes returned the captured default 500; no working add-form screenshot was invented.
- **Industry document pages:** the viewer interface was captured but its PDF content could not be rendered in this local checkout.
- **Separate privacy, terms, standalone newsletter, stock, portfolio-management, failed-payment, logout-confirmation and automated-return pages:** none were found in the audited application. Do not treat their absence from screenshots as a capture failure.
- **Other unexercised variations:** not every form validation/error message, CRUD action, admin model permission, responsive breakpoint, PDF page, third-party link, email delivery, webhook, or browser/device was tested. Contact and newsletter success was validated locally, not against real email delivery. Responsive observations are limited to Chromium at the two specified viewport sizes and the scrolled states supplied.
