from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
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
