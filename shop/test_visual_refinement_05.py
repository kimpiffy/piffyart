from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Category, Product, ProductVariant


class ShopVisualRefinementTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name="Visual fixtures")
        cls.available = Product.objects.create(
            title="Available artwork", category=category, price="12.00", stock=5,
        )
        cls.sold = Product.objects.create(
            title="Sold artwork", category=category, price="15.00", stock=0,
        )
        cls.variant_product = Product.objects.create(
            title="Variant artwork", category=category, price="20.00", stock=0,
        )
        cls.variant = ProductVariant.objects.create(
            product=cls.variant_product, name="Small", stock=2, price_adjust="3.00",
        )

    def test_catalogue_marks_only_products_with_no_available_stock_sold_out(self):
        response = self.client.get(reverse("shop:shop_index"))
        products = {p.pk: p for p in response.context["products"]}
        self.assertFalse(products[self.available.pk].has_variants)
        self.assertTrue(products[self.variant_product.pk].has_stocked_variants)
        self.assertContains(response, '<span class="product-sold-out">Sold out</span>', count=1)
        self.assertContains(response, 'class="price">£15.00</div>')
        self.variant.stock = 0
        self.variant.save(update_fields=["stock"])
        response = self.client.get(reverse("shop:shop_index"))
        self.assertContains(response, '<span class="product-sold-out">Sold out</span>', count=2)
        self.assertContains(response, 'class="price">£20.00</div>')

    def test_sold_out_detail_retains_price_and_disables_cart_button(self):
        response = self.client.get(reverse("shop:product_detail", args=[self.sold.slug]))
        self.assertContains(response, 'aria-atomic="true">£15.00</div>')
        self.assertContains(response, "Sold out")
        self.assertContains(response, '<button class="buy-btn" disabled>')

    def test_payment_cancelled_copy_and_back_link(self):
        response = self.client.get(reverse("shop:cancel"))
        self.assertContains(response, "Payment Cancelled")
        self.assertContains(response, "Your payment has been cancelled.")
        self.assertContains(response, f'href="{reverse("shop:shop_index")}">Back</a>')
        self.assertNotContains(response, "Canceled")
        self.assertNotContains(response, "canceled")

    @override_settings(STRIPE_SECRET_KEY="")
    def test_shop_feedback_keeps_success_and_error_announcement_roles(self):
        response = self.client.post(
            reverse("shop:add_to_cart", args=[self.available.pk]), follow=True,
        )
        self.assertContains(response, 'class="feedback-banner" role="status"')
        response = self.client.post(reverse("shop:create_checkout_session"), follow=True)
        self.assertContains(response, 'class="feedback-banner" role="alert"')
        self.assertContains(response, "Checkout is temporarily unavailable")
