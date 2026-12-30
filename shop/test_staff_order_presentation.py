from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from shop.models import Category, Order, OrderItem, Product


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

    def test_order_list_marks_each_order_for_responsive_card_layout(self):
        response = self.client.get(reverse("shop:manage_orders"))
        self.assertContains(response, 'class="staff-order-row"')
        self.assertContains(response, 'class="staff-order-total"')
        self.assertContains(response, 'class="text-end staff-order-action"')

    def test_order_detail_uses_snapshot_when_catalogue_product_is_missing(self):
        OrderItem.objects.create(
            order=self.order, product=None, product_title="Purchased artwork",
            variant_description="Large", unit_price="8.50", quantity=2,
        )
        response = self.client.get(reverse("shop:order_detail", args=[self.order.pk]))
        self.assertContains(response, "Purchased artwork (Large)")
        self.assertContains(response, "£8.50 each")
        self.assertNotContains(response, "current title")

    def test_order_detail_handles_legacy_items_with_and_without_product(self):
        category = Category.objects.create(name="Order legacy fixture")
        product = Product.objects.create(
            category=category, title="Current catalogue title", price="3.00"
        )
        OrderItem.objects.create(order=self.order, product=product, quantity=1)
        OrderItem.objects.create(order=self.order, product=None, quantity=1)
        response = self.client.get(reverse("shop:order_detail", args=[self.order.pk]))
        self.assertContains(response, "Current catalogue title (current title; purchase-time title unavailable)")
        self.assertContains(response, "Historical product details unavailable")
        self.assertContains(response, "purchase-time price unavailable", count=2)

    def test_staff_order_pages_and_status_updates_reject_nonstaff(self):
        customer = get_user_model().objects.create_user(username="order-customer")
        for user in (None, customer):
            self.client.logout()
            if user:
                self.client.force_login(user)
            for url in (
                reverse("shop:manage_orders"),
                reverse("shop:order_detail", args=[self.order.pk]),
            ):
                with self.subTest(user=user, url=url):
                    response = self.client.get(url)
                    status = 403 if user else 302
                    self.assertEqual(response.status_code, status)
                    self.assertNotContains(response, self.order.email, status_code=status)
            response = self.client.post(
                reverse("shop:order_detail", args=[self.order.pk]), {"status": "shipped"}
            )
            self.assertEqual(response.status_code, 403 if user else 302)
            self.order.refresh_from_db()
            self.assertEqual(self.order.status, "paid")

    def test_invalid_status_does_not_change_order(self):
        response = self.client.post(
            reverse("shop:order_detail", args=[self.order.pk]), {"status": "invalid"}
        )
        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "paid")
