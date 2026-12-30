from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from pages.models import ContactMessage, NewsletterSubscriber
from shop.models import Category, Order, Product, ProductImage, ProductVariant


class StaffBackNavigationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = get_user_model().objects.create_user(
            username="back-navigation-staff", is_staff=True
        )
        cls.category = Category.objects.create(name="Back navigation category")
        cls.product = Product.objects.create(
            title="Back navigation product", category=cls.category, price="5.00"
        )
        cls.variant = ProductVariant.objects.create(product=cls.product, name="Small")
        cls.order = Order.objects.create(total_price="5.00")
        cls.message = ContactMessage.objects.create(
            full_name="Visitor", email="visitor@example.test",
            query_related="art", message="Hello",
        )
        cls.subscriber = NewsletterSubscriber.objects.create(email="subscriber@example.test")

    def setUp(self):
        self.client.force_login(self.staff)

    def test_staff_pages_have_one_bottom_link_to_the_named_parent(self):
        pages = (
            ("shop:manage_products", [], "dashboard", []),
            ("shop:manage_categories", [], "dashboard", []),
            ("shop:manage_orders", [], "dashboard", []),
            ("dashboard_messages", [], "dashboard", []),
            ("dashboard_newsletter", [], "dashboard", []),
            ("shop:add_product", [], "shop:manage_products", []),
            ("shop:edit_product", [self.product.pk], "shop:manage_products", []),
            ("shop:add_category", [], "shop:manage_categories", []),
            ("shop:edit_category", [self.category.pk], "shop:manage_categories", []),
            ("shop:add_variant", [self.product.pk], "shop:edit_product", [self.product.pk]),
            ("shop:edit_variant", [self.variant.pk], "shop:edit_product", [self.product.pk]),
            ("shop:order_detail", [self.order.pk], "shop:manage_orders", []),
            ("dashboard_message_detail", [self.message.pk], "dashboard_messages", []),
            ("dashboard_message_delete", [self.message.pk], "dashboard_messages", []),
            ("dashboard_newsletter_delete", [self.subscriber.pk], "dashboard_newsletter", []),
        )
        for page, args, parent, parent_args in pages:
            with self.subTest(page=page):
                response = self.client.get(reverse(page, args=args))
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                self.assertIn(
                    f'<a href="{reverse(parent, args=parent_args)}" '
                    'class="contact-btn management-back">Back</a>',
                    html,
                )
                self.assertEqual(html.count('management-back'), 1)
                self.assertGreater(html.index('management-back'), html.rfind("</form>"))

    def test_cancel_links_on_delete_confirmations_go_to_the_parent(self):
        for page, pk, parent, args in (
            ("dashboard_message_delete", self.message.pk, "dashboard_message_detail", [self.message.pk]),
            ("dashboard_newsletter_delete", self.subscriber.pk, "dashboard_newsletter", []),
        ):
            with self.subTest(page=page):
                response = self.client.get(reverse(page, args=[pk]))
                self.assertContains(response, f'href="{reverse(parent, args=args)}" class="btn management-view">Cancel</a>')
        self.assertTrue(ContactMessage.objects.filter(pk=self.message.pk).exists())
        self.assertTrue(NewsletterSubscriber.objects.filter(pk=self.subscriber.pk).exists())

    def test_post_only_deletions_return_to_their_parent(self):
        image = ProductImage.objects.create(
            product=self.product, image="products/back-navigation-example.png"
        )
        empty_category = Category.objects.create(name="Empty back navigation category")
        for endpoint, pk, parent, parent_args in (
            ("shop:delete_product_image", image.pk, "shop:edit_product", [self.product.pk]),
            ("shop:delete_variant", self.variant.pk, "shop:edit_product", [self.product.pk]),
            ("shop:delete_category", empty_category.pk, "shop:manage_categories", []),
        ):
            with self.subTest(endpoint=endpoint):
                url = reverse(endpoint, args=[pk])
                self.assertEqual(self.client.get(url).status_code, 405)
                self.assertRedirects(self.client.post(url, {"confirm_delete": "yes"}), reverse(parent, args=parent_args))
