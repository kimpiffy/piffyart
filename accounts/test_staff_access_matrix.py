from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from pages.models import ContactMessage, NewsletterSubscriber
from shop.models import Category, Order, Product, ProductImage, ProductVariant


@override_settings(DEBUG=False)
class StaffAccessMatrixTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model()
        cls.staff = users.objects.create_user(
            username="fictional-staff", password="fictional-password", is_staff=True,
        )
        cls.customer = users.objects.create_user(username="fictional-customer")
        cls.other = users.objects.create_user(username="fictional-other")
        cls.category = Category.objects.create(name="Fictional category")
        cls.product = Product.objects.create(
            title="Fictional product", category=cls.category, price="12.00", stock=8,
        )
        cls.variant = ProductVariant.objects.create(product=cls.product, name="Fictional variant", stock=3)
        cls.image = ProductImage.objects.create(product=cls.product, image="fictional/test.png")
        cls.order = Order.objects.create(user=cls.other, email="private@example.test", total_price="12.00")
        cls.own_order = Order.objects.create(user=cls.customer, total_price="5.00")
        cls.guest_order = Order.objects.create(email="guest@example.test", total_price="7.00")
        cls.message = ContactMessage.objects.create(
            full_name="Fictional sender", email="private-message@example.test",
            query_related="art", message="Fictional private message", admin_notes="Original",
        )
        cls.subscriber = NewsletterSubscriber.objects.create(email="private-sub@example.test")

    def endpoints(self):
        product = self.product
        category = self.category
        variant = self.variant
        image = self.image
        order = self.order
        message = self.message
        subscriber = self.subscriber
        product_data = {
            "title": "Changed product", "category": category.pk, "price": "14.00",
            "stock": 7, "stock_at_load": product.stock, "is_active": "on",
            "shipping_type": "small", "shipping_units": 1,
        }
        variant_data = {"name": "Changed variant", "stock": 2, "stock_at_load": variant.stock, "price_adjust": "1.00"}
        # name, args, staff GET, staff POST, attempted POST payload
        return [
            ("shop:manage_products", [], 200, 200, {}),
            ("shop:add_product", [], 200, 302, product_data),
            ("shop:edit_product", [product.pk], 200, 302, product_data),
            ("shop:delete_product", [product.pk], 405, 200, {}),
            ("shop:bulk_delete", [], 405, 200, {"selected_products[]": [product.pk]}),
            ("shop:duplicate_product", [product.pk], 405, 302, {}),
            ("shop:manage_orders", [], 200, 200, {}),
            ("shop:order_detail", [order.pk], 200, 302, {"status": "shipped"}),
            ("shop:upload_product_image", [product.pk], 405, 302, {}),
            ("shop:delete_product_image", [image.pk], 405, 200, {}),
            ("shop:update_image_order", [], 405, 200, {"order[]": [image.pk]}),
            ("shop:manage_categories", [], 200, 200, {}),
            ("shop:add_category", [], 200, 302, {"name": "New fictional category"}),
            ("shop:edit_category", [category.pk], 200, 302, {"name": "Changed category"}),
            ("shop:delete_category", [category.pk], 405, 200, {}),
            ("shop:add_variant", [product.pk], 200, 302, variant_data),
            ("shop:edit_variant", [variant.pk], 200, 302, variant_data),
            ("shop:delete_variant", [variant.pk], 405, 200, {}),
            ("dashboard_messages", [], 200, 200, {}),
            ("dashboard_messages_bulk_delete", [], 405, 302, {"selected_messages": [message.pk]}),
            ("dashboard_message_detail", [message.pk], 200, 302, {"admin_notes": "Changed"}),
            ("dashboard_message_delete", [message.pk], 200, 200, {}),
            ("dashboard_newsletter", [], 200, 200, {}),
            ("dashboard_newsletter_export_csv", [], 200, 200, {}),
            ("dashboard_newsletter_delete", [subscriber.pk], 200, 200, {}),
        ]

    def snapshot(self):
        return {
            model.__name__: list(model.objects.order_by("pk").values())
            for model in (Category, Product, ProductVariant, ProductImage, Order, ContactMessage, NewsletterSubscriber)
        }

    def test_staff_only_endpoints_by_role_and_method(self):
        baseline = self.snapshot()
        for role, user in (("anonymous", None), ("customer", self.customer), ("staff", self.staff)):
            client = Client()
            if user:
                client.force_login(user)
            for name, args, staff_get, staff_post, payload in self.endpoints():
                url = reverse(name, args=args)
                for method, expected in (("get", staff_get), ("post", staff_post)):
                    with self.subTest(role=role, endpoint=name, method=method), transaction.atomic():
                        response = getattr(client, method)(url, payload if method == "post" else {})
                        if role == "anonymous":
                            self.assertEqual(response.status_code, 302)
                            self.assertEqual(response.url, f'{reverse("staff_login")}?next={url}')
                        elif role == "customer":
                            self.assertEqual(response.status_code, 403)
                            self.assertTemplateUsed(response, "403.html")
                            self.assertNotContains(response, "private@example.test", status_code=403)
                            self.assertNotContains(response, "private-message@example.test", status_code=403)
                            self.assertNotContains(response, "private-sub@example.test", status_code=403)
                        else:
                            self.assertEqual(response.status_code, expected)
                        transaction.set_rollback(True)
        self.assertEqual(self.snapshot(), baseline)

    def test_unauthorised_posts_cannot_mutate_records(self):
        baseline = self.snapshot()
        for user in (None, self.customer):
            client = Client()
            if user:
                client.force_login(user)
            for name, args, _, _, payload in self.endpoints():
                with self.subTest(user=user, endpoint=name):
                    response = client.post(reverse(name, args=args), payload)
                    self.assertEqual(response.status_code, 302 if user is None else 403)
                    self.assertEqual(self.snapshot(), baseline)

    def test_staff_posts_remain_csrf_protected(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        baseline = self.snapshot()
        for name, args, _, _, payload in self.endpoints():
            with self.subTest(endpoint=name):
                self.assertEqual(client.post(reverse(name, args=args), payload).status_code, 403)
                self.assertEqual(self.snapshot(), baseline)

    def test_valid_csrf_does_not_authorise_nonstaff_mutations(self):
        baseline = self.snapshot()
        for user in (None, self.customer):
            client = Client(enforce_csrf_checks=True)
            if user:
                client.force_login(user)
            client.get(reverse("pages:contact"))
            response = client.post(
                reverse("shop:order_detail", args=[self.order.pk]),
                {"status": "shipped"}, HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value,
            )
            self.assertEqual(response.status_code, 302 if user is None else 403)
            if user:
                self.assertTemplateUsed(response, "403.html")
            self.assertEqual(self.snapshot(), baseline)

    def test_manipulated_identifiers_do_not_bypass_authorisation(self):
        baseline = self.snapshot()
        for user in (None, self.customer):
            client = Client()
            if user:
                client.force_login(user)
            for name, args, _, _, payload in self.endpoints():
                if not args:
                    continue
                url = reverse(name, args=[999999 for _ in args])
                for method in ("get", "post"):
                    with self.subTest(user=user, endpoint=name, method=method):
                        response = getattr(client, method)(url, payload if method == "post" else {})
                        self.assertEqual(response.status_code, 302 if user is None else 403)
                        if user is None:
                            self.assertEqual(response.url, f'{reverse("staff_login")}?next={url}')
                        else:
                            self.assertTemplateUsed(response, "403.html")
        self.assertEqual(self.snapshot(), baseline)

    def test_staff_login_returns_to_requested_management_page(self):
        url = reverse("shop:manage_products")
        response = self.client.get(url)
        self.assertEqual(response.url, f'{reverse("staff_login")}?next={url}')
        self.assertEqual(self.client.get(response.url).status_code, 200)
        response = self.client.post(response.url, {
            "username": "fictional-staff", "password": "fictional-password", "next": url,
        })
        self.assertRedirects(response, url)

    def test_shared_dashboard_and_customer_order_ownership(self):
        client = Client()
        dashboard_url = reverse("dashboard")
        self.assertEqual(client.get(dashboard_url).url, f'{reverse("login")}?next={dashboard_url}')
        order_url = reverse("customer_order_detail", args=[self.order.pk])
        self.assertEqual(client.get(order_url).url, f'{reverse("login")}?next={order_url}')
        client.force_login(self.customer)
        dashboard = client.get(reverse("dashboard"))
        self.assertTemplateUsed(dashboard, "accounts/customer_dashboard.html")
        self.assertNotContains(dashboard, "private@example.test")
        self.assertEqual(client.get(reverse("customer_order_detail", args=[self.own_order.pk])).status_code, 200)
        for pk in (self.order.pk, self.guest_order.pk, 999999):
            with self.subTest(order=pk):
                self.assertEqual(client.get(reverse("customer_order_detail", args=[pk])).status_code, 404)
        client.force_login(self.staff)
        self.assertTemplateUsed(client.get(reverse("dashboard")), "accounts/dashboard.html")
