from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Category, CheckoutCartSnapshot, Order, Product


@override_settings(STRIPE_SECRET_KEY="test-key", DEFAULT_FROM_EMAIL="studio@example.test")
class DeliveryCheckoutTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name="Delivery fixtures")
        cls.tshirt = Product.objects.create(
            title="Fictional shirt", category=category, price="10.00",
            stock=20, shipping_type="tshirt",
        )
        cls.a3 = Product.objects.create(
            title="Fictional prints", category=category, price="12.00",
            stock=20, shipping_type="a3", shipping_units=2,
        )
        cls.user = get_user_model().objects.create_user(username="delivery-customer")

    def setUp(self):
        self.enterContext(patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"))

    def add(self, product, quantity=1):
        self.client.post(reverse("shop:add_to_cart", args=[product.pk]), {"quantity": quantity})

    def test_guest_and_customer_basket_recalculates(self):
        for authenticated in (False, True):
            with self.subTest(authenticated=authenticated):
                self.client.logout()
                if authenticated:
                    self.client.force_login(self.user)
                self.add(self.tshirt)
                response = self.client.get(reverse("shop:cart"))
                self.assertContains(response, "£3.50")
                self.assertContains(response, "£13.50")
                self.add(self.a3)
                response = self.client.get(reverse("shop:cart"))
                self.assertContains(response, "£5.50")
                self.assertContains(response, "£27.50")

    def test_stripe_payload_order_and_email_preserve_delivery(self):
        from .views import process_verified_checkout

        self.add(self.tshirt)
        with patch("shop.reservations.stripe.checkout.Session.create", return_value=SimpleNamespace(
            id="cs_delivery", url="https://checkout.example.test/"
        )) as create:
            response = self.client.post(reverse("shop:create_checkout_session"))
        self.assertEqual(response.status_code, 302)
        snapshot = CheckoutCartSnapshot.objects.get()
        self.assertEqual(snapshot.delivery_amount, 350)
        payload = create.call_args.kwargs
        self.assertEqual(payload["shipping_address_collection"], {"allowed_countries": ["GB"]})
        self.assertEqual(
            sum(line["price_data"]["unit_amount"] * line["quantity"] for line in payload["line_items"]),
            1350,
        )
        checkout = {
            "id": "cs_delivery", "client_reference_id": snapshot.reservation_key,
            "payment_status": "paid", "status": "complete", "mode": "payment",
            "currency": "gbp", "amount_total": 1350,
            "customer_details": {"email": "buyer@example.test"},
            "shipping_details": {"address": {"country": "GB"}},
        }
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(process_verified_checkout("cs_delivery", checkout, "checkout.session.completed"), 200)
        order = Order.objects.get()
        self.assertEqual(str(order.total_price), "13.50")
        self.assertEqual(str(order.delivery_charge), "3.50")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Delivery: £3.50", mail.outbox[0].body)
        self.assertIn("Total: £13.50", mail.outbox[0].body)
