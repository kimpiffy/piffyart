from pathlib import Path
import re

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from shop.models import Category, Product

from .forms import ContactMessageForm
from .models import ContactMessage, NewsletterSubscriber


class ContactInputTests(TestCase):
    def test_other_is_available_without_javascript_and_has_accessible_names(self):
        response = self.client.get(reverse("pages:contact"))
        self.assertContains(response, '<div class="field field-full" id="otherWrap">')
        self.assertContains(response, 'aria-label="Query related to"')
        self.assertContains(response, 'aria-label="Please specify your query"')
        self.assertContains(response, '<noscript>')

    def test_invalid_other_submission_preserves_values_and_associates_errors(self):
        data = {
            "full_name": "Synthetic visitor",
            "email": "visitor@example.test",
            "query_related": "other",
            "other_specify": "",
            "message": "A return enquiry",
            "newsletter": "on",
        }
        response = self.client.post(reverse("pages:contact"), data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<div class="field field-full" id="otherWrap">')
        self.assertContains(response, 'aria-describedby="id_other_specify_error"')
        self.assertContains(response, 'id="id_other_specify_error"')
        self.assertContains(response, "Please specify your query.")
        form = response.context["form"]
        self.assertEqual(form["query_related"].value(), "other")
        self.assertEqual(form["full_name"].value(), data["full_name"])
        self.assertEqual(form["message"].value(), data["message"])
        self.assertTrue(form["newsletter"].value())
        self.assertFalse(ContactMessage.objects.exists())

    def test_invalid_other_submission_preserves_the_specified_value(self):
        response = self.client.post(reverse("pages:contact"), {
            "full_name": "Synthetic visitor",
            "email": "invalid",
            "query_related": "other",
            "other_specify": "Order return",
            "message": "Previously entered text",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["form"]["other_specify"].value(), "Order return")
        self.assertContains(response, 'value="Order return"')
        self.assertContains(response, 'aria-describedby="id_email_error"')

    def test_non_other_submission_and_newsletter_opt_in(self):
        response = self.client.post(reverse("pages:contact"), {
            "full_name": "Synthetic visitor",
            "email": "visitor@example.test",
            "query_related": "art",
            "message": "An enquiry",
            "newsletter": "on",
        })
        self.assertRedirects(response, reverse("pages:contact"))
        message = ContactMessage.objects.get()
        self.assertEqual(message.query_related, "art")
        self.assertEqual(message.other_specify, "")
        self.assertEqual(message.subscriber, NewsletterSubscriber.objects.get(email=message.email))

    def test_email_disables_text_correction_and_supports_autofill(self):
        attrs = ContactMessageForm().fields["email"].widget.attrs
        self.assertEqual(attrs.get("autocapitalize"), "none")
        self.assertEqual(attrs.get("autocorrect"), "off")
        self.assertEqual(attrs.get("spellcheck"), "false")
        self.assertEqual(attrs.get("autocomplete"), "email")

    def test_return_prefill_accepts_only_positive_order_numbers(self):
        response = self.client.get(reverse("pages:contact"))
        self.assertIsNone(response.context["form"]["message"].value())
        for value in ("0", "-1", "12abc", "<script>alert(1)</script>", "9" * 20):
            with self.subTest(value=value):
                self.assertEqual(
                    self.client.get(reverse("pages:contact"), {"return_order": value}).status_code,
                    400,
                )

    def test_invalid_contact_post_preserves_entered_message_with_return_query(self):
        response = self.client.post(
            reverse("pages:contact") + "?return_order=123",
            {"message": "My edited return request"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["form"]["message"].value(), "My edited return request")


class ContactSuccessModalTests(TestCase):
    def test_success_renders_initially_inert_named_dialog_with_or_without_opt_in(self):
        for newsletter in ("", "on"):
            with self.subTest(newsletter=newsletter):
                response = self.client.post(reverse("pages:contact"), {
                    "full_name": "Synthetic visitor",
                    "email": "visitor@example.test",
                    "query_related": "art",
                    "message": "An enquiry",
                    "newsletter": newsletter,
                }, follow=True)
                self.assertRedirects(response, reverse("pages:contact"))
                html = response.content.decode()
                modal = html.split('<div class="contact-modal-overlay"', 1)[1].split(">", 1)[0]
                self.assertIn('role="dialog"', modal)
                self.assertIn('aria-modal="true"', modal)
                self.assertIn('aria-label="Message sent"', modal)
                self.assertIn('aria-describedby="contactModalDescription"', modal)
                self.assertIn('aria-hidden="true"', modal)
                self.assertIn("inert", modal)
                self.assertContains(response, 'id="contactModalDescription"')
                self.assertContains(response, "I aim to reply within 1–3 working days.")
                self.assertContains(response, "In the meantime, check out my socials:")
        self.assertEqual(ContactMessage.objects.count(), 2)
        self.assertEqual(NewsletterSubscriber.objects.count(), 1)

    def test_invalid_submission_does_not_render_success_modal(self):
        response = self.client.post(reverse("pages:contact"), {
            "full_name": "Synthetic visitor",
            "email": "invalid",
            "query_related": "art",
            "message": "An enquiry",
            "newsletter": "on",
        })
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="contactModal"')
        self.assertFalse(ContactMessage.objects.exists())
        self.assertFalse(NewsletterSubscriber.objects.exists())


class HomepageNavigationTests(TestCase):
    def test_cart_quantity_is_in_the_accessible_cart_link(self):
        session = self.client.session
        session["cart"] = {"fixture": {"quantity": 2}}
        session.save()
        response = self.client.get(reverse("shop:shop_index"))
        html = response.content.decode()
        cart_link = html.split('class="cart-icon-fixed"', 1)[1].split("</a>", 1)[0]
        self.assertIn('aria-label="Cart, 2 items"', cart_link)
        self.assertIn('class="cart-count-badge">2</span>', cart_link)

    def test_footer_navigation_contains_requested_links(self):
        response = self.client.get(reverse("pages:home"))
        html = response.content.decode()
        footer_nav = html.split('<nav class="footer-nav"', 1)[1].split("</nav>", 1)[0]
        links = re.findall(r'<a class="footer-link" href="([^"]+)">([^<]+)</a>', footer_nav)

        self.assertEqual(links, [
            (reverse("pages:about"), "ABOUT"),
            (reverse("shop:shop_index"), "SHOP"),
            (reverse("pages:contact"), "CONTACT"),
            (reverse("login"), "LOGIN"),
        ])

    def test_public_navigation_for_anonymous_customer_and_staff(self):
        users = get_user_model()
        customer = users.objects.create_user(username="navigation-customer")
        staff = users.objects.create_user(username="navigation-staff", is_staff=True)
        public_urls = (
            reverse("pages:home"),
            reverse("pages:about"),
            reverse("pages:contact"),
            reverse("portfolio:art"),
            reverse("portfolio:digital"),
            reverse("portfolio:people"),
            reverse("portfolio:art_project_detail", args=["polycephaly"]),
            reverse("community_project_detail", args=["wishing-tree"]),
        )
        for user, destination, label in (
            (None, "login", "LOGIN"),
            (customer, "dashboard", "ACCOUNT"),
            (staff, "customer_order_history", "ACCOUNT"),
        ):
            if user:
                self.client.force_login(user)
            else:
                self.client.logout()
            for url in (
                *public_urls, reverse("shop:shop_index"), reverse("shop:cart"),
                reverse("shop:cancel"), reverse("shop:success"),
            ):
                with self.subTest(user=label, url=url):
                    response = self.client.get(url)
                    self.assertEqual(response.status_code, 200)
                    html = response.content.decode()
                    footer = html.split('<nav class="footer-nav"', 1)[1].split("</nav>", 1)[0]
                    self.assertIn(f'href="{reverse(destination)}">{label}</a>', footer)
                    self.assertNotIn(reverse("staff_login"), html)
                    if url in public_urls:
                        self.assertNotIn('class="cart-nav-shell"', html)
                    else:
                        cart = html.split('<div class="cart-nav-shell"', 1)[1].split("</div>", 1)[0]
                        self.assertIn(f'href="{reverse(destination)}">{"Account" if user else "Log in"}</a>', cart)
                        self.assertIn('class="cart-icon-fixed"', cart)

    def test_guest_login_is_next_to_cart_on_shop_pages_only(self):
        category = Category.objects.create(name="Navigation test")
        product = Product.objects.create(title="Navigation test", category=category, price="1.00")
        urls = [
            reverse("pages:home"),
            reverse("shop:shop_index"),
            reverse("shop:product_detail", args=[product.slug]),
            reverse("shop:cart"),
            reverse("shop:cancel"),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                menu = html.split('<div class="collapse navbar-collapse nav-panel"', 1)[1].split("</nav>", 1)[0]
                self.assertNotIn(reverse("login"), menu)
                if url != reverse("pages:home"):
                    cart = html.split('<div class="cart-nav-shell"', 1)[1].split("</div>", 1)[0]
                    self.assertIn(f'<a class="cart-login picnic-interactive" href="{reverse("login")}">Log in</a>', cart)
                    self.assertIn('class="cart-icon-fixed"', cart)
                else:
                    self.assertNotIn('class="cart-login"', html)

    def test_authenticated_account_is_next_to_cart_on_shop_pages_only(self):
        user = get_user_model().objects.create_user(username="customer", password="testpass123")
        category = Category.objects.create(name="Account navigation test")
        product = Product.objects.create(title="Account navigation test", category=category, price="1.00")
        self.client.force_login(user)
        for url in (
            reverse("pages:home"),
            reverse("shop:shop_index"),
            reverse("shop:product_detail", args=[product.slug]),
            reverse("shop:cart"),
            reverse("shop:cancel"),
        ):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                menu = html.split('<div class="collapse navbar-collapse nav-panel"', 1)[1].split("</nav>", 1)[0]
                self.assertNotIn(f'href="{reverse("dashboard")}">Account</a>', menu)
                if url != reverse("pages:home"):
                    cart = html.split('<div class="cart-nav-shell"', 1)[1].split("</div>", 1)[0]
                    self.assertIn(f'<a class="cart-login picnic-interactive" href="{reverse("dashboard")}">Account</a>', cart)
                    self.assertIn('class="cart-icon-fixed"', cart)
                    self.assertNotIn(f'href="{reverse("login")}"', cart)
                else:
                    self.assertNotIn('class="cart-login', html)

    def test_homepage_bio_modal_keeps_live_links_without_styles(self):
        response = self.client.get(reverse("pages:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "data-url-art=")
        self.assertContains(response, "data-url-digital=")
        self.assertContains(response, "data-url-community=")
        self.assertContains(response, 'data-url-shop="/shop/"')
        self.assertContains(response, 'data-key="shop" href="/shop/"')
        self.assertContains(response, "data-url-contact=")
        self.assertNotContains(response, "data-url-style=")

        for route_name in (
            "portfolio:art",
            "portfolio:digital",
            "portfolio:people",
            "shop:shop_index",
            "pages:contact",
        ):
            with self.subTest(route=route_name):
                linked_page = self.client.get(reverse(route_name))
                self.assertEqual(linked_page.status_code, 200)

        project_root = Path(__file__).resolve().parent.parent
        for script in (
            "static/js/about/orbit.desktop.js",
            "static/js/about/orbit.mobile.static.js",
        ):
            source = (project_root / script).read_text()
            self.assertNotIn("/work/styles/", source)
            self.assertNotIn("styleLink", source)


class NotFoundPageTests(TestCase):
    @override_settings(DEBUG=False)
    def test_unknown_url_renders_branded_404_with_home_link(self):
        response = self.client.get("/page-that-does-not-exist/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")
        self.assertContains(response, '<h1 class="contact-title">404</h1>', status_code=404, html=True)
        self.assertContains(response, f'href="{reverse("pages:home")}"', status_code=404)
