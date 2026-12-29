from html.parser import HTMLParser

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from pages.models import ContactMessage, NewsletterSubscriber
from shop.models import Category, Product, ProductVariant


class ElementCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = []

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


class StaffManagementStylingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = get_user_model().objects.create_user(
            username="management-styling-staff", is_staff=True
        )
        cls.category = Category.objects.create(name="Styling category")
        cls.product = Product.objects.create(
            title="Styling product", category=cls.category, price="5.00"
        )
        cls.variant = ProductVariant.objects.create(product=cls.product, name="Small")
        cls.message = ContactMessage.objects.create(
            full_name="Visitor", email="visitor@example.test",
            query_related="art", message="Hello",
        )
        cls.subscriber = NewsletterSubscriber.objects.create(email="subscriber@example.test")

    def setUp(self):
        self.client.force_login(self.staff)

    def elements(self, response):
        parser = ElementCollector()
        parser.feed(response.content.decode())
        return parser.elements

    def test_management_pages_use_the_shared_heading_and_back_button(self):
        pages = (
            ("shop:manage_products", []),
            ("shop:manage_categories", []),
            ("shop:add_product", []),
            ("shop:edit_product", [self.product.pk]),
            ("shop:add_category", []),
            ("shop:edit_category", [self.category.pk]),
            ("shop:add_variant", [self.product.pk]),
            ("shop:edit_variant", [self.variant.pk]),
            ("dashboard_messages", []),
            ("dashboard_message_detail", [self.message.pk]),
            ("dashboard_message_delete", [self.message.pk]),
            ("dashboard_newsletter", []),
            ("dashboard_newsletter_delete", [self.subscriber.pk]),
        )
        for name, args in pages:
            with self.subTest(page=name):
                response = self.client.get(reverse(name, args=args))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "css/contact.css")
                elements = self.elements(response)
                headings = [attrs for tag, attrs in elements if tag == "h1"]
                self.assertEqual(len(headings), 1)
                self.assertIn("contact-title", headings[0].get("class", "").split())
                back = [
                    attrs for tag, attrs in elements
                    if tag == "a" and "management-back" in attrs.get("class", "").split()
                ]
                self.assertEqual(len(back), 1)
                self.assertIn("contact-btn", back[0].get("class", "").split())

    def test_form_primary_actions_use_the_shared_button(self):
        for name, args in (
            ("shop:add_product", []),
            ("shop:edit_product", [self.product.pk]),
            ("shop:add_category", []),
            ("shop:add_variant", [self.product.pk]),
            ("dashboard_message_detail", [self.message.pk]),
        ):
            with self.subTest(page=name):
                elements = self.elements(self.client.get(reverse(name, args=args)))
                self.assertTrue(any(
                    tag == "button" and attrs.get("type") == "submit"
                    and "contact-btn" in attrs.get("class", "").split()
                    for tag, attrs in elements
                ))

    def test_upload_field_has_an_associated_label(self):
        elements = self.elements(self.client.get(
            reverse("shop:edit_product", args=[self.product.pk])
        ))
        upload = next(attrs for tag, attrs in elements if tag == "input" and attrs.get("name") == "images")
        self.assertTrue(upload.get("id"))
        self.assertTrue(any(
            tag == "label" and attrs.get("for") == upload["id"]
            for tag, attrs in elements
        ))

    def test_category_validation_errors_remain_visible(self):
        response = self.client.post(reverse("shop:add_category"), {"name": "", "description": ""})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This field is required.")
