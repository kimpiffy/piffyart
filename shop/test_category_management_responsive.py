from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from shop.models import Category


class CategoryManagementTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = get_user_model().objects.create_user(
            username="category-layout-staff", is_staff=True
        )
        cls.customer = get_user_model().objects.create_user(
            username="category-layout-customer"
        )
        cls.category = Category.objects.create(
            name="Category layout fixture", description="Example description"
        )

    def setUp(self):
        self.client.force_login(self.staff)

    def test_listing_exposes_responsive_labels_and_action_destinations(self):
        response = self.client.get(reverse("shop:manage_categories"))
        for label in ("Name", "Slug", "Description"):
            self.assertContains(response, f'data-label="{label}"')
        self.assertContains(response, reverse("shop:edit_category", args=[self.category.pk]))
        self.assertContains(response, reverse("shop:delete_category", args=[self.category.pk]))

    def test_create_edit_validation_and_post_only_delete(self):
        add = reverse("shop:add_category")
        listing = reverse("shop:manage_categories")
        self.assertRedirects(
            self.client.post(add, {"name": "New category", "description": "First"}),
            listing,
        )
        category = Category.objects.get(name="New category")
        edit = reverse("shop:edit_category", args=[category.pk])
        self.assertRedirects(
            self.client.post(edit, {"name": "Changed category", "description": "Updated"}),
            listing,
        )
        category.refresh_from_db()
        self.assertEqual((category.name, category.description), ("Changed category", "Updated"))
        invalid = self.client.post(edit, {"name": self.category.name, "description": "Invalid"})
        self.assertEqual(invalid.status_code, 200)
        self.assertFalse(invalid.context["form"].is_valid())
        category.refresh_from_db()
        self.assertEqual(category.name, "Changed category")
        delete = reverse("shop:delete_category", args=[category.pk])
        self.assertEqual(self.client.get(delete).status_code, 405)
        self.assertTrue(Category.objects.filter(pk=category.pk).exists())
        self.assertRedirects(self.client.post(delete, {"confirm_delete": "yes"}), listing)
        self.assertFalse(Category.objects.filter(pk=category.pk).exists())

    def test_category_endpoints_reject_nonstaff(self):
        self.client.force_login(self.customer)
        for name, args in (
            ("shop:manage_categories", []),
            ("shop:add_category", []),
            ("shop:edit_category", [self.category.pk]),
        ):
            with self.subTest(page=name):
                response = self.client.get(reverse(name, args=args))
                self.assertEqual(response.status_code, 403)
                self.assertTemplateUsed(response, "403.html")
        response = self.client.post(reverse("shop:delete_category", args=[self.category.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, "403.html")
        self.assertTrue(Category.objects.filter(pk=self.category.pk).exists())
