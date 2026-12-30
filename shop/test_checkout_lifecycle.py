import io
import json
import os
import subprocess
import sys
import tempfile
import time
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

import stripe
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import Cart, Category, CheckoutCartSnapshot, Order, Product


@override_settings(DEFAULT_FROM_EMAIL="studio@example.test")
class CheckoutLifecycleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.customer = get_user_model().objects.create_user(username="checkout-customer")
        cls.staff = get_user_model().objects.create_user(username="checkout-staff", is_staff=True)
        cls.category = Category.objects.create(name="Checkout lifecycle fixtures")

    def setUp(self):
        mail.get_connection()
        self.enterContext(patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"))
        self.enterContext(patch("shop.views.settings.STRIPE_WEBHOOK_SECRET", "fixture-secret"))

    def signed_notification(self, client, checkout, event_type="checkout.session.completed"):
        event = {"id": "evt_fixture", "object": "event", "type": event_type,
                 "data": {"object": {"id": checkout["id"]}}}
        payload = json.dumps(event)
        timestamp = int(time.time())
        signature = stripe.WebhookSignature._compute_signature(
            f"{timestamp}.{payload}", "fixture-secret"
        )
        with patch("shop.views.stripe.checkout.Session.retrieve", return_value=checkout), \
             self.captureOnCommitCallbacks(execute=True):
            return client.post(
                reverse("shop:stripe_webhook"), data=payload, content_type="application/json",
                HTTP_STRIPE_SIGNATURE=f"t={timestamp},v1={signature}",
            )

    def test_guest_and_customer_orders_match_each_postage_tier(self):
        cases = [
            ("small", [("small", 1)], 350),
            ("same_type", [("tshirt", 2), ("small", 1)], 450),
            ("mixed", [("hoodie", 1), ("tshirt", 1), ("small", 1)], 550),
        ]
        for authenticated in (False, True):
            for name, items, delivery in cases:
                with self.subTest(authenticated=authenticated, tier=name):
                    client = Client()
                    if authenticated:
                        client.force_login(self.customer)
                    products = []
                    for index, (kind, quantity) in enumerate(items):
                        product = Product.objects.create(
                            title=f"Fixture {authenticated} {name} {index}",
                            category=self.category, price="10.00", stock=10, shipping_type=kind,
                        )
                        products.append((product, quantity))
                        response = client.post(reverse("shop:add_to_cart", args=[product.pk]), {"quantity": quantity})
                        self.assertEqual(response.status_code, 302)

                    amount = 1000 * sum(quantity for _, quantity in products) + delivery
                    basket = client.get(reverse("shop:cart"))
                    self.assertEqual(basket.context["delivery"], Decimal(delivery) / 100)
                    self.assertEqual(basket.context["total"], Decimal(amount) / 100)
                    session_id = f"cs_fixture_{authenticated}_{name}"
                    with patch("shop.reservations.stripe.checkout.Session.create", return_value=SimpleNamespace(
                        id=session_id, url="https://checkout.example.test/"
                    )) as create:
                        self.assertEqual(client.post(reverse("shop:create_checkout_session")).status_code, 302)
                    snapshot = CheckoutCartSnapshot.objects.get(stripe_session_id=session_id)
                    payload = create.call_args.kwargs
                    self.assertEqual(payload["shipping_address_collection"], {"allowed_countries": ["GB"]})
                    self.assertEqual(sum(
                        line["price_data"]["unit_amount"] * line["quantity"] for line in payload["line_items"]
                    ), amount)
                    self.assertEqual(snapshot.delivery_amount, delivery)
                    for product, quantity in products:
                        product.refresh_from_db()
                        self.assertEqual(product.stock, 10 - quantity)

                    checkout = {
                        "id": session_id, "client_reference_id": snapshot.reservation_key,
                        "payment_status": "paid", "status": "complete", "mode": "payment",
                        "currency": "gbp", "amount_total": amount,
                        "customer_details": {"email": "buyer@example.test"},
                        "shipping_details": {"address": {"country": "GB"}},
                    }
                    email_count = len(mail.outbox)
                    for _ in range(2):
                        self.assertEqual(self.signed_notification(client, checkout).status_code, 200)
                    order = Order.objects.get(stripe_session_id=session_id)
                    self.assertEqual(order.user_id, self.customer.pk if authenticated else None)
                    self.assertEqual(order.total_price, Decimal(amount) / 100)
                    self.assertEqual(order.delivery_charge, Decimal(delivery) / 100)
                    self.assertEqual(len(mail.outbox), email_count + 1)
                    for body in (mail.outbox[-1].body, mail.outbox[-1].alternatives[0].content):
                        self.assertIn(f"£{delivery / 100:.2f}", body)
                        self.assertIn(f"£{amount / 100:.2f}", body)
                    self.assertEqual(client.get(reverse("shop:cart")).context["items"], [])
                    snapshot.refresh_from_db()
                    self.assertEqual(snapshot.reservation_status, "paid")
                    self.assertFalse(snapshot.stock_lines.exists())
                    for product, quantity in products:
                        product.refresh_from_db()
                        self.assertEqual(product.stock, 10 - quantity)

                    if authenticated:
                        detail = client.get(reverse("customer_order_detail", args=[order.pk]))
                        self.assertContains(detail, f"£{delivery / 100:.2f}")
                        self.assertContains(detail, f"£{amount / 100:.2f}")
                    client.force_login(self.staff)
                    detail = client.get(reverse("shop:order_detail", args=[order.pk]))
                    self.assertContains(detail, f"£{delivery / 100:.2f}")
                    self.assertContains(detail, f"£{amount / 100:.2f}")

    def test_invalid_real_signature_does_not_retrieve_checkout(self):
        with patch("shop.views.stripe.checkout.Session.retrieve") as retrieve:
            response = self.client.post(
                reverse("shop:stripe_webhook"), data='{"type":"checkout.session.completed"}',
                content_type="application/json", HTTP_STRIPE_SIGNATURE=f"t={int(time.time())},v1=invalid",
            )
        self.assertEqual(response.status_code, 400)
        retrieve.assert_not_called()
        self.assertFalse(Order.objects.exists())

    def test_expiry_and_failure_release_each_higher_delivery_tier_once(self):
        cases = [
            ("expired", ["hoodie"], 450, "checkout.session.expired", "expired"),
            ("failed", ["tshirt", "a3"], 550, "checkout.session.async_payment_failed", "complete"),
        ]
        for authenticated in (False, True):
            for name, kinds, delivery, event_type, status in cases:
                with self.subTest(authenticated=authenticated, outcome=name):
                    client = Client()
                    if authenticated:
                        Cart.objects.filter(user=self.customer).delete()
                        client.force_login(self.customer)
                    products = []
                    for kind in kinds:
                        product = Product.objects.create(
                            title=f"Release {authenticated} {name} {kind}",
                            category=self.category, price="10.00", stock=3, shipping_type=kind,
                        )
                        products.append(product)
                        client.post(reverse("shop:add_to_cart", args=[product.pk]), {"quantity": 1})
                    session_id = f"cs_release_{authenticated}_{name}"
                    with patch("shop.reservations.stripe.checkout.Session.create", return_value=SimpleNamespace(
                        id=session_id, url="https://checkout.example.test/"
                    )):
                        self.assertEqual(client.post(reverse("shop:create_checkout_session")).status_code, 302)
                    snapshot = CheckoutCartSnapshot.objects.get(stripe_session_id=session_id)
                    self.assertEqual(snapshot.delivery_amount, delivery)
                    self.assertEqual(client.get(reverse("shop:cancel")).status_code, 200)
                    snapshot.refresh_from_db()
                    self.assertEqual(snapshot.reservation_status, "open")
                    for product in products:
                        product.refresh_from_db()
                        self.assertEqual(product.stock, 2)
                    checkout = {
                        "id": session_id, "client_reference_id": snapshot.reservation_key,
                        "payment_status": "unpaid", "status": status, "mode": "payment",
                        "currency": "gbp", "amount_total": 1000 * len(products) + delivery,
                    }
                    for _ in range(2):
                        self.assertEqual(self.signed_notification(client, checkout, event_type).status_code, 200)
                    snapshot.refresh_from_db()
                    self.assertEqual(snapshot.reservation_status, "released")
                    self.assertFalse(snapshot.stock_lines.exists())
                    self.assertFalse(Order.objects.filter(stripe_session_id=session_id).exists())
                    self.assertEqual(len(client.get(reverse("shop:cart")).context["items"]), len(products))
                    for product in products:
                        product.refresh_from_db()
                        self.assertEqual(product.stock, 3)
        self.assertEqual(len(mail.outbox), 0)

    def test_cancel_then_paid_reconciliation_keeps_mixed_delivery_and_clears_cart(self):
        products = [
            Product.objects.create(
                title=f"Reconcile {kind}", category=self.category, price="10.00",
                stock=3, shipping_type=kind,
            )
            for kind in ("tshirt", "a3")
        ]
        for product in products:
            self.client.post(reverse("shop:add_to_cart", args=[product.pk]), {"quantity": 1})
        with patch("shop.reservations.stripe.checkout.Session.create", return_value=SimpleNamespace(
            id="cs_reconcile_mixed", url="https://checkout.example.test/"
        )):
            self.client.post(reverse("shop:create_checkout_session"))
        snapshot = CheckoutCartSnapshot.objects.get(stripe_session_id="cs_reconcile_mixed")
        self.assertEqual(self.client.get(reverse("shop:cancel")).status_code, 200)
        snapshot.refresh_from_db()
        self.assertEqual(snapshot.reservation_status, "open")
        self.assertEqual(len(self.client.get(reverse("shop:cart")).context["items"]), 2)
        checkout = {
            "id": snapshot.stripe_session_id, "client_reference_id": snapshot.reservation_key,
            "payment_status": "paid", "status": "complete", "mode": "payment",
            "currency": "gbp", "amount_total": 2550,
            "customer_details": {"email": "buyer@example.test"},
            "shipping_details": {"address": {"country": "GB"}},
        }
        with patch("shop.reservations.stripe.checkout.Session.retrieve", return_value=checkout), \
             self.captureOnCommitCallbacks(execute=True):
            call_command("reconcile_checkouts", stdout=io.StringIO())
        order = Order.objects.get(stripe_session_id=snapshot.stripe_session_id)
        self.assertEqual((order.total_price, order.delivery_charge), (Decimal("25.50"), Decimal("5.50")))
        self.assertEqual(self.client.get(reverse("shop:cart")).context["items"], [])
        self.assertIn("Delivery: £5.50", mail.outbox[0].body)
        snapshot.refresh_from_db()
        self.assertEqual(snapshot.reservation_status, "paid")
        for product in products:
            product.refresh_from_db()
            self.assertEqual(product.stock, 2)

    def test_migration_0030_preserves_existing_order_and_edited_product(self):
        script = """
import sys
from pathlib import Path
from django.conf import settings
settings.DATABASES["default"]["NAME"] = str(Path(sys.argv[1]) / "upgrade.sqlite3")
settings.MEDIA_ROOT = Path(sys.argv[1]) / "media"
import django
django.setup()
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
before = [("shop", "0029_checkoutcartsnapshot_guest_session_key")]
executor = MigrationExecutor(connection)
executor.migrate(before)
apps = executor.loader.project_state(before).apps
Product = apps.get_model("shop", "Product")
product = Product.objects.get(slug="try-and-stop-me-t-shirt")
product.description = "Fictional manual edit"
product.price = "12.34"
product.stock = 7
product.save()
variant = apps.get_model("shop", "ProductVariant").objects.create(
    product=product, name="Fictional option", stock=4, price_adjust="1.25"
)
image = apps.get_model("shop", "ProductImage").objects.create(
    product=product, image="products/fixture.webp", position=9
)
order = apps.get_model("shop", "Order").objects.create(total_price="24.68", stripe_session_id="old-session")
item = apps.get_model("shop", "OrderItem").objects.create(
    order=order, product=product, product_title="Historic title", unit_price="12.34", quantity=2
)
snapshot = apps.get_model("shop", "CheckoutCartSnapshot").objects.create(
    stripe_session_id="old-session", order=order, lines=[]
)
after = [("shop", "0030_checkoutcartsnapshot_delivery_amount_and_more")]
executor = MigrationExecutor(connection)
executor.migrate(after)
apps = executor.loader.project_state(after).apps
product = apps.get_model("shop", "Product").objects.get(pk=product.pk)
order = apps.get_model("shop", "Order").objects.get(pk=order.pk)
item = apps.get_model("shop", "OrderItem").objects.get(pk=item.pk)
snapshot = apps.get_model("shop", "CheckoutCartSnapshot").objects.get(pk=snapshot.pk)
assert (product.description, str(product.price), product.stock) == ("Fictional manual edit", "12.34", 7)
assert (product.shipping_type, product.shipping_units) == ("small", 1)
assert str(order.total_price) == "24.68" and order.delivery_charge is None
assert (item.order_id, item.product_id, item.product_title, str(item.unit_price), item.quantity) == (
    order.pk, product.pk, "Historic title", "12.34", 2
)
assert snapshot.order_id == order.pk and snapshot.delivery_amount is None
product.shipping_type = "tshirt"
product.shipping_units = 2
product.save(update_fields=["shipping_type", "shipping_units"])
from django.core.management import call_command
import io
call_command("seed_shop", stdout=io.StringIO())
product.refresh_from_db()
assert (product.description, str(product.price), product.stock) == ("Fictional manual edit", "12.34", 7)
assert (product.shipping_type, product.shipping_units) == ("tshirt", 2)
assert apps.get_model("shop", "ProductVariant").objects.filter(
    pk=variant.pk, product_id=product.pk, name="Fictional option", stock=4
).exists()
assert apps.get_model("shop", "ProductImage").objects.filter(
    pk=image.pk, product_id=product.pk, image="products/fixture.webp", position=9
).exists()
order.refresh_from_db()
assert str(order.total_price) == "24.68" and order.delivery_charge is None
"""
        with tempfile.TemporaryDirectory() as root:
            result = subprocess.run(
                [sys.executable, "-c", script, root], capture_output=True, text=True,
                env={**os.environ, "DJANGO_SETTINGS_MODULE": "config.test_settings"},
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
