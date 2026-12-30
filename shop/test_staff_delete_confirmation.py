from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import Client, TestCase
from django.urls import reverse

from pages.models import ContactMessage, NewsletterSubscriber
from shop.models import Category, Order, OrderItem, Product, ProductImage, ProductVariant


class StaffDeleteConfirmationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model()
        cls.staff = users.objects.create_user(username="delete-staff", is_staff=True)
        cls.customer = users.objects.create_user(username="delete-customer")
        cls.category = Category.objects.create(name="Fictional category")
        cls.empty_category = Category.objects.create(name="Empty category")
        cls.product = Product.objects.create(title="Fictional product", category=cls.category, price="12.00")
        cls.other = Product.objects.create(title="Other product", category=cls.category, price="4.00")
        cls.image = ProductImage.objects.create(product=cls.product, image="fictional/image.png")
        cls.variant = ProductVariant.objects.create(product=cls.product, name="Fictional option", stock=2)
        cls.message = ContactMessage.objects.create(
            full_name="Fictional sender", email="sender@example.test", query_related="art", message="Fictional",
        )
        cls.subscriber = NewsletterSubscriber.objects.create(email="subscriber@example.test")

    def setUp(self):
        self.client.force_login(self.staff)

    def cases(self):
        return [
            ("shop:delete_product", [self.product.pk], {}, Product, self.product.pk),
            ("shop:bulk_delete", [], {"selected_products[]": [self.product.pk]}, Product, self.product.pk),
            ("shop:delete_category", [self.empty_category.pk], {}, Category, self.empty_category.pk),
            ("shop:delete_variant", [self.variant.pk], {}, ProductVariant, self.variant.pk),
            ("shop:delete_product_image", [self.image.pk], {}, ProductImage, self.image.pk),
            ("dashboard_message_delete", [self.message.pk], {}, ContactMessage, self.message.pk),
            ("dashboard_newsletter_delete", [self.subscriber.pk], {}, NewsletterSubscriber, self.subscriber.pk),
        ]

    def test_initial_post_requires_explicit_confirmation(self):
        for name, args, data, model, pk in self.cases():
            with self.subTest(endpoint=name):
                response = self.client.post(reverse(name, args=args), data)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'name="confirm_delete" value="yes" class="btn management-delete">Delete</button>')
                self.assertContains(response, "Cancel")
                self.assertContains(
                    response, 'class="message-delete-dialog management-confirmation"'
                )
                self.assertTrue(model.objects.filter(pk=pk).exists())

    def test_confirmed_post_deletes_only_selected_record(self):
        for name, args, data, model, pk in self.cases():
            with self.subTest(endpoint=name), transaction.atomic():
                response = self.client.post(reverse(name, args=args), {**data, "confirm_delete": "yes"})
                self.assertEqual(response.status_code, 302)
                self.assertFalse(model.objects.filter(pk=pk).exists())
                self.assertTrue(Product.objects.filter(pk=self.other.pk).exists())
                transaction.set_rollback(True)

    def test_invalid_bulk_selections_do_not_delete_anything(self):
        url = reverse("shop:bulk_delete")
        for ids in ([], ["bad"], [str(self.product.pk), str(self.product.pk)], [self.product.pk, 999999]):
            with self.subTest(ids=ids):
                response = self.client.post(url, {"selected_products[]": ids, "confirm_delete": "yes"})
                self.assertEqual(response.status_code, 400)
                self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())
                self.assertTrue(Product.objects.filter(pk=self.other.pk).exists())

    def test_category_with_products_cannot_delete_catalogue(self):
        response = self.client.post(
            reverse("shop:delete_category", args=[self.category.pk]),
            {"confirm_delete": "yes"}, follow=True,
        )
        self.assertContains(response, "category contains products")
        self.assertTrue(Category.objects.filter(pk=self.category.pk).exists())
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())

    def test_historical_purchase_blocks_legacy_product_deletion(self):
        order = Order.objects.create(total_price="12.00")
        item = OrderItem.objects.create(order=order, product=self.product, quantity=1)
        response = self.client.post(
            reverse("shop:delete_product", args=[self.product.pk]),
            {"confirm_delete": "yes"}, follow=True,
        )
        self.assertContains(response, "cannot be deleted")
        self.assertTrue(OrderItem.objects.filter(pk=item.pk, product=self.product).exists())

    def test_completed_order_snapshot_survives_confirmed_deletion(self):
        order = Order.objects.create(total_price="12.00")
        item = OrderItem.objects.create(
            order=order, product=self.product, quantity=1,
            product_title="Purchased artwork", unit_price="12.00",
        )
        response = self.client.post(
            reverse("shop:delete_product", args=[self.product.pk]), {"confirm_delete": "yes"},
        )
        self.assertEqual(response.status_code, 302)
        item.refresh_from_db()
        self.assertIsNone(item.product_id)
        self.assertEqual((item.product_title, str(item.unit_price), item.quantity), ("Purchased artwork", "12.00", 1))

    def test_bulk_fallback_preserves_selection_for_confirmation(self):
        response = self.client.post(reverse("shop:bulk_delete"), {
            "selected_products[]": [self.product.pk, self.other.pk],
        })
        self.assertContains(response, "Delete 2 selected products?")
        for product in (self.product, self.other):
            self.assertContains(response, f'name="selected_products[]" value="{product.pk}"')
            self.assertTrue(Product.objects.filter(pk=product.pk).exists())

    def test_missing_individual_records_are_not_deleted(self):
        for name, args, data, model, pk in self.cases():
            if not args:
                continue
            with self.subTest(endpoint=name):
                response = self.client.post(reverse(name, args=[999999]), {"confirm_delete": "yes"})
                self.assertEqual(response.status_code, 404)
                self.assertTrue(model.objects.filter(pk=pk).exists())

    def test_confirmation_does_not_replace_staff_or_csrf_checks(self):
        for name, args, data, model, pk in self.cases():
            for user in (None, self.customer):
                client = Client()
                if user:
                    client.force_login(user)
                response = client.post(reverse(name, args=args), {**data, "confirm_delete": "yes"})
                self.assertIn(response.status_code, (302, 403))
                self.assertTrue(model.objects.filter(pk=pk).exists())
            client = Client(enforce_csrf_checks=True)
            client.force_login(self.staff)
            self.assertEqual(client.post(reverse(name, args=args), {**data, "confirm_delete": "yes"}).status_code, 403)
            self.assertTrue(model.objects.filter(pk=pk).exists())
