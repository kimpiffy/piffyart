from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import Category, Product, ProductVariant


class VariantPricingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name="Fictional pricing category")
        cls.product = Product.objects.create(
            title="Fictional edition", category=category, price="10.00", stock=10,
        )
        cls.unavailable = ProductVariant.objects.create(
            product=cls.product, name="A unavailable", stock=0, price_adjust="5.00",
        )
        cls.first = ProductVariant.objects.create(
            product=cls.product, name="B standard", stock=10, price_adjust="2.50",
        )
        cls.same = ProductVariant.objects.create(
            product=cls.product, name="C same price", stock=10, price_adjust="2.50",
        )
        cls.other = ProductVariant.objects.create(
            product=cls.product, name="D premium", stock=10, price_adjust="13.75",
        )
        cls.plain = Product.objects.create(
            title="Fictional card", category=category, price="3.25", stock=10,
        )
        cls.user = get_user_model().objects.create_user(username="pricing-test")

    def detail(self, product):
        return self.client.get(reverse("shop:product_detail", args=[product.slug]))

    def test_initial_price_is_first_available_variant_and_options_carry_prices(self):
        response = self.detail(self.product)
        self.assertContains(response, f'value="{self.unavailable.pk}" data-price="£15.00" disabled')
        self.assertContains(response, f'value="{self.first.pk}" data-price="£12.50" selected')
        self.assertContains(response, f'value="{self.same.pk}" data-price="£12.50"')
        self.assertContains(response, f'value="{self.other.pk}" data-price="£23.75"')
        self.assertContains(response, 'aria-atomic="true">£12.50</div>')

    def test_all_sold_out_variants_show_a_reference_price_without_enabling_purchase(self):
        self.product.variants.update(stock=0)
        response = self.detail(self.product)
        self.assertContains(response, 'aria-atomic="true">From £12.50</div>')
        self.assertContains(response, "Sold out")
        self.assertContains(response, '<button class="buy-btn" disabled>')

    def test_invalid_negative_variant_price_is_unavailable(self):
        self.first.price_adjust = Decimal("-10.01")
        self.first.save(update_fields=["price_adjust"])
        response = self.detail(self.product)
        self.assertContains(response, f'value="{self.first.pk}" data-price="£-0.01" disabled')
        self.assertContains(response, f'value="{self.same.pk}" data-price="£12.50" selected')

    def test_product_without_variants_keeps_standard_price(self):
        response = self.detail(self.plain)
        self.assertContains(response, 'aria-atomic="true">£3.25</div>')
        self.assertNotContains(response, 'id="variantSelect"')

    def test_cart_and_mocked_checkout_ignore_client_price_for_guest_and_customer(self):
        for user in (None, self.user):
            with self.subTest(user=user):
                client = Client()
                if user:
                    client.force_login(user)
                client.post(reverse("shop:add_to_cart", args=[self.product.pk]), {
                    "variant_id": self.other.pk, "quantity": 2, "price": "0.01",
                })
                cart = client.get(reverse("shop:cart"))
                item = cart.context["items"][0]
                self.assertEqual((item["variant"].pk, item["unit_price"], item["quantity"], item["total_price"]),
                                 (self.other.pk, Decimal("23.75"), 2, Decimal("47.50")))
                self.assertContains(cart, "D premium")
                self.assertContains(cart, "£23.75 each")
                self.assertContains(cart, "£47.50")
                with patch("shop.views.settings.STRIPE_SECRET_KEY", "fictional-test-key"), \
                     patch("shop.views.stripe.checkout.Session.create", return_value=SimpleNamespace(
                         id=f"cs_pricing_{'customer' if user else 'guest'}",
                         url="https://checkout.example.test/",
                     )) as create:
                    client.post(reverse("shop:create_checkout_session"), {"unit_amount": "1", "price": "0.01"})
                line = create.call_args.kwargs["line_items"][0]
                self.assertEqual((line["price_data"]["unit_amount"], line["quantity"]), (2375, 2))
                self.assertEqual(line["price_data"]["product_data"]["description"], "D premium")

    def test_unavailable_and_other_products_variants_are_rejected(self):
        other_variant = ProductVariant.objects.create(product=self.plain, name="Other", stock=5)
        for variant in (self.unavailable, other_variant):
            with self.subTest(variant=variant.pk):
                response = self.client.post(reverse("shop:add_to_cart", args=[self.product.pk]), {
                    "variant_id": variant.pk, "price": "0.01",
                }, follow=True)
                self.assertTrue(list(response.context["messages"]))
                self.assertEqual(self.client.get(reverse("shop:cart")).context["items"], [])
