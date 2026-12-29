from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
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
            "price": "12.50", "stock": "4", "is_active": "on", **overrides,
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
        self.assertTrue(ProductImage.objects.filter(product=self.product, position=1).exists())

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
