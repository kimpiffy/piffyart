from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from shop.models import Category, Product


class ProductManagementFilterTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = get_user_model().objects.create_user(
            username="filter-staff", password="test-password", is_staff=True
        )
        cls.prints = Category.objects.create(name="Filter prints")
        cls.cards = Category.objects.create(name="Filter cards")
        cls.empty = Category.objects.create(name="Filter empty")
        cls.print = Product.objects.create(
            title="Print product", category=cls.prints, price="5.00"
        )
        cls.card = Product.objects.create(
            title="Card product", category=cls.cards, price="3.00", is_active=False
        )

    def setUp(self):
        self.client.force_login(self.staff)
        self.url = reverse("shop:manage_products")

    def test_all_categories_including_empty_and_retired_products(self):
        response = self.client.get(self.url)
        self.assertTrue(
            {self.cards, self.empty, self.prints}.issubset(set(response.context["categories"]))
        )
        self.assertContains(response, f'value="{self.empty.pk}"')
        self.assertContains(response, "Print product")
        self.assertContains(response, "Card product")
        self.assertContains(response, 'value="">All Categories', html=False)

    def test_category_filters_products_and_preserves_selection(self):
        response = self.client.get(self.url, {"category": self.cards.pk})
        self.assertContains(response, "Card product")
        self.assertNotContains(response, "Print product")
        self.assertContains(
            response,
            f'<option value="{self.cards.pk}" selected>Filter cards</option>',
            html=True,
        )

    def test_empty_category_and_reset(self):
        response = self.client.get(self.url, {"category": self.empty.pk})
        self.assertContains(response, "No products in this category.")
        self.assertNotContains(response, "Print product")
        self.assertNotContains(response, "Card product")
        response = self.client.get(self.url, {"category": ""})
        self.assertContains(response, "Print product")
        self.assertContains(response, "Card product")

    def test_empty_unfiltered_catalogue(self):
        Product.objects.all().delete()
        response = self.client.get(self.url)
        self.assertContains(response, "No products yet.")

    def test_invalid_category_is_rejected(self):
        for value in ("not-a-number", "-1", "999999999999999999999999"):
            with self.subTest(value=value):
                self.assertEqual(self.client.get(self.url, {"category": value}).status_code, 400)
