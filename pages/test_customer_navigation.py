from django.test import TestCase
from django.urls import reverse

from shop.models import Category, Product


class CustomerNavigationTests(TestCase):
    def test_product_detail_back_link(self):
        category = Category.objects.create(name="Fictional navigation")
        product = Product.objects.create(title="Fictional product", category=category, price="1.00")
        response = self.client.get(reverse("shop:product_detail", args=[product.slug]))
        self.assertContains(response, f'<a class="shop-back" href="{reverse("shop:shop_index")}">back</a>', html=True)
