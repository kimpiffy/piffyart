# Piffy.art — From Static Artist Portfolio to Full-Stack E-Commerce Platform

[Live website](https://piffy.art/)

Piffy.art develops Kim Piffy's original static artist portfolio into a Django-powered website combining art, digital and community portfolios with an integrated e-commerce platform. The project builds on the original visual identity and user-centred design goals while introducing database-backed content, customer accounts, product management and payment processing.

## UX — Planning and Goals

### Business Goals

- Showcase artistic and technical skills across art, digital and community practice.
- Attract clients, employers and collaborators and strengthen the artist's online presence.
- Enable customers to browse and purchase products through an integrated shop.
- Support sustainable administration of portfolio and shop content.

### User Profiles

- Potential employers, recruiters and clients.
- Fellow artists, developers and community collaborators.
- Art enthusiasts, collectors and customers.
- Students and learners.
- Site administrators.

### User Stories

The original portfolio user stories provide the foundation for the upgraded application.

* As a **recruiter** I want to see a clear, well-structured site with intuitive navigation, so I can easily assess Kim’s understanding of UX/UI principles and her approach to design.
* As a **prospective client** I want to view smooth and interactive web elements so I can get a clear idea of how Kim's technical skills and creativity fit together.
* As a **potential employer** I want to view Kim’s past credentials and get an in depth look at her professional profile so I can make an informed decision on whether or not to invite her to an interview.
* As a **potential collaborator** I want to find a contact form or email link easily, so I can reach out to discuss possible partnerships or freelance opportunities.
* As an **art enthusiast** I want to browse through a gallery of Kim's work, so I can see her style and enjoy the creative content.
* As a **first-time visitor** I want to see clear calls-to-action which will guide me through the site towards contacting Kim for appropriate web development or creative projects.
* As a **student** I want to research and gather information on Kim’s artistic career to get an in-depth look at her credentials, creative process and web development techniques so that I can learn from her experiences.

#### Full-stack extension — draft user stories

- As a customer, I want to browse products, select available variants and complete checkout securely.
- As a customer, I want clear feedback about payment and order status.
- As a returning customer, I want to register and sign in to my account.
- As a site administrator, I want to manage products and associated data securely.

### Minimum Viable Product

- Responsive homepage, biography modal and intuitive shared navigation.
- Art, digital and community portfolios with project previews and relevant project links or details.
- Contact and newsletter functionality.
- Database-backed shop, cart, checkout and order confirmation.
- Customer registration and authentication, and protected administration.

## Visual Design

## Wireframes

Retrospective wireframes showing desktop and mobile layouts.

### Main Site Views

| Page | Desktop | Mobile |
| --- | --- | --- |
| Homepage | ![homepage desktop](docs/wireframes/webp/homepage-desktop.webp)<br><br>![bio-modal desktop](docs/wireframes/webp/bio-modal-desktop.webp) | ![homepage mobile](docs/wireframes/webp/homepage-mobile.webp)<br><br>![bio-modal mobile](docs/wireframes/webp/bio-modal-mobile.webp) |
| Art | ![art-portfolio desktop](docs/wireframes/webp/art-portfolio-desktop.webp)<br><br>![art-modal desktop](docs/wireframes/webp/art-modal-desktop.webp)<br><br>![art-project desktop](docs/wireframes/webp/art-project-desktop.webp) | ![art-portfolio mobile](docs/wireframes/webp/art-portfolio-mobile.webp)<br><br>![art-modal mobile](docs/wireframes/webp/art-modal-mobile.webp)<br><br>![art-project mobile](docs/wireframes/webp/art-project-mobile.webp) |
| Digital | ![digital-portfolio desktop](docs/wireframes/webp/digital-portfolio-desktop.webp)<br><br>![digital-modal desktop](docs/wireframes/webp/digital-modal-desktop.webp) | ![digital-portfolio mobile](docs/wireframes/webp/digital-portfolio-mobile.webp)<br><br>![digital-modal mobile](docs/wireframes/webp/digital-modal-mobile.webp) |
| Community | ![community-portfolio desktop](docs/wireframes/webp/community-portfolio-desktop.webp)<br><br>![community-modal desktop](docs/wireframes/webp/community-modal-desktop.webp)<br><br>![community-project desktop](docs/wireframes/webp/community-project-desktop.webp) | ![community-portfolio mobile](docs/wireframes/webp/community-portfolio-mobile.webp)<br><br>![community-modal mobile](docs/wireframes/webp/community-modal-mobile.webp)<br><br>![community-project mobile](docs/wireframes/webp/community-project-mobile.webp) |

Digital projects open in external browser tabs. The standardized mobile art carousel and rectangular project hero represent intended design changes; implementation must be verified separately.

<!-- Contact wireframes to be added to Main Site Views. -->

### Shop and Checkout Views

| Page | Desktop | Mobile |
| --- | --- | --- |
| Shop catalogue | ![Shop catalogue — desktop](docs/wireframes/webp/01-shop-listing-desktop.webp) | ![Shop catalogue — mobile](docs/wireframes/webp/01-shop-listing-mobile.webp) |
| Standard product detail | ![Standard product detail — desktop](docs/wireframes/webp/02-standard-product-detail-desktop.webp) | ![Standard product detail — mobile](docs/wireframes/webp/02-standard-product-detail-mobile.webp) |
| Product with variants | ![Product with variants — desktop](docs/wireframes/webp/03-variant-product-detail-desktop.webp) | ![Product with variants — mobile](docs/wireframes/webp/03-variant-product-detail-mobile.webp) |
| Shopping cart | ![Shopping cart — desktop](docs/wireframes/webp/04-populated-cart-desktop.webp) | ![Shopping cart — mobile](docs/wireframes/webp/04-populated-cart-mobile.webp) |
| Empty cart | ![Empty cart — desktop](docs/wireframes/webp/07-empty-cart-desktop.webp) | ![Empty cart — mobile](docs/wireframes/webp/07-empty-cart-mobile.webp) |
| Stripe checkout | ![Stripe checkout — desktop](docs/wireframes/webp/06-stripe-checkout-desktop.webp) | ![Stripe checkout — mobile](docs/wireframes/webp/06-stripe-checkout-mobile.webp) |
| Payment successful | ![Payment successful — desktop](docs/wireframes/webp/05-checkout-success-desktop.webp) | ![Payment successful — mobile](docs/wireframes/webp/05-checkout-success-mobile.webp) |

Stripe checkout is an externally hosted interface. The mobile Stripe checkout and payment success wireframes are provisional.

<!-- Add-to-cart confirmation and payment cancellation wireframes to be added. -->

### Customer Account Views

| Page | Desktop | Mobile |
| --- | --- | --- |
| Customer login | ![Customer login — desktop](docs/wireframes/webp/08-customer-login-desktop.webp) | ![Customer login — mobile](docs/wireframes/webp/08-customer-login-mobile.webp) |
| Create an account | ![Create an account — desktop](docs/wireframes/webp/09-create-account-desktop.webp) | ![Create an account — mobile](docs/wireframes/webp/09-create-account-mobile.webp) |
| Registration email sent | ![Registration email sent — desktop](docs/wireframes/webp/10-registration-email-sent-desktop.webp) | ![Registration email sent — mobile](docs/wireframes/webp/10-registration-email-sent-mobile.webp) |
| Choose a password | ![Choose a password — desktop](docs/wireframes/webp/11-registration-password-setup-desktop.webp) | ![Choose a password — mobile](docs/wireframes/webp/11-registration-password-setup-mobile.webp) |
| Email verified — login confirmation | ![Email verified — login confirmation — desktop](docs/wireframes/webp/12-email-verification-successful-desktop.webp) | ![Email verified — login confirmation — mobile](docs/wireframes/webp/12-email-verification-successful-mobile.webp) |
| Reset password | ![Reset password — desktop](docs/wireframes/webp/13-password-reset-request-desktop.webp) | ![Reset password — mobile](docs/wireframes/webp/13-password-reset-request-mobile.webp) |
| Password reset email sent | ![Password reset email sent — desktop](docs/wireframes/webp/14-password-reset-email-sent-desktop.webp) | ![Password reset email sent — mobile](docs/wireframes/webp/14-password-reset-email-sent-mobile.webp) |
| Choose a new password | ![Choose a new password — desktop](docs/wireframes/webp/15-choose-new-password-desktop.webp) | ![Choose a new password — mobile](docs/wireframes/webp/15-choose-new-password-mobile.webp) |
| Password changed | ![Password changed — desktop](docs/wireframes/webp/16-password-changed-desktop.webp) | ![Password changed — mobile](docs/wireframes/webp/16-password-changed-mobile.webp) |
| Account — empty order history | ![Account — empty order history — desktop](docs/wireframes/webp/19-customer-account-empty-desktop.webp) | ![Account — empty order history — mobile](docs/wireframes/webp/19-customer-account-empty-mobile.webp) |
| Account — populated order history | ![Account — populated order history — desktop](docs/wireframes/webp/17-customer-account-populated-desktop.webp) | ![Account — populated order history — mobile](docs/wireframes/webp/17-customer-account-populated-mobile.webp) |
| Order details | ![Order details — desktop](docs/wireframes/webp/18-order-details-desktop.webp) | ![Order details — mobile](docs/wireframes/webp/18-order-details-mobile.webp) |

### Staff Management Views

<!-- Staff management wireframes to be added after review. -->

<!-- Further README sections to be added. -->
