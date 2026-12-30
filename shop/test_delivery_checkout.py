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
                content = response.content.decode()
                self.assertLess(content.index('class="cart-total"'), content.index('class="cart-delivery-link"'))
                self.assertLess(content.index('class="cart-delivery-link"'), content.index('class="cart-checkout-form"'))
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
        html = mail.outbox[0].alternatives[0].content
        for body in (mail.outbox[0].body, html):
            self.assertIn("HR8 1QN", body)
            self.assertIn("direct cost", body)
            self.assertIn("Optional cancellation form", body)
            self.assertIn("£3.50", body)

    def test_quantity_change_and_removal_recalculate_guest_and_customer(self):
        for authenticated in (False, True):
            with self.subTest(authenticated=authenticated):
                self.client.logout()
                if authenticated:
                    self.client.force_login(self.user)
                self.add(self.tshirt)
                cart = self.client.get(reverse("shop:cart"))
                item_id = cart.context["items"][0]["id"]
                self.client.post(reverse("shop:update_cart_item", args=[item_id]), {"quantity": 2})
                cart = self.client.get(reverse("shop:cart"))
                self.assertEqual(str(cart.context["delivery"]), "4.5")
                self.assertEqual(str(cart.context["total"]), "24.50")
                self.client.post(reverse("shop:remove_from_cart", args=[item_id]))
                cart = self.client.get(reverse("shop:cart"))
                self.assertContains(cart, "Your cart is empty")
                self.assertIsNone(cart.context["delivery"])

    def test_reservation_amount_mismatch_does_not_create_order(self):
        from .views import process_verified_checkout

        self.add(self.tshirt)
        with patch("shop.reservations.stripe.checkout.Session.create", return_value=SimpleNamespace(
            id="cs_mismatch", url="https://checkout.example.test/"
        )):
            self.client.post(reverse("shop:create_checkout_session"))
        snapshot = CheckoutCartSnapshot.objects.get()
        for amount in (1000, 1349, 1351):
            checkout = {
                "id": "cs_mismatch", "client_reference_id": snapshot.reservation_key,
                "payment_status": "paid", "status": "complete", "mode": "payment",
                "currency": "gbp", "amount_total": amount,
            }
            with self.subTest(amount=amount):
                self.assertEqual(process_verified_checkout("cs_mismatch", checkout, "checkout.session.completed"), 503)
                self.assertFalse(Order.objects.exists())

    def test_legacy_snapshot_keeps_delivery_unrecorded(self):
        from .views import process_verified_checkout

        self.add(self.tshirt)
        with patch("shop.reservations.stripe.checkout.Session.create", return_value=SimpleNamespace(
            id="cs_legacy_delivery", url="https://checkout.example.test/"
        )):
            self.client.post(reverse("shop:create_checkout_session"))
        snapshot = CheckoutCartSnapshot.objects.get()
        snapshot.delivery_amount = None
        snapshot.save(update_fields=["delivery_amount"])
        checkout = {
            "id": "cs_legacy_delivery", "client_reference_id": snapshot.reservation_key,
            "payment_status": "paid", "status": "complete", "mode": "payment",
            "currency": "gbp", "amount_total": 1000,
            "customer_details": {"email": "buyer@example.test"},
        }
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(process_verified_checkout("cs_legacy_delivery", checkout, "checkout.session.completed"), 200)
        self.assertIsNone(Order.objects.get().delivery_charge)
        self.assertNotIn("direct cost", mail.outbox[0].body)
