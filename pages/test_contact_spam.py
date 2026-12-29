from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, TestCase, TransactionTestCase, override_settings, skipUnlessDBFeature
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape

from accounts.models import AuthenticationThrottle
from .models import ContactMessage, NewsletterSubscriber


@override_settings(
    CONTACT_IP_ATTEMPT_LIMIT=2,
    CONTACT_EMAIL_ATTEMPT_LIMIT=2,
    CONTACT_RATE_LIMIT_SECONDS=900,
    CONTACT_BEHIND_PROXY=False,
    CONTACT_TRUSTED_IP_HEADER="",
    AUTH_CLEANUP_EVERY=1000000,
)
class ContactSpamPreventionTests(TestCase):
    def setUp(self):
        self.url = reverse("pages:contact")
        self.data = {
            "full_name": "Synthetic visitor",
            "email": "visitor@example.test",
            "query_related": "art",
            "message": "A genuine enquiry",
        }
        mail.get_connection()

    def post(self, data=None, address="192.0.2.10", **extra):
        return self.client.post(
            self.url, data if data is not None else self.data,
            REMOTE_ADDR=address, **extra,
        )

    def test_text_trap_is_excluded_from_accessibility_and_keyboard_navigation(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'class="contact-honeypot" aria-hidden="true"')
        self.assertContains(response, 'name="website"')
        self.assertContains(response, 'tabindex="-1"')
        self.assertContains(response, 'autocomplete="off"')

    def test_filled_traps_never_create_messages_subscribers_or_emails(self):
        for field, value in (("website", "automated"), ("website", " "), ("_gotcha", "automated")):
            with self.subTest(field=field, value=value):
                response = self.post({**self.data, field: value, "newsletter": "on"})
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, 'id="contactModal"')
        self.assertFalse(ContactMessage.objects.exists())
        self.assertFalse(NewsletterSubscriber.objects.exists())
        self.assertEqual(mail.outbox, [])

    def test_duplicate_trap_values_cannot_hide_a_filled_value(self):
        response = self.post({**self.data, "website": ["automated", ""], "newsletter": "on"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(ContactMessage.objects.exists())
        self.assertFalse(NewsletterSubscriber.objects.exists())
        self.assertEqual(mail.outbox, [])

    def test_valid_submissions_are_limited_per_direct_client_address(self):
        for index in range(3):
            response = self.post({
                **self.data, "email": f"person{index}@example.test", "newsletter": "on",
            }, HTTP_X_FORWARDED_FOR=f"198.51.100.{index + 1}")
            self.assertEqual(response.status_code, 302 if index < 2 else 429)
        self.assertContains(response, "15 minutes", status_code=429)
        self.assertContains(response, 'role="alert"', status_code=429)
        self.assertNotContains(response, 'id="contactModal"', status_code=429)
        self.assertEqual(response["Retry-After"], "900")
        self.assertEqual(ContactMessage.objects.count(), 2)
        self.assertEqual(NewsletterSubscriber.objects.count(), 2)
        self.assertEqual(mail.outbox, [])

    def test_valid_submissions_are_limited_per_normalized_email(self):
        for index, email in enumerate(("visitor@example.test", "VISITOR@example.test", "visitor@example.test")):
            response = self.post({**self.data, "email": email}, address=f"192.0.2.{index + 1}")
            self.assertEqual(response.status_code, 302 if index < 2 else 429)
        self.assertEqual(ContactMessage.objects.count(), 2)

    def test_ipv4_mapped_ipv6_uses_the_same_client_limit(self):
        for index, address in enumerate(("192.0.2.10", "::ffff:192.0.2.10", "192.0.2.10")):
            response = self.post({**self.data, "email": f"mapped{index}@example.test"}, address=address)
            self.assertEqual(response.status_code, 302 if index < 2 else 429)

    def test_invalid_submissions_and_visits_do_not_consume_limits(self):
        for _ in range(4):
            self.assertEqual(self.client.get(self.url).status_code, 200)
            self.assertEqual(self.post({**self.data, "email": "invalid"}).status_code, 200)
            self.assertEqual(self.post({**self.data, "query_related": "other"}).status_code, 200)
            self.assertEqual(self.post({**self.data, "website": "automated"}).status_code, 200)
        self.assertEqual(self.post().status_code, 302)
        self.assertEqual(self.post().status_code, 302)
        self.assertEqual(self.post().status_code, 429)
        self.assertEqual(ContactMessage.objects.count(), 2)

    def test_pending_success_message_does_not_open_modal_on_invalid_post(self):
        self.assertEqual(self.post().status_code, 302)
        response = self.post({**self.data, "email": "invalid"})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="contactModal"')

    def test_limit_expires_and_new_submission_succeeds(self):
        self.assertEqual(self.post().status_code, 302)
        self.assertEqual(self.post().status_code, 302)
        self.assertEqual(self.post().status_code, 429)
        AuthenticationThrottle.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.post().status_code, 302)
        self.assertEqual(ContactMessage.objects.count(), 3)

    @override_settings(CONTACT_IP_ATTEMPT_LIMIT=3, CONTACT_EMAIL_ATTEMPT_LIMIT=3)
    def test_contact_limits_are_configurable(self):
        self.assertEqual([self.post().status_code for _ in range(4)], [302, 302, 302, 429])

    @override_settings(CONTACT_RATE_LIMIT_SECONDS=120, AUTH_RATE_LIMIT_SECONDS=900)
    def test_contact_window_is_independent_of_authentication_window(self):
        self.assertEqual(self.post().status_code, 302)
        self.assertEqual(self.post().status_code, 302)
        response = self.post()
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response["Retry-After"], "120")
        self.assertContains(response, "2 minutes", status_code=429)

    @override_settings(CONTACT_BEHIND_PROXY=True)
    def test_unverified_proxy_headers_do_not_create_a_shared_or_spoofable_ip_limit(self):
        with self.assertLogs("pages.views", level="WARNING"):
            statuses = [
                self.post(
                    {**self.data, "email": f"person{index}@example.test"},
                    address="10.0.0.1", HTTP_X_FORWARDED_FOR=f"198.51.100.{index + 1}",
                ).status_code
                for index in range(3)
            ]
        self.assertEqual(statuses, [302, 302, 302])
        self.assertEqual(self.post(self.data, address="10.0.0.1").status_code, 302)
        self.assertEqual(self.post(self.data, address="10.0.0.1").status_code, 302)
        self.assertEqual(self.post(self.data, address="10.0.0.1").status_code, 429)

    @override_settings(CONTACT_BEHIND_PROXY=True, CONTACT_TRUSTED_IP_HEADER="HTTP_X_VERIFIED_CLIENT_IP")
    def test_verified_proxy_header_separates_clients_and_ignores_forwarded_for(self):
        statuses = []
        for index, verified in enumerate(("198.51.100.1", "198.51.100.2", "198.51.100.1", "198.51.100.1")):
            response = self.post(
                {**self.data, "email": f"person{index}@example.test"},
                address="10.0.0.1", HTTP_X_VERIFIED_CLIENT_IP=verified,
                HTTP_X_FORWARDED_FOR=f"203.0.113.{index + 1}",
            )
            statuses.append(response.status_code)
        self.assertEqual(statuses, [302, 302, 302, 429])
        self.assertEqual(ContactMessage.objects.count(), 3)

    @override_settings(CONTACT_BEHIND_PROXY=True, CONTACT_TRUSTED_IP_HEADER="HTTP_X_VERIFIED_CLIENT_IP")
    def test_missing_or_malformed_configured_proxy_header_fails_closed(self):
        for header in ("", "198.51.100.1, 198.51.100.2", "invalid"):
            with self.subTest(header=header):
                with self.assertLogs("pages.views", level="ERROR"):
                    response = self.post(
                        {**self.data, "newsletter": "on"},
                        HTTP_X_VERIFIED_CLIENT_IP=header,
                    )
                self.assertEqual(response.status_code, 503)
        self.assertFalse(ContactMessage.objects.exists())
        self.assertFalse(NewsletterSubscriber.objects.exists())
        self.assertEqual(mail.outbox, [])

    def test_field_length_limits_are_enforced_server_side(self):
        for field, size in (
            ("full_name", 121), ("email", 255), ("telephone", 41),
            ("location", 121), ("other_specify", 121), ("message", 10001),
        ):
            with self.subTest(field=field):
                value = "a" * size
                if field == "email":
                    value = "a" * 243 + "@example.test"
                response = self.post({**self.data, field: value, "newsletter": "on"})
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["form"].errors)
        self.assertFalse(ContactMessage.objects.exists())
        self.assertFalse(NewsletterSubscriber.objects.exists())
        self.assertEqual(mail.outbox, [])

    def test_maximum_length_and_legitimate_other_return_enquiry_succeed(self):
        message = "a" * 10000
        response = self.post({
            **self.data, "query_related": "other", "other_specify": "Order return",
            "message": message, "newsletter": "on",
        })
        self.assertEqual(response.status_code, 302)
        saved = ContactMessage.objects.get()
        self.assertEqual(saved.message, message)
        self.assertEqual(saved.other_specify, "Order return")
        self.assertIsNotNone(saved.subscriber)
        self.assertContains(self.client.get(self.url), 'id="contactModal"')
        self.assertEqual(mail.outbox, [])

    def test_submitted_markup_is_escaped_in_staff_message_views(self):
        payload = '<script>alert("synthetic")</script>'
        response = self.post({
            **self.data, "full_name": payload, "query_related": "other",
            "other_specify": payload, "message": payload,
        })
        self.assertEqual(response.status_code, 302)
        msg = ContactMessage.objects.get()
        staff = get_user_model().objects.create_user(username="spam-test-staff", is_staff=True)
        self.client.force_login(staff)
        for url in (reverse("dashboard_messages"), reverse("dashboard_message_detail", args=[msg.pk])):
            with self.subTest(url=url):
                page = self.client.get(url)
                self.assertContains(page, escape(payload))
                self.assertNotContains(page, payload)

    def test_limiter_failures_are_not_treated_as_success(self):
        with patch("pages.views.allow_attempt", side_effect=RuntimeError("test limiter failure")):
            with self.assertRaises(RuntimeError):
                self.post({**self.data, "newsletter": "on"})
        self.assertFalse(ContactMessage.objects.exists())
        self.assertFalse(NewsletterSubscriber.objects.exists())
        self.assertEqual(mail.outbox, [])

    def test_failed_message_save_rolls_back_subscriber(self):
        with patch.object(ContactMessage, "save", side_effect=RuntimeError("test save failure")):
            with self.assertRaises(RuntimeError):
                self.post({**self.data, "newsletter": "on"})
        self.assertFalse(ContactMessage.objects.exists())
        self.assertFalse(NewsletterSubscriber.objects.exists())
        self.assertEqual(mail.outbox, [])


@skipUnlessDBFeature("has_select_for_update")
@override_settings(
    CONTACT_IP_ATTEMPT_LIMIT=2,
    CONTACT_EMAIL_ATTEMPT_LIMIT=2,
    CONTACT_RATE_LIMIT_SECONDS=900,
    CONTACT_BEHIND_PROXY=False,
    CONTACT_TRUSTED_IP_HEADER="",
    AUTH_CLEANUP_EVERY=1000000,
)
class ContactSpamConcurrencyTests(TransactionTestCase):
    def run_concurrent_submissions(self, shared_email):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections

        barrier = Barrier(4)

        def submit(index):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                return Client().post(reverse("pages:contact"), {
                    "full_name": "Synthetic visitor",
                    "email": "concurrent@example.test" if shared_email else f"concurrent{index}@example.test",
                    "query_related": "art",
                    "message": "A genuine enquiry",
                }, REMOTE_ADDR=f"192.0.2.{index + 100}" if shared_email else "192.0.2.100").status_code
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=4) as executor:
            statuses = list(executor.map(submit, range(4)))
        self.assertEqual(sorted(statuses), [302, 302, 429, 429])
        self.assertEqual(ContactMessage.objects.count(), 2)

    def test_concurrent_valid_submissions_share_the_ip_limit(self):
        self.run_concurrent_submissions(shared_email=False)

    def test_concurrent_valid_submissions_share_the_email_limit(self):
        self.run_concurrent_submissions(shared_email=True)
