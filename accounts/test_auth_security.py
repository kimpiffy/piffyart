import re
from datetime import timedelta
from unittest.mock import patch
from urllib.parse import urlsplit

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone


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
