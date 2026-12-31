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

These retrospective wireframes represent the developed interface at desktop and mobile sizes. Project detail diagrams show a general layout shared by Art and Community projects; individual image proportions and galleries vary. Equivalent states are grouped where their underlying layout is the same.

### Main Site Views

| Page / View | Desktop | Mobile |
| --- | --- | --- |
| Homepage | ![Homepage desktop](docs/wireframes/webp/homepage-desktop.webp) | ![Homepage mobile](docs/wireframes/webp/homepage-mobile.webp) |
| Bio modal | ![Bio desktop](docs/wireframes/webp/bio-modal-desktop.webp) | ![Bio mobile](docs/wireframes/webp/bio-modal-mobile.webp) |
| Horoscope detail — all three glyphs | ![Horoscope desktop](docs/wireframes/webp/horoscope-detail-desktop.webp) | ![Horoscope mobile](docs/wireframes/webp/horoscope-detail-mobile.webp) |
| Expanded navigation | ![Navigation desktop](docs/wireframes/webp/navigation-expanded-desktop.webp) | ![Navigation mobile](docs/wireframes/webp/navigation-expanded-mobile.webp) |
| Work submenu | ![Work menu desktop](docs/wireframes/webp/navigation-work-desktop.webp) | ![Work menu mobile](docs/wireframes/webp/navigation-work-mobile.webp) |
| Art portfolio | ![Art portfolio desktop](docs/wireframes/webp/art-portfolio-desktop.webp) | ![Art portfolio mobile](docs/wireframes/webp/art-portfolio-mobile.webp) |
| Art project modal | ![Art modal desktop](docs/wireframes/webp/art-modal-desktop.webp) | ![Art modal mobile](docs/wireframes/webp/art-modal-mobile.webp) |
| Art project detail — general layout | ![Art project desktop](docs/wireframes/webp/art-project-desktop.webp) | ![Art project mobile](docs/wireframes/webp/art-project-mobile.webp) |
| Digital portfolio | ![Digital portfolio desktop](docs/wireframes/webp/digital-portfolio-desktop.webp) | ![Digital portfolio mobile](docs/wireframes/webp/digital-portfolio-mobile.webp) |
| Digital project modal | ![Digital modal desktop](docs/wireframes/webp/digital-modal-desktop.webp) | ![Digital modal mobile](docs/wireframes/webp/digital-modal-mobile.webp) |
| Community portfolio | ![Community portfolio desktop](docs/wireframes/webp/community-portfolio-desktop.webp) | ![Community portfolio mobile](docs/wireframes/webp/community-portfolio-mobile.webp) |
| Community project modal | ![Community modal desktop](docs/wireframes/webp/community-modal-desktop.webp) | ![Community modal mobile](docs/wireframes/webp/community-modal-mobile.webp) |
| Community project detail — general layout | ![Community project desktop](docs/wireframes/webp/community-project-desktop.webp) | ![Community project mobile](docs/wireframes/webp/community-project-mobile.webp) |
| Project image enlargement | ![Project image viewer desktop](docs/wireframes/webp/project-image-viewer-desktop.webp) | ![Project image viewer mobile](docs/wireframes/webp/project-image-viewer-mobile.webp) |
| Contact form | ![Contact desktop](docs/wireframes/webp/contact-form-desktop.webp) | ![Contact mobile](docs/wireframes/webp/contact-form-mobile.webp) |
| Contact validation | ![Contact validation desktop](docs/wireframes/webp/contact-validation-desktop.webp) | ![Contact validation mobile](docs/wireframes/webp/contact-validation-mobile.webp) |
| Contact success | ![Contact success desktop](docs/wireframes/webp/contact-success-desktop.webp) | ![Contact success mobile](docs/wireframes/webp/contact-success-mobile.webp) |
| Delivery & Returns | ![Delivery and returns desktop](docs/wireframes/webp/delivery-returns-desktop.webp) | ![Delivery and returns mobile](docs/wireframes/webp/delivery-returns-mobile.webp) |

Digital projects open in external browser tabs.

### Shop and Checkout Views

| Page / View | Desktop | Mobile |
| --- | --- | --- |
| Shop catalogue | ![Shop catalogue — desktop](docs/wireframes/webp/01-shop-listing-desktop.webp) | ![Shop catalogue — mobile](docs/wireframes/webp/01-shop-listing-mobile.webp) |
| Standard product detail | ![Standard product detail — desktop](docs/wireframes/webp/02-standard-product-detail-desktop.webp) | ![Standard product detail — mobile](docs/wireframes/webp/02-standard-product-detail-mobile.webp) |
| Product with variants | ![Product with variants — desktop](docs/wireframes/webp/03-variant-product-detail-desktop.webp) | ![Product with variants — mobile](docs/wireframes/webp/03-variant-product-detail-mobile.webp) |
| Sold-out product | ![Sold-out product desktop](docs/wireframes/webp/sold-out-product-desktop.webp) | ![Sold-out product mobile](docs/wireframes/webp/sold-out-product-mobile.webp) |
| Added-to-basket confirmation | ![Added to basket desktop](docs/wireframes/webp/added-to-basket-desktop.webp) | ![Added to basket mobile](docs/wireframes/webp/added-to-basket-mobile.webp) |
| Product image enlargement | ![Product image viewer desktop](docs/wireframes/webp/product-image-viewer-desktop.webp) | ![Product image viewer mobile](docs/wireframes/webp/product-image-viewer-mobile.webp) |
| Shopping cart | ![Shopping cart — desktop](docs/wireframes/webp/04-populated-cart-desktop.webp) | ![Shopping cart — mobile](docs/wireframes/webp/04-populated-cart-mobile.webp) |
| Empty cart | ![Empty cart — desktop](docs/wireframes/webp/07-empty-cart-desktop.webp) | ![Empty cart — mobile](docs/wireframes/webp/07-empty-cart-mobile.webp) |
| Stripe checkout | ![Stripe checkout — desktop](docs/wireframes/webp/06-stripe-checkout-desktop.webp) | ![Stripe checkout — mobile](docs/wireframes/webp/06-stripe-checkout-mobile.webp) |
| Payment successful | ![Payment successful — desktop](docs/wireframes/webp/05-checkout-success-desktop.webp) | ![Payment successful — mobile](docs/wireframes/webp/05-checkout-success-mobile.webp) |
| Payment cancelled | ![Payment cancelled desktop](docs/wireframes/webp/payment-cancelled-desktop.webp) | ![Payment cancelled mobile](docs/wireframes/webp/payment-cancelled-mobile.webp) |
| Confirmation pending | ![Confirmation pending desktop](docs/wireframes/webp/confirmation-pending-desktop.webp) | ![Confirmation pending mobile](docs/wireframes/webp/confirmation-pending-mobile.webp) |
| Checkout unavailable | ![Checkout unavailable desktop](docs/wireframes/webp/checkout-unavailable-desktop.webp) | ![Checkout unavailable mobile](docs/wireframes/webp/checkout-unavailable-mobile.webp) |

Stripe checkout is externally hosted; both Stripe wireframes are provisional pending verification. The payment-success layout is based on a simulated confirmation, not a live payment.

### Customer Account Views

| Page / View | Desktop | Mobile |
| --- | --- | --- |
| Customer login | ![Customer login — desktop](docs/wireframes/webp/08-customer-login-desktop.webp) | ![Customer login — mobile](docs/wireframes/webp/08-customer-login-mobile.webp) |
| Create an account | ![Create an account — desktop](docs/wireframes/webp/09-create-account-desktop.webp) | ![Create an account — mobile](docs/wireframes/webp/09-create-account-mobile.webp) |
| Registration email sent | ![Registration email sent — desktop](docs/wireframes/webp/10-registration-email-sent-desktop.webp) | ![Registration email sent — mobile](docs/wireframes/webp/10-registration-email-sent-mobile.webp) |
| Choose a password | ![Choose a password — desktop](docs/wireframes/webp/11-registration-password-setup-desktop.webp) | ![Choose a password — mobile](docs/wireframes/webp/11-registration-password-setup-mobile.webp) |
| Email verified — login confirmation | ![Email verified — login confirmation — desktop](docs/wireframes/webp/12-email-verification-successful-desktop.webp) | ![Email verified — login confirmation — mobile](docs/wireframes/webp/12-email-verification-successful-mobile.webp) |
| Existing account email verification request | ![Verification request desktop](docs/wireframes/webp/email-verification-request-desktop.webp) | ![Verification request mobile](docs/wireframes/webp/email-verification-request-mobile.webp) |
| Verification email sent | ![Verification sent desktop](docs/wireframes/webp/email-verification-sent-desktop.webp) | ![Verification sent mobile](docs/wireframes/webp/email-verification-sent-mobile.webp) |
| Confirm account email | ![Verification confirmation desktop](docs/wireframes/webp/email-verification-confirm-desktop.webp) | ![Verification confirmation mobile](docs/wireframes/webp/email-verification-confirm-mobile.webp) |
| Invalid or expired verification / reset link | ![Invalid link desktop](docs/wireframes/webp/invalid-verification-reset-desktop.webp) | ![Invalid link mobile](docs/wireframes/webp/invalid-verification-reset-mobile.webp) |
| Reset password | ![Reset password — desktop](docs/wireframes/webp/13-password-reset-request-desktop.webp) | ![Reset password — mobile](docs/wireframes/webp/13-password-reset-request-mobile.webp) |
| Password reset email sent | ![Password reset email sent — desktop](docs/wireframes/webp/14-password-reset-email-sent-desktop.webp) | ![Password reset email sent — mobile](docs/wireframes/webp/14-password-reset-email-sent-mobile.webp) |
| Choose a new password | ![Choose a new password — desktop](docs/wireframes/webp/15-choose-new-password-desktop.webp) | ![Choose a new password — mobile](docs/wireframes/webp/15-choose-new-password-mobile.webp) |
| Password changed | ![Password changed — desktop](docs/wireframes/webp/16-password-changed-desktop.webp) | ![Password changed — mobile](docs/wireframes/webp/16-password-changed-mobile.webp) |
| Account — empty order history | ![Account — empty order history — desktop](docs/wireframes/webp/19-customer-account-empty-desktop.webp) | ![Account — empty order history — mobile](docs/wireframes/webp/19-customer-account-empty-mobile.webp) |
| Account — populated order history | ![Account — populated order history — desktop](docs/wireframes/webp/17-customer-account-populated-desktop.webp) | ![Account — populated order history — mobile](docs/wireframes/webp/17-customer-account-populated-mobile.webp) |
| Order details | ![Order details — desktop](docs/wireframes/webp/18-order-details-desktop.webp) | ![Order details — mobile](docs/wireframes/webp/18-order-details-mobile.webp) |
| Return enquiry | ![Return enquiry desktop](docs/wireframes/webp/return-enquiry-desktop.webp) | ![Return enquiry mobile](docs/wireframes/webp/return-enquiry-mobile.webp) |

### Staff Management Views

| Page / View | Desktop | Mobile |
| --- | --- | --- |
| Staff login | ![Staff login desktop](docs/wireframes/webp/staff-login-desktop.webp) | ![Staff login mobile](docs/wireframes/webp/staff-login-mobile.webp) |
| Dashboard | ![Dashboard desktop](docs/wireframes/webp/staff-dashboard-desktop.webp) | ![Dashboard mobile](docs/wireframes/webp/staff-dashboard-mobile.webp) |
| Product management | ![Products desktop](docs/wireframes/webp/staff-products-desktop.webp) | ![Products mobile](docs/wireframes/webp/staff-products-mobile.webp) |
| Create product | ![Create product desktop](docs/wireframes/webp/staff-product-create-desktop.webp) | ![Create product mobile](docs/wireframes/webp/staff-product-create-mobile.webp) |
| Edit product and manage its images and variants | ![Edit product desktop](docs/wireframes/webp/staff-product-edit-desktop.webp) | ![Edit product mobile](docs/wireframes/webp/staff-product-edit-mobile.webp) |
| Category management | ![Categories desktop](docs/wireframes/webp/staff-categories-desktop.webp) | ![Categories mobile](docs/wireframes/webp/staff-categories-mobile.webp) |
| Create / edit category | ![Category form desktop](docs/wireframes/webp/staff-category-form-desktop.webp) | ![Category form mobile](docs/wireframes/webp/staff-category-form-mobile.webp) |
| Create / edit variant | ![Variant form desktop](docs/wireframes/webp/staff-variant-form-desktop.webp) | ![Variant form mobile](docs/wireframes/webp/staff-variant-form-mobile.webp) |
| Order management | ![Orders desktop](docs/wireframes/webp/staff-orders-desktop.webp) | ![Orders mobile](docs/wireframes/webp/staff-orders-mobile.webp) |
| Order details | ![Staff order details desktop](docs/wireframes/webp/staff-order-detail-desktop.webp) | ![Staff order details mobile](docs/wireframes/webp/staff-order-detail-mobile.webp) |
| Message management | ![Messages desktop](docs/wireframes/webp/staff-messages-desktop.webp) | ![Messages mobile](docs/wireframes/webp/staff-messages-mobile.webp) |
| Message details | ![Message details desktop](docs/wireframes/webp/staff-message-detail-desktop.webp) | ![Message details mobile](docs/wireframes/webp/staff-message-detail-mobile.webp) |
| Newsletter subscribers | ![Newsletter desktop](docs/wireframes/webp/staff-newsletter-desktop.webp) | ![Newsletter mobile](docs/wireframes/webp/staff-newsletter-mobile.webp) |
| Representative deletion confirmation | ![Deletion confirmation desktop](docs/wireframes/webp/staff-delete-confirmation-desktop.webp) | ![Deletion confirmation mobile](docs/wireframes/webp/staff-delete-confirmation-mobile.webp) |

### System and Error Views

| Page / View | Desktop | Mobile |
| --- | --- | --- |
| Representative branded error page — 403, CSRF, 404 and 500 | ![Error page desktop](docs/wireframes/webp/branded-error-desktop.webp) | ![Error page mobile](docs/wireframes/webp/branded-error-mobile.webp) |

<!-- Further README sections to be added. -->
