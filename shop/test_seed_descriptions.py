import io
import json
import os
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase

from shop.models import Category, Product, ProductImage, ProductVariant


class SeedCatalogPreservationTests(TestCase):
    def setUp(self):
        seed_file = Path(__file__).parent / "seed_data" / "shop_products.json"
        self.seed_products = {
            item["slug"]: item for item in json.loads(seed_file.read_text(encoding="utf-8"))
        }

    def test_seed_preserves_existing_product_data_on_repeated_runs(self):
        edited = Product.objects.get(slug="try-and-stop-me-t-shirt")
        blank = Product.objects.get(slug="tune-in-hoodie")
        category = Category.objects.create(name="Staff category", slug="staff-category")
        retired = Product.objects.create(
            slug="mudra-mandala-square-postcard", title="Staff product",
            category=category, price="12.34", is_active=True,
        )
        variant = ProductVariant.objects.create(
            product=edited, name="Staff variant", stock=3, price_adjust="2.50"
        )
        edited.images.all().delete()
        placeholder = ProductImage.objects.create(
            product=edited, image="products/placeholder-product.svg", position=4
        )
        retired_variant = ProductVariant.objects.create(
            product=retired, name="Retained variant", stock=2
        )
        retired_image = ProductImage.objects.create(
            product=retired, image="products/retained.webp", position=2
        )

        for render in (False, True):
            with self.subTest(render=render), patch.dict(os.environ):
                if render:
                    os.environ["RENDER"] = "1"
                else:
                    os.environ.pop("RENDER", None)
                edited.title = "Staff title"
                edited.description = "Synthetic staff edit"
                edited.price = "1.23"
                edited.category = category
                edited.featured = False
                edited.is_active = False
                edited.stock = 0
                edited.save(update_fields=[
                    "title", "description", "price", "category",
                    "featured", "is_active", "stock",
                ])
                blank.description = ""
                blank.save(update_fields=["description"])
                saved_at = edited.updated_at

                for _ in range(2):
                    call_command("seed_shop", stdout=io.StringIO())
                    edited.refresh_from_db()
                    blank.refresh_from_db()
                    retired.refresh_from_db()
                    variant.refresh_from_db()
                    self.assertEqual(edited.description, "Synthetic staff edit")
                    self.assertEqual(blank.description, "")
                    self.assertEqual(edited.title, "Staff title")
                    self.assertEqual(str(edited.price), "1.23")
                    self.assertEqual(edited.category_id, category.pk)
                    self.assertFalse(edited.featured)
                    self.assertFalse(edited.is_active)
                    self.assertEqual(edited.stock, 0)
                    self.assertEqual(edited.updated_at, saved_at)
                    self.assertEqual((variant.name, variant.stock, str(variant.price_adjust)),
                                     ("Staff variant", 3, "2.50"))
                    self.assertEqual(
                        list(edited.images.values_list("pk", "image", "position")),
                        [(placeholder.pk, "products/placeholder-product.svg", 4)],
                    )
                    self.assertTrue(retired.is_active)
                    self.assertTrue(ProductVariant.objects.filter(pk=retired_variant.pk).exists())
                    self.assertTrue(ProductImage.objects.filter(pk=retired_image.pk).exists())

    @patch.dict(os.environ, {"RENDER": "1"})
    def test_seed_sets_description_for_new_products(self):
        slug = "tune-in-hoodie"
        Product.objects.filter(slug=slug).delete()

        call_command("seed_shop", stdout=io.StringIO())

        product = Product.objects.get(slug=slug)
        self.assertEqual(product.description, self.seed_products[slug]["description"])
        self.assertEqual(product.stock, self.seed_products[slug]["stock"])
        self.assertEqual(str(product.price), self.seed_products[slug]["price"])
        images = list(product.images.values_list("pk", "image", "position"))
        self.assertTrue(images)

        call_command("seed_shop", stdout=io.StringIO())
        self.assertEqual(list(product.images.values_list("pk", "image", "position")), images)

    def test_renamed_category_is_reused_for_missing_products(self):
        slug = "tune-in-hoodie"
        category = Product.objects.get(slug=slug).category
        category.name = "Staff renamed category"
        category.save(update_fields=["name"])
        Product.objects.filter(slug=slug).delete()

        call_command("seed_shop", stdout=io.StringIO())

        self.assertEqual(Product.objects.get(slug=slug).category_id, category.pk)
        category.refresh_from_db()
        self.assertEqual(category.name, "Staff renamed category")

    def test_failed_image_initialization_rolls_back_product_for_retry(self):
        slug = "tune-in-hoodie"
        Product.objects.filter(slug=slug).delete()

        with patch(
            "shop.management.commands.seed_shop.Command.save_canonical_image",
            side_effect=OSError("Synthetic storage failure"),
        ), self.assertRaises(OSError):
            call_command("seed_shop", stdout=io.StringIO())
        self.assertFalse(Product.objects.filter(slug=slug).exists())

        call_command("seed_shop", stdout=io.StringIO())
        self.assertTrue(Product.objects.get(slug=slug).images.exists())
