from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from shop.models import Order


class StaffOrderPresentationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = get_user_model().objects.create_user(
            username="order-presentation-staff", is_staff=True
        )
        cls.order = Order.objects.create(
            email="a-long-customer-address@example.test",
            total_price="12.50",
            status="paid",
        )

    def setUp(self):
        self.client.force_login(self.staff)

    def test_order_list_has_labeled_responsive_rows_and_back_link(self):
        response = self.client.get(reverse("shop:manage_orders"))
        self.assertContains(response, '<h1 class="mb-4">Orders</h1>', html=True)
        self.assertContains(response, 'class="management-list-box"')
        self.assertContains(response, 'class="btn btn-sm management-view"')
        for label in ("ID", "Date", "Customer", "Total", "Status"):
            self.assertContains(response, f'data-label="{label}"')
        self.assertContains(response, self.order.email)
        self.assertContains(response, self.order.get_status_display())
        self.assertContains(response, reverse("shop:order_detail", args=[self.order.pk]))
        self.assertContains(
            response,
            f'<a href="{reverse("dashboard")}" class="contact-btn management-back">Back</a>',
            html=True,
        )

    def test_order_detail_has_styled_status_and_back_link(self):
        response = self.client.get(reverse("shop:order_detail", args=[self.order.pk]))
        self.assertContains(response, self.order.email)
        self.assertContains(response, 'name="status"')
        self.assertContains(response, 'class="order-update')
        self.assertContains(
            response,
            f'<a href="{reverse("shop:manage_orders")}" class="contact-btn management-back">Back</a>',
            html=True,
        )
        response = self.client.post(
            reverse("shop:order_detail", args=[self.order.pk]), {"status": "shipped"}
        )
        self.assertRedirects(response, reverse("shop:order_detail", args=[self.order.pk]))
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "shipped")
