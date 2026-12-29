import csv
import io

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from pages.models import ContactMessage, NewsletterSubscriber


class StaffListPresentationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = get_user_model().objects.create_user(
            username="list-presentation-staff", is_staff=True
        )
        cls.message = ContactMessage.objects.create(
            full_name="Visitor", email="visitor@example.test", query_related="art", message="Hello"
        )
        cls.subscriber = NewsletterSubscriber.objects.create(email="subscriber@example.test")

    def setUp(self):
        self.client.force_login(self.staff)

    def test_messages_list_is_boxed_with_a_view_style_open_button(self):
        response = self.client.get(reverse("dashboard_messages"))
        self.assertContains(response, 'class="management-list-box"')
        self.assertContains(response, "message-management-table")
        self.assertContains(response, 'class="btn btn-sm management-view"')
        self.assertContains(response, reverse("dashboard_message_detail", args=[self.message.pk]))
        self.assertContains(response, 'data-label="Email"')

    def test_newsletter_list_is_boxed_with_labelled_rows(self):
        response = self.client.get(reverse("dashboard_newsletter"))
        self.assertContains(response, 'class="management-list-box"')
        self.assertContains(response, 'data-label="Email"')
        self.assertContains(response, 'class="btn btn-sm management-delete"')

    def test_long_communication_text_uses_wrapping_blocks(self):
        for endpoint, obj, count in (
            ("dashboard_message_detail", self.message, 3),
            ("dashboard_message_delete", self.message, 1),
            ("dashboard_newsletter_delete", self.subscriber, 1),
        ):
            with self.subTest(endpoint=endpoint):
                response = self.client.get(reverse(endpoint, args=[obj.pk]))
                self.assertContains(response, 'class="management-wrap"', count=count)

    def test_message_detail_places_message_and_actions_in_uranium_box(self):
        response = self.client.get(reverse("dashboard_message_detail", args=[self.message.pk]))
        self.assertContains(response, '<div class="management-list-box management-message-box">')
        html = response.content.decode()
        box = html.split('<div class="management-list-box management-message-box">', 1)[1]
        self.assertIn(self.message.full_name, box)
        self.assertIn(self.message.message, box)
        self.assertIn('name="admin_notes"', box)
        self.assertIn('class="management-delete"', box)

    def test_newsletter_csv_exports_subscriber_data(self):
        response = self.client.get(reverse("dashboard_newsletter_export_csv"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertIn("newsletter_subscribers.csv", response["Content-Disposition"])
        rows = list(csv.reader(io.StringIO(response.content.decode())))
        self.assertEqual(rows[0], ["email", "created_at", "is_active"])
        self.assertIn(
            [self.subscriber.email, self.subscriber.created_at.isoformat(), "True"], rows
        )

    def test_communication_pages_and_csv_are_staff_only(self):
        customer = get_user_model().objects.create_user(username="list-customer")
        paths = (
            reverse("dashboard_messages"),
            reverse("dashboard_message_detail", args=[self.message.pk]),
            reverse("dashboard_message_delete", args=[self.message.pk]),
            reverse("dashboard_newsletter"),
            reverse("dashboard_newsletter_delete", args=[self.subscriber.pk]),
            reverse("dashboard_newsletter_export_csv"),
        )
        for user in (None, customer):
            self.client.logout()
            if user:
                self.client.force_login(user)
            for url in paths:
                with self.subTest(user=user, url=url):
                    response = self.client.get(url)
                    self.assertIn(response.status_code, (302, 403))
                    self.assertNotContains(response, self.message.email, status_code=response.status_code)
                    self.assertNotContains(response, self.subscriber.email, status_code=response.status_code)

    def test_save_message_notes_and_reply_status(self):
        url = reverse("dashboard_message_detail", args=[self.message.pk])
        response = self.client.post(url, {"admin_notes": "Staff note", "mark_replied": "1"})
        self.assertRedirects(response, url)
        self.message.refresh_from_db()
        self.assertEqual(self.message.admin_notes, "Staff note")
        self.assertTrue(self.message.is_read)
        self.assertTrue(self.message.is_replied)
        self.assertIsNotNone(self.message.replied_at)

