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
| Industry | `/work/industry/` | Brand-guidelines/document viewer. |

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
- Stripe Checkout session creation, webhook handling, cancellation and thank-you routes are present. Payment completion requires correct Stripe settings and webhook configuration.
- On the initiating browser's confirmation visit, a verified paid session with a matching persisted order clears purchased cart quantities once; later additions remain. The webhook no longer deletes the entire cart. See [TESTING.md](TESTING.md#task-008-cart-clearance-following-successful-payment-2026-12-20) for evidence and limitations.
- Signed payment notifications are verified against Stripe before guest or authenticated orders are persisted and a multipart confirmation email is attempted. Email status is visible on the staff order page; see [TESTING.md](TESTING.md#task-009-order-confirmation-email-delivery-2026-12-20).
- Staff-only shop management includes product/category management, product duplication, bulk deletion, image upload/delete/reordering and order review. Variant endpoints exist, but variant management and variant checkout behavior are currently incomplete; see [Known issues and current limitations](#known-issues-and-current-limitations).
- `seed_shop` loads catalogue records and associated images. Existing non-placeholder galleries are preserved; changing a gallery requires an explicit management action.

**Limit:** Stripe sandbox/live transactions and webhook delivery have not been independently evidenced in the historical record. See [TESTING.md](TESTING.md) before relying on payment behavior.

### Staff dashboard

Authenticated routes under `/accounts/` include a dashboard, contact-message and newsletter tools. The shop-management routes are under `/shop/manage/`. Management views use staff checks; login/logout use Django authentication views and a custom login form. There is no self-service account-registration flow in the current routes.

### Creative prompt endpoint

`/interactions/prompt/` exposes a GET endpoint for the footer's creative prompt feature. The implementation uses an OpenAI integration when configured and includes a local fallback. Historical development commits report an API-generation issue; successful external API operation is not established by that history.

## Technical architecture

### Applications

| Django app | Responsibility |
|---|---|
| `pages` | Home, About, Contact, contact/newsletter models, SEO metadata, sitemap and robots support. |
| `portfolio` | Art, Digital, Community and Industry portfolio views and project data. |
| `shop` | Catalogue, cart, orders, product media, likes, Stripe integration and staff shop management. |
| `accounts` | Login/logout, dashboard, contact-message and newsletter administration. |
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
| `CheckoutCartSnapshot` | Records checkout-time cart lines and one-time clearance state for a Stripe session. |
| `Order` → `OrderItem` | An order stores payment/shipping details and its product/quantity rows. |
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

- **Styles publication retired:** The standalone InDesign publication was intentionally removed after production-equivalent static collection reproduced a missing-font failure. Its old route and assets are no longer part of the application. The separate Industry brand-guidelines viewer and its original PDF asset have been preserved. Regression and collection evidence is recorded in [TESTING.md](TESTING.md).
- **Product variants are incomplete:** variant routes are present, but the views refer to add/edit template names that are not in the repository (the available template is `shop/templates/shop/manage/variant_form.html`). Product detail variant selection is not connected to the add-to-cart submission; variant pricing/stock is not carried through the cart and checkout.
- **Guest orders:** Guest order persistence is supported for verified paid checkouts with a Task 008 snapshot, and was tested with isolated fixtures. Legacy checkouts without snapshots, live provider behavior and broader webhook reliability still require Task 010.
- **Cart clearance depends on confirmation:** clearance requires the initiating browser session, a verified paid status and a complete matching order. A lost session, pre-existing checkout without a snapshot, missing order, or abandoned confirmation visit leaves the cart unchanged.
- **Webhook and email reliability:** New snapshot-backed notifications are deduplicated; legacy orders require review and no automated email retry occurs after a failed or uncertain send. Live provider integration, historical reconciliation and PostgreSQL concurrency remain unverified.
- **Cart validation is incomplete:** user-provided quantities and cart edge cases do not have comprehensive defensive validation or automated coverage.
- **Mutation methods need review:** some destructive shop management actions are not consistently restricted to POST; test and secure each state-changing route.
- **Checkout validation is incomplete:** the checkout form contains placeholder validation logic; verify the data passed to Stripe and the resulting transaction feedback.
- **Account registration is absent:** users can log in/out, but there is no self-service registration workflow or anonymous-only restriction for authentication pages.
- **Email delivery is unverified live:** Isolated multipart email tests pass, but SMTP acceptance and final inbox delivery have not been tested with a real provider.
- **Creative prompt API reliability is unverified:** historical commits report API generation problems; a fallback is present, but a successful external API response has not been evidenced.

### Security, deployment and assessment-evidence limitations

- **Dependency security:** Django is pinned to 5.2.20 LTS and the eight vulnerable Python dependencies identified in Task 003B were updated. The final production-requirements `pip-audit` reported no known vulnerabilities; see [TESTING.md](TESTING.md) for the original findings, actual test results and limitations. Cloudinary was exercised only with mocked network calls.
- **Database support:** The site owner manually confirmed that the live Render database runs PostgreSQL 18. `render.yaml` declares the same major version for the Blueprint. The database was not independently inspected or changed during this task; staging PostgreSQL compatibility remains unverified.
- **Render Blueprint validation:** Render's published schema rejects the existing database `engine` property and web service `env` declaration. Review these fields before a future Blueprint sync; see [TESTING.md](TESTING.md).
- **Production secret configuration:** Code now forces `DEBUG=False` on Render, requires a configured secret when debug is disabled, reads `DJANGO_SECRET_KEY`, and temporarily accepts the existing `SECRET_KEY` name. Automated coverage is in `AUTO-CONFIG-SEC-001` through `AUTO-CONFIG-SEC-004`; the live Render environment has not been inspected or changed. Before the next manual Render deploy, set `DJANGO_SECRET_KEY` in the service environment to the existing secret value using Render's private dashboard, retain the previous variable until the new deployment is verified, and keep `DEBUG=False`. Do not paste the value into Git, logs or chat.
- **Local environment history:** `.env.local` is now ignored and untracked, and tracked `.venv/` files have been removed from the Git index without deleting local copies. Historical revisions of `.env.local` were reviewed without displaying values; no secret-named variables or database URL credentials were detected. The local file still contains unresolved merge markers and remains on disk; review it privately before using it. Removing it from the current Git tree does not rewrite prior history.
- **Deployment parity is not demonstrated:** Render build/deployment configuration exists, but matching local/production behavior, production database operation, persistent media and payment flows are not evidenced.
- **Test coverage is limited:** the current 157-test suite does not comprehensively cover CRUD, cart edge cases, payment/webhook handling, responsive layouts or accessibility.
- **Design and assessment records are incomplete:** approved user stories, wireframes, detailed model field documentation, an ERD, comprehensive manual test evidence, broader TDD evidence and external-source attribution records remain TODO.
- **Code-quality/standards results are absent:** no repository-wide Python PEP 8, HTML, CSS or JavaScript validation result is documented.
- **Other route/UI issues need review:** the Stripe webhook is registered at two paths, and no custom 404 redirect behavior is documented. Confirm intended routes and error-page behavior.

Track fixes with stable test IDs and results in [TESTING.md](TESTING.md), and add corresponding dated evidence to [BUGLOG.md](BUGLOG.md).

## Future development

The sequence below is a proposed development backlog informed by the assessment audit; it is not a statement that work is underway.

| Priority | Proposed work | Completion evidence |
|---|---|---|
| P0 | Complete the manual Render secret-variable transition without unintentionally rotating the key; inspect the local ignored environment file privately. | Render configuration review and a successful manually initiated production security check. |
| P0 | Complete variant management and connect variant selection, stock and price through cart, Stripe and order records. | Regression tests for variant CRUD and end-to-end test-mode checkout. |
| P0 | Make guest order persistence compatible with the model and make payment webhook processing idempotent. | Tests for guest/member orders, repeated events, invalid signatures and clear transaction feedback. |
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
| `SEO_CANONICAL_BASE_URL`, `SEO_PRODUCTION_HOSTS` | Canonical URL and production SEO host configuration. |

`.env.example` contains variable names and safe placeholders only. For local setup, copy it to `.env` and replace the development secret placeholder with a locally generated key. Never commit `.env` or `.env.local`; both are ignored. `.env.local` exists in earlier Git history and remains as an ignored local file, so review it privately before use. The repository history review found no secret-named assignments or database URL credentials in its recorded revisions; no credential rotation is indicated by that review.

### Order email configuration on Render

1. In the Render Dashboard, open the web service's **Environment** page. Privately configure `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET`; configure Stripe to send signed `checkout.session.completed` and `checkout.session.async_payment_succeeded` events to `/shop/webhooks/stripe/`. Never put credential values in Git, logs or chat.
2. Select an SMTP provider that supports STARTTLS on a port reachable from the service. Set `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` and the provider-verified `DEFAULT_FROM_EMAIL` in Render's environment. The defaults are Gmail and port 587; [Render blocks ports 25, 465 and 587 on free web services](https://render.com/docs/free#other-limitations), so a free service needs a provider supporting an allowed STARTTLS port such as 2525, or a suitable paid plan. Confirm the provider's actual port and authentication requirements.
3. Use **Save only** if you are not ready to deploy; Render applies saved values on the next deployment. After an approved deployment, migration 0025 must be applied and the provider configuration verified with an explicitly authorized test recipient and test-mode checkout. See [Render environment-variable instructions](https://render.com/docs/configure-environment-variables).
4. Review the staff order page and application logs for **Failed**, **Sending - review if stuck**, or **Existing order - review required**. **Accepted by mail server** means SMTP acceptance, not inbox delivery. Before any manual resend, check the provider's delivery records: a timeout or interrupted process can be ambiguous, and notifications are intentionally not retried automatically.

No live email service, Render settings or payment transaction was changed or tested as part of Task 009.

### Seed shop data

The management command is used by the deployment build and can be run locally:

```bash
python manage.py seed_shop
```

The deployment build runs migrations before this command. After migration `0022`, seeding deletes retired products without order items but retains purchased products as inactive, preserving their order references. Inactive products are excluded from the shop, sitemap, new carts and checkout; an existing cart must remove them before checkout. Product or category deletion is blocked when it would remove a product referenced by an order. The owner reports that the Mudra postcard was never purchased; this was not checked against production.

This protection cannot restore previously deleted order items. Existing order items reference the current product title and price rather than immutable purchase-time snapshots, so editing those fields can still change displayed historical details. Back up the database before a manually initiated deployment; these changes have only been tested with isolated SQLite databases.

Fresh migrations and seeding have been verified with an isolated temporary SQLite database; see [TESTING.md](TESTING.md). **TODO:** Document how to reset local development data safely.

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
