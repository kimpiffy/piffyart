from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, TransactionTestCase, skipUnlessDBFeature
from django.urls import reverse

from shop.models import Cart, CartItem, Category, CheckoutCartSnapshot, Order, Product, ProductVariant
from shop.views import process_verified_checkout


class CartLoginTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username="cart-owner", password="A-strong-passphrase-47"
        )
        category = Category.objects.create(name="Cart artwork")
        cls.product = Product.objects.create(
            category=category, title="Cart print", price="10.00", stock=50
        )
        cls.variant = ProductVariant.objects.create(
            product=cls.product, name="Large", stock=50, price_adjust="2.00"
        )

    def login(self):
        return self.client.post(reverse("login"), {
            "username": "cart-owner", "password": "A-strong-passphrase-47",
        })

    def add_guest(self, quantity):
        self.client.post(reverse("shop:add_to_cart", args=[self.product.pk]), {
            "variant_id": self.variant.pk, "quantity": quantity,
        })

    def quantities(self):
        return list(CartItem.objects.filter(
            cart__user=self.user, product=self.product, variant=self.variant
        ).values_list("quantity", flat=True))

    def start_guest_checkout(self):
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture"), \
             patch("shop.views.stripe.checkout.Session.create") as create:
            create.return_value.id = "cs_guest_login"
            create.return_value.url = "https://checkout.example.test/"
            self.client.post(reverse("shop:create_checkout_session"))
        return CheckoutCartSnapshot.objects.get(stripe_session_id="cs_guest_login")

    def finish_checkout(self, snapshot):
        return process_verified_checkout(snapshot.stripe_session_id, {
            "id": snapshot.stripe_session_id,
            "client_reference_id": snapshot.reservation_key,
            "mode": "payment", "currency": "gbp", "amount_total": 2400,
            "payment_status": "paid", "customer_details": {"email": "guest@example.test"},
        }, "checkout.session.completed")

    def test_login_preserves_existing_and_guest_cart_items(self):
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, product=self.product, variant=self.variant, quantity=3)
        self.add_guest(2)
        self.assertEqual(self.login().status_code, 302)
        self.assertEqual(sum(self.quantities()), 5)
        self.assertNotIn("cart", self.client.session)

    def test_bad_password_does_not_transfer_guest_cart(self):
        self.add_guest(2)
        self.client.post(reverse("login"), {"username": "cart-owner", "password": "wrong"})
        self.assertEqual(self.quantities(), [])
        self.assertEqual(self.client.session["cart"][f"{self.product.pk}-{self.variant.pk}"]["quantity"], 2)

    def test_pending_guest_payment_clears_only_purchased_quantity_after_login(self):
        self.add_guest(2)
        snapshot = self.start_guest_checkout()
        self.add_guest(1)
        self.login()
        self.assertEqual(sum(self.quantities()), 3)
        self.assertEqual(self.finish_checkout(snapshot), 200)
        self.assertEqual(sum(self.quantities()), 1)
        self.assertIsNone(Order.objects.get(stripe_session_id=snapshot.stripe_session_id).user_id)
        self.assertEqual(self.finish_checkout(snapshot), 200)
        self.assertEqual(sum(self.quantities()), 1)

    def test_guest_payment_does_not_remove_readded_items_after_login(self):
        self.add_guest(2)
        snapshot = self.start_guest_checkout()
        self.login()
        item = CartItem.objects.get(cart__user=self.user)
        self.client.post(reverse("shop:remove_from_cart", args=[item.pk]))
        self.client.post(reverse("shop:add_to_cart", args=[self.product.pk]), {
            "variant_id": self.variant.pk, "quantity": 1,
        })
        self.assertEqual(self.finish_checkout(snapshot), 200)
        self.assertEqual(sum(self.quantities()), 1)

    def test_guest_checkout_can_settle_after_logout(self):
        self.add_guest(2)
        snapshot = self.start_guest_checkout()
        self.add_guest(1)
        self.login()
        self.client.post(reverse("logout"))
        self.assertEqual(self.finish_checkout(snapshot), 200)
        self.assertEqual(sum(self.quantities()), 1)

    def test_invalid_guest_data_does_not_discard_cart_or_log_customer_in(self):
        session = self.client.session
        session["cart"] = {"invalid": {"quantity": 2}}
        session.save()
        response = self.login()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Your cart is invalid")
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(self.client.session["cart"], {"invalid": {"quantity": 2}})


@skipUnlessDBFeature("has_select_for_update")
class PostgreSQLCartLoginConcurrencyTests(TransactionTestCase):
    def test_guest_payment_and_login_serialize_in_both_lock_orders(self):
        from concurrent.futures import ThreadPoolExecutor
        from queue import Queue
        from threading import Event
        from time import monotonic, sleep

        from django.contrib.sessions.models import Session
        from django.db import close_old_connections, connection
        from shop.cart import clear_stored_guest_cart

        user = get_user_model().objects.create_user(
            username="concurrent-owner", password="Concurrency-passphrase-47"
        )
        category = Category.objects.create(name="Concurrent login")
        for login_first in (True, False):
            with self.subTest(login_first=login_first):
                product = Product.objects.create(
                    category=category, title=f"Concurrent print {login_first}",
                    price="10.00", stock=10,
                )
                client = Client()
                client.post(reverse("shop:add_to_cart", args=[product.pk]), {"quantity": 2})
                session_id = f"cs_login_{login_first}"
                with patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture"), \
                     patch("shop.views.stripe.checkout.Session.create") as create:
                    create.return_value.id = session_id
                    create.return_value.url = "https://checkout.example.test/"
                    client.post(reverse("shop:create_checkout_session"))
                client.post(reverse("shop:add_to_cart", args=[product.pk]), {"quantity": 1})
                snapshot = CheckoutCartSnapshot.objects.get(stripe_session_id=session_id)
                checkout = {
                    "id": session_id, "client_reference_id": snapshot.reservation_key,
                    "mode": "payment", "currency": "gbp", "amount_total": 2000,
                    "payment_status": "paid", "customer_details": {"email": "guest@example.test"},
                }
                locked, release = Event(), Event()
                pids = Queue()
                select_session = Session.objects.select_for_update

                def hold_login(*args, **kwargs):
                    locked.set()
                    if not release.wait(10):
                        raise TimeoutError("Timed out waiting to release login")
                    return select_session(*args, **kwargs)

                def hold_webhook(*args, **kwargs):
                    locked.set()
                    if not release.wait(10):
                        raise TimeoutError("Timed out waiting to release webhook")
                    return clear_stored_guest_cart(*args, **kwargs)

                def login():
                    close_old_connections()
                    try:
                        connection.ensure_connection()
                        pids.put(connection.connection.info.backend_pid)
                        return client.post(reverse("login"), {
                            "username": user.username, "password": "Concurrency-passphrase-47",
                        }).status_code
                    finally:
                        close_old_connections()

                def webhook():
                    close_old_connections()
                    try:
                        connection.ensure_connection()
                        pids.put(connection.connection.info.backend_pid)
                        return process_verified_checkout(session_id, checkout, "checkout.session.completed")
                    finally:
                        close_old_connections()

                target = "accounts.views.Session.objects.select_for_update" if login_first else "shop.views.clear_stored_guest_cart"
                wrapper = hold_login if login_first else hold_webhook
                with patch(target, side_effect=wrapper), \
                     patch("shop.views.send_order_confirmation"), \
                     ThreadPoolExecutor(max_workers=2) as pool:
                    first = pool.submit(login if login_first else webhook)
                    self.assertTrue(locked.wait(10))
                    pids.get(timeout=10)
                    second = pool.submit(webhook if login_first else login)
                    waiting_pid = pids.get(timeout=10)
                    try:
                        deadline = monotonic() + 8
                        blocked = False
                        while monotonic() < deadline:
                            with connection.cursor() as cursor:
                                cursor.execute("SELECT pg_blocking_pids(%s)", [waiting_pid])
                                blocked = bool(cursor.fetchone()[0])
                            if blocked:
                                break
                            sleep(0.05)
                        self.assertTrue(blocked, "Expected the second transaction to wait on a lock")
                    finally:
                        release.set()
                    self.assertEqual(first.result(timeout=10), 302 if login_first else 200)
                    self.assertEqual(second.result(timeout=10), 200 if login_first else 302)
                self.assertEqual(
                    sum(CartItem.objects.filter(cart__user=user, product=product).values_list("quantity", flat=True)),
                    1,
                )
                self.assertIsNone(Order.objects.get(stripe_session_id=session_id).user_id)
