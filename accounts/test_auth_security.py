import re
from datetime import datetime, timedelta
from smtplib import SMTPException
from unittest.mock import patch
from urllib.parse import urlsplit

from django.contrib.auth import get_user_model
from django.core import mail
from django.db import IntegrityError
from django.test import Client, TestCase, TransactionTestCase, override_settings, skipUnlessDBFeature
from django.urls import reverse
from django.utils import timezone

from shop.models import CartItem, Category, Order, Product

from .models import AuthenticationThrottle, PendingRegistration, RegistrationToken, VerifiedCustomerEmail
from .security import allow_attempt
from .views import save_verified_email


@override_settings(
    AUTH_LOGIN_ATTEMPT_LIMIT=2,
    AUTH_EMAIL_REQUEST_LIMIT=2,
    AUTH_RATE_LIMIT_SECONDS=900,
    AUTH_VERIFICATION_TIMEOUT=3600,
    AUTH_EMAIL_BASE_URL="https://accounts.example.test",
)
class AuthenticationSecurityTests(TestCase):
    password = "Strong-customer-password-689!"

    @classmethod
    def setUpTestData(cls):
        cls.legacy = get_user_model().objects.create_user(
            username="legacy", email="legacy@example.test", password=cls.password,
        )
        cls.staff = get_user_model().objects.create_user(
            username="staff", email="staff@example.test", password=cls.password, is_staff=True,
        )

    def request_verification(self, email="new@example.test"):
        return self.client.post(reverse("register"), {"email": email})

    def verification_link(self, index=-1):
        self.assertGreater(len(mail.outbox), 0, "Registration must send a verification email")
        match = re.search(r"https?://[^\s]+/verify/[^\s]+", mail.outbox[index].body)
        self.assertIsNotNone(match, "The email must contain a verification link")
        return urlsplit(match.group()).path

    def complete_verification(self, path, password=None):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 302)
        self.assertNotIn(path.rstrip("/").split("/")[-1], response.url)
        return self.client.post(response.url, {
            "new_password1": password or self.password,
            "new_password2": password or self.password,
        })

    def test_registration_requires_email_before_setting_a_password(self):
        response = self.request_verification()
        self.assertEqual(response.status_code, 302)
        self.assertFalse(get_user_model().objects.filter(email__iexact="new@example.test").exists())
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("https://accounts.example.test/", mail.outbox[0].body)
        self.assertFalse(self.client.login(username="new@example.test", password=self.password))

        link = self.verification_link()
        response = self.complete_verification(link)
        self.assertEqual(response.status_code, 302)
        user = get_user_model().objects.get(email__iexact="new@example.test")
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertTrue(user.check_password(self.password))
        self.assertTrue(self.client.login(username="new@example.test", password=self.password))
        self.client.logout()
        self.assertContains(self.client.get(link, follow=True), "invalid", status_code=200)

    def test_legacy_customer_and_staff_remain_able_to_log_in(self):
        for user in (self.legacy, self.staff):
            with self.subTest(user=user.username):
                self.assertTrue(self.client.login(username=user.username, password=self.password))
                self.client.logout()

    def test_legacy_customer_can_login_by_email_after_successful_reset(self):
        guest_order = Order.objects.create(email=self.legacy.email, total_price="12.00")
        self.assertFalse(VerifiedCustomerEmail.objects.filter(user=self.legacy).exists())
        self.client.post(reverse("password_reset"), {"email": self.legacy.email.upper()})
        path = urlsplit(next(word for word in mail.outbox[-1].body.split() if "/reset/" in word)).path
        confirmation = self.client.get(path)
        new_password = "New-legacy-password-628!"
        response = self.client.post(confirmation.url, {
            "new_password1": new_password, "new_password2": new_password,
        })
        self.assertRedirects(response, reverse("password_reset_complete"))
        self.legacy.refresh_from_db()
        self.assertTrue(self.legacy.check_password(new_password))
        self.assertFalse(self.legacy.check_password(self.password))
        guest_order.refresh_from_db()
        self.assertIsNone(guest_order.user_id)

        response = self.client.post(reverse("login"), {
            "username": self.legacy.username, "password": new_password,
        })
        self.assertRedirects(response, reverse("dashboard"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.legacy.pk)
        self.client.post(reverse("logout"))

        response = self.client.post(reverse("login"), {
            "username": self.legacy.email, "password": new_password,
        })
        self.assertRedirects(response, reverse("dashboard"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.legacy.pk)
        self.assertTrue(VerifiedCustomerEmail.objects.filter(user=self.legacy).exists())

    def test_existing_accounts_can_verify_email_without_changing_password(self):
        for user in (self.legacy, self.staff):
            with self.subTest(staff=user.is_staff):
                original = (user.pk, user.username, user.password, user.is_staff)
                self.assertFalse(self.client.login(username=user.email, password=self.password))
                response = self.client.post(reverse("legacy_email_request"), {"email": user.email.upper()})
                self.assertRedirects(response, reverse("legacy_email_done"))
                link = urlsplit(next(word for word in mail.outbox[-1].body.split()
                                     if "/verify-existing/" in word)).path
                landing = self.client.get(link)
                self.assertEqual(landing.status_code, 302)
                self.assertEqual(landing["Referrer-Policy"], "no-referrer")
                self.assertNotIn(link, landing.url)
                self.assertFalse(VerifiedCustomerEmail.objects.filter(user=user).exists())
                self.assertRedirects(self.client.post(landing.url), reverse("login"))
                user.refresh_from_db()
                self.assertEqual((user.pk, user.username, user.password, user.is_staff), original)
                self.assertContains(self.client.get(link), "invalid")
                self.assertTrue(self.client.login(username=user.email.upper(), password=self.password))
                self.client.logout()
                self.assertTrue(self.client.login(username=user.username, password=self.password))
                self.client.logout()

    def test_legacy_staff_password_reset_enables_verified_email_login(self):
        original_pk = self.staff.pk
        self.client.post(reverse("password_reset"), {"email": self.staff.email})
        path = urlsplit(next(word for word in mail.outbox[-1].body.split() if "/reset/" in word)).path
        confirmation = self.client.get(path)
        new_password = "New-staff-password-792!"
        self.assertRedirects(self.client.post(confirmation.url, {
            "new_password1": new_password, "new_password2": new_password,
        }), reverse("password_reset_complete"))
        self.staff.refresh_from_db()
        self.assertEqual(self.staff.pk, original_pk)
        self.assertTrue(self.staff.is_staff)
        self.assertFalse(self.staff.check_password(self.password))
        self.assertTrue(self.client.login(username=self.staff.email, password=new_password))
        self.client.logout()
        self.assertTrue(self.client.login(username=self.staff.username, password=new_password))

    def test_existing_email_verification_rejects_ambiguous_and_inactive_accounts(self):
        get_user_model().objects.create_user(
            username="duplicate", email=self.legacy.email.upper(), password=self.password,
        )
        self.staff.is_active = False
        self.staff.save(update_fields=["is_active"])
        for email in (self.legacy.email, self.staff.email, "unknown@example.test"):
            self.assertRedirects(
                self.client.post(reverse("legacy_email_request"), {"email": email}),
                reverse("legacy_email_done"),
            )
        self.assertEqual(len(mail.outbox), 0)
        self.assertFalse(VerifiedCustomerEmail.objects.exists())

    def test_existing_email_verification_link_requires_post_and_csrf_and_is_not_a_reset_link(self):
        self.client.post(reverse("legacy_email_request"), {"email": self.staff.email})
        path = urlsplit(next(word for word in mail.outbox[-1].body.split()
                             if "/verify-existing/" in word)).path
        uid, token = path.strip("/").split("/")[-2:]
        reset = reverse("password_reset_confirm", args=[uid, token])
        self.assertContains(self.client.get(reset), "invalid")
        client = Client(enforce_csrf_checks=True)
        response = client.get(path)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(client.get(response.url)["Referrer-Policy"], "same-origin")
        self.assertEqual(client.post(response.url).status_code, 403)
        self.assertFalse(VerifiedCustomerEmail.objects.filter(user=self.staff).exists())
        landing = self.client.get(path)
        self.staff.email = "changed@example.test"
        self.staff.save(update_fields=["email"])
        self.assertContains(self.client.post(landing.url), "invalid")
        self.assertFalse(VerifiedCustomerEmail.objects.filter(user=self.staff).exists())

    def test_existing_email_verification_requests_are_throttled(self):
        responses = [self.client.post(reverse("legacy_email_request"), {"email": self.staff.email})
                     for _ in range(3)]
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(len({(r.status_code, r.url) for r in responses}), 1)

    def test_existing_email_verification_expires_and_rechecks_duplicate_accounts(self):
        self.client.post(reverse("legacy_email_request"), {"email": self.legacy.email})
        path = urlsplit(next(word for word in mail.outbox[-1].body.split()
                             if "/verify-existing/" in word)).path
        future = datetime.now() + timedelta(seconds=3601)
        with patch("django.contrib.auth.tokens.PasswordResetTokenGenerator._now", return_value=future):
            self.assertContains(self.client.get(path), "invalid")
        landing = self.client.get(path)
        get_user_model().objects.create_user(
            username="duplicate-later", email=self.legacy.email.upper(), password=self.password,
        )
        self.assertContains(self.client.post(landing.url), "cannot be used")
        self.assertFalse(VerifiedCustomerEmail.objects.filter(user=self.legacy).exists())

    def test_ambiguous_legacy_reset_changes_password_without_verifying_email(self):
        get_user_model().objects.create_user(
            username="duplicate-reset", email=self.legacy.email.upper(), password=self.password,
        )
        self.client.post(reverse("password_reset"), {"email": self.legacy.email})
        self.assertEqual(len(mail.outbox), 2)
        path = urlsplit(next(word for word in mail.outbox[0].body.split() if "/reset/" in word)).path
        landing = self.client.get(path)
        new_password = "New-ambiguous-password-785!"
        response = self.client.post(landing.url, {
            "new_password1": new_password, "new_password2": new_password,
        }, follow=True)
        self.assertContains(response, "email login could not be enabled")
        self.legacy.refresh_from_db()
        self.assertTrue(self.legacy.check_password(new_password))
        self.assertFalse(VerifiedCustomerEmail.objects.filter(user=self.legacy).exists())
        self.assertTrue(self.client.login(username=self.legacy.username, password=new_password))

    def test_unexpected_verification_integrity_error_is_not_hidden(self):
        with patch("django.db.models.query.QuerySet.get_or_create", side_effect=IntegrityError("unexpected")):
            with self.assertRaisesMessage(IntegrityError, "unexpected"):
                save_verified_email(self.legacy)

    def test_registration_does_not_disclose_existing_email(self):
        known = self.request_verification("LEGACY@example.test")
        unknown = self.request_verification("unknown@example.test")
        self.assertEqual(known.status_code, 302)
        self.assertEqual(unknown.status_code, 302)
        self.assertEqual((known.status_code, known.url), (unknown.status_code, unknown.url))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["unknown@example.test"])
        self.legacy.refresh_from_db()
        self.assertTrue(self.legacy.is_active)
        self.assertTrue(self.legacy.check_password(self.password))

    def test_second_request_does_not_invalidate_first_link(self):
        self.request_verification()
        first = self.verification_link()
        self.request_verification()
        self.assertEqual(len(mail.outbox), 2)
        self.complete_verification(first)
        self.assertTrue(get_user_model().objects.filter(email__iexact="new@example.test").exists())
        self.assertContains(self.client.get(self.verification_link(), follow=True), "invalid")

    def test_expired_link_can_be_replaced_without_creating_account(self):
        self.request_verification()
        link = self.verification_link()
        future = timezone.now() + timedelta(seconds=3601)
        with patch("django.utils.timezone.now", return_value=future):
            self.assertContains(self.client.get(link, follow=True), "expired")
            self.assertFalse(get_user_model().objects.filter(email__iexact="new@example.test").exists())
            self.request_verification()
            self.complete_verification(self.verification_link())
        self.assertTrue(get_user_model().objects.filter(email__iexact="new@example.test").exists())

    def test_invalid_token_does_not_create_account(self):
        response = self.client.get("/accounts/verify/not-a-valid-token/", follow=True)
        self.assertContains(response, "invalid", status_code=200)
        self.assertFalse(get_user_model().objects.filter(email__iexact="new@example.test").exists())

    def test_verification_resend_is_throttled_without_disclosing_state(self):
        responses = [self.request_verification() for _ in range(3)]
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(len({(r.status_code, r.url) for r in responses}), 1)

    def test_failed_logins_are_throttled_and_recover_after_window(self):
        for _ in range(2):
            self.client.post(reverse("login"), {"username": "legacy", "password": "wrong"})
        blocked = self.client.post(reverse("login"), {
            "username": "legacy", "password": self.password,
        })
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertContains(blocked, "try again", status_code=200)
        future = timezone.now() + timedelta(seconds=901)
        with patch("django.utils.timezone.now", return_value=future):
            response = self.client.post(reverse("login"), {
                "username": "legacy", "password": self.password,
            })
        self.assertEqual(response.status_code, 302)
        self.assertIn("_auth_user_id", self.client.session)

    def test_admin_login_is_throttled_too(self):
        for _ in range(2):
            self.client.post("/admin/login/", {"username": "staff", "password": "wrong"})
        self.client.post("/admin/login/", {"username": "staff", "password": self.password})
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_staff_login_opens_custom_dashboard_and_rejects_customers(self):
        response = self.client.get(reverse("staff_login"))
        self.assertContains(response, "Staff login")
        self.assertTemplateUsed(response, "registration/staff_login.html")
        self.assertContains(response, 'aria-label="Primary"')
        self.assertContains(response, 'class="staff-login-logo"')
        self.assertContains(response, '<label class="login-label" for="id_username">Username or email</label>', html=True)
        self.assertContains(response, '<label class="login-label" for="id_password">Password</label>', html=True)
        self.assertContains(response, '<button type="submit" class="contact-btn">log in</button>', html=True)
        response = self.client.post(reverse("staff_login"), {
            "username": self.legacy.username, "password": self.password,
        })
        self.assertContains(response, "Please enter a correct")
        self.assertNotIn("_auth_user_id", self.client.session)
        response = self.client.post(reverse("staff_login"), {
            "username": self.staff.username, "password": self.password,
        })
        self.assertRedirects(response, reverse("dashboard"))
        self.assertTemplateUsed(self.client.get(reverse("dashboard")), "accounts/dashboard.html")
        self.assertRedirects(self.client.get(reverse("staff_login")), reverse("dashboard"))

    def test_staff_login_can_switch_from_customer_session(self):
        self.client.force_login(self.legacy)
        response = self.client.post(reverse("staff_login"), {
            "username": self.staff.username, "password": self.password,
        })
        self.assertRedirects(response, reverse("dashboard"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.staff.pk)

    def test_staff_login_shares_login_throttle(self):
        for _ in range(2):
            self.client.post(reverse("staff_login"), {"username": "staff", "password": "wrong"})
        response = self.client.post(reverse("login"), {
            "username": "staff", "password": self.password,
        })
        self.assertContains(response, "try again")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_reset_requests_are_throttled_and_do_not_disclose_account(self):
        known = [self.client.post(reverse("password_reset"), {"email": self.legacy.email}) for _ in range(3)]
        unknown = [self.client.post(reverse("password_reset"), {"email": "missing@example.test"}) for _ in range(3)]
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(len({(r.status_code, r.url) for r in known + unknown}), 1)

    @override_settings(ALLOWED_HOSTS=["testserver", "attacker.example.test"])
    def test_email_links_never_use_request_host(self):
        self.client.post(reverse("password_reset"), {"email": self.legacy.email}, HTTP_HOST="attacker.example.test")
        self.assertIn("https://accounts.example.test/", mail.outbox[0].body)
        self.assertNotIn("attacker.example.test", mail.outbox[0].body)
        self.request_verification()
        self.assertIn("https://accounts.example.test/", mail.outbox[1].body)

    def test_verification_pages_require_csrf(self):
        self.request_verification()
        link = self.verification_link()
        client = Client(enforce_csrf_checks=True)
        confirmation = client.get(link)
        self.assertEqual(confirmation.status_code, 302)
        self.assertEqual(client.post(confirmation.url, {
            "new_password1": self.password, "new_password2": self.password,
        }).status_code, 403)

    def test_existing_model_backend_session_remains_valid(self):
        self.client.force_login(self.legacy, backend="django.contrib.auth.backends.ModelBackend")
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.legacy.pk)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)

    def test_verified_email_cannot_authenticate_after_address_changes(self):
        self.request_verification()
        self.complete_verification(self.verification_link())
        user = get_user_model().objects.get(email="new@example.test")
        user.email = "changed@example.test"
        user.save(update_fields=["email"])
        self.assertFalse(self.client.login(username="new@example.test", password=self.password))
        self.assertFalse(self.client.login(username="changed@example.test", password=self.password))

    def test_password_reset_can_reverify_a_changed_customer_email(self):
        self.request_verification()
        self.complete_verification(self.verification_link())
        user = get_user_model().objects.get(email="new@example.test")
        user.email = "changed@example.test"
        user.save(update_fields=["email"])
        self.client.post(reverse("password_reset"), {"email": user.email})
        path = urlsplit(next(word for word in mail.outbox[-1].body.split() if "/reset/" in word)).path
        confirmation = self.client.get(path)
        new_password = "Different-strong-password-897!"
        response = self.client.post(confirmation.url, {
            "new_password1": new_password, "new_password2": new_password,
        })
        self.assertRedirects(response, reverse("password_reset_complete"))
        self.assertTrue(self.client.login(username="changed@example.test", password=new_password))
        self.client.logout()
        self.assertFalse(self.client.login(username="new@example.test", password=new_password))

    def test_verified_customer_can_login_after_password_reset(self):
        self.request_verification("Mixed.Case@example.test")
        self.complete_verification(self.verification_link())
        user = get_user_model().objects.get(email__iexact="mixed.case@example.test")
        original_pk, original_hash = user.pk, user.password
        response = self.client.post(reverse("login"), {
            "username": "MIXED.CASE@example.test", "password": self.password,
        })
        self.assertRedirects(response, reverse("dashboard"))
        self.client.post(reverse("logout"))

        self.client.post(reverse("password_reset"), {"email": "mixed.case@example.test"})
        path = urlsplit(next(word for word in mail.outbox[-1].body.split() if "/reset/" in word)).path
        confirmation = self.client.get(path)
        new_password = "Different-Mixed-case-Password-897!"
        response = self.client.post(confirmation.url, {
            "new_password1": new_password, "new_password2": new_password,
        })
        self.assertRedirects(response, reverse("password_reset_complete"))
        user.refresh_from_db()
        self.assertEqual(user.pk, original_pk)
        self.assertNotEqual(user.password, original_hash)
        self.assertTrue(user.is_active)
        self.assertTrue(user.check_password(new_password))
        self.assertFalse(user.check_password(self.password))
        self.assertFalse(user.check_password(new_password.upper()))
        self.assertContains(self.client.post(reverse("login"), {
            "username": "mixed.case@example.test", "password": self.password,
        }), "Please enter a correct")
        response = self.client.post(reverse("login"), {
            "username": "mixed.case@example.test", "password": new_password,
        })
        self.assertRedirects(response, reverse("dashboard"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), original_pk)

    def test_credential_fields_disable_text_correction_and_support_autofill(self):
        self.request_verification()
        verification = self.client.get(self.verification_link())
        self.client.post(reverse("password_reset"), {"email": self.legacy.email})
        reset_path = urlsplit(next(word for word in mail.outbox[-1].body.split() if "/reset/" in word)).path
        reset = self.client.get(reset_path)
        forms = (
            (self.client.get(reverse("login")), {"username": "username", "password": "current-password"}),
            (self.client.get(reverse("staff_login")), {"username": "username", "password": "current-password"}),
            (self.client.get(reverse("register")), {"email": "email"}),
            (self.client.get(reverse("password_reset")), {"email": "email"}),
            (self.client.get(verification.url), {"new_password1": "new-password", "new_password2": "new-password"}),
            (self.client.get(reset.url), {"new_password1": "new-password", "new_password2": "new-password"}),
        )
        for response, fields in forms:
            for name, autocomplete in fields.items():
                with self.subTest(path=response.request["PATH_INFO"], field=name):
                    attrs = response.context["form"].fields[name].widget.attrs
                    self.assertEqual(attrs.get("autocapitalize"), "none")
                    self.assertEqual(attrs.get("autocorrect"), "off")
                    self.assertEqual(attrs.get("spellcheck"), "false")
                    self.assertEqual(attrs.get("autocomplete"), autocomplete)

    def test_customer_can_login_with_password_reset_to_include_outer_spaces(self):
        self.request_verification()
        self.complete_verification(self.verification_link())
        user = get_user_model().objects.get(email="new@example.test")
        self.client.post(reverse("password_reset"), {"email": user.email})
        path = urlsplit(next(word for word in mail.outbox[-1].body.split() if "/reset/" in word)).path
        confirmation = self.client.get(path)
        password = " Mixed-case-reset-password-76! "
        self.assertRedirects(self.client.post(confirmation.url, {
            "new_password1": password, "new_password2": password,
        }), reverse("password_reset_complete"))
        user.refresh_from_db()
        self.assertTrue(user.check_password(password))
        self.assertFalse(user.check_password(password.strip()))
        self.assertContains(self.client.post(reverse("login"), {
            "username": user.email, "password": password.strip(),
        }), "Please enter a correct")
        self.assertRedirects(self.client.post(reverse("login"), {
            "username": user.email, "password": password,
        }), reverse("dashboard"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_staff_login_preserves_password_outer_spaces(self):
        password = " Mixed-case-staff-password-76! "
        self.staff.set_password(password)
        self.staff.save(update_fields=["password"])
        self.assertRedirects(self.client.post(reverse("staff_login"), {
            "username": self.staff.username, "password": password,
        }), reverse("dashboard"))

    def test_activation_does_not_claim_historical_guest_orders(self):
        order = Order.objects.create(email="new@example.test", total_price="12.00")
        self.request_verification()
        self.complete_verification(self.verification_link())
        order.refresh_from_db()
        self.assertIsNone(order.user_id)

    def test_verified_customer_login_transfers_existing_guest_cart(self):
        category = Category.objects.create(name="Verification cart")
        product = Product.objects.create(category=category, title="Print", price="12.00", stock=5)
        self.client.post(reverse("shop:add_to_cart", args=[product.pk]), {"quantity": 2})
        self.request_verification()
        self.complete_verification(self.verification_link())
        response = self.client.post(reverse("login"), {
            "username": "new@example.test", "password": self.password,
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(CartItem.objects.get(cart__user__email="new@example.test").quantity, 2)

    def test_email_failure_is_logged_without_disclosing_account_state(self):
        with patch("accounts.views.send_mail", side_effect=SMTPException("offline")):
            with self.assertLogs("accounts.views", level="ERROR"):
                new = self.request_verification()
        known = self.request_verification(self.legacy.email)
        self.assertEqual((new.status_code, new.url), (known.status_code, known.url))
        self.assertFalse(get_user_model().objects.filter(email="new@example.test").exists())

    @override_settings(AUTH_EMAIL_IP_LIMIT=2, AUTH_CLIENT_IP_HEADER="")
    def test_untrusted_forwarded_for_cannot_bypass_ip_limit(self):
        for number in range(3):
            self.client.post(reverse("register"), {"email": f"client{number}@example.test"},
                             HTTP_X_FORWARDED_FOR=f"192.0.2.{number + 1}")
        self.assertEqual(len(mail.outbox), 2)

    def test_verification_token_is_not_stored_in_plaintext_or_referred(self):
        self.request_verification()
        path = self.verification_link()
        raw_token = path.rstrip("/").rsplit("/", 1)[-1]
        self.assertFalse(RegistrationToken.objects.filter(token_hash=raw_token).exists())
        initial = self.client.get(path)
        self.assertEqual(initial["Referrer-Policy"], "no-referrer")
        self.assertIn("no-store", initial["Cache-Control"])
        self.assertNotIn(raw_token, str(dict(self.client.session)))
        confirm = self.client.get(initial.url)
        self.assertEqual(confirm["Referrer-Policy"], "same-origin")
        self.assertIn("no-store", confirm["Cache-Control"])

    def test_password_reset_referrer_policy_allows_same_origin_confirmation(self):
        self.client.post(reverse("password_reset"), {"email": self.legacy.email})
        path = urlsplit(next(word for word in mail.outbox[0].body.split() if "/reset/" in word)).path
        initial = self.client.get(path)
        self.assertEqual(initial["Referrer-Policy"], "no-referrer")
        confirm = self.client.get(initial.url)
        self.assertEqual(confirm["Referrer-Policy"], "same-origin")

    @override_settings(AUTH_VERIFY_IP_LIMIT=2)
    def test_verification_attempts_are_throttled(self):
        self.request_verification()
        link = self.verification_link()
        self.client.get("/accounts/verify/invalid-one/")
        self.client.get("/accounts/verify/invalid-two/")
        self.assertContains(self.client.get(link), "try again")
        self.assertFalse(get_user_model().objects.filter(email="new@example.test").exists())

    def test_password_reset_link_expires_after_one_hour(self):
        self.client.post(reverse("password_reset"), {"email": self.legacy.email})
        path = urlsplit(next(word for word in mail.outbox[0].body.split() if "/reset/" in word)).path
        future = datetime.now() + timedelta(seconds=3601)
        with patch("django.contrib.auth.tokens.PasswordResetTokenGenerator._now", return_value=future):
            self.assertContains(self.client.get(path, follow=True), "invalid")

    @override_settings(AUTH_CLEANUP_EVERY=1)
    def test_expired_security_records_are_pruned_on_later_requests(self):
        self.request_verification("old@example.test")
        pending = PendingRegistration.objects.get(email="old@example.test")
        future = timezone.now() + timedelta(days=2)
        with patch("django.utils.timezone.now", return_value=future):
            self.request_verification("fresh@example.test")
        self.assertFalse(PendingRegistration.objects.filter(pk=pending.pk).exists())
        self.assertFalse(AuthenticationThrottle.objects.filter(expires_at__lte=future).exists())
        self.assertEqual(AuthenticationThrottle.objects.count(), 2)
        self.assertTrue(PendingRegistration.objects.filter(email="fresh@example.test").exists())


@skipUnlessDBFeature("has_select_for_update")
@override_settings(
    AUTH_LOGIN_ATTEMPT_LIMIT=2,
    AUTH_RATE_LIMIT_SECONDS=900,
    AUTH_EMAIL_BASE_URL="https://accounts.example.test",
)
class PostgreSQLAuthenticationConcurrencyTests(TransactionTestCase):
    def test_concurrent_attempts_share_an_atomic_limit(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections

        barrier = Barrier(4)

        def attempt():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                return allow_attempt("concurrent-test", "same-identity", 2)
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: attempt(), range(4)))
        self.assertEqual(results.count(True), 2)
        self.assertEqual(results.count(False), 2)

    def test_simultaneous_verification_can_create_only_one_account(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections

        requester = Client()
        requester.post(reverse("register"), {"email": "race@example.test"})
        link = urlsplit(next(word for word in mail.outbox[0].body.split() if "/verify/" in word)).path
        clients = [Client(), Client()]
        confirm_paths = [client.get(link).url for client in clients]
        barrier = Barrier(2)

        def complete(index):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                return clients[index].post(confirm_paths[index], {
                    "new_password1": "Unique-verified-passphrase-812!",
                    "new_password2": "Unique-verified-passphrase-812!",
                }).status_code
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(complete, range(2)))
        self.assertEqual(sorted(statuses), [200, 302])
        self.assertEqual(get_user_model().objects.filter(email="race@example.test").count(), 1)
