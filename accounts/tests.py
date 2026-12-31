from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from pages.models import ContactMessage, NewsletterSubscriber
from shop.models import Category, Order, Product, ProductVariant
from .forms import LoginForm


class StaffNavigationConsistencyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = get_user_model().objects.create_user(
            username="navigation-staff", is_staff=True
        )
        cls.customer = get_user_model().objects.create_user(username="navigation-customer")
        category = Category.objects.create(name="Navigation category")
        product = Product.objects.create(title="Navigation product", category=category, price="5.00")
        variant = ProductVariant.objects.create(product=product, name="Small")
        cls.order = Order.objects.create(total_price="5.00")
        message = ContactMessage.objects.create(
            full_name="Visitor", email="visitor@example.com", query_related="art", message="Hello"
        )
        subscriber = NewsletterSubscriber.objects.create(email="subscriber@example.com")
        cls.pages = (
            ("shop:manage_products", []),
            ("shop:add_product", []),
            ("shop:edit_product", [product.pk]),
            ("shop:manage_categories", []),
            ("shop:add_category", []),
            ("shop:edit_category", [category.pk]),
            ("shop:add_variant", [product.pk]),
            ("shop:edit_variant", [variant.pk]),
            ("dashboard_messages", []),
            ("dashboard_message_detail", [message.pk]),
            ("dashboard_message_delete", [message.pk]),
            ("dashboard_newsletter", []),
            ("dashboard_newsletter_delete", [subscriber.pk]),
            ("shop:manage_orders", []),
        )

    def test_shared_navigation_on_other_staff_management_pages(self):
        self.client.force_login(self.staff)
        for name, args in self.pages:
            with self.subTest(page=name):
                response = self.client.get(reverse(name, args=args))
                self.assertContains(response, 'aria-label="Dashboard navigation"', count=1)
                self.assertContains(response, 'id="shopDropdown"', count=1)
                self.assertContains(response, 'id="contactDropdown"', count=1)
                for destination in (
                    "dashboard", "shop:manage_products", "shop:manage_categories",
                    "shop:manage_orders", "dashboard_messages", "dashboard_newsletter",
                ):
                    self.assertContains(response, f'href="{reverse(destination)}"')

    def test_dashboard_and_order_detail_keep_original_navigation(self):
        self.client.force_login(self.staff)
        for name, args in (
            ("dashboard", []),
            ("shop:order_detail", [self.order.pk]),
        ):
            with self.subTest(page=name):
                response = self.client.get(reverse(name, args=args))
                self.assertContains(response, '<nav id="navbar"', count=1)
                self.assertNotContains(response, 'aria-label="Dashboard navigation"')

    def test_customer_dashboard_and_staff_login_do_not_show_staff_navigation(self):
        self.client.force_login(self.customer)
        self.assertNotContains(self.client.get(reverse("dashboard")), 'aria-label="Dashboard navigation"')
        self.assertNotContains(self.client.get(reverse("staff_login")), 'aria-label="Dashboard navigation"')


class LoginFormRegressionTests(TestCase):
    def test_login_form_disables_autocapitalization(self):
        form = LoginForm()
        self.assertEqual(form.fields["username"].widget.attrs["autocapitalize"], "none")
        self.assertEqual(form.fields["username"].widget.attrs["autocorrect"], "off")
        self.assertEqual(form.fields["username"].widget.attrs["spellcheck"], "false")
        self.assertEqual(form.fields["username"].widget.attrs["autocomplete"], "username")

    def test_login_page_renders_custom_form_attributes(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn('autocapitalize="none"', html)
        self.assertIn('autocomplete="username"', html)

    def test_login_page_has_accessible_fields_and_shows_login_errors(self):
        response = self.client.post(reverse("login"), {"username": "missing", "password": "wrong"})
        self.assertContains(response, '<h1 class="contact-title">customers</h1>', html=True)
        self.assertContains(response, '<label class="login-label" for="id_username">Username or email</label>', html=True)
        self.assertContains(response, '<label class="login-label" for="id_password">Password</label>', html=True)
        self.assertContains(response, 'placeholder="Username or email"')
        self.assertContains(response, 'placeholder="Password"')
        self.assertContains(response, '<button type="submit" class="contact-btn">log in</button>', html=True)
        self.assertContains(response, "Please enter a correct")


class DashboardMutationSecurityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.staff = User.objects.create_user(username="dashboard-staff", is_staff=True)
        cls.customer = User.objects.create_user(username="dashboard-customer")
        cls.message = ContactMessage.objects.create(
            full_name="Visitor", email="visitor@example.com",
            query_related="art", message="Hello", admin_notes="Existing notes",
        )
        cls.subscriber = NewsletterSubscriber.objects.create(email="subscriber@example.com")

    def setUp(self):
        self.client.force_login(self.staff)

    def test_staff_dashboard_uses_account_layout_and_retains_all_links(self):
        response = self.client.get(reverse("dashboard"))
        self.assertTemplateUsed(response, "registration/account_base.html")
        self.assertContains(response, '<h1 class="contact-title">Dashboard</h1>', html=True)
        self.assertNotContains(response, 'id="tessellatedBg"')
        for name in (
            "shop:manage_products", "shop:manage_categories", "shop:manage_orders",
            "dashboard_messages", "dashboard_newsletter", "customer_order_history",
        ):
            with self.subTest(name=name):
                self.assertContains(response, f'href="{reverse(name)}"')

    def test_message_and_newsletter_management_use_scoped_theme(self):
        for name, args in (
            ("dashboard_messages", []),
            ("dashboard_message_detail", [self.message.pk]),
            ("dashboard_message_delete", [self.message.pk]),
            ("dashboard_newsletter", []),
            ("dashboard_newsletter_delete", [self.subscriber.pk]),
        ):
            with self.subTest(name=name):
                response = self.client.get(reverse(name, args=args))
                self.assertContains(response, 'staff-management')
                self.assertContains(response, 'css/management.css')
                if name not in ("dashboard_messages",):
                    self.assertContains(response, 'management-delete"')

    def test_shared_management_navigation_has_keyboard_buttons_and_destinations(self):
        for page in ("shop:manage_products", "shop:manage_orders", "dashboard_messages"):
            with self.subTest(page=page):
                response = self.client.get(reverse(page))
                for dropdown_id, label in (("shopDropdown", "Shop"), ("contactDropdown", "Contact")):
                    self.assertContains(
                        response,
                        f'<button class="nav-link dropdown-toggle" type="button" '
                        f'id="{dropdown_id}" data-bs-toggle="dropdown" '
                        f'data-bs-display="static" aria-expanded="false">{label}</button>',
                        html=True,
                    )
                    self.assertContains(response, f'aria-labelledby="{dropdown_id}"')
                self.assertContains(
                    response,
                    f'<a class="navbar-brand" href="{reverse("dashboard")}"><span>Dashboard</span></a>',
                    html=True,
                )
                for destination, label in (
                    ("shop:manage_products", "Products"),
                    ("shop:manage_categories", "Categories"),
                    ("shop:manage_orders", "Orders"),
                    ("dashboard_messages", "Messages"),
                    ("dashboard_newsletter", "Newsletter"),
                ):
                    self.assertContains(
                        response,
                        f'<a class="dropdown-item" href="{reverse(destination)}">{label}</a>',
                        html=True,
                    )

    def test_shared_management_navigation_destinations_are_accessible(self):
        for destination in (
            "dashboard", "shop:manage_products", "shop:manage_categories",
            "shop:manage_orders", "dashboard_messages", "dashboard_newsletter",
        ):
            with self.subTest(destination=destination):
                self.assertEqual(self.client.get(reverse(destination)).status_code, 200)

    def test_shared_management_logout_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        response = client.get(reverse("shop:manage_products"))
        self.assertContains(
            response,
            f'<form method="post" action="{reverse("logout")}">',
        )
        self.assertEqual(client.post(reverse("logout")).status_code, 403)
        response = client.post(
            reverse("logout"), HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value
        )
        self.assertRedirects(response, reverse("login"))
        self.assertNotIn("_auth_user_id", client.session)

    def test_dashboard_bottom_logout_uses_csrf_protected_post(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        response = client.get(reverse("dashboard"))
        html = response.content.decode()
        form = html.split(f'<form method="post" action="{reverse("logout")}" class="contact-form account-logout">', 1)[1].split("</form>", 1)[0]
        self.assertIn('name="csrfmiddlewaretoken"', form)
        self.assertIn(">Log out</button>", form)
        self.assertEqual(client.post(reverse("logout")).status_code, 403)
        response = client.post(reverse("logout"), HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value)
        self.assertRedirects(response, reverse("login"))
        self.assertNotIn("_auth_user_id", client.session)

    def test_get_message_detail_does_not_mark_read(self):
        response = self.client.get(reverse("dashboard_message_detail", args=[self.message.pk]))
        self.assertEqual(response.status_code, 200)
        self.message.refresh_from_db()
        self.assertFalse(self.message.is_read)

    def test_opening_message_via_post_marks_read_without_erasing_notes(self):
        response = self.client.post(
            reverse("dashboard_message_detail", args=[self.message.pk]), {"action": "open"}
        )
        self.assertEqual(response.status_code, 302)
        self.message.refresh_from_db()
        self.assertTrue(self.message.is_read)
        self.assertEqual(self.message.admin_notes, "Existing notes")

    def test_message_list_opens_with_post(self):
        response = self.client.get(reverse("dashboard_messages"))
        html = response.content.decode()
        url = reverse("dashboard_message_detail", args=[self.message.pk])
        self.assertNotIn(f'href="{url}"', html)
        self.assertIn(f'action="{url}"', html)
        self.assertContains(response, 'method="post"')

    def test_get_delete_confirmations_do_not_delete(self):
        for name, obj in (
            ("dashboard_message_delete", self.message),
            ("dashboard_newsletter_delete", self.subscriber),
        ):
            with self.subTest(endpoint=name):
                response = self.client.get(reverse(name, args=[obj.pk]))
                self.assertEqual(response.status_code, 200)
                self.assertTrue(type(obj).objects.filter(pk=obj.pk).exists())

    def test_unauthorized_posts_do_not_change_messages_or_subscribers(self):
        for user in (None, self.customer):
            self.client.logout()
            if user:
                self.client.force_login(user)
            for name, obj, data in (
                ("dashboard_message_detail", self.message, {"admin_notes": "Changed", "mark_replied": "1"}),
                ("dashboard_message_detail", self.message, {"action": "open"}),
                ("dashboard_message_delete", self.message, {}),
                ("dashboard_newsletter_delete", self.subscriber, {}),
            ):
                with self.subTest(user=user, endpoint=name, data=data):
                    response = self.client.post(reverse(name, args=[obj.pk]), data)
                    self.assertIn(response.status_code, (302, 403))
                    self.message.refresh_from_db()
                    self.assertFalse(self.message.is_read)
                    self.assertFalse(self.message.is_replied)
                    self.assertEqual(self.message.admin_notes, "Existing notes")
                    self.assertTrue(NewsletterSubscriber.objects.filter(pk=self.subscriber.pk).exists())

    def test_dashboard_posts_require_csrf_and_allow_valid_tokens(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        for name, obj, data in (
            ("dashboard_message_detail", self.message, {"action": "open"}),
            ("dashboard_message_detail", self.message, {"admin_notes": "Changed"}),
            ("dashboard_message_delete", self.message, {}),
            ("dashboard_newsletter_delete", self.subscriber, {}),
        ):
            with self.subTest(endpoint=name, data=data):
                response = client.post(reverse(name, args=[obj.pk]), data)
                self.assertEqual(response.status_code, 403)
        self.message.refresh_from_db()
        self.assertFalse(self.message.is_read)
        self.assertEqual(self.message.admin_notes, "Existing notes")
        self.assertTrue(NewsletterSubscriber.objects.filter(pk=self.subscriber.pk).exists())

        client.get(reverse("dashboard_messages"))
        token = client.cookies["csrftoken"].value
        response = client.post(
            reverse("dashboard_message_detail", args=[self.message.pk]),
            {"action": "open"}, HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 302)
        self.message.refresh_from_db()
        self.assertTrue(self.message.is_read)
        for name, obj in (
            ("dashboard_message_delete", self.message),
            ("dashboard_newsletter_delete", self.subscriber),
        ):
            response = client.post(
                reverse(name, args=[obj.pk]), {"confirm_delete": "yes"}, HTTP_X_CSRFTOKEN=token
            )
            self.assertEqual(response.status_code, 302)
            self.assertFalse(type(obj).objects.filter(pk=obj.pk).exists())
