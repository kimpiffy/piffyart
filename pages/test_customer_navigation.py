from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from shop.models import Category, Product


class CustomerNavigationTests(TestCase):
    def test_customer_login_and_account_on_public_pages(self):
        routes = ("pages:about", "pages:contact", "portfolio:art", "portfolio:digital", "portfolio:people")
        for authenticated in (False, True):
            if authenticated:
                user = get_user_model().objects.create_user(username="customer-nav", password="testpass123")
                self.client.force_login(user)
            for name in routes:
                with self.subTest(route=name, authenticated=authenticated):
                    response = self.client.get(reverse(name))
                    self.assertEqual(response.status_code, 200)
                    url = reverse("dashboard" if authenticated else "login")
                    label = "Account" if authenticated else "Log in"
                    self.assertContains(response, f'<a class="cart-login picnic-interactive" href="{url}">{label}</a>')
                    self.assertNotContains(response, 'aria-label="Cart')

    def test_product_detail_back_link(self):
        category = Category.objects.create(name="Fictional navigation")
        product = Product.objects.create(title="Fictional product", category=category, price="1.00")
        response = self.client.get(reverse("shop:product_detail", args=[product.slug]))
        self.assertContains(response, f'<a class="shop-back" href="{reverse("shop:shop_index")}">back</a>', html=True)
