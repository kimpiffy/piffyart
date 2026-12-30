from decimal import Decimal
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from time import monotonic, sleep
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import close_old_connections, connection, transaction
from django.test import Client, TestCase, TransactionTestCase, skipUnlessDBFeature
from django.urls import reverse
from PIL import Image

from .models import Category, Product, ProductImage, ProductVariant


class AdminCatalogueTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser(
            username="fixture-admin", password="fixture-password",
        )
        cls.viewer = get_user_model().objects.create_user(
            username="fixture-viewer", is_staff=True,
        )
        cls.viewer.user_permissions.add(*Permission.objects.filter(
            content_type__app_label="shop",
            codename__in=["view_product", "view_productvariant"],
        ))
        cls.staff = get_user_model().objects.create_user(username="fixture-staff", is_staff=True)
        cls.category = Category.objects.create(name="Fictional category")
        cls.product = Product.objects.create(
            title="Fictional original", category=cls.category, price="10.00", stock=5,
        )
        cls.variant = ProductVariant.objects.create(
            product=cls.product, name="Fictional option", stock=3, price_adjust="2.00",
        )

    def setUp(self):
        self.client.force_login(self.admin)

    def product_data(self, **overrides):
        return {
            "title": "Fictional product", "slug": "fictional-product",
            "category": str(self.category.pk), "description": "Fictional description",
            "price": "12.50", "stock": "4", "is_active": "on",
            "shipping_type": "small", "shipping_units": "1", **overrides,
        }

    def variant_data(self, **overrides):
        return {
            "product": str(self.product.pk), "name": "Fictional large",
            "stock": "2", "price_adjust": "3.25", **overrides,
        }

    def test_creation_pages_have_no_stale_stock_field(self):
        for model in ("product", "productvariant"):
            with self.subTest(model=model):
                response = self.client.get(reverse(f"admin:shop_{model}_add"))
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, 'name="stock_at_load"')
                self.assertContains(response, 'name="stock"')

    def test_product_and_variant_create_view_edit_and_delete(self):
        response = self.client.post(reverse("admin:shop_product_add"), self.product_data())
        self.assertEqual(response.status_code, 302)
        product = Product.objects.get(slug="fictional-product")
        self.assertEqual((product.category_id, product.price, product.stock),
                         (self.category.pk, Decimal("12.50"), 4))

        response = self.client.post(reverse("admin:shop_productvariant_add"),
                                    self.variant_data(product=str(product.pk)))
        self.assertEqual(response.status_code, 302)
        variant = ProductVariant.objects.get(product=product)
        self.assertEqual((variant.name, variant.stock, variant.final_price),
                         ("Fictional large", 2, Decimal("15.75")))

        for model, instance in (("product", product), ("productvariant", variant)):
            response = self.client.get(reverse(f"admin:shop_{model}_change", args=[instance.pk]))
            self.assertContains(response, 'name="stock_at_load"')

        response = self.client.post(reverse("admin:shop_product_change", args=[product.pk]),
                                    self.product_data(stock="3", stock_at_load="4", price="13.00"))
        self.assertEqual(response.status_code, 302)
        response = self.client.post(reverse("admin:shop_productvariant_change", args=[variant.pk]),
                                    self.variant_data(product=str(product.pk), stock="1", stock_at_load="2"))
        self.assertEqual(response.status_code, 302)
        product.refresh_from_db()
        variant.refresh_from_db()
        self.assertEqual((product.price, product.stock, variant.stock, variant.final_price),
                         (Decimal("13.00"), 3, 1, Decimal("16.25")))

        self.assertEqual(self.client.post(reverse("admin:shop_productvariant_delete", args=[variant.pk]),
                                          {"post": "yes"}).status_code, 302)
        self.assertFalse(ProductVariant.objects.filter(pk=variant.pk).exists())
        self.assertEqual(self.client.post(reverse("admin:shop_product_delete", args=[product.pk]),
                                          {"post": "yes"}).status_code, 302)
        self.assertFalse(Product.objects.filter(pk=product.pk).exists())

    def test_product_image_can_be_added_and_associated(self):
        buffer = BytesIO()
        Image.new("RGB", (4, 4), "purple").save(buffer, format="PNG")
        image = SimpleUploadedFile("fictional.png", buffer.getvalue(), content_type="image/png")
        response = self.client.post(reverse("admin:shop_productimage_add"),
                                    {"product": self.product.pk, "image": image, "position": "1"})
        self.assertEqual(response.status_code, 302)
        record = ProductImage.objects.get(product=self.product, position=1)
        change = reverse("admin:shop_productimage_change", args=[record.pk])
        self.assertEqual(self.client.get(change).status_code, 200)
        self.assertEqual(self.client.post(change, {"product": self.product.pk, "position": "2"}).status_code, 302)
        record.refresh_from_db()
        self.assertEqual((record.product_id, record.position), (self.product.pk, 2))
        self.assertEqual(self.client.post(reverse("admin:shop_productimage_delete", args=[record.pk]),
                                          {"post": "yes"}).status_code, 302)
        self.assertFalse(ProductImage.objects.filter(pk=record.pk).exists())

    def test_invalid_additions_show_errors_without_writes(self):
        for model, data, field in (
            ("product", self.product_data(stock="-1"), "stock"),
            ("product", self.product_data(price="-1.00"), "price"),
            ("product", self.product_data(category="999999"), "category"),
            ("productvariant", self.variant_data(stock="-1"), "stock"),
            ("productvariant", self.variant_data(price_adjust="-10.01"), "price_adjust"),
            ("productvariant", self.variant_data(product="999999"), "product"),
        ):
            with self.subTest(model=model, field=field):
                response = self.client.post(reverse(f"admin:shop_{model}_add"), data)
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["adminform"].form.errors)
        self.assertFalse(Product.objects.filter(slug="fictional-product").exists())
        self.assertFalse(ProductVariant.objects.filter(name="Fictional large").exists())

    def test_admin_rejects_price_reduction_that_invalidates_existing_variant(self):
        self.variant.price_adjust = Decimal("-9.00")
        self.variant.save(update_fields=["price_adjust"])
        response = self.client.post(reverse("admin:shop_product_change", args=[self.product.pk]),
                                    self.product_data(title=self.product.title, slug=self.product.slug,
                                                      price="8.00", stock="5", stock_at_load="5"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("price", response.context["adminform"].form.errors)
        self.product.refresh_from_db()
        self.assertEqual(self.product.price, Decimal("10.00"))

    def test_edit_requires_current_stock_token(self):
        for model, instance, data in (
            ("product", self.product, self.product_data(
                title=self.product.title, slug=self.product.slug, stock="5",
            )),
            ("productvariant", self.variant, self.variant_data(
                name=self.variant.name, stock="3",
            )),
        ):
            for token in ("", "999"):
                with self.subTest(model=model, token=token):
                    response = self.client.post(
                        reverse(f"admin:shop_{model}_change", args=[instance.pk]),
                        {**data, "stock_at_load": token},
                    )
                    self.assertEqual(response.status_code, 200)
                    self.assertTrue(response.context["adminform"].form.errors)
                    instance.refresh_from_db()
                    self.assertEqual(instance.stock, int(data["stock"]))

    def test_view_only_and_unauthorised_access(self):
        viewer = Client()
        viewer.force_login(self.viewer)
        for model, instance in (("product", self.product), ("productvariant", self.variant)):
            with self.subTest(model=model):
                detail = reverse(f"admin:shop_{model}_change", args=[instance.pk])
                self.assertEqual(viewer.get(detail).status_code, 200)
                self.assertEqual(viewer.post(detail, {}).status_code, 403)
                self.assertEqual(viewer.get(reverse(f"admin:shop_{model}_add")).status_code, 403)
                self.assertEqual(viewer.get(reverse(f"admin:shop_{model}_delete", args=[instance.pk])).status_code, 403)
        denied = Client()
        denied.force_login(self.staff)
        self.assertEqual(denied.get(reverse("admin:shop_product_add")).status_code, 403)
        self.assertEqual(Client().get(reverse("admin:shop_product_add")).status_code, 302)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.admin)
        self.assertEqual(csrf.post(reverse("admin:shop_product_add"), self.product_data()).status_code, 403)


@skipUnlessDBFeature("has_select_for_update")
class AdminStockLockTests(TransactionTestCase):
    def test_admin_waits_for_checkout_and_rejects_stale_stock(self):
        manager = get_user_model().objects.create_superuser(
            username="fixture-lock-admin", password="fixture-password",
        )
        category = Category.objects.create(name="Fictional locking category")
        for variant_case in (False, True):
            with self.subTest(variant=variant_case):
                product = Product.objects.create(
                    title=f"Fictional lock {variant_case}", category=category, price="10.00", stock=1,
                )
                variant = ProductVariant.objects.create(
                    product=product, name="Fictional lock option", stock=1,
                ) if variant_case else None
                buyer = Client()
                buyer.post(reverse("shop:add_to_cart", args=[product.pk]), {
                    "quantity": "1", **({"variant_id": variant.pk} if variant else {}),
                })
                admin_client = Client()
                admin_client.force_login(manager)
                model = "productvariant" if variant else "product"
                target = variant if variant else product
                url = reverse(f"admin:shop_{model}_change", args=[target.pk])
                data = (
                    {"product": product.pk, "name": variant.name, "price_adjust": "0",
                     "stock": "1", "stock_at_load": "1"}
                    if variant else
                    {"title": product.title, "slug": product.slug, "category": category.pk,
                     "price": "10.00", "stock": "1", "stock_at_load": "1", "is_active": "on"}
                )
                reserved, release, saving = Event(), Event(), Event()

                def checkout():
                    close_old_connections()
                    try:
                        with transaction.atomic(), \
                             patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"), \
                             patch("shop.views.stripe.checkout.Session.create", return_value=SimpleNamespace(
                                 id=f"cs_admin_lock_{variant_case}", url="https://checkout.example.test/",
                             )):
                            response = buyer.post(reverse("shop:create_checkout_session"))
                            if response.status_code != 302:
                                raise AssertionError(f"Checkout returned {response.status_code}")
                            reserved.set()
                            if not release.wait(15):
                                raise AssertionError("Timed out waiting to release checkout")
                    finally:
                        close_old_connections()

                def save():
                    close_old_connections()
                    try:
                        with connection.cursor() as cursor:
                            cursor.execute("SET application_name = %s", ["piffy_task12_admin"])
                        saving.set()
                        return admin_client.post(url, data)
                    finally:
                        close_old_connections()

                with ThreadPoolExecutor(max_workers=2) as pool:
                    checkout_future = pool.submit(checkout)
                    try:
                        self.assertTrue(reserved.wait(10), "Checkout did not reserve stock")
                        save_future = pool.submit(save)
                        self.assertTrue(saving.wait(10), "Admin save did not start")
                        blocked = False
                        deadline = monotonic() + 10
                        while monotonic() < deadline:
                            with connection.cursor() as cursor:
                                cursor.execute(
                                    "SELECT EXISTS(SELECT 1 FROM pg_stat_activity "
                                    "WHERE application_name = %s AND wait_event_type = 'Lock' "
                                    "AND cardinality(pg_blocking_pids(pid)) > 0)",
                                    ["piffy_task12_admin"],
                                )
                                blocked = cursor.fetchone()[0]
                            if blocked:
                                break
                            sleep(0.05)
                        self.assertTrue(blocked, "Admin save did not wait for the checkout row lock")
                    finally:
                        release.set()
                    checkout_future.result(timeout=10)
                    response = save_future.result(timeout=10)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Stock changed")
                target.refresh_from_db()
                self.assertEqual(target.stock, 0)
