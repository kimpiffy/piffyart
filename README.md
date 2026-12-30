<h1 align="center">Piffy Studio</h1>

<p align="center">
  <img src="static/img/logo.webp" alt="Piffy Studio logo" width="180">
</p>

Piffy Studio is a Django-powered portfolio and creative studio website for Kim Piffy. It brings together art, digital and community work, a contact and newsletter flow, and a product shop. Django provides the server-rendered pages, forms, data models and staff tools; custom CSS and JavaScript provide the site's responsive visual identity and interactive portfolio experiences.

The application includes Stripe Checkout and optional Cloudinary/OpenAI integrations. These require correctly configured credentials and external service testing; their presence in the code does not establish that a live transaction or third-party integration has been verified.

> **Assessment evidence note:** This README describes capabilities found in the repository. It does not claim that every feature, device layout or external integration has passed manual or live testing. See [TESTING.md](TESTING.md) for the current automated test result and evidence gaps, and [BUGLOG.md](BUGLOG.md) for reconstructed development history.

<!-- TODO: Add a current, Piffy Studio screenshot after capturing and approving a representative desktop and mobile view. Do not copy screenshots from another project. -->

### Table of Contents

<details><summary><strong>Project overview</strong></summary>

- Purpose and users
- Project-derived user journeys
- Visual design and accessibility
</details>

<details><summary><strong>Features</strong></summary>

- Shared site shell
- Public pages and portfolio
- Contact and newsletter
- Shop and payments
- Customer accounts
- Staff dashboard
- Creative prompt endpoint
</details>

<details><summary><strong>Technical architecture</strong></summary>

- Django apps
- Data model and relationships
- Static files and media
- External services
- Known issues and current limitations
- Future development
</details>

<details><summary><strong>Development setup</strong></summary>

- Requirements
- Installation
- Environment configuration
- Run locally
- Seed the shop
</details>

<details><summary><strong>Testing and assessment evidence</strong></summary>

- Automated testing
- Manual testing
- TDD, user stories and design evidence
</details>

<details><summary><strong>Deployment</strong></summary>

- Render configuration
- Production considerations
</details>

<details><summary><strong>Credits, licensing and contact</strong></summary></details>

---

## Project overview

### Purpose

The site presents a multidisciplinary creative practice and provides visitors with a direct route to explore work, make contact and browse the shop. Staff-facing Django views support management of shop products, orders, contact messages and newsletter subscriber data.

### Users and project-derived journeys

The following are journeys inferred from the current product and routes. They are **not a recovered, approved user-story specification**.

| User | Project-derived journey |
|---|---|
| Portfolio visitor | Explore About, Art, Digital and Community pages; open project details and view associated media. |
| Potential client or collaborator | Review the studio's work and submit a categorized contact message. |
| Newsletter subscriber | Opt in through the contact form; the address is stored for staff review/export. |
| Shop customer | Browse products, view a product, manage a cart and continue to Stripe Checkout when payment configuration is available. |
| Account customer | Register, sign in, reset a password and review their own account orders. Guest checkout remains available. |
| Staff member | Sign in to manage products and images, view orders and review contact/newsletter records. |

**TODO:** Confirm these journeys with the project owner/assessment brief, then add approved user stories and acceptance criteria.

### Visual design and accessibility

The site uses a custom visual identity, expressive typography, animated/blob-inspired portfolio layouts and responsive CSS. The shared templates include a primary navigation landmark, a main-content region and labelled controls in several interactive views. The source also contains mobile-specific layout and interaction logic.

These are implementation details, not an accessibility or responsive pass result. **TODO:** document the approved wireframes, full colour/typography palette, contrast checks, keyboard/screen-reader review and device/browser evidence in [TESTING.md](TESTING.md).

## Features

### Shared site shell

- Shared base template with page title/SEO metadata, navigation, footer and a loading indicator.
- Navigation links to About, Art, Digital, Community, Shop and Contact.
- Bootstrap 5.3.3 and Font Awesome are loaded by the shared template.
- Django static-file handling and WhiteNoise support production static assets.

### Public pages and portfolio

| Page | Route | Current purpose |
|---|---|---|
| Home | `/` | Studio landing page and animated navigation/intro. |
| About | `/about/` | Studio biography and About-page interactions. |
| Contact | `/contact/` | Contact form and optional newsletter opt-in. |
| Art | `/work/art/` | Art portfolio and project details. |
| Digital | `/work/digital/` | Digital work portfolio and project interactions. |
| Community | `/work/people/` | Community/creative-health work and project details. |

Named routes are maintained in `pages/urls.py` and `portfolio/urls.py`. Community project detail routes are registered at `/community/<slug>/`.

### Contact and newsletter

- Contact data is validated with a Django `ModelForm`; categories include art, web design, community projects, creative facilitation, collaboration and other.
- The form has a honeypot field and requires a further description when “other” is selected.
- Contact messages and newsletter subscribers are stored in the database; an opted-in contact is associated with a subscriber record.
- Staff tools provide message review, read/replied state, notes, deletion, subscriber review, deletion and CSV export.

**Limit:** The code stores and exports newsletter addresses; a third-party newsletter delivery service is not configured in the application flow.

### Shop and payments

- Product listing and product detail pages, category and variant data, product images/galleries and anonymous product likes.
- Cart operations include add, update and remove; the server also supports session-based cart data.
- UK-only Royal Mail Tracked 48 delivery is calculated on the server from product shipping classifications: £3.50, £4.50 or a £5.50 maximum. The basket, Stripe Checkout, order records and confirmation emails include delivery. See [Delivery & Returns](/delivery-returns/) for the policy.
- Stripe Checkout session creation, webhook handling, cancellation and thank-you routes are present. Payment completion requires correct Stripe settings and webhook configuration.
- Verified payment and order persistence trigger one-time clearance of purchased quantities, including later additions protection. Guest database sessions can be cleared without a confirmation visit; other session backends require a subsequent visit. See [TESTING.md](TESTING.md#task-010-checkout-and-order-integrity) for evidence and limitations.
- Signed payment notifications are verified against Stripe before guest or authenticated orders are persisted and a multipart confirmation email is attempted. Email status is visible on the staff order page; see [TESTING.md](TESTING.md#task-009-order-confirmation-email-delivery-2026-12-20).
- Staff-only shop management includes product/category and variant management, product duplication, bulk deletion, image upload/delete/reordering and order review.
- `seed_shop` creates missing catalogue products and their initial images; it does not change or remove existing products, variants or images. Edit existing catalogue content explicitly through staff management. Previously unapplied historical data migrations are separate from seeding and should be reviewed before deployment.

**Limit:** Stripe sandbox/live transactions and webhook delivery have not been independently evidenced in the historical record. See [TESTING.md](TESTING.md) before relying on payment behavior.

### Customer accounts

Customers can register at `/accounts/register/`, log in at `/accounts/login/` using the public footer or the link beside the shop cart, request a password reset and view their own orders at `/accounts/dashboard/`. When signed in, those links lead to their account instead; the account page contains the logout button. Staff using customer login or these account links reach their own customer history at `/accounts/orders/`. Staff login remains separate at `/accounts/staff/login/` and is not advertised in the public footer. Staff can navigate between their history and dashboard without a second account. A safe requested `next` destination takes precedence over these default login destinations. Logout requires a CSRF-protected POST. Customers cannot access staff management views.

Account history displays the recorded purchase-time title, variant, quantity and unit price rather than current catalogue values. Missing historical snapshots are labelled unavailable. Orders placed as a guest remain guest orders; matching an email address does not attach them to an account. When a guest signs in, their cart lines are transferred alongside their existing account cart. An open guest checkout remains a guest order, and its payment clears only the applicable transferred quantities. Invalid guest cart data must be resolved before login.

An owned order's detail page links to the contact form with its order number in an editable return-enquiry message. Customers choose the relevant contact category and submit the enquiry; returns are handled manually, not automatically approved or refunded. The supplied order number is not proof of ownership.

New customers enter an email address first, then follow a one-hour, single-use verification link to choose their password. No account or password is created before ownership is demonstrated; resending does not invalidate an earlier unexpired link. New customers sign in with their verified email; legacy customer and staff usernames continue to work. A generic registration/reset response avoids directly disclosing whether an address exists. Password reset uses Django's single-use tokens, also valid for one hour.

Existing accounts can still request email verification directly at `/accounts/verify-existing/`; the login pages do not link to it.

Database-backed limits apply across workers: five login attempts per identity and 60 per source address per 15 minutes; three registration or reset requests per address and 30 per source address per flow per 15 minutes; and 60 verification requests per source address per 15 minutes. A successful login clears the identity counter. Expired limiter and pending-verification records are periodically removed. Rate limits can temporarily deny legitimate users, particularly on shared networks.

**Rollout:** Apply `accounts.0001` and `accounts.0002` alongside existing migrations through `shop.0029`. Existing accounts and sessions are not migrated to a verified state and continue to use their existing credentials; their historic email ownership remains unverified. Review duplicate or outdated legacy addresses before relying on password reset: Django's user email field has no global uniqueness constraint. If staff change a verified customer's address, the old address no longer authenticates; a password reset to the new address re-verifies it, provided it is not shared with another account. New verification records enforce uniqueness for this registration flow, not arbitrary staff/database edits.

Set `AUTH_EMAIL_BASE_URL` to the canonical HTTPS origin used in email links, and configure reachable STARTTLS SMTP credentials and a verified `DEFAULT_FROM_EMAIL`. Test delivery only in an explicitly approved non-production environment. The default client address is `REMOTE_ADDR`; behind a proxy it may represent many customers. Set `AUTH_CLIENT_IP_HEADER` only to a **single-address WSGI header overwritten by a trusted proxy**, after verifying clients cannot bypass that proxy or supply the header. Never trust an unvalidated forwarded-for chain. Incorrect configuration can allow rate-limit bypass or lock out unrelated users. Redact token-bearing URLs from proxy/application logs and monitor email errors and database growth.

**Release limitations:** Email sending is synchronous, so response timing may still reveal differences despite generic messages. Per-identity limits can be abused to temporarily deny service; distributed attacks and arbitrary legacy-email duplication need additional operational controls. Verify proxy identity, SMTP delivery, provider abuse controls and staging behavior, and obtain security/owner sign-off before deployment. No real email delivery was tested. Cart transfer uses database-backed Django sessions; follow the existing [checkout operations and migration](#checkout-operations-and-migration) guidance when coordinating mixed-worker rollout and rollback.

Task 011 maps registration, validation, login and reset to assessment **3.1**; the customer dashboard, access control and guest-compatible cart to **3.2**; and owned order history with purchase-time details to **3.3**. These mappings reflect the task's requested scope; see [TESTING.md](TESTING.md#task-011-customer-accounts) for evidence and limitations.

### Staff dashboard

Authenticated routes under `/accounts/` include a dashboard, contact-message and newsletter tools. The shop-management routes are under `/shop/manage/`. Management views use staff checks; login/logout use Django authentication views and a custom login form.

Shop-management pages provide a bottom link back to their parent page, or to the dashboard from each main listing.

### Creative prompt endpoint

`/interactions/prompt/` exposes a GET endpoint for the footer's creative prompt feature. The implementation uses an OpenAI integration when configured and includes a local fallback. Historical development commits report an API-generation issue; successful external API operation is not established by that history.

## Technical architecture

### Applications

| Django app | Responsibility |
|---|---|
| `pages` | Home, About, Contact, contact/newsletter models, SEO metadata, sitemap and robots support. |
| `portfolio` | Art, Digital and Community portfolio views and project data. |
| `shop` | Catalogue, cart, orders, product media, likes, Stripe integration and staff shop management. |
| `accounts` | Customer verification, login/logout, order history, rate limiting, dashboard and staff administration. |
| `interactions` | Creative-prompt API endpoint and generation/fallback logic. |
| `config` | Django settings, root URL configuration and WSGI/ASGI entry points. |

### Data model

The database schema is defined in Django models and migrations. The principal relationships include:

| Model group | Relationship and purpose |
|---|---|
| `Category` → `Product` | A category has products; a product belongs to a category. |
| `Product` → `ProductImage` | A product can have ordered gallery images. |
| `Product` → `ProductVariant` | A product can have named variants with stock and price adjustments. |
| `Cart` → `CartItem` | A cart contains product/quantity rows. Session cart behavior also exists in the shop views. |
| `CheckoutCartSnapshot` | Records purchase-time lines, reservation and one-time clearance state for a Stripe session. |
| `Order` → `OrderItem` | An order stores payment/shipping details and purchase-time product, variant, price and quantity snapshots when available. |
| `Product` → `ProductLike` | Anonymous likes are associated with a product and unique anonymous token. |
| `NewsletterSubscriber` → `ContactMessage` | A contact message may refer to a subscriber who opted in. |

The `pages` app defines the custom `ContactMessage` and `NewsletterSubscriber` models; the `shop` app defines the product, cart, order and like models.

### Detailed model field tables

These are documentation placeholders, not a substitute for checking each field against the current model source. Complete the tables from `pages/models.py` and `shop/models.py`, including every field, Django field type, options/defaults, validators, relationship, deletion behavior, constraint and design rationale.

| Model | Field | Django type and options | Relationship / constraint / delete behavior | Purpose and design rationale |
|---|---|---|---|---|
| `pages.NewsletterSubscriber` | TODO: enumerate fields | TODO | TODO | TODO |
| `pages.ContactMessage` | TODO: enumerate fields | TODO | TODO | TODO |
| `shop.Category` | TODO: enumerate fields | TODO | TODO | TODO |
| `shop.Product` | TODO: enumerate fields | TODO | TODO | TODO |
| `shop.ProductImage` | TODO: enumerate fields | TODO | TODO | TODO |
| `shop.ProductVariant` | TODO: enumerate fields | TODO | TODO | TODO |
| `shop.Cart` | TODO: enumerate fields | TODO | TODO | TODO |
| `shop.CartItem` | TODO: enumerate fields | TODO | TODO | TODO |
| `shop.Order` | TODO: enumerate fields | TODO | TODO | TODO |
| `shop.OrderItem` | TODO: enumerate fields | TODO | TODO | TODO |
| `shop.ProductLike` | TODO: enumerate fields | TODO | TODO | TODO |

### Entity-relationship diagram (ERD)

> **TODO — ERD not yet supplied:** Add a reviewed diagram of the custom models and their cardinalities, including the product, category, image, variant, cart, order, contact-message and subscriber relationships. Add a brief note describing normalization and any deliberate denormalization.

<!-- TODO: Replace this note with a Mermaid ER diagram or an accessible, repository-hosted ERD image after the model relationships have been verified. -->

### Static files and uploaded media

- Source CSS, JavaScript, fonts, images and video are in `static/`.
- User-uploaded product media is stored under `media/` locally. When Cloudinary configuration is present, the custom shop storage backend is selected.
- Historical catalogue migrations use an explicit canonical gallery manifest and reuse existing storage objects. They do not clean up previously generated duplicates; see [TESTING.md](TESTING.md) for the investigation, limitations and proposed approval-based cleanup.
- Local duplicate cleanup requires an `audit_local_media` dry-run manifest, explicit review and approval, a verified backup and stopped writers. The old filename-only pruning script is disabled. See [TESTING.md](TESTING.md) before considering deletion.
- In production, WhiteNoise serves collected static assets from `STATIC_ROOT`.
- The build script runs the media optimizer, installs Python requirements, applies migrations, seeds the shop and collects static assets.

### External services

| Service | Use in application | Configuration |
|---|---|---|
| Render | Web service and PostgreSQL deployment declared in `render.yaml`. | Render environment and database settings. |
| Stripe | Hosted checkout and payment webhook. | Stripe secret and webhook settings; configure test/live credentials deliberately. |
| Cloudinary | Optional remote product media storage. | Cloudinary URL or cloud name/API key/API secret. |
| OpenAI | Optional footer creative-prompt generation. | OpenAI API key and optional prompt model setting. |
| Gmail SMTP | Django email backend configuration for order email. | Email user and password settings. Delivery must be tested separately. |

## Known issues and current limitations

These items come from the code and the read-only Gateway Qualifications assessment audit. Resolved items are identified with their test evidence; unresolved items remain limitations. Link verification details from [TESTING.md](TESTING.md).

### Functional and payment limitations

- **Publications retired:** The standalone Styles publication and the Industry brand-guidelines viewer are no longer part of the application. Historical regression and collection evidence is recorded in [TESTING.md](TESTING.md).
- **Legacy and uncertain checkouts:** Old snapshots cannot establish purchase-time totals; reconcile existing sessions before deployment and review any remaining legacy or uncertain sessions manually. Live provider behavior is not verified.
- **Stock and cart clearance:** Reservation safety requires PostgreSQL row locking and controlled inventory edits. Direct database writes can invalidate stock; other session backends may require a guest's next visit for clearance. Lost sessions cannot be cleared.
- **Webhook and email reliability:** New snapshot-backed notifications are deduplicated; failed or uncertain email attempts require manual review, not automatic retry. Exactly-once inbox delivery is not guaranteed.
- **Mutation methods need review:** some destructive shop management actions are not consistently restricted to POST; test and secure each state-changing route.
- **Account security rollout:** legacy emails remain unverified; SMTP, proxy attribution, enumeration timing and operational abuse controls require staging and security review.
- **Email delivery is unverified live:** Isolated multipart email tests pass, but SMTP acceptance and final inbox delivery have not been tested with a real provider.
- **Creative prompt API reliability is unverified:** historical commits report API generation problems; a fallback is present, but a successful external API response has not been evidenced.

### Security, deployment and assessment-evidence limitations

- **Dependency security:** Django is pinned to 5.2.20 LTS and the eight vulnerable Python dependencies identified in Task 003B were updated. The final production-requirements `pip-audit` reported no known vulnerabilities; see [TESTING.md](TESTING.md) for the original findings, actual test results and limitations. Cloudinary was exercised only with mocked network calls.
- **Database support:** The site owner manually confirmed that the live Render database runs PostgreSQL 18. Isolated PostgreSQL 18 migration and concurrency tests passed; the live database was not inspected or changed and staging remains unverified.
- **Render Blueprint validation:** Render's published schema rejects the existing database `engine` property and web service `env` declaration. Review these fields before a future Blueprint sync; see [TESTING.md](TESTING.md).
- **Production secret configuration:** Code now forces `DEBUG=False` on Render, requires a configured secret when debug is disabled, reads `DJANGO_SECRET_KEY`, and temporarily accepts the existing `SECRET_KEY` name. Automated coverage is in `AUTO-CONFIG-SEC-001` through `AUTO-CONFIG-SEC-004`; the live Render environment has not been inspected or changed. Before the next manual Render deploy, set `DJANGO_SECRET_KEY` in the service environment to the existing secret value using Render's private dashboard, retain the previous variable until the new deployment is verified, and keep `DEBUG=False`. Do not paste the value into Git, logs or chat.
- **Local environment history:** `.env.local` is now ignored and untracked, and tracked `.venv/` files have been removed from the Git index without deleting local copies. Historical revisions of `.env.local` were reviewed without displaying values; no secret-named variables or database URL credentials were detected. The local file still contains unresolved merge markers and remains on disk; review it privately before using it. Removing it from the current Git tree does not rewrite prior history.
- **Deployment parity is not demonstrated:** Render build/deployment configuration exists, but matching local/production behavior, production database operation, persistent media and payment flows are not evidenced.
- **Test coverage is limited:** automated and mocked browser tests do not comprehensively cover CRUD, provider integration, responsive layouts or accessibility.
- **Design and assessment records are incomplete:** approved user stories, wireframes, detailed model field documentation, an ERD, comprehensive manual test evidence, broader TDD evidence and external-source attribution records remain TODO.
- **Code-quality/standards results are absent:** no repository-wide Python PEP 8, HTML, CSS or JavaScript validation result is documented.
- **Other route/UI issues need review:** the Stripe webhook is registered at two paths, and no custom 404 redirect behavior is documented. Confirm intended routes and error-page behavior.

Track fixes with stable test IDs and results in [TESTING.md](TESTING.md), and add corresponding dated evidence to [BUGLOG.md](BUGLOG.md).

## Future development

The sequence below is a proposed development backlog informed by the assessment audit; it is not a statement that work is underway.

| Priority | Proposed work | Completion evidence |
|---|---|---|
| P0 | Complete the manual Render secret-variable transition without unintentionally rotating the key; inspect the local ignored environment file privately. | Render configuration review and a successful manually initiated production security check. |
| P0 | Verify checkout, inventory and webhook recovery in an approved staging environment. | Stripe test-mode and webhook reconciliation evidence, with no production customer data. |
| P1 | Review all state-changing routes and validate form/cart input; complete CRUD and permission coverage. | Route-by-route automated tests and recorded negative/authorization cases. |
| P1 | Verify deployment parity and external integrations in a safe staging/test environment. | Build, migration, static/media, email and Stripe test-mode evidence recorded in TESTING.md. |
| P1 | Establish documented Python/style validation and a repeatable local test setup. | Agreed lint/validation commands, clean reports and saved evidence. |
| P2 | Complete target-user stories, wireframes, model field tables, ERD and design rationale. | Reviewed assessment documentation linked from this README. |
| P2 | Perform responsive/accessibility/manual usability checks and complete attribution. | Dated reports/screenshots, identified assistive technology/devices, and asset/AI-source records. |

## Development setup

### Requirements

- Python 3.11 or newer is required by the pinned Pillow 13.0.0; use a currently supported Python release. Task 003B was tested locally on Python 3.12.3. A user-provided Render build log reported Python 3.13.4 for the previous deployment; the upgraded dependencies have not been deployed there.
- `pip` and Git.
- Node.js/npm for the media optimization steps in the Render build script.
- Optional service credentials for Stripe, Cloudinary, OpenAI and SMTP, depending on the feature being tested.

### Install and run

```bash
git clone https://github.com/kimpiffy/piffystudiorestore.git
cd piffystudiorestore

python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell:
# .venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

### Environment configuration

`config/settings.py` reads local dotenv files outside Render and reads runtime environment settings for deployment. Supply secrets through a local, ignored environment file or a deployment secret manager; **never paste secret values into documentation or commit them**.

| Setting name | Purpose |
|---|---|
| `DJANGO_SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` | Django application security and host/debug configuration. |
| `DATABASE_URL` | Optional database URL; without it the app uses SQLite. Render declares PostgreSQL. |
| `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` | Checkout session and signed webhook configuration. |
| `STRIPE_SUCCESS_URL`, `STRIPE_CANCEL_URL`, `STRIPE_TEST_PUBLIC_KEY` | Checkout redirect/client configuration when used. |
| `CLOUDINARY_URL` or `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | Optional remote media storage. |
| `OPENAI_API_KEY`, `OPENAI_PROMPT_MODEL` | Optional creative-prompt integration. |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | STARTTLS SMTP endpoint, login credentials and verified sender address. |
| `AUTH_EMAIL_BASE_URL` | Canonical origin for verification and reset links; HTTPS is required in production. Defaults to `SEO_CANONICAL_BASE_URL`. |
| `AUTH_CLIENT_IP_HEADER` | Optional trusted, proxy-overwritten single-address WSGI header; otherwise `REMOTE_ADDR` is used. |
| `SEO_CANONICAL_BASE_URL`, `SEO_PRODUCTION_HOSTS` | Canonical URL and production SEO host configuration. |

`.env.example` contains variable names and safe placeholders only. For local setup, copy it to `.env` and replace the development secret placeholder with a locally generated key. Never commit `.env` or `.env.local`; both are ignored. `.env.local` exists in earlier Git history and remains as an ignored local file, so review it privately before use. The repository history review found no secret-named assignments or database URL credentials in its recorded revisions; no credential rotation is indicated by that review.

### Order email configuration on Render

1. In the Render Dashboard, open the web service's **Environment** page. Privately configure `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET`; configure Stripe to send signed `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `checkout.session.async_payment_failed` and `checkout.session.expired` events to `/shop/webhooks/stripe/`. Never put credential values in Git, logs or chat.
2. Select an SMTP provider that supports STARTTLS on a port reachable from the service. Set `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` and the provider-verified `DEFAULT_FROM_EMAIL` in Render's environment. The defaults are Gmail and port 587; [Render blocks ports 25, 465 and 587 on free web services](https://render.com/docs/free#other-limitations), so a free service needs a provider supporting an allowed STARTTLS port such as 2525, or a suitable paid plan. Confirm the provider's actual port and authentication requirements.
3. Use **Save only** if you are not ready to deploy; Render applies saved values on the next deployment. After an approved deployment and migrations through 0029, verify provider configuration with an explicitly authorized test recipient and test-mode checkout. See [Render environment-variable instructions](https://render.com/docs/configure-environment-variables).
4. Review the staff order page and application logs for **Failed**, **Sending - review if stuck**, or **Existing order - review required**. **Accepted by mail server** means SMTP acceptance, not inbox delivery. Before any manual resend, check the provider's delivery records: a timeout or interrupted process can be ambiguous, and notifications are intentionally not retried automatically.

No live email service, Render settings or payment transaction was changed or tested as part of Tasks 009–010.

### Checkout operations and migration

Task 18A also requires migration `shop.0030`. Before accepting orders, staff must review and set the shipping type and units for every existing larger product: existing products default to small, and a diptych of two A3 prints needs type A3 and two units. Classification is per product, not per variant; products with variants requiring different postage treatment need separate products or further development. New products also default to small. Historic orders and legacy checkout snapshots retain an unrecorded delivery amount rather than a fabricated charge. Review the policy with a qualified adviser and verify checkout and email in a safe staging/test environment before any approved release.

Before any approved deployment, back up and test restoration of the database; drain and reconcile pre-existing checkout sessions. Migrations 0026–0029 add purchase snapshots, reservations, nullable customer links and guest-session tracking. Old missing title, variant and price information is not fabricated; incomplete legacy checkouts require manual review. Migration 0025 is also required if not yet applied.

Stock represents **available**, not total physical inventory: checkout reserves it atomically, and authoritative expiry or definitive failure releases it. The requested Stripe session expiry is 31 minutes, allowing one minute for network/clock differences beyond Stripe's minimum. Uncertain provider results keep stock reserved. Schedule and monitor `python manage.py reconcile_checkouts` with the production environment and database; inspect unresolved references with `python manage.py reconcile_checkouts --list`. After locating an uncertain session in Stripe, use `python manage.py reconcile_checkouts --session-id SESSION_ID` for verified recovery. Creation retries are limited to 20 hours; thereafter investigate with Stripe and escalate rather than releasing stock by elapsed time alone. Alert on command failures and unresolved reservations.

Make inventory changes through the stock-protected staff/admin forms; refresh stale forms and coordinate physical stock counts with active reservations. Direct SQL, scripts or other unmanaged writes bypass these safeguards. Do not remove or move reserved variants. A cancelled checkout can remain reserved until Stripe confirms expiry or failure.

### Seed shop data

The management command is used by the deployment build and can be run locally:

```bash
python manage.py seed_shop
```

The deployment build runs migrations before this command. Seeding preserves existing stock and retains retired products with orders or active reservations as inactive. Inactive products are excluded from the shop, sitemap, new carts and checkout; an existing cart must remove them before checkout. The owner reports that the Mudra postcard was never purchased; this was not checked against production.

This protection cannot restore previously deleted order items or reconstruct missing historical purchase-time details. New orders retain their purchase-time snapshots even after catalogue edits or deletion.

Fresh migrations, repeated seeding and historical-order preservation have been verified on isolated SQLite and PostgreSQL; see [TESTING.md](TESTING.md#task-011a-database-compatibility-verification). Live Render, Cloudinary and production data were not tested. **TODO:** Document how to reset local development data safely.

## Testing and assessment evidence

Automated tests are maintained in the apps' `tests.py` modules. A current local test run and the evidence gaps are documented in [TESTING.md](TESTING.md). Tasks 002 and 002A have separate test-first commits and recorded red/green results; that evidence does not establish test-first development for the rest of the project history.

**TODO:** Add approved user stories, wireframes, database schema diagram, manual test evidence and external code/AI attribution records as they are completed.

## Deployment

Render configuration is provided by `render.yaml`; `build.sh` installs npm/Python dependencies, optimizes media, migrates the database, seeds shop data and runs `collectstatic`. The configured start command runs Gunicorn with `config.wsgi:application`.

Before deploying, configure a production secret key, allowed hosts, database and only the service credentials actually required. Verify HTTPS/security settings, Stripe webhook URLs and secrets, Cloudinary behavior, SMTP delivery, backups and static/media persistence in the target environment.

**Deployment status:** A user-provided Render log reported a successful deployment of the prior Django 4.2.26 dependencies on 14 December 2026. The Task 003B upgrades and external integrations have not been verified on Render.

## Credits, licensing and contact

- Frameworks, packages, fonts, images, video and portfolio content retain their respective licenses and ownership.
- **TODO:** Add a complete attribution table for externally sourced assets and references.
- **TODO:** Confirm the intended project license and repository distribution terms.
- Developer/contact: Kim Piffy; see the published studio contact details on the site.

### AI assistance and authorship

Git history is preserved. Copilot assisted with the isolated test configuration and coverage setup (Task 001), production security tests/configuration and related documentation (Task 002), and the Styles-removal regression tests, implementation, Industry PDF restoration and assessment documentation (Task 002A). This disclosure records that assistance; it does not claim that AI authored the pre-existing application, portfolio content, design work or assets. Test outcomes and the scope of the AI-assisted changes are documented in [TESTING.md](TESTING.md) and [BUGLOG.md](BUGLOG.md).
