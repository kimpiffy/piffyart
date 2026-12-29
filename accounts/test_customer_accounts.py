from decimal import Decimal
from urllib.parse import urlencode, urlsplit

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, TestCase
from django.urls import reverse

from pages.models import ContactMessage
from shop.models import Category, Order, OrderItem, Product

from .models import VerifiedCustomerEmail
from .security import email_key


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

    def test_existing_email_verification_remains_available_without_login_links(self):
        for name in ("login", "staff_login"):
            with self.subTest(name=name):
                self.assertNotContains(self.client.get(reverse(name)), reverse("legacy_email_request"))
        self.assertEqual(self.client.get(reverse("legacy_email_request")).status_code, 200)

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

    def test_customer_order_presentation_identifies_history_number_and_back_link(self):
        self.client.force_login(self.user)
        history = self.client.get(reverse("customer_order_history"))
        self.assertContains(history, 'class="customer-history"')
        self.assertContains(history, 'class="customer-history-heading"')
        self.assertContains(history, f'class="customer-order-number">Order #{self.order.pk}</a>')
        detail = self.client.get(reverse("customer_order_detail", args=[self.order.pk]))
        self.assertContains(detail, 'class="customer-order-back"')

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

    def test_account_logout_follows_order_history_and_remains_post_only(self):
        staff = get_user_model().objects.create_user(username="logout-staff", is_staff=True)
        for user, last_content in (
            (self.user, f"Order #{self.order.pk}"),
            (staff, "You have no orders yet."),
        ):
            with self.subTest(user=user.username):
                client = Client()
                client.force_login(user)
                response = client.get(reverse("customer_order_history"))
                html = response.content.decode()
                self.assertGreater(html.index(f'action="{reverse("logout")}"'), html.index(last_content))
                self.assertEqual(client.get(reverse("logout")).status_code, 405)
                self.assertRedirects(client.post(reverse("logout")), reverse("login"))
                self.assertNotIn("_auth_user_id", client.session)

    def test_staff_customer_login_opens_own_account_and_keeps_staff_access(self):
        staff = get_user_model().objects.create_user(
            username="staff-customer", email="staff-customer@example.test",
            password="Staff-customer-password-27!", is_staff=True,
        )
        own = Order.objects.create(user=staff, total_price=Decimal("15.00"))
        guest = Order.objects.create(email=staff.email, total_price=Decimal("16.00"))
        response = self.client.post(reverse("login"), {
            "username": staff.username, "password": "Staff-customer-password-27!",
        })
        self.assertRedirects(response, reverse("customer_order_history"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), staff.pk)
        history = self.client.get(response.url)
        self.assertContains(history, f"Order #{own.pk}")
        self.assertNotContains(history, f"Order #{self.order.pk}")
        self.assertNotContains(history, f"Order #{guest.pk}")
        self.assertContains(history, reverse("dashboard"))
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("shop:manage_products")).status_code, 200)
        shop = self.client.get(reverse("shop:shop_index"))
        self.assertContains(shop, f'href="{reverse("customer_order_history")}">Account</a>')
        self.assertRedirects(self.client.get(reverse("login")), reverse("customer_order_history"))
        guest.refresh_from_db()
        self.assertIsNone(guest.user_id)

    def test_staff_login_uses_dashboard_and_nonstaff_cannot_use_staff_login(self):
        staff = get_user_model().objects.create_user(
            username="staff-entry", password="Staff-entry-password-27!", is_staff=True,
        )
        rejected = self.client.post(reverse("staff_login"), {
            "username": self.user.username, "password": "A-strong-passphrase-47",
        })
        self.assertContains(rejected, "Please enter a correct")
        self.assertNotIn("_auth_user_id", self.client.session)
        response = self.client.post(reverse("staff_login"), {
            "username": staff.username, "password": "Staff-entry-password-27!",
        })
        self.assertRedirects(response, reverse("dashboard"))
        self.assertContains(self.client.get(response.url), reverse("customer_order_history"))
        self.assertEqual(self.client.get(reverse("customer_order_history")).status_code, 200)

    def test_login_routes_honor_safe_next_and_reject_external_redirects(self):
        staff = get_user_model().objects.create_user(
            username="redirect-staff", password="Redirect-staff-password-27!", is_staff=True,
        )
        for route, default in (("login", "customer_order_history"), ("staff_login", "dashboard")):
            for next_url, destination in (
                (reverse("shop:cart"), reverse("shop:cart")),
                ("https://attacker.example/path", reverse(default)),
                ("//attacker.example/path", reverse(default)),
            ):
                with self.subTest(route=route, next_url=next_url):
                    client = Client()
                    response = client.post(reverse(route), {
                        "username": staff.username, "password": "Redirect-staff-password-27!",
                        "next": next_url,
                    })
                    self.assertRedirects(response, destination)
                    self.assertEqual(int(client.session["_auth_user_id"]), staff.pk)

    def test_staff_email_login_requires_verification_for_both_routes(self):
        staff = get_user_model().objects.create_user(
            username="verified-staff", email="verified-staff@example.test",
            password="Verified-staff-password-27!", is_staff=True,
        )
        for route in ("login", "staff_login"):
            client = Client()
            response = client.post(reverse(route), {
                "username": staff.email, "password": "Verified-staff-password-27!",
            })
            self.assertContains(response, "Please enter a correct")
            self.assertNotIn("_auth_user_id", client.session)
        VerifiedCustomerEmail.objects.create(user=staff, email_key=email_key(staff.email))
        for route, destination in (("login", "customer_order_history"), ("staff_login", "dashboard")):
            with self.subTest(route=route):
                client = Client()
                response = client.post(reverse(route), {
                    "username": staff.email.upper(), "password": "Verified-staff-password-27!",
                })
                self.assertRedirects(response, reverse(destination))
                self.assertEqual(int(client.session["_auth_user_id"]), staff.pk)

    def test_login_forms_preserve_safe_next_query_string(self):
        staff = get_user_model().objects.create_user(
            username="next-staff", password="Next-staff-password-27!", is_staff=True,
        )
        destination = reverse("shop:cart")
        for route in ("login", "staff_login"):
            with self.subTest(route=route):
                client = Client()
                url = f'{reverse(route)}?{urlencode({"next": destination})}'
                self.assertEqual(client.get(url).status_code, 200)
                response = client.post(url, {
                    "username": staff.username, "password": "Next-staff-password-27!",
                })
                self.assertRedirects(response, destination)

    def test_nonstaff_login_and_direct_staff_management_remain_restricted(self):
        response = self.client.post(reverse("login"), {
            "username": self.user.username, "password": "A-strong-passphrase-47",
        })
        self.assertRedirects(response, reverse("dashboard"))
        self.assertContains(self.client.get(response.url), f"Order #{self.order.pk}")
        for path in (
            reverse("shop:manage_products"), reverse("shop:add_product"),
            reverse("shop:manage_categories"), reverse("shop:manage_orders"),
            reverse("dashboard_messages"), reverse("dashboard_newsletter"),
        ):
            with self.subTest(path=path):
                self.assertIn(self.client.get(path).status_code, (302, 403))

    def test_history_requires_login_and_other_customer_order_is_not_accessible(self):
        detail = reverse("customer_order_detail", args=[self.other_order.pk])
        self.assertEqual(self.client.get(detail).status_code, 302)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.assertEqual(self.client.get(reverse("customer_order_detail", args=[self.order.pk])).status_code, 200)

    def test_return_link_prefills_contact_and_saves_customer_edited_enquiry(self):
        self.client.force_login(self.user)
        detail = self.client.get(reverse("customer_order_detail", args=[self.order.pk]))
        contact_url = f'{reverse("pages:contact")}?return_order={self.order.pk}'
        self.assertContains(detail, f'href="{contact_url}">Request a return</a>')
        contact = self.client.get(contact_url)
        initial_message = f"Hello, I would like to request a return for order #{self.order.pk}."
        self.assertEqual(contact.context["form"]["message"].value(), initial_message)
        self.assertEqual(ContactMessage.objects.count(), 0)
        edited_message = f"{initial_message}\nThe item arrived damaged."
        response = self.client.post(contact_url, {
            "full_name": "Test Customer",
            "email": "customer@example.test",
            "query_related": "other",
            "other_specify": "Order return",
            "message": edited_message,
        })
        self.assertRedirects(response, reverse("pages:contact"))
        self.assertEqual(ContactMessage.objects.get().message, edited_message)
        self.order.refresh_from_db()
        self.guest_order.refresh_from_db()
        self.assertEqual(self.order.user_id, self.user.pk)
        self.assertIsNone(self.guest_order.user_id)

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
                self.assertContains(response, '<body class="d-flex flex-column min-vh-100 account-page account-auth-page">')
                self.assertContains(response, '<nav id="navbar"')
                self.assertContains(response, "css/login.css")
                self.assertContains(response, 'id="tessellatedBg"')
                self.assertContains(response, "js/contact.js")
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
                self.assertNotContains(response, 'id="tessellatedBg"')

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
        self.assertContains(response, '<body class="d-flex flex-column min-vh-100 account-page account-auth-page">')
        self.assertContains(response, '<nav id="navbar"')

    def test_empty_account_history_uses_the_account_layout(self):
        empty_user = get_user_model().objects.create_user(username="empty-history")
        self.client.force_login(empty_user)
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, 'class="contact-title"')
        self.assertContains(response, "You have no orders yet.")
        self.assertContains(response, '<body class="d-flex flex-column min-vh-100 account-page">')
        self.assertContains(response, '<nav id="navbar"')
