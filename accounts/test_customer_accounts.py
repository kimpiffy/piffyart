from decimal import Decimal
from urllib.parse import urlsplit

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, TestCase
from django.urls import reverse

from shop.models import Category, Order, OrderItem, Product


class CustomerAccountTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username="customer", email="customer@example.com", password="A-strong-passphrase-47"
        )
        cls.other = get_user_model().objects.create_user(
            username="other", email="other@example.com", password="Another-strong-passphrase-84"
        )
        category = Category.objects.create(name="Account artwork")
        cls.product = Product.objects.create(
            category=category, title="Current title", price=Decimal("45.00")
        )
        cls.order = Order.objects.create(user=cls.user, total_price=Decimal("24.00"))
        OrderItem.objects.create(
            order=cls.order, product=cls.product, product_title="Original title",
            variant_description="Original variant", unit_price=Decimal("12.00"), quantity=2,
        )
        cls.other_order = Order.objects.create(user=cls.other, total_price=Decimal("7.00"))
        cls.guest_order = Order.objects.create(
            email=cls.user.email, total_price=Decimal("9.00")
        )

    def test_registration_validates_and_creates_customer_without_claiming_guest_orders(self):
        response = self.client.post(reverse("register"), {
            "email": self.user.email.upper(),
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 0)
        response = self.client.post(reverse("register"), {
            "email": "new@example.com",
        })
        self.assertEqual(response.status_code, 302)
        self.assertFalse(get_user_model().objects.filter(email="new@example.com").exists())
        self.assertEqual(len(mail.outbox), 1)
        self.guest_order.refresh_from_db()
        self.assertIsNone(self.guest_order.user_id)

    def test_registration_rejects_bad_email_and_password(self):
        response = self.client.post(reverse("register"), {
            "username": "newcustomer", "email": "not-an-email",
            "password1": "123", "password2": "different",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Enter a valid email address")
        self.assertFalse(get_user_model().objects.filter(username="newcustomer").exists())

    def test_empty_registration_shows_required_field_errors(self):
        response = self.client.post(reverse("register"), {})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This field is required")
        self.assertContains(response, '<label class="login-label" for="id_email">Email</label>', html=True)
        self.assertContains(response, 'placeholder="Email"')
        self.assertContains(response, '<button type="submit" class="contact-btn">send link</button>', html=True)

    def test_password_reset_form_renders_accessible_email_and_errors(self):
        response = self.client.post(reverse("password_reset"), {"email": "not-an-email"})
        self.assertContains(response, "Enter a valid email address")
        self.assertContains(response, '<label class="login-label" for="id_email">Email</label>', html=True)
        self.assertContains(response, 'placeholder="Email"')
        self.assertContains(response, '<button type="submit" class="contact-btn">send link</button>', html=True)

    def test_authenticated_users_are_redirected_from_login_and_registration(self):
        self.client.force_login(self.user)
        for name in ("login", "register"):
            with self.subTest(name=name):
                self.assertRedirects(self.client.get(reverse(name)), reverse("dashboard"))

    def test_login_invalid_credentials_and_post_only_logout(self):
        response = self.client.post(reverse("login"), {
            "username": self.user.username, "password": "wrong"
        })
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.client.login(username=self.user.username, password="A-strong-passphrase-47")
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("logout")), reverse("login"))

    def test_customer_dashboard_shows_only_owned_orders_and_purchase_snapshots(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "Original title")
        self.assertContains(response, "Original variant")
        self.assertContains(response, "12.00")
        self.assertNotContains(response, "Current title")
        self.assertContains(response, f"Order #{self.order.pk}")
        self.assertNotContains(response, f"Order #{self.other_order.pk}")
        self.assertNotContains(response, f"Order #{self.guest_order.pk}")

    def test_staff_can_view_only_their_owned_orders_and_return_to_dashboard(self):
        staff = get_user_model().objects.create_user(
            username="staff-history", email="staff-history@example.test",
            password="Staff-history-password-27!", is_staff=True,
        )
        own = Order.objects.create(user=staff, total_price=Decimal("15.00"))
        guest = Order.objects.create(email=staff.email, total_price=Decimal("16.00"))
        history = reverse("customer_order_history")
        self.assertEqual(self.client.get(history).status_code, 302)
        self.client.force_login(staff)
        dashboard = self.client.get(reverse("dashboard"))
        self.assertContains(dashboard, history)
        self.assertContains(dashboard, "/shop/manage/products/")
        response = self.client.get(history)
        self.assertContains(response, f"Order #{own.pk}")
        self.assertNotContains(response, f"Order #{self.order.pk}")
        self.assertNotContains(response, f"Order #{guest.pk}")
        self.assertContains(response, reverse("dashboard"))
        self.assertIn("no-store", response["Cache-Control"])
        detail = self.client.get(reverse("customer_order_detail", args=[own.pk]))
        self.assertContains(detail, history)
        self.assertEqual(self.client.get(reverse("customer_order_detail", args=[guest.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("customer_order_detail", args=[self.order.pk])).status_code, 404)
        guest.refresh_from_db()
        self.assertIsNone(guest.user_id)

    def test_staff_order_history_empty_state(self):
        staff = get_user_model().objects.create_user(username="empty-staff", is_staff=True)
        self.client.force_login(staff)
        self.assertContains(self.client.get(reverse("customer_order_history")), "You have no orders yet")

    def test_history_requires_login_and_other_customer_order_is_not_accessible(self):
        detail = reverse("customer_order_detail", args=[self.other_order.pk])
        self.assertEqual(self.client.get(detail).status_code, 302)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.assertEqual(self.client.get(reverse("customer_order_detail", args=[self.order.pk])).status_code, 200)

    def test_customer_pages_are_not_cacheable(self):
        self.client.force_login(self.user)
        for url in (reverse("dashboard"), reverse("customer_order_detail", args=[self.order.pk])):
            with self.subTest(url=url):
                self.assertIn("no-store", self.client.get(url)["Cache-Control"])

    def test_legacy_missing_sale_details_are_not_replaced_by_current_catalogue(self):
        OrderItem.objects.create(order=self.order, product=self.product, quantity=1)
        self.client.force_login(self.user)
        response = self.client.get(reverse("customer_order_detail", args=[self.order.pk]))
        self.assertContains(response, "Historical product details unavailable")
        self.assertContains(response, "price unavailable")
        self.assertNotContains(response, "Current title")

    def test_customer_cannot_reach_staff_management(self):
        self.client.force_login(self.user)
        for path in ("/shop/manage/products/", "/shop/manage/categories/", "/shop/manage/orders/",
                     "/accounts/dashboard/messages/", "/accounts/dashboard/newsletter/"):
            with self.subTest(path=path):
                self.assertNotEqual(self.client.get(path).status_code, 200)
        self.assertNotContains(self.client.get(reverse("dashboard")), "/shop/manage/")

    def test_staff_dashboard_rejects_customer_without_login_redirect_loop(self):
        self.client.force_login(self.user)
        for name in ("dashboard_messages", "dashboard_newsletter"):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 403)

    def test_password_reset_is_private_and_invalidates_used_token(self):
        response = self.client.post(reverse("password_reset"), {"email": self.user.email})
        self.assertRedirects(response, reverse("password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)
        url = next(word for word in mail.outbox[0].body.split() if "/reset/" in word)
        path = url.split("testserver", 1)[1]
        response = self.client.get(path)
        self.assertEqual(response.status_code, 302)
        confirm_path = response.url
        response = self.client.post(confirm_path, {
            "new_password1": "A-new-strong-passphrase-58",
            "new_password2": "A-new-strong-passphrase-58",
        })
        self.assertRedirects(response, reverse("password_reset_complete"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("A-new-strong-passphrase-58"))
        self.assertContains(self.client.get(path, follow=True), "invalid")
        self.client.post(reverse("password_reset"), {"email": "unknown@example.com"})
        self.assertEqual(len(mail.outbox), 1)

    def test_authentication_forms_require_csrf(self):
        client = Client(enforce_csrf_checks=True)
        for name in ("register", "login", "password_reset"):
            with self.subTest(name=name):
                self.assertEqual(client.post(reverse(name), {}).status_code, 403)

    def test_account_views_share_contact_styling(self):
        self.client.post(reverse("register"), {"email": "new-visual@example.test"})
        verification_path = urlsplit(next(
            word for word in mail.outbox[-1].body.split() if "/verify/" in word
        )).path
        verification = self.client.get(verification_path)
        self.client.post(reverse("password_reset"), {"email": self.user.email})
        reset_path = urlsplit(next(
            word for word in mail.outbox[-1].body.split() if "/reset/" in word
        )).path
        reset = self.client.get(reset_path)
        urls = [
            reverse("login"), reverse("staff_login"), reverse("register"),
            reverse("registration_done"), verification.url,
            "/accounts/verify/invalid-token/", reverse("password_reset"),
            reverse("password_reset_done"), reset.url,
            reset_path.rsplit("/", 2)[0] + "/invalid/",
            reverse("password_reset_complete"),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, '<body class="d-flex flex-column min-vh-100 account-page">')
                self.assertContains(response, '<nav id="navbar"')
                self.assertContains(response, "css/login.css")
                if url != reverse("staff_login"):
                    self.assertContains(response, 'class="contact-title"')

        self.client.force_login(self.user)
        for url in (reverse("dashboard"), reverse("customer_order_detail", args=[self.order.pk])):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, '<body class="d-flex flex-column min-vh-100 account-page">')
                self.assertContains(response, '<nav id="navbar"')
                self.assertContains(response, "css/login.css")
                self.assertContains(response, 'class="contact-title"')

    def test_password_setup_keeps_accessible_guidance_and_errors(self):
        self.client.post(reverse("register"), {"email": "new-setup@example.test"})
        path = urlsplit(next(word for word in mail.outbox[-1].body.split() if "/verify/" in word)).path
        confirmation = self.client.get(path)
        response = self.client.post(confirmation.url, {
            "new_password1": "Strong-password-example-42!",
            "new_password2": "Different-password-example-42!",
        })
        self.assertContains(response, 'for="id_new_password1"')
        self.assertContains(response, 'id="id_new_password1_helptext"')
        self.assertContains(response, 'aria-describedby="id_new_password1_helptext"')
        self.assertContains(response, "The two password fields")
        self.assertContains(response, 'class="contact-btn"')

    def test_verification_success_uses_the_login_message(self):
        self.client.post(reverse("register"), {"email": "new-verified@example.test"})
        path = urlsplit(next(word for word in mail.outbox[-1].body.split() if "/verify/" in word)).path
        confirmation = self.client.get(path)
        response = self.client.post(confirmation.url, {
            "new_password1": "Strong-password-example-42!",
            "new_password2": "Strong-password-example-42!",
        }, follow=True)
        self.assertContains(response, "Your email is verified and your account is ready.")
        self.assertContains(response, 'class="alert alert-secondary"')
        self.assertContains(response, "css/login.css")
        self.assertContains(response, '<body class="d-flex flex-column min-vh-100 account-page">')
        self.assertContains(response, '<nav id="navbar"')

    def test_empty_account_history_uses_the_account_layout(self):
        empty_user = get_user_model().objects.create_user(username="empty-history")
        self.client.force_login(empty_user)
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, 'class="contact-title"')
        self.assertContains(response, "You have no orders yet.")
        self.assertContains(response, '<body class="d-flex flex-column min-vh-100 account-page">')
        self.assertContains(response, '<nav id="navbar"')
