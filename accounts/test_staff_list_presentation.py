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
        NewsletterSubscriber.objects.create(email="subscriber@example.test")

    def setUp(self):
        self.client.force_login(self.staff)

    def test_messages_list_is_boxed_with_a_view_style_open_button(self):
        response = self.client.get(reverse("dashboard_messages"))
        self.assertContains(response, 'class="management-list-box"')
        self.assertContains(response, 'class="btn btn-sm management-view"')
        self.assertContains(response, reverse("dashboard_message_detail", args=[self.message.pk]))
        self.assertContains(response, 'data-label="Email"')

    def test_newsletter_list_is_boxed_with_labelled_rows(self):
        response = self.client.get(reverse("dashboard_newsletter"))
        self.assertContains(response, 'class="management-list-box"')
        self.assertContains(response, 'data-label="Email"')
        self.assertContains(response, 'class="btn btn-sm management-delete"')
