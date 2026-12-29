from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from pages.models import ContactMessage, NewsletterSubscriber


class BulkMessageDeletionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        user = get_user_model()
        cls.staff = user.objects.create_user(username="bulk-staff", is_staff=True)
        cls.customer = user.objects.create_user(username="bulk-customer")
        cls.subscriber = NewsletterSubscriber.objects.create(email="fictional@example.test")
        cls.messages = [
            ContactMessage.objects.create(
                full_name=f"Fictional visitor {index}",
                email=f"fictional{index}@example.test",
                query_related="art",
                message="Fictional enquiry",
                subscriber=cls.subscriber,
            )
            for index in range(3)
        ]

    def setUp(self):
        self.client.force_login(self.staff)
        self.url = "/accounts/dashboard/messages/bulk-delete/"
        self.ids = [message.pk for message in self.messages]

    def test_listing_exposes_selection_and_confirmation_controls(self):
        response = self.client.get(reverse("dashboard_messages"))
        self.assertContains(response, 'id="select-all-messages"')
        self.assertContains(response, 'name="selected_messages"', count=3)
        self.assertContains(response, 'id="selected-message-count"')
        self.assertContains(response, 'id="delete-selected-messages"')
        self.assertContains(response, 'id="bulk-delete-dialog"')
        self.assertContains(response, 'name="action" value="open"', count=3)

    def test_only_explicitly_selected_messages_are_deleted_with_feedback(self):
        response = self.client.post(
            self.url, {"selected_messages": [self.ids[0], self.ids[2]]}, follow=True
        )
        self.assertRedirects(response, reverse("dashboard_messages"))
        self.assertContains(response, "2 messages deleted")
        self.assertEqual(list(ContactMessage.objects.values_list("pk", flat=True)), [self.ids[1]])
        self.assertTrue(NewsletterSubscriber.objects.filter(pk=self.subscriber.pk).exists())

    def test_single_message_feedback_is_singular(self):
        response = self.client.post(self.url, {"selected_messages": [self.ids[0]]}, follow=True)
        self.assertContains(response, "1 message deleted")

    def test_rejects_empty_invalid_duplicate_and_stale_selections_atomically(self):
        cases = (
            [],
            [self.ids[0], "not-an-id"],
            [self.ids[0], "-1"],
            [self.ids[0], "9223372036854775808"],
            [self.ids[0], "9" * 100],
            [self.ids[0], self.ids[0]],
            [self.ids[0], f"0{self.ids[0]}"],
            [self.ids[0], 999999],
            [f"{self.ids[0]},"],
            [f"{self.ids[0]},{self.ids[0]}"],
        )
        for values in cases:
            with self.subTest(values=values):
                response = self.client.post(self.url, {"selected_messages": values})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(set(ContactMessage.objects.values_list("pk", flat=True)), set(self.ids))

    def test_large_displayed_selection_uses_one_request_field(self):
        ContactMessage.objects.bulk_create([
            ContactMessage(
                full_name="Fictional visitor",
                email=f"bulk{index}@example.test",
                query_related="art",
                message="Fictional enquiry",
            )
            for index in range(1000)
        ])
        ids = ContactMessage.objects.values_list("pk", flat=True)
        response = self.client.post(self.url, {"selected_messages": ",".join(map(str, ids))})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(ContactMessage.objects.exists())

    def test_get_and_other_methods_do_not_delete(self):
        for method in (self.client.get, self.client.put, self.client.delete):
            with self.subTest(method=method.__name__):
                self.assertEqual(method(self.url).status_code, 405)
                self.assertEqual(ContactMessage.objects.count(), 3)

    def test_anonymous_and_nonstaff_cannot_delete(self):
        for user in (None, self.customer):
            self.client.logout()
            if user:
                self.client.force_login(user)
            response = self.client.post(self.url, {"selected_messages": self.ids})
            self.assertIn(response.status_code, (302, 403))
            self.assertEqual(ContactMessage.objects.count(), 3)

    def test_post_requires_csrf_even_for_staff(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        self.assertEqual(client.post(self.url, {"selected_messages": self.ids}).status_code, 403)
        self.assertEqual(ContactMessage.objects.count(), 3)
        client.get(reverse("dashboard_messages"))
        response = client.post(
            self.url,
            {"selected_messages": [self.ids[0]]},
            HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value,
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(ContactMessage.objects.count(), 2)
