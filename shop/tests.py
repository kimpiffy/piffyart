import hashlib
import importlib
import io
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.apps import apps
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.base import ContentFile
from django.core.files.storage import InMemoryStorage
from django.core.management import call_command, CommandError
from django.db import IntegrityError, connection, transaction
from django.db.models.deletion import ProtectedError
from django.test import Client, TestCase, TransactionTestCase, override_settings, skipUnlessDBFeature
from django.urls import reverse
from PIL import Image

from shop.management.commands.seed_shop import Command as SeedShopCommand
from shop.models import Cart, CartItem, Category, CheckoutCartSnapshot, Order, OrderItem, Product, ProductImage, ProductVariant, StockReservationLine


class StaffAccessTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="regularuser",
            password="testpass123",
        )
        self.staff_user = get_user_model().objects.create_user(
            username="staffuser",
            password="testpass123",
            is_staff=True,
        )

    def test_non_staff_cannot_access_shop_management(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("shop:manage_products"))
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, "403.html")

    def test_staff_can_access_shop_management(self):
        self.client.force_login(self.staff_user)
        response = self.client.get(reverse("shop:manage_products"))
        self.assertEqual(response.status_code, 200)

    def test_shop_management_pages_use_scoped_theme(self):
        self.client.force_login(self.staff_user)
        category = Category.objects.create(name="Theme category")
        product = Product.objects.create(
            title="Theme product", category=category, price="5.00"
        )
        order = Order.objects.create(total_price="5.00")
        for name, args in (
            ("shop:manage_products", []),
            ("shop:edit_product", [product.pk]),
            ("shop:manage_categories", []),
            ("shop:edit_category", [category.pk]),
            ("shop:add_variant", [product.pk]),
            ("shop:manage_orders", []),
            ("shop:order_detail", [order.pk]),
        ):
            with self.subTest(name=name):
                response = self.client.get(reverse(name, args=args))
                self.assertContains(response, 'staff-management')
                self.assertContains(response, 'css/management.css')
        response = self.client.get(reverse("shop:manage_products"))
        self.assertContains(response, 'class="btn btn-secondary btn-sm management-duplicate"')

    def test_shop_management_pages_link_back_to_their_parent(self):
        self.client.force_login(self.staff_user)
        category = Category.objects.create(name="Navigation category")
        product = Product.objects.create(
            title="Navigation product", category=category, price="5.00"
        )
        variant = ProductVariant.objects.create(product=product, name="Small")
        order = Order.objects.create(total_price="5.00")
        for name, args, parent, parent_args in (
            ("shop:manage_products", [], "dashboard", []),
            ("shop:manage_categories", [], "dashboard", []),
            ("shop:manage_orders", [], "dashboard", []),
            ("shop:add_product", [], "shop:manage_products", []),
            ("shop:edit_product", [product.pk], "shop:manage_products", []),
            ("shop:add_category", [], "shop:manage_categories", []),
            ("shop:edit_category", [category.pk], "shop:manage_categories", []),
            ("shop:add_variant", [product.pk], "shop:edit_product", [product.pk]),
            ("shop:edit_variant", [variant.pk], "shop:edit_product", [product.pk]),
            ("shop:order_detail", [order.pk], "shop:manage_orders", []),
        ):
            with self.subTest(page=name):
                response = self.client.get(reverse(name, args=args))
                expected = f'<a href="{reverse(parent, args=parent_args)}" class="contact-btn management-back">Back</a>'
                self.assertContains(response, expected, html=True)

    def test_dashboard_navigation_links_to_staff_sections(self):
        self.client.force_login(self.staff_user)
        response = self.client.get(reverse("shop:manage_products"))
        for name in (
            "dashboard", "shop:manage_products", "shop:manage_categories",
            "shop:manage_orders", "dashboard_messages", "dashboard_newsletter",
        ):
            with self.subTest(destination=name):
                self.assertContains(response, f'href="{reverse(name)}"')


class SeedShopCommandTests(TestCase):
    def test_seed_preserves_mixed_order_and_reservation_references(self):
        category = Category.objects.get(slug="postcards")
        products = {}
        for slug in ("division", "communion", "antagony", "mudra-mandala-square-postcard"):
            products[slug], _ = Product.objects.update_or_create(
                slug=slug,
                defaults={"title": slug, "category": category, "price": "9.00", "is_active": True},
            )
        order = Order.objects.create(total_price="21.00", email="guest@example.test")
        first = OrderItem.objects.create(
            order=order, product=products["division"], product_title="Historic title",
            variant_description="Historic edition", unit_price="7.00", quantity=2,
        )
        second = OrderItem.objects.create(
            order=order, product=products["antagony"], product_title="Other title",
            unit_price="7.00", quantity=1,
        )
        OrderItem.objects.create(
            order=order, product=products["division"], product_title="Second line",
            unit_price="0.00", quantity=1,
        )
        snapshot = CheckoutCartSnapshot.objects.create(
            stripe_session_id="cs_seed_mixed", lines=[], reservation_status="open"
        )
        for slug in ("communion", "antagony"):
            StockReservationLine.objects.create(
                snapshot=snapshot, product=products[slug], quantity=1,
            )

        with patch.dict(os.environ, {"RENDER": "1"}):
            for _ in range(2):
                output = io.StringIO()
                call_command("seed_shop", stdout=output)
                for slug in products:
                    products[slug].refresh_from_db()
                    self.assertTrue(products[slug].is_active)
                first.refresh_from_db()
                second.refresh_from_db()
                self.assertEqual(
                    (first.order_id, first.product_id, first.product_title,
                     first.variant_description, str(first.unit_price), first.quantity),
                    (order.pk, products["division"].pk, "Historic title", "Historic edition", "7.00", 2),
                )
                self.assertEqual((second.product_id, second.product_title), (products["antagony"].pk, "Other title"))
                self.assertEqual(snapshot.stock_lines.count(), 2)

    def test_seed_does_not_restore_sold_or_reserved_stock(self):
        product = Product.objects.get(slug="try-and-stop-me-t-shirt")
        product.stock = 0
        product.save(update_fields=["stock"])
        call_command("seed_shop")
        product.refresh_from_db()
        self.assertEqual(product.stock, 0)

    def test_seed_preserves_active_product_with_pending_reservation(self):
        from types import SimpleNamespace

        product = Product.objects.create(
            slug="mudra-mandala-square-postcard", title="Reserved postcard",
            category=Category.objects.get(slug="postcards"), price="2.00", stock=1,
        )
        self.client.post(reverse("shop:add_to_cart", args=[product.pk]), {"quantity": 1})
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"), \
             patch("shop.views.stripe.checkout.Session.create", return_value=SimpleNamespace(
                 id="cs_retired_reservation", url="https://checkout.example.test/"
             )):
            self.client.post(reverse("shop:create_checkout_session"))
        call_command("seed_shop")
        product.refresh_from_db()
        self.assertTrue(product.is_active)
        self.assertEqual(product.stock, 0)

    def test_seed_command_is_idempotent(self):
        call_command("seed_shop")
        first_count = Product.objects.count()
        first_image_count = ProductImage.objects.count()

        call_command("seed_shop")

        self.assertEqual(Product.objects.count(), first_count)
        self.assertEqual(Product.objects.count(), 12)
        self.assertEqual(ProductImage.objects.count(), first_image_count)
        self.assertGreaterEqual(ProductImage.objects.count(), 24)
        self.assertEqual(Category.objects.count(), 5)

    def test_seed_command_does_not_duplicate_media_files(self):
        media_root = Path(settings.MEDIA_ROOT)

        def media_snapshot():
            return {
                str(path.relative_to(media_root)):
                    hashlib.sha256(path.read_bytes()).hexdigest()
                for path in media_root.rglob("*")
                if path.is_file()
            }

        call_command("seed_shop")

        first_files = media_snapshot()

        self.assertTrue(
            first_files,
            "The first seed run should produce media files.",
        )

        call_command("seed_shop")

        second_files = media_snapshot()

        self.assertEqual(
            first_files,
            second_files,
            "Repeated seeding must not create, remove or modify media files.",
        )

    def test_seed_keeps_products_outside_seed_catalogue(self):
        retired_slugs = [
            "match-my-freak-badges",
            "division",
            "communion",
            "antagony",
            "solastalgia",
            "paroxysm",
            "goldberry-postcard",
            "mudra-mandala-sticker",
            "dragon-postcard",
            "tantra-mandala-sticker",
        ]
        category = Category.objects.get(slug="postcards")
        for slug in retired_slugs:
            Product.objects.get_or_create(
                slug=slug, defaults={"title": slug, "category": category, "price": "2.00"}
            )

        call_command("seed_shop")
        self.assertEqual(Product.objects.filter(slug__in=retired_slugs).count(), len(retired_slugs))

    def test_seed_keeps_existing_mudra_postcard(self):
        slug = "mudra-mandala-square-postcard"
        Product.objects.get_or_create(
            slug=slug,
            defaults={
                "title": "Mudra Mandala Square Postcard",
                "category": Category.objects.get(slug="postcards"),
                "price": "2.00",
            },
        )

        call_command("seed_shop")
        self.assertTrue(Product.objects.filter(slug=slug).exists())
        call_command("seed_shop")
        self.assertTrue(Product.objects.filter(slug=slug).exists())

    def test_seed_keeps_purchased_product_and_order_items(self):
        category = Category.objects.get(slug="postcards")
        product = Product.objects.create(
            slug="mudra-mandala-square-postcard",
            title="Purchased postcard",
            category=category,
            price="2.00",
        )
        customer = get_user_model().objects.create_user(username="order-customer")
        order = Order.objects.create(user=customer, total_price="4.00")
        item = OrderItem.objects.create(order=order, product=product, quantity=2)

        for _ in range(2):
            call_command("seed_shop")
            item.refresh_from_db()
            self.assertEqual((item.order_id, item.product_id, item.quantity),
                             (order.pk, product.pk, 2))
            self.assertTrue(Order.objects.filter(pk=order.pk, total_price="4.00").exists())
            self.assertTrue(Product.objects.filter(pk=product.pk, title="Purchased postcard").exists())
            product.refresh_from_db()
            self.assertTrue(product.is_active)

    def test_historical_lineup_migration_preserves_purchased_placeholder(self):
        product = Product.objects.create(
            slug="harbour-light-study", title="Purchased placeholder",
            category=Category.objects.get(slug="postcards"), price="2.00",
        )
        customer = get_user_model().objects.create_user(username="migration-customer")
        order = Order.objects.create(user=customer, total_price="2.00")
        item = OrderItem.objects.create(order=order, product=product, quantity=1)

        migration = importlib.import_module("shop.migrations.0008_update_shop_lineup_2025")
        migration.load_lineup(apps, None)

        item.refresh_from_db()
        self.assertEqual((item.order_id, item.product_id, item.quantity),
                         (order.pk, product.pk, 1))

    def test_upgrade_from_before_lineup_migration_preserves_order(self):
        script = """
import sys
from pathlib import Path
from django.conf import settings
settings.DATABASES["default"]["NAME"] = str(Path(sys.argv[1]) / "upgrade.sqlite3")
settings.MEDIA_ROOT = Path(sys.argv[1]) / "media"
import django
django.setup()
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

executor = MigrationExecutor(connection)
before = [("shop", "0007_product_category")]
executor.migrate(before)
apps = executor.loader.project_state(before).apps
User = apps.get_model("auth", "User")
Category = apps.get_model("shop", "Category")
Product = apps.get_model("shop", "Product")
Order = apps.get_model("shop", "Order")
OrderItem = apps.get_model("shop", "OrderItem")
user = User.objects.create(username="migration-user")
category = Category.objects.create(name="Historical", slug="historical")
product = Product.objects.create(
    title="Historical purchase", slug="harbour-light-study",
    category=category, price="2.00",
)
unsold = Product.objects.create(
    title="Unsold placeholder", slug="moss-window",
    category=category, price="2.00",
)
order = Order.objects.create(user=user, total_price="4.00")
item = OrderItem.objects.create(order=order, product=product, quantity=2)
executor = MigrationExecutor(connection)
after = [("shop", "0022_product_is_active_alter_orderitem_product")]
executor.migrate(after)
apps = executor.loader.project_state(after).apps
product = apps.get_model("shop", "Product").objects.get(pk=product.pk)
item = apps.get_model("shop", "OrderItem").objects.get(pk=item.pk)
assert not product.is_active
assert not apps.get_model("shop", "Product").objects.filter(pk=unsold.pk).exists()
assert (item.order_id, item.product_id, item.quantity) == (order.pk, product.pk, 2)
"""
        with tempfile.TemporaryDirectory() as root:
            result = subprocess.run(
                [sys.executable, "-c", script, root],
                capture_output=True, text=True,
                env={**os.environ, "DJANGO_SETTINGS_MODULE": "config.test_settings"},
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_inactive_products_already_in_carts_cannot_be_checked_out(self):
        product = Product.objects.create(
            slug="mudra-mandala-square-postcard", title="Purchased postcard",
            category=Category.objects.get(slug="postcards"), price="2.00", is_active=False,
        )
        customer = get_user_model().objects.create_user(username="cart-customer")
        order = Order.objects.create(user=customer, total_price="2.00")
        OrderItem.objects.create(order=order, product=product, quantity=1)
        cart = Cart.objects.create(user=customer)
        CartItem.objects.create(cart=cart, product=product, quantity=1)
        session = self.client.session
        session["cart"] = {
            str(product.pk): {"title": product.title, "price": 2.0, "quantity": 1}
        }
        session.save()
        call_command("seed_shop")

        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.create") as create_session:
            create_session.return_value.url = "https://checkout.example.test/"
            for user in (None, customer):
                if user:
                    self.client.force_login(user)
                response = self.client.post(reverse("shop:create_checkout_session"), follow=True)
                self.assertRedirects(response, reverse("shop:cart"))
                self.assertContains(response, "no longer available")
            create_session.assert_not_called()

    def test_seed_command_preserves_existing_placeholder_images(self):
        product = Product.objects.get(slug="try-and-stop-me-t-shirt")
        original_description = product.description
        ProductImage.objects.filter(product=product).delete()
        placeholder = ProductImage.objects.create(
            product=product,
            image="products/placeholder-product.svg",
            position=0,
        )

        call_command("seed_shop")
        product.refresh_from_db()

        self.assertEqual(product.description, original_description)
        self.assertEqual(list(product.images.values_list("pk", flat=True)), [placeholder.pk])

    def test_seed_command_populates_gallery_images_for_real_products(self):
        Product.objects.filter(slug__in=[
            "nature-vs-machine-diptych", "tune-in-hoodie", "try-and-stop-me-t-shirt",
        ]).delete()
        call_command("seed_shop")

        for slug in [
            "nature-vs-machine-diptych",
            "tune-in-hoodie",
            "try-and-stop-me-t-shirt",
        ]:
            product = Product.objects.get(slug=slug)
            self.assertGreaterEqual(product.images.count(), 4)
            self.assertFalse(
                product.images.filter(
                    image__icontains="placeholder-product"
                ).exists()
            )

    def test_seed_command_prefers_webp_gallery_files_over_png_duplicates(self):
        Product.objects.filter(slug="try-and-stop-me-t-shirt").delete()
        call_command("seed_shop")

        product = Product.objects.get(slug="try-and-stop-me-t-shirt")
        images = list(
            product.images.order_by("position").values_list(
                "image", flat=True
            )
        )

        self.assertTrue(images)
        self.assertTrue(
            all(".webp" in image.lower() for image in images)
        )
        self.assertFalse(
            any(".png" in image.lower() for image in images)
        )

    def test_absolute_creatures_swaps_only_shop_card_images(self):
        product = Product.objects.get(slug="absolute-creatures-sticker-pack")
        first, second = list(product.images.all()[:2])
        other = Product.objects.get(slug="try-and-stop-me-t-shirt")
        other_first, other_second = list(other.images.all()[:2])

        response = self.client.get(reverse("shop:shop_index"))
        html = response.content.decode()
        card = html.split(f'data-product-slug="{product.slug}"', 1)[1].split("</article>", 1)[0]
        other_card = html.split(f'data-product-slug="{other.slug}"', 1)[1].split("</article>", 1)[0]
        self.assertRegex(card, rf'class="product-main-image"\s+src="{re.escape(second.image.url)}"')
        self.assertRegex(card, rf'class="product-alt-image"\s+src="{re.escape(first.image.url)}"')
        self.assertRegex(other_card, rf'class="product-main-image"\s+src="{re.escape(other_first.image.url)}"')
        self.assertRegex(other_card, rf'class="product-alt-image"\s+src="{re.escape(other_second.image.url)}"')

        detail = self.client.get(reverse("shop:product_detail", args=[product.slug]))
        self.assertEqual(detail.context["images"][0].pk, first.pk)

    def test_absolute_creatures_single_image_remains_visible(self):
        product = Product.objects.get(slug="absolute-creatures-sticker-pack")
        first = product.images.first()
        product.images.exclude(pk=first.pk).delete()

        response = self.client.get(reverse("shop:shop_index"))
        html = response.content.decode()
        card = html.split(f'data-product-slug="{product.slug}"', 1)[1].split("</article>", 1)[0]
        self.assertRegex(card, rf'class="product-main-image"\s+src="{re.escape(first.image.url)}"')
        self.assertNotIn('class="product-alt-image"', card)

    def test_shop_pages_render_with_local_placeholder_media(self):
        call_command("seed_shop")
        product = Product.objects.get(slug="try-and-stop-me-t-shirt")

        shop_response = self.client.get(reverse("shop:shop_index"))
        self.assertEqual(shop_response.status_code, 200)
        self.assertContains(shop_response, product.title)
        self.assertNotContains(shop_response, "placeholder-product")
        self.assertNotContains(shop_response, "blob")
        self.assertContains(shop_response, "product-main-image")
        self.assertContains(shop_response, "product-alt-image")
        self.assertNotContains(shop_response, "Match My Freak! Badges")
        self.assertNotContains(shop_response, "Division")
        self.assertNotContains(shop_response, "Communion")
        self.assertNotContains(shop_response, "Antagony")
        self.assertNotContains(shop_response, "Solastalgia")
        self.assertNotContains(shop_response, "Paroxysm")
        self.assertNotContains(shop_response, "Goldberry Postcard")
        self.assertNotContains(shop_response, "Mudra Mandala Sticker")
        self.assertNotContains(shop_response, "Dragon Postcard")
        self.assertNotContains(shop_response, "Tantra Mandala Sticker")

        detail_response = self.client.get(
            reverse("shop:product_detail", args=[product.slug])
        )
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, product.title)
        self.assertNotContains(detail_response, "placeholder-product")

        staff_user = get_user_model().objects.create_user(
            username="staffpageuser",
            password="testpass123",
            is_staff=True,
        )
        self.client.force_login(staff_user)
        management_response = self.client.get(
            reverse("shop:manage_products")
        )
        self.assertEqual(management_response.status_code, 200)
        self.assertContains(management_response, "Products")


@skipUnlessDBFeature("has_select_for_update")
class PostgreSQLSeedConcurrencyTests(TransactionTestCase):
    def test_seed_does_not_lock_or_change_existing_reserved_product(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event

        from django.db import close_old_connections

        category, _ = Category.objects.get_or_create(name="Seed concurrency", defaults={"slug": "seed-concurrency"})
        product, _ = Product.objects.update_or_create(
            slug="division", defaults={"title": "Reserved print", "category": category, "price": "10.00"}
        )
        snapshot = CheckoutCartSnapshot.objects.create(
            stripe_session_id="cs_seed_concurrency", lines=[], reservation_status="open",
        )
        reserved, release = Event(), Event()

        def reserve():
            close_old_connections()
            try:
                with transaction.atomic():
                    Product.objects.select_for_update().get(pk=product.pk)
                    StockReservationLine.objects.create(snapshot_id=snapshot.pk, product_id=product.pk, quantity=1)
                    reserved.set()
                    if not release.wait(10):
                        raise TimeoutError("Timed out waiting to release reservation")
            finally:
                close_old_connections()

        def seed():
            close_old_connections()
            try:
                call_command("seed_shop", stdout=io.StringIO())
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            reservation = pool.submit(reserve)
            self.assertTrue(reserved.wait(10))
            seeding = pool.submit(seed)
            try:
                seeding.result(timeout=8)
            finally:
                release.set()
            reservation.result(timeout=10)

        product.refresh_from_db()
        self.assertTrue(product.is_active)
        self.assertTrue(StockReservationLine.objects.filter(snapshot=snapshot, product=product).exists())


class MigrationMediaRegressionTests(TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.media = self.root / "media" / "products"
        self.media.mkdir(parents=True)
        seed_dir = self.root / "shop" / "seed_data"
        seed_dir.mkdir(parents=True)
        (seed_dir / "shop_products.json").write_text(json.dumps([{
            "title": "Try and Stop Me! T-Shirt",
            "slug": "try-and-stop-me-t-shirt",
            "category": "Clothing",
            "price": "25.00",
        }]))
        (seed_dir / "placeholder-product.svg").write_bytes(b"placeholder")
        for number in range(1, 6):
            (self.media / f"tryandstopme{number}.webp").write_bytes(
                f"gallery image {number}".encode()
            )
        (self.media / "tryandstopme1_Ab12345.webp").write_bytes(b"gallery image 1")
        (self.media / "tryandstopme1_Ab12345_Zy98765.webp").write_bytes(b"gallery image 1")
        self.settings_override = self.settings(MEDIA_ROOT=self.root / "media")
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)
        self.migration = importlib.import_module("shop.migrations.0008_update_shop_lineup_2025")
        self.migration_file = self.root / "shop" / "migrations" / "0008_update_shop_lineup_2025.py"

    def snapshot(self):
        return {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in self.media.iterdir() if path.is_file()
        }

    def load_lineup(self):
        with patch.object(self.migration, "__file__", str(self.migration_file)):
            self.migration.load_lineup(apps, None)

    def test_lineup_uses_canonical_numbered_images_without_copying(self):
        Product.objects.filter(slug="try-and-stop-me-t-shirt").delete()
        before = self.snapshot()
        self.load_lineup()
        product = Product.objects.get(slug="try-and-stop-me-t-shirt")
        self.assertEqual(
            list(product.images.order_by("position").values_list("image", flat=True)),
            [f"products/tryandstopme{number}.webp" for number in range(1, 6)],
        )
        self.assertEqual(self.snapshot(), before)

    def test_lineup_does_not_enumerate_media_directory(self):
        Product.objects.filter(slug="try-and-stop-me-t-shirt").delete()
        with patch.object(Path, "iterdir", side_effect=AssertionError("media scan")):
            self.load_lineup()
        self.assertEqual(
            Product.objects.get(slug="try-and-stop-me-t-shirt").images.count(), 5
        )

    def test_lineup_preserves_existing_custom_image_references(self):
        product = Product.objects.get(slug="try-and-stop-me-t-shirt")
        product.images.all().delete()
        original = ProductImage.objects.create(
            product=product, image="products/custom-existing.webp", position=0
        )
        self.load_lineup()
        self.assertEqual(
            list(product.images.values_list("pk", "image")),
            [(original.pk, "products/custom-existing.webp")],
        )

    def test_later_gallery_migration_reuses_existing_files(self):
        product = Product.objects.get(slug="try-and-stop-me-t-shirt")
        product.images.all().delete()
        migration = importlib.import_module("shop.migrations.0020_rebuild_try_and_stop_me_gallery")
        migration_file = self.root / "shop" / "migrations" / "0020_rebuild_try_and_stop_me_gallery.py"
        before = self.snapshot()
        with patch.object(migration, "__file__", str(migration_file)):
            migration.rebuild_gallery(apps, None)
            migration.rebuild_gallery(apps, None)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(
            list(product.images.order_by("position").values_list("image", flat=True)),
            [f"products/tryandstopme{number}.webp" for number in range(1, 6)],
        )

    def test_later_gallery_migration_preserves_existing_custom_references(self):
        product = Product.objects.get(slug="try-and-stop-me-t-shirt")
        product.images.all().delete()
        original = ProductImage.objects.create(
            product=product, image="products/custom-existing.webp", position=0
        )
        migration = importlib.import_module("shop.migrations.0020_rebuild_try_and_stop_me_gallery")
        migration_file = self.root / "shop" / "migrations" / "0020_rebuild_try_and_stop_me_gallery.py"
        with patch.object(migration, "__file__", str(migration_file)):
            migration.rebuild_gallery(apps, None)
        self.assertEqual(
            list(product.images.values_list("pk", "image")),
            [(original.pk, "products/custom-existing.webp")],
        )

    def test_seed_does_not_delete_a_shared_suffixed_file(self):
        product = Product.objects.get(slug="try-and-stop-me-t-shirt")
        duplicate = "products/tryandstopme1_Ab12345.webp"
        image = ProductImage.objects.create(product=product, image=duplicate, position=50)
        shared = ProductImage.objects.create(product=product, image=duplicate, position=51)
        SeedShopCommand.save_canonical_image(image, self.media / "tryandstopme1.webp")
        shared.refresh_from_db()
        self.assertTrue((self.root / "media" / shared.image.name).exists())
        self.assertEqual(shared.image.name, duplicate)

    def test_seed_preserves_existing_custom_gallery_references(self):
        product = Product.objects.get(slug="try-and-stop-me-t-shirt")
        product.images.all().delete()
        original = ProductImage.objects.create(
            product=product, image="products/custom-existing.webp", position=0
        )
        import shop.management.commands.seed_shop as seed_module
        seed_file = self.root / "shop" / "management" / "commands" / "seed_shop.py"
        with patch.object(seed_module, "__file__", str(seed_file)):
            call_command("seed_shop", verbosity=0)
        self.assertEqual(
            list(product.images.values_list("pk", "image")),
            [(original.pk, "products/custom-existing.webp")],
        )

    def test_incremental_gallery_migrations_add_missing_numbered_images(self):
        product = Product.objects.get(slug="try-and-stop-me-t-shirt")
        product.images.all().delete()
        existing = ProductImage.objects.create(
            product=product, image="products/tryandstopme1.webp", position=0
        )
        migration = importlib.import_module("shop.migrations.0019_add_try_and_stop_me_second_image")
        migration_file = self.root / "shop" / "migrations" / "0019_add_try_and_stop_me_second_image.py"
        with patch.object(migration, "__file__", str(migration_file)):
            migration.add_second_image(apps, None)
            migration.add_second_image(apps, None)
        self.assertTrue(ProductImage.objects.filter(pk=existing.pk, image=existing.image.name).exists())
        self.assertEqual(
            list(product.images.order_by("position").values_list("image", flat=True)),
            ["products/tryandstopme1.webp", "products/tryandstopme2.webp"],
        )

    def test_incremental_migration_recognizes_cloudinary_public_ids(self):
        product = Product.objects.get(slug="try-and-stop-me-t-shirt")
        product.images.all().delete()
        for number in range(1, 6):
            ProductImage.objects.create(
                product=product,
                image=f"media/products/tryandstopme{number}",
                position=number - 1,
            )
        migration = importlib.import_module("shop.migrations.0019_add_try_and_stop_me_second_image")
        migration_file = self.root / "shop" / "migrations" / "0019_add_try_and_stop_me_second_image.py"
        with patch.object(migration, "__file__", str(migration_file)):
            migration.add_second_image(apps, None)
        self.assertEqual(
            list(product.images.order_by("position").values_list("image", flat=True)),
            [f"media/products/tryandstopme{number}" for number in range(1, 6)],
        )

    def test_existing_remote_objects_are_reused_without_suffixed_uploads(self):
        Product.objects.filter(slug="try-and-stop-me-t-shirt").delete()
        storage = InMemoryStorage()
        for number in range(1, 6):
            storage.save(
                f"products/tryandstopme{number}.webp",
                ContentFile(f"gallery image {number}".encode()),
            )
        field = ProductImage._meta.get_field("image")
        with patch.object(field, "storage", storage):
            self.load_lineup()
            product = Product.objects.get(slug="try-and-stop-me-t-shirt")
            names = list(product.images.order_by("position").values_list("image", flat=True))
        self.assertEqual(names, [f"products/tryandstopme{number}.webp" for number in range(1, 6)])
        self.assertEqual(len(storage.listdir("products")[1]), 5)

    def test_seed_records_storage_returned_name_for_remote_upload(self):
        class PublicIdStorage(InMemoryStorage):
            def _save(self, name, content):
                return super()._save(name.removesuffix(".webp"), content)

        product = Product.objects.get(slug="try-and-stop-me-t-shirt")
        image = ProductImage(product=product)
        storage = PublicIdStorage()
        field = ProductImage._meta.get_field("image")
        with patch.object(field, "storage", storage):
            SeedShopCommand.save_canonical_image(image, self.media / "tryandstopme1.webp")
        self.assertEqual(image.image.name, "products/tryandstopme1")
        self.assertTrue(storage.exists(image.image.name))

    def test_cloudinary_backend_reuses_objects_and_records_public_id(self):
        script = """
import sys
from pathlib import Path
from unittest.mock import patch
import django
django.setup()
from django.conf import settings
settings.CLOUDINARY_STORAGE = {
    "CLOUD_NAME": "test-cloud", "API_KEY": "test-key", "API_SECRET": "test-secret"
}
from shop.storage import OverwritingMediaCloudinaryStorage
from shop.management.commands.seed_shop import Command
from shop.models import ProductImage
storage = OverwritingMediaCloudinaryStorage()
field = ProductImage._meta.get_field("image")
with patch.object(field, "storage", storage), \\
     patch("cloudinary_storage.storage.requests.head") as head, \\
     patch("cloudinary.uploader.upload", return_value={"public_id": "media/products/tryandstopme1"}) as upload:
    head.return_value.status_code = 404
    image = ProductImage()
    Command.save_canonical_image(image, Path(sys.argv[1]))
    assert image.image.name == "media/products/tryandstopme1", image.image.name
    assert upload.call_args.kwargs["public_id"] == "media/products/tryandstopme1"
    assert upload.call_args.kwargs["unique_filename"] is False
    head.return_value.status_code = 200
    second = ProductImage()
    Command.save_canonical_image(second, Path(sys.argv[1]))
    assert second.image.name == "products/tryandstopme1.webp", second.image.name
    assert upload.call_count == 1
"""
        result = subprocess.run(
            [sys.executable, "-c", script, str(self.media / "tryandstopme1.webp")],
            capture_output=True, text=True,
            env={**os.environ, "DJANGO_SETTINGS_MODULE": "config.test_settings"},
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_fresh_database_and_repeated_seeding_do_not_create_copies(self):
        before = self.snapshot()
        script = """
import importlib
import os
import pkgutil
import sys
from pathlib import Path
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
import shop.migrations
import shop.management.commands.seed_shop as seed
root = Path(sys.argv[1])
settings.DATABASES["default"]["NAME"] = str(root / "fresh.sqlite3")
settings.MEDIA_ROOT = root / "media"
for module in pkgutil.iter_modules(shop.migrations.__path__):
    if module.name[0].isdigit():
        imported = importlib.import_module("shop.migrations." + module.name)
        imported.__file__ = str(root / "shop" / "migrations" / (module.name + ".py"))
seed.__file__ = str(root / "shop" / "management" / "commands" / "seed_shop.py")
call_command("migrate", verbosity=0, interactive=False)
call_command("seed_shop", verbosity=0)
call_command("seed_shop", verbosity=0)
"""
        result = subprocess.run(
            [sys.executable, "-c", script, str(self.root)],
            capture_output=True, text=True,
            env={**os.environ, "DJANGO_SETTINGS_MODULE": "config.test_settings"},
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.snapshot(), before)
        db = sqlite3.connect(self.root / "fresh.sqlite3")
        try:
            names = [row[0] for row in db.execute(
                "SELECT image FROM shop_productimage ORDER BY position"
            )]
        finally:
            db.close()
        self.assertEqual(names, [f"products/tryandstopme{number}.webp" for number in range(1, 6)])


class LocalMediaCleanupTests(TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "project"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        self.media = self.repo / "media"
        self.products = self.media / "products"
        self.products.mkdir(parents=True)
        self.db = self.repo / "local.sqlite3"
        db = sqlite3.connect(self.db)
        db.execute("CREATE TABLE shop_productimage (id INTEGER PRIMARY KEY, image TEXT)")
        db.execute("CREATE TABLE extra_references (description TEXT)")
        db.executemany(
            "INSERT INTO shop_productimage (image) VALUES (?)",
            [("products/portrait1_Ref1234.png",), ("products/portrait1_Ref1234.png",)],
        )
        db.execute(
            "INSERT INTO extra_references VALUES (?)",
            ("embedded products/portrait1_DbX1234.png reference",),
        )
        db.commit()
        db.close()
        self.png = self.image_bytes("red")
        for name in (
            "portrait1.png",
            "portrait1_Ab12345.png",
            "portrait1_Ab12345_Zy98765.png",
            "portrait1_Ref1234.png",
            "portrait1_DbX1234.png",
            "portrait1_Cod1234.png",
            "portrait1_Git1234.png",
        ):
            (self.products / name).write_bytes(self.png)
        (self.products / "portrait2.png").write_bytes(self.image_bytes("blue"))
        (self.products / "portrait1_Dif1234.png").write_bytes(self.image_bytes("green"))
        (self.products / "portrait1_Bad1234.png").write_bytes(b"corrupt")
        (self.products / "portrait1_short.png").write_bytes(self.png)
        (self.products / "portrait3.png").write_bytes(self.png)
        (self.repo / "reference.py").write_text(
            'image = "products/portrait1_Cod1234.png"\n'
        )
        subprocess.run(
            ["git", "-C", str(self.repo), "add", "media/products/portrait1.png",
             "media/products/portrait2.png", "media/products/portrait1_Git1234.png",
             "reference.py"],
            check=True,
        )
        self.report = self.root / "report.json"

    @staticmethod
    def image_bytes(color):
        image = Image.new("RGB", (2, 2), color)
        stream = io.BytesIO()
        image.save(stream, format="PNG")
        return stream.getvalue()

    def run_report(self, **kwargs):
        call_command(
            "audit_local_media",
            project_root=str(self.repo), media_root=str(self.media),
            database_path=str(self.db), output=str(self.report),
            stdout=io.StringIO(), **kwargs,
        )
        return json.loads(self.report.read_text())

    def apply_report(self, report_path=None, digest=None):
        path = report_path or self.report
        call_command(
            "audit_local_media",
            project_root=str(self.repo), media_root=str(self.media),
            database_path=str(self.db), apply_manifest=str(path),
            approved_sha256=digest or hashlib.sha256(path.read_bytes()).hexdigest(),
            confirm_quiescent=True, confirm_backup=True,
            stdout=io.StringIO(),
        )

    def test_dry_run_reports_only_verified_unreferenced_copies(self):
        before = {p.name: p.read_bytes() for p in self.products.iterdir()}
        report = self.run_report()
        candidates = {entry["path"] for entry in report["candidates"]}
        self.assertEqual(candidates, {
            "products/portrait1_Ab12345.png",
            "products/portrait1_Ab12345_Zy98765.png",
        })
        self.assertEqual(report["summary"]["file_count"], len(before))
        self.assertEqual(report["summary"]["removable_count"], 2)
        self.assertEqual(report["summary"]["recoverable_bytes"], len(self.png) * 2)
        self.assertEqual(report["summary"]["expected_remaining"], len(before) - 2)
        self.assertEqual({p.name: p.read_bytes() for p in self.products.iterdir()}, before)
        protected = {entry["path"] for entry in report["protected"]}
        for name in ("portrait1.png", "portrait2.png", "portrait1_Git1234.png",
                     "portrait1_Ref1234.png", "portrait1_DbX1234.png",
                     "portrait1_Cod1234.png"):
            self.assertIn(f"products/{name}", protected)
        ambiguous = {entry["path"] for entry in report["ambiguous"]}
        for name in ("portrait1_Bad1234.png", "portrait1_Dif1234.png",
                     "portrait1_short.png", "portrait3.png"):
            self.assertIn(f"products/{name}", ambiguous)

    def test_approved_manifest_deletes_only_confirmed_fixture_copies(self):
        self.run_report()
        self.apply_report()
        self.assertFalse((self.products / "portrait1_Ab12345.png").exists())
        self.assertFalse((self.products / "portrait1_Ab12345_Zy98765.png").exists())
        for name in ("portrait1.png", "portrait2.png", "portrait1_Ref1234.png",
                     "portrait1_Git1234.png", "portrait1_Cod1234.png",
                     "portrait1_Bad1234.png", "portrait1_Dif1234.png"):
            self.assertTrue((self.products / name).exists())

    def test_apply_requires_matching_manifest_approval(self):
        self.run_report()
        with self.assertRaises(CommandError):
            self.apply_report(digest="0" * 64)
        self.assertTrue((self.products / "portrait1_Ab12345.png").exists())

    def test_apply_requires_quiescent_writer_confirmation(self):
        self.run_report()
        with self.assertRaises(CommandError):
            call_command(
                "audit_local_media",
                project_root=str(self.repo), media_root=str(self.media),
                database_path=str(self.db), apply_manifest=str(self.report),
                approved_sha256=hashlib.sha256(self.report.read_bytes()).hexdigest(),
                stdout=io.StringIO(),
            )
        self.assertTrue((self.products / "portrait1_Ab12345.png").exists())

    def test_apply_requires_verified_backup_confirmation(self):
        self.run_report()
        with self.assertRaises(CommandError):
            call_command(
                "audit_local_media",
                project_root=str(self.repo), media_root=str(self.media),
                database_path=str(self.db), apply_manifest=str(self.report),
                approved_sha256=hashlib.sha256(self.report.read_bytes()).hexdigest(),
                confirm_quiescent=True, stdout=io.StringIO(),
            )
        self.assertTrue((self.products / "portrait1_Ab12345.png").exists())

    def test_apply_aborts_if_a_candidate_gains_a_database_reference(self):
        self.run_report()
        db = sqlite3.connect(self.db)
        db.execute("INSERT INTO shop_productimage (image) VALUES (?)",
                   ("products/portrait1_Ab12345.png",))
        db.commit()
        db.close()
        with self.assertRaises(CommandError):
            self.apply_report()
        self.assertTrue((self.products / "portrait1_Ab12345.png").exists())
        self.assertTrue((self.products / "portrait1_Ab12345_Zy98765.png").exists())

    def test_extensionless_cloudinary_id_protects_local_file(self):
        db = sqlite3.connect(self.db)
        db.execute(
            "INSERT INTO shop_productimage (image) VALUES (?)",
            ("media/products/portrait1_Ab12345",),
        )
        db.commit()
        db.close()
        report = self.run_report()
        self.assertIn(
            "products/portrait1_Ab12345.png",
            {entry["path"] for entry in report["protected"]},
        )
        self.assertNotIn(
            "products/portrait1_Ab12345.png",
            {entry["path"] for entry in report["candidates"]},
        )

    def test_extensionless_source_reference_protects_local_file(self):
        (self.repo / "reference.py").write_text(
            'image = "products/portrait1_Ab12345"\n'
        )
        report = self.run_report()
        self.assertIn(
            "products/portrait1_Ab12345.png",
            {entry["path"] for entry in report["protected"]},
        )

    def test_legacy_prune_script_cannot_delete_media(self):
        scripts = self.repo / "scripts"
        scripts.mkdir()
        script = scripts / "prune_product_media_duplicates.py"
        shutil.copyfile(
            Path(settings.BASE_DIR) / "scripts" / script.name, script
        )
        result = subprocess.run(
            [sys.executable, str(script)], capture_output=True, text=True
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("disabled", result.stderr.lower())
        self.assertTrue((self.products / "portrait1_Ab12345.png").exists())
        self.assertTrue((self.products / "portrait1_Ref1234.png").exists())

    def test_apply_aborts_if_canonical_file_changes(self):
        self.run_report()
        (self.products / "portrait1.png").write_bytes(self.image_bytes("yellow"))
        with self.assertRaises(CommandError):
            self.apply_report()
        self.assertTrue((self.products / "portrait1_Ab12345.png").exists())

    def test_apply_aborts_if_candidate_gains_a_source_reference(self):
        self.run_report()
        (self.repo / "reference.py").write_text(
            'image = "products/portrait1_Ab12345.png"\n'
        )
        with self.assertRaises(CommandError):
            self.apply_report()
        self.assertTrue((self.products / "portrait1_Ab12345.png").exists())
        self.assertTrue((self.products / "portrait1_Ab12345_Zy98765.png").exists())

    def test_report_does_not_write_through_symlink_into_media(self):
        link = self.repo / "reports"
        link.symlink_to(self.media, target_is_directory=True)
        with self.assertRaises(CommandError):
            call_command(
                "audit_local_media",
                project_root=str(self.repo), media_root=str(self.media),
                database_path=str(self.db), output=str(link / "report.json"),
                stdout=io.StringIO(),
            )
        self.assertFalse((self.media / "report.json").exists())

    def test_apply_aborts_if_candidate_becomes_a_symlink(self):
        self.run_report()
        path = self.products / "portrait1_Ab12345.png"
        path.unlink()
        path.symlink_to(self.products / "portrait1.png")
        with self.assertRaises(CommandError):
            self.apply_report()
        self.assertTrue(path.is_symlink())
        self.assertTrue((self.products / "portrait1.png").exists())

    def test_changed_files_in_prior_inventory_are_excluded(self):
        entries = []
        for path in self.products.iterdir():
            stat = path.stat()
            entries.append({
                "path": str(path.relative_to(self.media)), "size": stat.st_size,
                "mtime_ns": stat.st_mtime_ns, "dev": stat.st_dev, "inode": stat.st_ino,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            })
        inventory = self.root / "inventory.json"
        inventory.write_text(json.dumps({"root": str(self.media), "files": entries}))
        changed = self.products / "portrait1_Ab12345.png"
        changed.write_bytes(self.image_bytes("purple"))
        report = self.run_report(inventory=str(inventory))
        self.assertNotIn(
            "products/portrait1_Ab12345.png",
            {entry["path"] for entry in report["candidates"]},
        )
        self.assertIn(
            "products/portrait1_Ab12345.png",
            {entry["path"] for entry in report["ambiguous"]},
        )


class StripeCheckoutConfigurationTests(TestCase):
    def test_active_products_can_still_reach_checkout(self):
        product = Product.objects.get(slug="try-and-stop-me-t-shirt")
        customer = get_user_model().objects.create_user(username="checkout-customer")
        cart = Cart.objects.create(user=customer)
        CartItem.objects.create(cart=cart, product=product, quantity=1)
        session = self.client.session
        session["cart"] = {
            str(product.pk): {
                "title": product.title, "price": str(product.price), "quantity": 1
            }
        }
        session.save()

        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.create") as create_session:
            create_session.return_value.url = "https://checkout.example.test/"
            for user in (None, customer):
                create_session.return_value.id = f"cs_test_checkout_{'user' if user else 'guest'}"
                if user:
                    self.client.force_login(user)
                response = self.client.post(reverse("shop:create_checkout_session"))
                self.assertRedirects(
                    response, "https://checkout.example.test/",
                    fetch_redirect_response=False,
                )
            self.assertEqual(create_session.call_count, 2)

    def test_checkout_redirects_cleanly_when_stripe_is_unconfigured(self):
        session = self.client.session
        session["cart"] = {
            "1": {
                "title": "Test Artwork",
                "price": "49.99",
                "quantity": 1,
            }
        }
        session.save()

        with self.settings(STRIPE_SECRET_KEY=None):
            response = self.client.post(
                reverse("shop:create_checkout_session")
            )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("shop:cart"))
        messages = list(response.wsgi_request._messages)
        self.assertTrue(
            any("Stripe" in str(message) for message in messages)
        )


class CheckoutConfirmationTests(TestCase):
    def setUp(self):
        self.product = Product.objects.get(slug="try-and-stop-me-t-shirt")
        self.user = get_user_model().objects.create_user(username="order-owner")
        self.order = Order.objects.create(
            user=self.user, stripe_session_id="cs_test_owner",
            total_price="27.50", email="private@example.test",
        )
        OrderItem.objects.create(order=self.order, product=self.product, quantity=2)
        self.url = reverse("shop:success")

    def remember_checkout(self, client, session_id="cs_test_owner"):
        session = client.session
        session["checkout_session_ids"] = [session_id]
        session.save()

    def test_checkout_remembers_provider_session_for_guest(self):
        session = self.client.session
        session["cart"] = {str(self.product.pk): {"quantity": 1}}
        session.save()
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.create") as create:
            create.return_value.id = "cs_test_owner"
            create.return_value.url = "https://checkout.example.test/"
            response = self.client.post(reverse("shop:create_checkout_session"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("cs_test_owner", self.client.session["checkout_session_ids"])

    def test_verified_owned_order_is_rendered_as_modal(self):
        self.remember_checkout(self.client)
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.retrieve") as retrieve:
            retrieve.return_value.payment_status = "paid"
            response = self.client.get(self.url, {"session_id": "cs_test_owner"})
        self.assertContains(response, 'aria-modal="true"')
        self.assertContains(response, "Payment successful", html=False)
        self.assertNotContains(response, "Order confirmed")
        self.assertContains(response, f"Order #{self.order.pk}")
        self.assertContains(response, self.product.title)
        self.assertContains(response, "Quantity: 2")
        self.assertContains(response, "27.50")
        self.assertContains(response, "Continue shopping")
        self.assertNotContains(response, "private@example.test")
        self.assertIn("no-store", response["Cache-Control"])

    def test_another_browser_cannot_read_order_even_with_session_id(self):
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.retrieve") as retrieve:
            response = self.client.get(self.url, {"session_id": "cs_test_owner"})
        self.assertNotContains(response, self.product.title)
        self.assertNotContains(response, f"Order #{self.order.pk}")
        self.assertNotContains(response, "Payment successful")
        retrieve.assert_not_called()

    def test_unpaid_or_unavailable_payment_never_shows_success_or_order(self):
        self.remember_checkout(self.client)
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.retrieve") as retrieve:
            for payment_status in ("unpaid", "no_payment_required"):
                with self.subTest(payment_status=payment_status):
                    retrieve.return_value.payment_status = payment_status
                    response = self.client.get(self.url, {"session_id": "cs_test_owner"})
                    self.assertContains(response, "confirmation is pending")
                    self.assertNotContains(response, "Payment successful")
                    self.assertNotContains(response, self.product.title)

    def test_paid_payment_without_order_remains_pending(self):
        self.order.delete()
        self.remember_checkout(self.client)
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.retrieve") as retrieve:
            retrieve.return_value.payment_status = "paid"
            response = self.client.get(self.url, {"session_id": "cs_test_owner"})
        self.assertContains(response, "confirmation is pending")
        self.assertNotContains(response, "Payment successful")

    def test_stripe_failure_remains_pending(self):
        import stripe

        self.remember_checkout(self.client)
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.retrieve",
                   side_effect=stripe.error.APIConnectionError("offline")), \
             self.assertLogs("shop.views", level="WARNING"):
            response = self.client.get(self.url, {"session_id": "cs_test_owner"})
        self.assertContains(response, "confirmation is pending")
        self.assertNotContains(response, "Payment successful")
        self.assertNotContains(response, self.product.title)

    def test_cancelled_order_is_not_confirmed(self):
        self.order.status = "cancelled"
        self.order.save(update_fields=["status"])
        self.remember_checkout(self.client)
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.retrieve") as retrieve:
            retrieve.return_value.payment_status = "paid"
            response = self.client.get(self.url, {"session_id": "cs_test_owner"})
        self.assertNotContains(response, "Payment successful")
        self.assertNotContains(response, self.product.title)

    def test_no_session_is_pending_not_success(self):
        response = self.client.get(self.url)
        self.assertContains(response, "confirmation is pending")
        self.assertNotContains(response, "Payment successful")

    def test_ambiguous_legacy_orders_do_not_show_any_customer_order(self):
        Order.objects.create(user=None, stripe_session_id="cs_test_owner", total_price="9.00")
        self.remember_checkout(self.client)
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.retrieve") as retrieve:
            retrieve.return_value.payment_status = "paid"
            response = self.client.get(self.url, {"session_id": "cs_test_owner"})
        self.assertContains(response, "confirmation is pending")
        self.assertNotContains(response, f"Order #{self.order.pk}")


class CheckoutCartClearanceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username="clearance-owner")
        cls.other = get_user_model().objects.create_user(username="clearance-other")
        category = Category.objects.create(name="Clearance")
        cls.product = Product.objects.create(
            title="Clearance print", category=category, price="10.00", stock=50
        )
        cls.extra = Product.objects.create(
            title="Extra print", category=category, price="5.00", stock=50
        )

    def add(self, client, product, quantity=1):
        return client.post(
            reverse("shop:add_to_cart", args=[product.pk]), {"quantity": quantity}
        )

    def lines(self, client):
        return client.get(reverse("shop:cart")).context["items"]

    def checkout(self, client, session_id):
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.create") as create:
            create.return_value.id = session_id
            create.return_value.url = "https://checkout.example.test/"
            response = client.post(reverse("shop:create_checkout_session"))
        self.assertEqual(response.status_code, 302)

    def persist_order(self, session_id, quantity=2, user=None, status="paid", link=True):
        snapshot = CheckoutCartSnapshot.objects.get(stripe_session_id=session_id)
        order = Order.objects.create(
            user=user if user is not None else snapshot.user, stripe_session_id=session_id,
            total_price="20.00", status=status,
        )
        if quantity:
            OrderItem.objects.create(order=order, product=self.product, quantity=quantity)
        if link:
            snapshot.order = order
            snapshot.save(update_fields=["order"])
        return order

    def confirm(self, client, session_id, status="paid"):
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.retrieve") as retrieve:
            retrieve.return_value.payment_status = status
            return client.get(reverse("shop:success"), {"session_id": session_id})

    def test_paid_order_clears_purchased_quantities_once_and_updates_badge(self):
        for index, user in enumerate((None, self.user)):
            with self.subTest(user=user):
                client = Client()
                if user:
                    client.force_login(user)
                self.add(client, self.product, 2)
                session_id = f"cs_clear_{index}"
                self.checkout(client, session_id)
                self.add(client, self.product, 3)
                self.add(client, self.extra)
                self.persist_order(session_id)
                response = self.confirm(client, session_id)
                self.assertContains(response, "Payment successful")
                self.assertContains(response, 'class="cart-count-badge">4</span>')
                self.assertEqual(
                    {item["product"].pk: item["quantity"] for item in self.lines(client)},
                    {self.product.pk: 3, self.extra.pk: 1},
                )
                self.add(client, self.product)
                self.confirm(client, session_id)
                self.assertEqual(
                    {item["product"].pk: item["quantity"] for item in self.lines(client)},
                    {self.product.pk: 4, self.extra.pk: 1},
                )

    def test_completely_purchased_cart_has_no_quantity_badge(self):
        for index, user in enumerate((None, self.user)):
            with self.subTest(user=user):
                client = Client()
                if user:
                    client.force_login(user)
                self.add(client, self.product, 2)
                session_id = f"cs_empty_{index}"
                self.checkout(client, session_id)
                self.persist_order(session_id)
                response = self.confirm(client, session_id)
                self.assertEqual(self.lines(client), [])
                self.assertNotContains(response, 'class="cart-count-badge"')

    def test_reduced_then_increased_line_only_clears_remaining_original_units(self):
        for index, user in enumerate((None, self.user)):
            with self.subTest(user=user):
                client = Client()
                if user:
                    client.force_login(user)
                self.add(client, self.product, 2)
                session_id = f"cs_adjust_{index}"
                self.checkout(client, session_id)
                item_id = self.lines(client)[0]["id"]
                client.post(reverse("shop:update_cart_item", args=[item_id]), {"quantity": 1})
                self.add(client, self.product, 2)
                self.persist_order(session_id)
                self.confirm(client, session_id)
                self.assertEqual(self.lines(client)[0]["quantity"], 2)

    def test_removed_and_readded_line_is_not_cleared(self):
        for index, user in enumerate((None, self.user)):
            with self.subTest(user=user):
                client = Client()
                if user:
                    client.force_login(user)
                self.add(client, self.product, 2)
                session_id = f"cs_readd_{index}"
                self.checkout(client, session_id)
                item_id = self.lines(client)[0]["id"]
                client.post(reverse("shop:remove_from_cart", args=[item_id]))
                self.add(client, self.product)
                self.persist_order(session_id)
                self.confirm(client, session_id)
                self.assertEqual(self.lines(client)[0]["quantity"], 1)

    def test_overlapping_checkouts_do_not_clear_later_additions_twice(self):
        for index, user in enumerate((None, self.user)):
            with self.subTest(user=user):
                client = Client()
                if user:
                    client.force_login(user)
                self.add(client, self.product, 2)
                first, second = f"cs_first_{index}", f"cs_second_{index}"
                self.checkout(client, first)
                self.checkout(client, second)
                self.add(client, self.product, 3)
                self.persist_order(first)
                self.persist_order(second)
                self.confirm(client, first)
                self.confirm(client, second)
                self.assertEqual(self.lines(client)[0]["quantity"], 3)

    def test_unpaid_missing_partial_or_cancelled_order_preserves_cart(self):
        for case in ("unpaid", "missing", "partial", "cancelled"):
            for index, user in enumerate((None, self.user)):
                with self.subTest(case=case, user=user):
                    client = Client()
                    if user:
                        client.force_login(user)
                        Cart.objects.filter(user=user).delete()
                    self.add(client, self.product, 2)
                    session_id = f"cs_{case}_{index}"
                    self.checkout(client, session_id)
                    if case != "missing":
                        self.persist_order(
                            session_id, quantity=1 if case == "partial" else 2,
                            status="cancelled" if case == "cancelled" else "paid",
                            link=case != "unpaid",
                        )
                    self.confirm(client, session_id, "unpaid" if case == "unpaid" else "paid")
                    self.assertEqual(self.lines(client)[0]["quantity"], 2)

    def test_another_browser_and_different_logged_in_user_cannot_clear_cart(self):
        self.add(self.client, self.product, 2)
        self.checkout(self.client, "cs_guest")
        self.persist_order("cs_guest")
        stranger = Client()
        self.add(stranger, self.product, 3)
        self.confirm(stranger, "cs_guest")
        self.assertEqual(self.lines(stranger)[0]["quantity"], 3)
        self.client.force_login(self.other)
        self.add(self.client, self.product, 4)
        self.confirm(self.client, "cs_guest")
        self.assertEqual(self.lines(self.client)[0]["quantity"], 4)

    def test_order_for_different_user_cannot_clear_authenticated_cart(self):
        self.client.force_login(self.user)
        self.add(self.client, self.product, 2)
        self.checkout(self.client, "cs_wrong_owner")
        self.persist_order("cs_wrong_owner", user=self.other)
        self.confirm(self.client, "cs_wrong_owner")
        self.assertEqual(self.lines(self.client)[0]["quantity"], 2)

    def test_partial_order_can_be_completed_before_later_clearance(self):
        self.add(self.client, self.product, 2)
        self.checkout(self.client, "cs_partial_retry")
        order = self.persist_order("cs_partial_retry", quantity=1)
        self.confirm(self.client, "cs_partial_retry")
        self.assertEqual(self.lines(self.client)[0]["quantity"], 2)
        order.items.update(quantity=2)
        self.confirm(self.client, "cs_partial_retry")
        self.assertEqual(self.lines(self.client), [])

    def test_other_authenticated_session_changes_are_preserved(self):
        self.client.force_login(self.user)
        other_tab = Client()
        other_tab.force_login(self.user)
        self.add(self.client, self.product, 2)
        self.checkout(self.client, "cs_two_browsers")
        item_id = self.lines(other_tab)[0]["id"]
        other_tab.post(reverse("shop:update_cart_item", args=[item_id]), {"quantity": 1})
        self.add(other_tab, self.product, 3)
        self.persist_order("cs_two_browsers")
        self.confirm(self.client, "cs_two_browsers")
        self.assertEqual(self.lines(self.client)[0]["quantity"], 3)

    def test_stripe_failure_and_cancel_page_preserve_cart(self):
        import stripe

        self.add(self.client, self.product, 2)
        self.checkout(self.client, "cs_network_failure")
        self.persist_order("cs_network_failure", link=False)
        self.client.get(reverse("shop:cancel"))
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.retrieve",
                   side_effect=stripe.error.APIConnectionError("offline")), \
             self.assertLogs("shop.views", level="WARNING"):
            self.client.get(reverse("shop:success"), {"session_id": "cs_network_failure"})
        self.assertEqual(self.lines(self.client)[0]["quantity"], 2)

    def test_variants_clear_only_the_purchased_lines(self):
        first = ProductVariant.objects.create(product=self.product, name="A", stock=20)
        second = ProductVariant.objects.create(product=self.product, name="B", stock=20)
        for index, user in enumerate((None, self.user)):
            with self.subTest(user=user):
                client = Client()
                if user:
                    client.force_login(user)
                client.post(reverse("shop:add_to_cart", args=[self.product.pk]),
                            {"variant_id": first.pk, "quantity": 2})
                session_id = f"cs_variant_{index}"
                self.checkout(client, session_id)
                client.post(reverse("shop:add_to_cart", args=[self.product.pk]),
                            {"variant_id": second.pk, "quantity": 3})
                self.persist_order(session_id)
                self.confirm(client, session_id)
                lines = self.lines(client)
                self.assertEqual(len(lines), 1)
                self.assertEqual((lines[0]["variant"].pk, lines[0]["quantity"]), (second.pk, 3))

    def test_webhook_clears_authenticated_cart_without_confirmation_visit(self):
        cart = Cart.objects.create(user=self.user)
        item = CartItem.objects.create(cart=cart, product=self.product, quantity=2)
        self.client.force_login(self.user)
        self.checkout(self.client, "cs_webhook")
        event = {
            "type": "checkout.session.completed",
            "data": {"object": {"id": "cs_webhook"}},
        }
        checkout = {
            "id": "cs_webhook", "payment_status": "paid", "mode": "payment",
            "currency": "gbp", "amount_total": 2350, "customer_details": {},
            "client_reference_id": CheckoutCartSnapshot.objects.get(
                stripe_session_id="cs_webhook"
            ).reservation_key,
        }
        with patch("shop.views.settings.STRIPE_WEBHOOK_SECRET", "test-secret"), \
             patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.Webhook.construct_event", return_value=event), \
             patch("shop.views.stripe.checkout.Session.retrieve", return_value=checkout):
            response = self.client.post(
                reverse("shop:stripe_webhook"), data="{}", content_type="application/json"
            )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(CartItem.objects.filter(pk=item.pk).exists())

    def test_guest_cart_clears_on_next_visit_without_confirmation_page(self):
        self.client.post(
            reverse("shop:add_to_cart", args=[self.product.pk]), {"quantity": 2}
        )
        self.checkout(self.client, "cs_guest_abandoned")
        self.client.post(
            reverse("shop:add_to_cart", args=[self.product.pk]), {"quantity": 1}
        )
        snapshot = CheckoutCartSnapshot.objects.get(stripe_session_id="cs_guest_abandoned")
        checkout = {
            "id": "cs_guest_abandoned", "payment_status": "paid", "mode": "payment",
            "currency": "gbp", "amount_total": 2350, "customer_details": {},
            "client_reference_id": snapshot.reservation_key,
        }
        event = {"type": "checkout.session.completed", "data": {"object": {"id": checkout["id"]}}}
        with patch("shop.views.settings.STRIPE_WEBHOOK_SECRET", "test-secret"), \
             patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.Webhook.construct_event", return_value=event), \
             patch("shop.views.stripe.checkout.Session.retrieve", return_value=checkout):
            self.assertEqual(Client().post(
                reverse("shop:stripe_webhook"), data="{}", content_type="application/json"
            ).status_code, 200)
        response = self.client.get(reverse("shop:cart"))
        self.assertEqual(response.context["items"][0]["quantity"], 1)

    def test_guest_cart_clears_at_payment_and_recovers_from_a_stale_session_write(self):
        self.client.post(
            reverse("shop:add_to_cart", args=[self.product.pk]), {"quantity": 2}
        )
        self.checkout(self.client, "cs_guest_now")
        self.client.post(
            reverse("shop:add_to_cart", args=[self.product.pk]), {"quantity": 1}
        )
        stale = self.client.session
        self.assertEqual(stale["cart"][str(self.product.pk)]["quantity"], 3)
        snapshot = CheckoutCartSnapshot.objects.get(stripe_session_id="cs_guest_now")
        checkout = {
            "id": snapshot.stripe_session_id, "payment_status": "paid", "mode": "payment",
            "currency": "gbp", "amount_total": 2350, "customer_details": {},
            "client_reference_id": snapshot.reservation_key,
        }
        event = {"type": "checkout.session.completed", "data": {"object": {"id": checkout["id"]}}}
        with patch("shop.views.settings.STRIPE_WEBHOOK_SECRET", "test-secret"), \
             patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.Webhook.construct_event", return_value=event), \
             patch("shop.views.stripe.checkout.Session.retrieve", return_value=checkout):
            self.assertEqual(Client().post(
                reverse("shop:stripe_webhook"), data="{}", content_type="application/json"
            ).status_code, 200)
        snapshot.refresh_from_db()
        self.assertIsNone(snapshot.guest_session_key)
        self.assertEqual(self.client.session["cart"][str(self.product.pk)]["quantity"], 1)
        stale.save()
        response = self.client.get(reverse("shop:cart"))
        self.assertEqual(response.context["items"][0]["quantity"], 1)
        response = self.client.get(reverse("shop:cart"))
        self.assertEqual(response.context["items"][0]["quantity"], 1)

    def test_confirmation_uses_linked_order_not_another_customer_duplicate(self):
        self.add(self.client, self.product, 2)
        self.checkout(self.client, "cs_duplicate_order")
        other_order = Order.objects.create(
            user=self.other, stripe_session_id="cs_duplicate_order", total_price="5.00"
        )
        OrderItem.objects.create(order=other_order, product=self.extra, quantity=1)
        correct = Order.objects.create(
            user=None, stripe_session_id="cs_duplicate_order", total_price="20.00"
        )
        OrderItem.objects.create(order=correct, product=self.product, quantity=2)
        snapshot = CheckoutCartSnapshot.objects.get(stripe_session_id="cs_duplicate_order")
        snapshot.order = correct
        snapshot.save(update_fields=["order"])
        response = self.confirm(self.client, "cs_duplicate_order")
        self.assertContains(response, f"Order #{correct.pk}")
        self.assertNotContains(response, f"Order #{other_order.pk}")
        self.assertNotContains(response, self.extra.title)

    def test_migration_preserves_existing_cart(self):
        script = """
import sys
from pathlib import Path
from django.conf import settings
settings.DATABASES["default"]["NAME"] = str(Path(sys.argv[1]) / "upgrade.sqlite3")
settings.MEDIA_ROOT = Path(sys.argv[1]) / "media"
import django
django.setup()
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
before = [("shop", "0023_cartitem_variant_cartitem_variant_selected_and_more")]
executor = MigrationExecutor(connection)
executor.migrate(before)
apps = executor.loader.project_state(before).apps
user = apps.get_model("auth", "User").objects.create(username="clearance-migration")
category = apps.get_model("shop", "Category").objects.create(name="Clearance migration")
product = apps.get_model("shop", "Product").objects.create(
    title="Migration print", slug="migration-print", category=category, price="5.00"
)
cart = apps.get_model("shop", "Cart").objects.create(user=user)
item = apps.get_model("shop", "CartItem").objects.create(cart=cart, product=product, quantity=2)
after = [("shop", "0024_cartitem_removed_quantity_checkoutcartsnapshot")]
executor = MigrationExecutor(connection)
executor.migrate(after)
apps = executor.loader.project_state(after).apps
item = apps.get_model("shop", "CartItem").objects.get(pk=item.pk)
assert (item.cart_id, item.product_id, item.quantity, item.removed_quantity) == (
    cart.pk, product.pk, 2, 0
)
"""
        with tempfile.TemporaryDirectory() as root:
            result = subprocess.run(
                [sys.executable, "-c", script, root],
                capture_output=True, text=True,
                env={**os.environ, "DJANGO_SETTINGS_MODULE": "config.test_settings"},
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


@override_settings(
    STRIPE_SECRET_KEY="fixture-key",
    STRIPE_WEBHOOK_SECRET="fixture-secret",
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="studio@example.test",
)
class CheckoutReservationTests(TestCase):
    def setUp(self):
        self.enterContext(patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"))
        self.enterContext(patch("shop.views.settings.STRIPE_WEBHOOK_SECRET", "fixture-secret"))
        category = Category.objects.create(name="Reservation fixtures")
        self.product = Product.objects.create(
            title="Last print", category=category, price="10.00", stock=1
        )

    def add(self, client):
        client.post(reverse("shop:add_to_cart", args=[self.product.pk]), {"quantity": 1})

    def create(self, client, session_id="cs_reservation"):
        from types import SimpleNamespace

        with patch("shop.views.stripe.checkout.Session.create",
                   return_value=SimpleNamespace(id=session_id, url="https://checkout.example.test/")) as create:
            response = client.post(reverse("shop:create_checkout_session"))
        return response, create

    def notify(self, snapshot, event_type, payment_status, status):
        event = {"type": event_type, "data": {"object": {"id": snapshot.stripe_session_id}}}
        checkout = {
            "id": snapshot.stripe_session_id, "payment_status": payment_status,
            "status": status, "mode": "payment", "currency": "gbp",
            "amount_total": 1350, "client_reference_id": snapshot.reservation_key,
            "customer_details": {"email": "buyer@example.test"},
        }
        with patch("shop.views.stripe.Webhook.construct_event", return_value=event), \
             patch("shop.views.stripe.checkout.Session.retrieve", return_value=checkout), \
             self.captureOnCommitCallbacks(execute=True):
            return self.client.post(
                reverse("shop:stripe_webhook"), data="{}", content_type="application/json",
                HTTP_STRIPE_SIGNATURE="fixture",
            )

    def test_last_item_is_reserved_before_provider_request_and_blocks_competitor(self):
        from django.utils import timezone

        other = Client()
        self.add(self.client)
        self.add(other)
        before = timezone.now().timestamp()
        response, create = self.create(self.client)
        self.assertEqual(response.status_code, 302)
        snapshot = CheckoutCartSnapshot.objects.get()
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 0)
        self.assertEqual(snapshot.reservation_status, "open")
        self.assertEqual(create.call_args.kwargs["idempotency_key"], snapshot.reservation_key)
        self.assertEqual(create.call_args.kwargs["client_reference_id"], snapshot.reservation_key)
        self.assertGreaterEqual(create.call_args.kwargs["expires_at"], int(before) + 1860)
        self.assertLessEqual(create.call_args.kwargs["expires_at"], int(before) + 1861)
        _, second_create = self.create(other, "cs_competitor")
        second_create.assert_not_called()
        self.assertEqual(CheckoutCartSnapshot.objects.count(), 1)

    def test_zero_total_checkout_does_not_create_an_unverifiable_reservation(self):
        self.product.price = "0.00"
        self.product.save(update_fields=["price"])
        self.add(self.client)
        response, create = self.create(self.client)
        self.assertEqual(response.status_code, 302)
        create.assert_not_called()
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 1)
        self.assertFalse(CheckoutCartSnapshot.objects.exists())

    def test_variant_moved_after_cart_validation_is_not_reserved(self):
        from types import SimpleNamespace
        from django.contrib.auth.models import AnonymousUser
        from shop.reservations import ReservationUnavailable, reserve_checkout

        variant = ProductVariant.objects.create(product=self.product, name="Option", stock=1)
        other = Product.objects.create(
            title="Other print", category=self.product.category, price="20.00", stock=1
        )
        ProductVariant.objects.filter(pk=variant.pk).update(product=other)
        item_id = f"{self.product.pk}-{variant.pk}"
        session = self.client.session
        session["cart"] = {item_id: {"quantity": 1}}
        request = SimpleNamespace(
            user=AnonymousUser(), session=session,
            build_absolute_uri=lambda url: f"http://testserver{url}",
        )
        items = [{
            "id": item_id, "product": self.product, "variant": variant,
            "quantity": 1, "removed_quantity": 0,
        }]

        with self.assertRaises(ReservationUnavailable):
            reserve_checkout(request, items)
        variant.refresh_from_db()
        self.assertEqual(variant.stock, 1)
        self.assertFalse(CheckoutCartSnapshot.objects.exists())

    def test_expired_session_releases_stock_once(self):
        self.add(self.client)
        self.create(self.client)
        snapshot = CheckoutCartSnapshot.objects.get()
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 0)
        for _ in range(2):
            self.assertEqual(self.notify(snapshot, "checkout.session.expired", "unpaid", "expired").status_code, 200)
        self.product.refresh_from_db()
        snapshot.refresh_from_db()
        self.assertEqual(self.product.stock, 1)
        self.assertEqual(snapshot.reservation_status, "released")
        self.assertFalse(Order.objects.exists())

    def test_delayed_payment_is_not_released_and_is_fulfilled_once(self):
        self.add(self.client)
        self.create(self.client)
        snapshot = CheckoutCartSnapshot.objects.get()
        self.assertEqual(self.notify(snapshot, "checkout.session.completed", "unpaid", "complete").status_code, 200)
        self.assertEqual(self.notify(snapshot, "checkout.session.expired", "unpaid", "complete").status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 0)
        for _ in range(2):
            self.assertEqual(self.notify(snapshot, "checkout.session.async_payment_succeeded", "paid", "complete").status_code, 200)
        snapshot.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(snapshot.reservation_status, "paid")
        self.assertEqual(self.product.stock, 0)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(OrderItem.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)

    def test_creation_outage_retains_reservation_and_reuses_idempotency_key(self):
        import stripe
        from types import SimpleNamespace

        self.add(self.client)
        with patch("shop.views.stripe.checkout.Session.create",
                   side_effect=stripe.error.APIConnectionError("offline")) as create:
            response = self.client.post(reverse("shop:create_checkout_session"))
        self.assertEqual(response.status_code, 302)
        snapshot = CheckoutCartSnapshot.objects.get()
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 0)
        self.assertEqual(snapshot.reservation_status, "creating")
        original_call = create.call_args.kwargs
        with patch("shop.reservations.stripe.checkout.Session.create",
                   return_value=SimpleNamespace(id="cs_recovered", url="https://checkout.example.test/")) as retry:
            call_command("reconcile_checkouts", stdout=io.StringIO())
        self.assertEqual(retry.call_args.kwargs, original_call)
        snapshot.refresh_from_db()
        self.assertEqual(snapshot.stripe_session_id, "cs_recovered")
        self.assertEqual(snapshot.reservation_status, "open")

    def test_definitive_async_failure_releases_stock_once(self):
        self.add(self.client)
        self.create(self.client)
        snapshot = CheckoutCartSnapshot.objects.get()
        for _ in range(2):
            self.assertEqual(self.notify(
                snapshot, "checkout.session.async_payment_failed", "unpaid", "complete"
            ).status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 1)
        self.assertFalse(Order.objects.exists())

    def test_reconciliation_recovers_expired_reservations(self):
        self.add(self.client)
        self.create(self.client)
        snapshot = CheckoutCartSnapshot.objects.get()
        checkout = {
            "id": snapshot.stripe_session_id, "payment_status": "unpaid",
            "status": "expired", "mode": "payment", "currency": "gbp",
            "amount_total": 1350, "client_reference_id": snapshot.reservation_key,
        }
        with patch("shop.reservations.stripe.checkout.Session.retrieve", return_value=checkout):
            call_command("reconcile_checkouts", stdout=io.StringIO())
        self.product.refresh_from_db()
        snapshot.refresh_from_db()
        self.assertEqual((self.product.stock, snapshot.reservation_status), (1, "released"))

    def test_expired_session_with_wrong_amount_does_not_release_stock(self):
        self.add(self.client)
        self.create(self.client)
        snapshot = CheckoutCartSnapshot.objects.get()
        checkout = {
            "id": snapshot.stripe_session_id, "payment_status": "unpaid",
            "status": "expired", "mode": "payment", "currency": "gbp",
            "amount_total": 1, "client_reference_id": snapshot.reservation_key,
        }
        event = {"type": "checkout.session.expired", "data": {"object": {"id": checkout["id"]}}}
        with patch("shop.views.stripe.Webhook.construct_event", return_value=event), \
             patch("shop.views.stripe.checkout.Session.retrieve", return_value=checkout):
            response = self.client.post(
                reverse("shop:stripe_webhook"), data="{}", content_type="application/json",
                HTTP_STRIPE_SIGNATURE="fixture",
            )
        self.assertEqual(response.status_code, 503)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 0)

    def test_reconciliation_outage_keeps_reserved_stock(self):
        import stripe

        self.add(self.client)
        self.create(self.client)
        with patch("shop.reservations.stripe.checkout.Session.retrieve",
                   side_effect=stripe.error.APIConnectionError("offline")), \
             self.assertRaises(CommandError):
            call_command("reconcile_checkouts", stdout=io.StringIO(), stderr=io.StringIO())
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 0)
        self.assertEqual(CheckoutCartSnapshot.objects.get().reservation_status, "open")

    def test_operator_can_reconcile_an_uncertain_creation_by_verified_session_id(self):
        import stripe
        from datetime import timedelta
        from django.utils import timezone

        self.add(self.client)
        with patch("shop.views.stripe.checkout.Session.create",
                   side_effect=stripe.error.APIConnectionError("offline")):
            self.client.post(reverse("shop:create_checkout_session"))
        snapshot = CheckoutCartSnapshot.objects.get()
        snapshot.reservation_created_at = timezone.now() - timedelta(hours=21)
        snapshot.save(update_fields=["reservation_created_at"])
        checkout = {
            "id": "cs_manually_found", "payment_status": "unpaid", "status": "expired",
            "mode": "payment", "currency": "gbp", "amount_total": 1350,
            "client_reference_id": snapshot.reservation_key,
        }
        with patch("shop.reservations.stripe.checkout.Session.retrieve", return_value=checkout), \
             patch("shop.reservations.stripe.checkout.Session.create") as create:
            call_command("reconcile_checkouts", session_id="cs_manually_found", stdout=io.StringIO())
        create.assert_not_called()
        snapshot.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(snapshot.stripe_session_id, "cs_manually_found")
        self.assertEqual((snapshot.reservation_status, self.product.stock), ("released", 1))

    def test_order_transaction_failure_keeps_reservation_for_retry(self):
        self.add(self.client)
        self.create(self.client)
        snapshot = CheckoutCartSnapshot.objects.get()
        with patch("shop.views.OrderItem.objects.create", side_effect=IntegrityError("failure")), \
             self.assertRaises(IntegrityError):
            self.notify(snapshot, "checkout.session.completed", "paid", "complete")
        snapshot.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual((snapshot.reservation_status, self.product.stock), ("open", 0))
        self.assertFalse(Order.objects.exists())
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(self.notify(snapshot, "checkout.session.completed", "paid", "complete").status_code, 200)
        self.assertEqual(Order.objects.count(), 1)


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="studio@example.test",
)
class PostgreSQLCheckoutConcurrencyTests(TransactionTestCase):
    @skipUnlessDBFeature("has_select_for_update")
    def test_competing_checkouts_cannot_reserve_the_same_last_item(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from types import SimpleNamespace

        from django.db import close_old_connections
        from shop.cart import cart_items

        category = Category.objects.create(name="Concurrency fixture")
        product = Product.objects.create(title="Only print", category=category, price="10.00", stock=1)
        clients = [Client(), Client()]
        for client in clients:
            client.post(reverse("shop:add_to_cart", args=[product.pk]), {"quantity": 1})
        barrier = Barrier(2, timeout=15)

        def synchronized_items(request):
            items = cart_items(request)
            barrier.wait()
            return items

        def checkout(client):
            close_old_connections()
            try:
                return client.post(reverse("shop:create_checkout_session")).status_code
            finally:
                close_old_connections()

        with patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"), \
             patch("shop.views.cart_items", side_effect=synchronized_items), \
             patch("shop.views.stripe.checkout.Session.create", return_value=SimpleNamespace(
                 id="cs_concurrent", url="https://checkout.example.test/"
             )) as create, ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(checkout, clients))
        product.refresh_from_db()
        self.assertEqual(results, [302, 302])
        self.assertEqual(create.call_count, 1)
        self.assertEqual(product.stock, 0)
        self.assertEqual(CheckoutCartSnapshot.objects.count(), 1)

    @skipUnlessDBFeature("has_select_for_update")
    def test_concurrent_paid_webhooks_create_one_order_and_one_email_attempt(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from types import SimpleNamespace

        from django.db import close_old_connections
        from shop.views import process_verified_checkout

        category = Category.objects.create(name="Concurrent webhook fixture")
        product = Product.objects.create(title="Print", category=category, price="10.00", stock=1)
        client = Client()
        client.post(reverse("shop:add_to_cart", args=[product.pk]), {"quantity": 1})
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"), \
             patch("shop.views.stripe.checkout.Session.create", return_value=SimpleNamespace(
                 id="cs_concurrent_paid", url="https://checkout.example.test/"
             )):
            client.post(reverse("shop:create_checkout_session"))
        snapshot = CheckoutCartSnapshot.objects.get()
        checkout = {
            "id": snapshot.stripe_session_id, "payment_status": "paid", "status": "complete",
            "mode": "payment", "currency": "gbp", "amount_total": 1350,
            "client_reference_id": snapshot.reservation_key,
            "customer_details": {"email": "buyer@example.test"},
        }
        event = {"type": "checkout.session.completed", "data": {"object": {"id": checkout["id"]}}}
        barrier = Barrier(2, timeout=15)

        def synchronized_processing(*args):
            barrier.wait()
            return process_verified_checkout(*args)

        def notify(_):
            close_old_connections()
            try:
                return Client().post(
                    reverse("shop:stripe_webhook"), data="{}", content_type="application/json",
                    HTTP_STRIPE_SIGNATURE="fixture",
                ).status_code
            finally:
                close_old_connections()

        with patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"), \
             patch("shop.views.settings.STRIPE_WEBHOOK_SECRET", "fixture-secret"), \
             patch("shop.views.stripe.Webhook.construct_event", return_value=event), \
             patch("shop.views.stripe.checkout.Session.retrieve", return_value=checkout), \
             patch("shop.views.process_verified_checkout", side_effect=synchronized_processing), \
             patch("shop.views.send_order_confirmation") as send, \
             ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(notify, range(2)))
        product.refresh_from_db()
        self.assertEqual(results, [200, 200])
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(OrderItem.objects.count(), 1)
        self.assertEqual(product.stock, 0)
        self.assertEqual(send.call_count, 1)


class StockManagementConcurrencyTests(TestCase):
    def test_stale_product_and_variant_forms_cannot_restore_reserved_stock(self):
        from types import SimpleNamespace

        manager = get_user_model().objects.create_superuser(
            username="stock-manager", email="manager@example.test", password="fixture"
        )
        self.client.force_login(manager)
        category = Category.objects.create(name="Stock management fixture")
        for variant_case in (False, True):
            for admin_case in (False, True):
                with self.subTest(variant=variant_case, admin=admin_case):
                    product = Product.objects.create(
                        title=f"Stock {variant_case} {admin_case}", category=category,
                        price="10.00", stock=1,
                    )
                    variant = ProductVariant.objects.create(
                        product=product, name="Fixture", stock=1
                    ) if variant_case else None
                    if admin_case:
                        model = "productvariant" if variant else "product"
                        pk = variant.pk if variant else product.pk
                        url = reverse(f"admin:shop_{model}_change", args=[pk])
                    else:
                        url = reverse(
                            "shop:edit_variant" if variant else "shop:edit_product",
                            args=[variant.pk if variant else product.pk],
                        )
                    form_response = self.client.get(url)
                    self.assertContains(form_response, 'name="stock_at_load"')
                    buyer = Client()
                    buyer.post(reverse("shop:add_to_cart", args=[product.pk]), {
                        "quantity": 1, **({"variant_id": variant.pk} if variant else {}),
                    })
                    with patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"), \
                         patch("shop.views.stripe.checkout.Session.create", return_value=SimpleNamespace(
                             id=f"cs_stock_{variant_case}_{admin_case}",
                             url="https://checkout.example.test/",
                         )):
                        buyer.post(reverse("shop:create_checkout_session"))
                    if variant:
                        data = {"name": "Changed", "stock": "1", "stock_at_load": "1",
                                "price_adjust": "0", "product": product.pk}
                    else:
                        data = {"title": "Changed", "slug": product.slug, "category": category.pk,
                                "price": "10.00", "stock": "1", "stock_at_load": "1",
                                "shipping_type": "small", "shipping_units": "1"}
                    response = self.client.post(url, data)
                    self.assertEqual(response.status_code, 200)
                    self.assertContains(response, "Stock changed")
                    (variant or product).refresh_from_db()
                    self.assertEqual((variant or product).stock, 0)
                    data["stock_at_load"] = "0"
                    data["stock"] = "0"
                    response = self.client.post(url, data)
                    self.assertEqual(response.status_code, 302)

    def reserved_variant(self):
        from types import SimpleNamespace

        manager = get_user_model().objects.create_superuser(
            username="variant-manager", email="manager@example.test", password="fixture"
        )
        self.client.force_login(manager)
        category = Category.objects.create(name="Variant protection fixture")
        product = Product.objects.create(title="Reserved", category=category, price="10.00")
        other = Product.objects.create(title="Other", category=category, price="10.00")
        variant = ProductVariant.objects.create(product=product, name="Option", stock=1)
        buyer = Client()
        buyer.post(reverse("shop:add_to_cart", args=[product.pk]), {
            "quantity": 1, "variant_id": variant.pk,
        })
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"), \
             patch("shop.views.stripe.checkout.Session.create", return_value=SimpleNamespace(
                 id="cs_variant_protected", url="https://checkout.example.test/"
             )):
            buyer.post(reverse("shop:create_checkout_session"))
        return product, other, variant

    def test_reserved_variant_cannot_be_deleted(self):
        product, other, variant = self.reserved_variant()
        response = self.client.post(
            reverse("shop:delete_variant", args=[variant.pk]), {"confirm_delete": "yes"}, follow=True
        )
        self.assertContains(response, "cannot be deleted")
        variant.refresh_from_db()
        self.assertEqual((variant.product_id, variant.stock), (product.pk, 0))

    def test_reserved_variant_cannot_be_moved_to_another_product(self):
        product, other, variant = self.reserved_variant()
        response = self.client.post(
            reverse("admin:shop_productvariant_change", args=[variant.pk]),
            {"product": other.pk, "name": variant.name, "stock": "0",
             "stock_at_load": "0", "price_adjust": "0"},
        )
        self.assertContains(response, "active reservations")
        variant.refresh_from_db()
        self.assertEqual((variant.product_id, variant.stock), (product.pk, 0))


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="studio@example.test",
)
class OrderConfirmationEmailTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username="mail-customer", email="account@example.test"
        )
        category = Category.objects.create(name="Email fixtures")
        cls.product = Product.objects.create(
            title="Print <One>", category=category, price="10.00", stock=10
        )
        cls.second = Product.objects.create(
            title="Studio card", category=category, price="7.50", stock=10
        )

    def setUp(self):
        mail.get_connection()

    def prepare_checkout(self, authenticated=False):
        if authenticated:
            self.client.force_login(self.user)
        for product, quantity in ((self.product, 2), (self.second, 1)):
            self.client.post(
                reverse("shop:add_to_cart", args=[product.pk]), {"quantity": quantity}
            )
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"), \
             patch("shop.views.stripe.checkout.Session.create") as create:
            create.return_value.id = "cs_mail_fixture"
            create.return_value.url = "https://checkout.example.test/"
            response = self.client.post(reverse("shop:create_checkout_session"))
        self.assertEqual(response.status_code, 302)

    def checkout_data(self, payment_status="paid", email="buyer@example.test"):
        snapshot = CheckoutCartSnapshot.objects.filter(
            stripe_session_id="cs_mail_fixture"
        ).first()
        return {
            "id": "cs_mail_fixture", "payment_status": payment_status,
            "mode": "payment", "currency": "gbp", "amount_total": 3100,
            "client_reference_id": snapshot.reservation_key if snapshot else None,
            "payment_intent": "pi_fixture",
            "customer_details": {"email": email, "name": "Buyer"},
            "collected_information": {"shipping_details": {
                "name": "Buyer", "address": {
                    "line1": "1 Fixture Street", "line2": "Flat 2",
                    "city": "London", "postal_code": "SW1A 1AA", "country": "GB",
                },
            }},
        }

    def notify(self, checkout=None, event_type="checkout.session.completed"):
        checkout = checkout or self.checkout_data()
        snapshot = CheckoutCartSnapshot.objects.get(stripe_session_id="cs_mail_fixture")
        event_data = dict(checkout)
        event_data["id"] = "cs_mail_fixture"
        event_data["metadata"] = {"user_id": snapshot.user_id} if snapshot.user_id else {}
        event = {"type": event_type, "data": {"object": event_data}}
        with patch("shop.views.settings.STRIPE_WEBHOOK_SECRET", "fixture-secret"), \
             patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"), \
             patch("shop.views.stripe.Webhook.construct_event", return_value=event), \
             patch("shop.views.stripe.checkout.Session.retrieve",
                   return_value=checkout), \
             patch("shop.views.stripe.checkout.Session.list_line_items", return_value={
                 "data": [
                     {"description": self.product.title, "quantity": 2},
                     {"description": self.second.title, "quantity": 1},
                 ],
             }), \
             self.captureOnCommitCallbacks(execute=True):
            return self.client.post(
                reverse("shop:stripe_webhook"), data="{}", content_type="application/json",
                HTTP_STRIPE_SIGNATURE="fixture-signature",
            )

    def assert_complete_email(self, authenticated):
        self.prepare_checkout(authenticated)
        response = self.notify()
        self.assertEqual(response.status_code, 200)
        order = Order.objects.get(stripe_session_id="cs_mail_fixture")
        self.assertEqual(order.user_id, self.user.pk if authenticated else None)
        self.assertEqual(str(order.total_price), "31.00")
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ["buyer@example.test"])
        self.assertEqual(message.from_email, "studio@example.test")
        self.assertIn("Piffy Studio", message.subject)
        self.assertIn(str(order.pk), message.subject)
        for content in (
            f"Order #{order.pk}", "Print <One>", "2", "Studio card", "1",
            "31.00", "Buyer", "1 Fixture Street", "Flat 2", "London",
            "SW1A 1AA", "GB",
        ):
            self.assertIn(content, message.body)
        self.assertEqual(len(message.alternatives), 1)
        html, mime_type = message.alternatives[0]
        self.assertEqual(mime_type, "text/html")
        self.assertIn("Print &lt;One&gt;", html)
        self.assertIn("31.00", html)
        self.assertIn("#031624", html)
        self.assertEqual(order.items.count(), 2)

    def test_guest_order_sends_complete_multipart_email(self):
        self.assert_complete_email(authenticated=False)

    def test_authenticated_order_sends_complete_multipart_email(self):
        self.assert_complete_email(authenticated=True)

    def test_customer_deletion_preserves_paid_order_history(self):
        self.prepare_checkout(authenticated=True)
        self.assertEqual(self.notify().status_code, 200)
        order_id = Order.objects.get(stripe_session_id="cs_mail_fixture").pk
        self.user.delete()
        order = Order.objects.get(pk=order_id)
        self.assertIsNone(order.user_id)
        self.assertEqual(order.items.count(), 2)
        self.assertIsNone(order.checkout_snapshot.user_id)

    def test_deleted_customer_checkout_cannot_clear_an_unrelated_guest_cart(self):
        self.prepare_checkout(authenticated=True)
        snapshot = CheckoutCartSnapshot.objects.get(stripe_session_id="cs_mail_fixture")
        cart_key = snapshot.lines[0]["id"]
        self.user.delete()
        session = self.client.session
        session["cart"] = {cart_key: {"quantity": 1, "token": "different", "removed": 0}}
        session.save()
        self.assertEqual(self.notify().status_code, 200)
        self.client.get(reverse("shop:shop_index"))
        self.assertEqual(self.client.session["cart"][cart_key]["quantity"], 1)

    def test_purchase_details_survive_catalogue_edits_and_deletion(self):
        variant = ProductVariant.objects.create(
            product=self.product, name="Framed", stock=5, price_adjust="2.50"
        )
        self.client.post(
            reverse("shop:add_to_cart", args=[self.product.pk]),
            {"quantity": 2, "variant_id": variant.pk},
        )
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"), \
             patch("shop.views.stripe.checkout.Session.create") as create:
            create.return_value.id = "cs_mail_fixture"
            create.return_value.url = "https://checkout.example.test/"
            self.client.post(reverse("shop:create_checkout_session"))
        self.product.title = "Renamed"
        self.product.price = "99.00"
        self.product.save()
        variant.name = "Changed"
        variant.save()

        checkout = self.checkout_data()
        checkout["amount_total"] = 2850
        self.assertEqual(self.notify(checkout).status_code, 200)
        item = Order.objects.get(stripe_session_id="cs_mail_fixture").items.get()
        self.assertEqual(
            (item.product_title, item.variant_description, str(item.unit_price), item.quantity),
            ("Print <One>", "Framed", "12.50", 2),
        )
        self.assertIn("Print <One>", mail.outbox[0].body)
        self.assertIn("Framed", mail.outbox[0].body)
        self.assertIn("12.50", mail.outbox[0].body)
        self.product.delete()
        item.refresh_from_db()
        self.assertIsNone(item.product_id)
        self.assertEqual(item.product_title, "Print <One>")

    def test_wrong_paid_amount_does_not_create_order_or_send_email(self):
        self.prepare_checkout()
        checkout = self.checkout_data()
        checkout["amount_total"] = 1
        self.assertEqual(self.notify(checkout).status_code, 503)
        self.assertFalse(Order.objects.filter(stripe_session_id="cs_mail_fixture").exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_legacy_order_item_does_not_invent_purchase_time_values(self):
        order = Order.objects.create(total_price="10.00")
        item = OrderItem.objects.create(order=order, product=self.product, quantity=1)
        self.assertIsNone(item.product_title)
        self.assertIsNone(item.variant_description)
        self.assertIsNone(item.unit_price)
        with self.assertRaises(ProtectedError):
            self.product.delete()

    def test_paid_legacy_checkout_without_purchase_details_requires_review(self):
        self.prepare_checkout()
        snapshot = CheckoutCartSnapshot.objects.get(stripe_session_id="cs_mail_fixture")
        for line in snapshot.lines:
            line.pop("title")
            line.pop("variant_description")
            line.pop("unit_amount")
        snapshot.save(update_fields=["lines"])
        self.assertEqual(self.notify().status_code, 503)
        self.assertFalse(Order.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_repeated_paid_notifications_send_only_once(self):
        self.prepare_checkout(authenticated=True)
        self.assertEqual(self.notify().status_code, 200)
        self.assertEqual(self.notify().status_code, 200)
        self.assertEqual(self.notify(event_type="checkout.session.async_payment_succeeded").status_code, 200)
        self.assertEqual(Order.objects.filter(stripe_session_id="cs_mail_fixture").count(), 1)
        self.assertEqual(len(mail.outbox), 1)

    def test_unpaid_or_unverified_notification_creates_no_order_or_email(self):
        self.prepare_checkout(authenticated=True)
        for status in ("unpaid", "no_payment_required"):
            with self.subTest(status=status):
                self.assertEqual(self.notify(self.checkout_data(payment_status=status)).status_code, 200)
                self.assertFalse(Order.objects.filter(stripe_session_id="cs_mail_fixture").exists())
                self.assertEqual(len(mail.outbox), 0)

    def test_provider_verification_failure_creates_no_order_or_email(self):
        import stripe

        self.prepare_checkout(authenticated=True)
        event_data = self.checkout_data()
        event_data["metadata"] = {"user_id": self.user.pk}
        event = {"type": "checkout.session.completed", "data": {"object": event_data}}
        with patch("shop.views.settings.STRIPE_WEBHOOK_SECRET", "fixture-secret"), \
             patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"), \
             patch("shop.views.stripe.Webhook.construct_event", return_value=event), \
             patch("shop.views.stripe.checkout.Session.retrieve",
                   side_effect=stripe.error.APIConnectionError("offline")), \
             patch("shop.views.stripe.checkout.Session.list_line_items", return_value={"data": []}):
            response = self.client.post(reverse("shop:stripe_webhook"), data="{}", content_type="application/json")
        self.assertEqual(response.status_code, 503)
        self.assertFalse(Order.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_paid_notification_without_checkout_snapshot_does_not_send(self):
        event = {"type": "checkout.session.completed", "data": {"object": self.checkout_data()}}
        with patch("shop.views.settings.STRIPE_WEBHOOK_SECRET", "fixture-secret"), \
             patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"), \
             patch("shop.views.stripe.Webhook.construct_event", return_value=event), \
             patch("shop.views.stripe.checkout.Session.retrieve", return_value=self.checkout_data()), \
             patch("shop.views.stripe.checkout.Session.list_line_items", return_value={"data": []}):
            response = self.client.post(reverse("shop:stripe_webhook"), data="{}", content_type="application/json")
        self.assertEqual(response.status_code, 503)
        self.assertFalse(Order.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_unpersisted_order_never_sends_email(self):
        self.prepare_checkout(authenticated=True)
        with patch("shop.views.OrderItem.objects.create", side_effect=IntegrityError("fixture failure")):
            with self.assertRaises(IntegrityError):
                self.notify()
        self.assertFalse(Order.objects.filter(stripe_session_id="cs_mail_fixture").exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_email_failure_is_recorded_without_losing_order_or_resending(self):
        import smtplib

        self.prepare_checkout(authenticated=True)
        with patch("django.core.mail.EmailMultiAlternatives.send",
                   side_effect=smtplib.SMTPException("fixture failure")) as send, \
             self.assertLogs("shop", level="ERROR"):
            self.assertEqual(self.notify().status_code, 200)
        order = Order.objects.get(stripe_session_id="cs_mail_fixture")
        self.assertEqual(order.items.count(), 2)
        self.assertEqual(order.checkout_snapshot.email_status, "failed")
        self.assertEqual(self.notify().status_code, 200)
        self.assertEqual(send.call_count, 1)
        self.assertEqual(len(mail.outbox), 0)

    def test_missing_recipient_does_not_send_and_records_failure(self):
        self.prepare_checkout()
        with self.assertLogs("shop", level="ERROR"):
            self.assertEqual(self.notify(self.checkout_data(email="")).status_code, 200)
        order = Order.objects.get(stripe_session_id="cs_mail_fixture")
        self.assertEqual(order.checkout_snapshot.email_status, "failed")
        self.assertEqual(len(mail.outbox), 0)

    def test_invalid_recipient_cannot_inject_email_headers(self):
        self.prepare_checkout()
        with self.assertLogs("shop", level="ERROR"):
            self.assertEqual(self.notify(self.checkout_data(email="bad\r\nBcc: other@example.test")).status_code, 200)
        order = Order.objects.get(stripe_session_id="cs_mail_fixture")
        self.assertEqual(order.checkout_snapshot.email_status, "failed")
        self.assertEqual(len(mail.outbox), 0)

    def test_recipient_comes_from_verified_checkout_not_notification_payload(self):
        self.prepare_checkout(authenticated=True)
        forged_data = self.checkout_data(email="other@example.test")
        event = {"type": "checkout.session.completed", "data": {"object": forged_data}}
        with patch("shop.views.settings.STRIPE_WEBHOOK_SECRET", "fixture-secret"), \
             patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"), \
             patch("shop.views.stripe.Webhook.construct_event", return_value=event), \
             patch("shop.views.stripe.checkout.Session.retrieve", return_value=self.checkout_data()), \
             self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse("shop:stripe_webhook"), data="{}", content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(mail.outbox[0].to, ["buyer@example.test"])

    def test_existing_legacy_order_is_not_resent_or_duplicated(self):
        self.prepare_checkout(authenticated=True)
        Order.objects.create(user=self.user, stripe_session_id="cs_mail_fixture", total_price="27.50")
        self.assertEqual(self.notify().status_code, 200)
        self.assertEqual(Order.objects.filter(stripe_session_id="cs_mail_fixture").count(), 1)
        self.assertEqual(len(mail.outbox), 0)

    def test_invalid_signature_never_verifies_or_sends(self):
        import stripe

        self.prepare_checkout()
        with patch("shop.views.settings.STRIPE_WEBHOOK_SECRET", "fixture-secret"), \
             patch("shop.views.stripe.Webhook.construct_event",
                   side_effect=stripe.error.SignatureVerificationError("bad", "sig")), \
             patch("shop.views.stripe.checkout.Session.retrieve") as retrieve:
            response = self.client.post(reverse("shop:stripe_webhook"), data="{}", content_type="application/json")
        self.assertEqual(response.status_code, 400)
        retrieve.assert_not_called()
        self.assertEqual(len(mail.outbox), 0)

    def test_smtp_host_and_port_are_configurable_from_environment(self):
        code = (
            "import json; from config import settings; "
            "print(json.dumps([settings.EMAIL_HOST, settings.EMAIL_PORT, "
            "settings.EMAIL_USE_TLS, settings.DEFAULT_FROM_EMAIL]))"
        )
        result = subprocess.run(
            [sys.executable, "-c", code], capture_output=True, text=True,
            env={
                **os.environ, "RENDER": "1", "DJANGO_SECRET_KEY": "fixture-only",
                "EMAIL_HOST": "smtp.example.test", "EMAIL_PORT": "2525",
                "EMAIL_HOST_USER": "login@example.test",
                "DEFAULT_FROM_EMAIL": "studio@example.test",
            },
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [
            "smtp.example.test", 2525, True, "studio@example.test",
        ])

    def test_delivery_waits_for_order_transaction_commit(self):
        self.prepare_checkout(authenticated=True)
        event = {"type": "checkout.session.completed", "data": {"object": {"id": "cs_mail_fixture"}}}
        with patch("shop.views.settings.STRIPE_WEBHOOK_SECRET", "fixture-secret"), \
             patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"), \
             patch("shop.views.stripe.Webhook.construct_event", return_value=event), \
             patch("shop.views.stripe.checkout.Session.retrieve", return_value=self.checkout_data()), \
             self.captureOnCommitCallbacks(execute=False) as callbacks:
            response = self.client.post(reverse("shop:stripe_webhook"), data="{}", content_type="application/json")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(len(callbacks), 1)
        callbacks[0]()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(Order.objects.get(stripe_session_id="cs_mail_fixture").checkout_snapshot.email_status, "sent")

    def test_paid_guest_order_also_drives_existing_modal_and_cart_clearance(self):
        from types import SimpleNamespace

        self.prepare_checkout()
        self.assertEqual(self.notify().status_code, 200)
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"), \
             patch("shop.views.stripe.checkout.Session.retrieve",
                   return_value=SimpleNamespace(payment_status="paid")):
            response = self.client.get(reverse("shop:success"), {"session_id": "cs_mail_fixture"})
        self.assertContains(response, "Payment successful")
        self.assertNotContains(response, 'class="cart-count-badge"')
        self.assertEqual(self.client.get(reverse("shop:cart")).context["items"], [])
        self.assertEqual(len(mail.outbox), 1)

    def test_malformed_verified_payment_details_do_not_create_orders(self):
        self.prepare_checkout(authenticated=True)
        cases = (
            {"id": "other-session"}, {"mode": "subscription"},
            {"currency": "usd"}, {"amount_total": None}, {"amount_total": -1},
        )
        for changes in cases:
            with self.subTest(changes=changes):
                checkout = self.checkout_data()
                checkout.update(changes)
                self.assertEqual(self.notify(checkout).status_code, 503)
                self.assertFalse(Order.objects.exists())
                self.assertEqual(len(mail.outbox), 0)

    def test_missing_product_does_not_send_partial_order(self):
        self.prepare_checkout()
        with self.assertRaises(ProtectedError):
            self.product.delete()
        self.assertFalse(Order.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_backend_zero_delivery_count_is_recorded_as_failure(self):
        self.prepare_checkout(authenticated=True)
        with patch("django.core.mail.EmailMultiAlternatives.send", return_value=0), \
             self.assertLogs("shop", level="ERROR"):
            self.assertEqual(self.notify().status_code, 200)
        self.assertEqual(Order.objects.get(stripe_session_id="cs_mail_fixture").checkout_snapshot.email_status, "failed")

    def test_async_payment_success_can_follow_unpaid_completion(self):
        self.prepare_checkout()
        self.assertEqual(self.notify(self.checkout_data(payment_status="unpaid")).status_code, 200)
        self.assertFalse(Order.objects.exists())
        self.assertEqual(self.notify(event_type="checkout.session.async_payment_succeeded").status_code, 200)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)

    def test_missing_webhook_secret_is_not_acknowledged(self):
        with patch("shop.views.settings.STRIPE_WEBHOOK_SECRET", ""), \
             self.assertLogs("shop.views", level="ERROR"):
            response = self.client.post(reverse("shop:stripe_webhook"), data="{}", content_type="application/json")
        self.assertEqual(response.status_code, 503)
        self.assertFalse(Order.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_legacy_stripe_shipping_details_are_included(self):
        self.prepare_checkout()
        checkout = self.checkout_data()
        checkout["shipping_details"] = checkout.pop("collected_information")["shipping_details"]
        self.assertEqual(self.notify(checkout).status_code, 200)
        self.assertIn("1 Fixture Street", mail.outbox[0].body)
        self.assertIn("SW1A 1AA", mail.outbox[0].body)

    def test_staff_order_detail_shows_delivery_status_and_actual_recipient(self):
        self.prepare_checkout(authenticated=True)
        self.assertEqual(self.notify().status_code, 200)
        order = Order.objects.get(stripe_session_id="cs_mail_fixture")
        staff = get_user_model().objects.create_user(username="email-staff", is_staff=True)
        self.client.force_login(staff)
        response = self.client.get(reverse("shop:order_detail", args=[order.pk]))
        self.assertContains(response, "buyer@example.test")
        self.assertContains(response, "Accepted by mail server")
        self.assertNotContains(response, "account@example.test")

    def test_existing_order_survives_email_migration(self):
        script = """
import sys
from pathlib import Path
from django.conf import settings
settings.DATABASES["default"]["NAME"] = str(Path(sys.argv[1]) / "upgrade.sqlite3")
settings.MEDIA_ROOT = Path(sys.argv[1]) / "media"
import django
django.setup()
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
before = [("shop", "0024_cartitem_removed_quantity_checkoutcartsnapshot")]
executor = MigrationExecutor(connection)
executor.migrate(before)
apps = executor.loader.project_state(before).apps
user = apps.get_model("auth", "User").objects.create(username="email-migration")
order = apps.get_model("shop", "Order").objects.create(
    user=user, stripe_session_id="old-session", total_price="12.50"
)
after = [("shop", "0025_checkoutcartsnapshot_email_status_and_more")]
executor = MigrationExecutor(connection)
executor.migrate(after)
apps = executor.loader.project_state(after).apps
Order = apps.get_model("shop", "Order")
preserved = Order.objects.get(pk=order.pk)
assert preserved.user_id == user.pk and str(preserved.total_price) == "12.50"
guest = Order.objects.create(user=None, stripe_session_id="guest", total_price="1.00")
assert guest.user_id is None
"""
        with tempfile.TemporaryDirectory() as root:
            result = subprocess.run(
                [sys.executable, "-c", script, root],
                capture_output=True, text=True,
                env={**os.environ, "DJANGO_SETTINGS_MODULE": "config.test_settings"},
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="studio@example.test",
)
class OrderConfirmationCommitTests(TransactionTestCase):
    def test_delivery_runs_after_real_database_commit(self):
        category = Category.objects.create(name="Commit fixture")
        product = Product.objects.create(
            title="Commit print", category=category, price="10.00", stock=10
        )
        CheckoutCartSnapshot.objects.create(
            stripe_session_id="cs_commit_fixture",
            lines=[{
                "product": product.pk, "variant": None, "quantity": 2,
                "title": "Commit print", "variant_description": None,
                "unit_amount": 1000,
            }],
        )
        checkout = {
            "id": "cs_commit_fixture", "payment_status": "paid",
            "mode": "payment", "currency": "gbp", "amount_total": 2000,
            "customer_details": {"email": "buyer@example.test"},
        }
        event = {"type": "checkout.session.completed", "data": {"object": {"id": checkout["id"]}}}

        def verify_committed(*args, **kwargs):
            self.assertFalse(connection.in_atomic_block)
            self.assertEqual(Order.objects.get(stripe_session_id=checkout["id"]).items.count(), 1)
            return 1

        with patch("shop.views.settings.STRIPE_WEBHOOK_SECRET", "fixture-secret"), \
             patch("shop.views.settings.STRIPE_SECRET_KEY", "fixture-key"), \
             patch("shop.views.stripe.Webhook.construct_event", return_value=event), \
             patch("shop.views.stripe.checkout.Session.retrieve", return_value=checkout), \
             patch("django.core.mail.EmailMultiAlternatives.send", side_effect=verify_committed) as send:
            response = self.client.post(reverse("shop:stripe_webhook"), data="{}", content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(send.call_count, 1)
        self.assertEqual(CheckoutCartSnapshot.objects.get(stripe_session_id=checkout["id"]).email_status, "sent")


class ContactMessageTests(TestCase):
    def test_contact_submission_renders_visible_success_banner(self):
        response = self.client.post(
            reverse("pages:contact"),
            {
                "full_name": "Test Person",
                "email": "person@example.com",
                "telephone": "123456",
                "location": "London",
                "query_related": "art",
                "other_specify": "",
                "message": "Hello there",
                "newsletter": "on",
                "_gotcha": "",
            },
            follow=True,
            HTTP_HOST="localhost:8000",
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "contact-success-banner")
        self.assertContains(
            response, "Thanks — your message has been sent."
        )


class ProductFormValidationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.staff = User.objects.create_user(username="form-manager", is_staff=True)
        cls.customer = User.objects.create_user(username="form-customer")
        cls.category = Category.objects.create(name="Form category")
        cls.product = Product.objects.create(
            title="Existing artwork", category=cls.category,
            price="12.00", stock=3, is_active=False,
        )
        cls.image = ProductImage.objects.create(
            product=cls.product, image="products/existing.png", position=1,
        )
        cls.order = Order.objects.create(user=cls.customer, total_price="12.00")
        cls.order_item = OrderItem.objects.create(
            order=cls.order, product=cls.product, quantity=1,
        )

    def setUp(self):
        self.client.force_login(self.staff)

    def form_data(self):
        return {
            "title": "New artwork",
            "category": str(self.category.pk),
            "description": "Keep this description",
            "price": "12.50",
            "stock": "2",
            "stock_at_load": "3",
            "featured": "on",
            "shipping_type": "small",
            "shipping_units": "1",
        }

    def test_invalid_create_and_edit_preserve_values_errors_and_records(self):
        invalid = (
            ("title", "", "This field is required."),
            ("title", " ", "This field is required."),
            ("title", "x" * 256, "Ensure this value has at most 255 characters"),
            ("category", "", "This field is required."),
            ("category", "99999999", "Select a valid choice"),
            ("price", "", "This field is required."),
            ("price", "not-a-price", "Enter a number."),
            ("price", "-0.01", "Ensure this value is greater than or equal to 0"),
            ("price", "1.234", "Ensure that there are no more than 2 decimal places"),
            ("price", "10000000", "Ensure that there are no more than 7 digits before the decimal point"),
            ("stock", "", "This field is required."),
            ("stock", "-1", "Ensure this value is greater than or equal to 0"),
            ("stock", "1.5", "Enter a whole number."),
        )
        for endpoint, args in (
            ("shop:add_product", []),
            ("shop:edit_product", [self.product.pk]),
        ):
            for field, value, error in invalid:
                with self.subTest(endpoint=endpoint, field=field, value=value):
                    with transaction.atomic():
                        before = list(Product.objects.order_by("pk").values())
                        images = list(ProductImage.objects.order_by("pk").values())
                        data = self.form_data()
                        data[field] = value
                        response = self.client.post(reverse(endpoint, args=args), data)
                        self.assertEqual(response.status_code, 200)
                        self.assertTrue(response.context["form"].is_bound)
                        self.assertIn(field, response.context["form"].errors)
                        self.assertContains(response, error)
                        self.assertContains(response, "Keep this description")
                        self.assertEqual(response.context["form"][field].value(), value)
                        self.assertEqual(list(Product.objects.order_by("pk").values()), before)
                        self.assertEqual(list(ProductImage.objects.order_by("pk").values()), images)
                        self.assertTrue(OrderItem.objects.filter(
                            pk=self.order_item.pk, product=self.product, order=self.order,
                        ).exists())
                        if args:
                            self.assertContains(response, "Existing Images")
                            self.assertContains(response, "products/existing.png")

    def test_new_product_requires_usable_unique_generated_slug(self):
        for title, error in (
            ("!!!", "Enter a title containing letters or numbers."),
            ("Existing artwork", "A product with this URL already exists."),
        ):
            with self.subTest(title=title):
                with transaction.atomic():
                    before = Product.objects.count()
                    data = {**self.form_data(), "title": title}
                    response = self.client.post(reverse("shop:add_product"), data)
                    self.assertEqual(response.status_code, 200)
                    self.assertIn("title", response.context["form"].errors)
                    self.assertContains(response, error)
                    self.assertContains(response, "Keep this description")
                    self.assertEqual(response.context["form"]["title"].value(), title)
                    self.assertEqual(Product.objects.count(), before)

    def test_slug_conflict_at_save_is_reported_without_losing_form(self):
        data = {**self.form_data(), "title": self.product.title}
        original_filter = Product.objects.filter
        matching = original_filter(slug=self.product.slug)
        with patch("shop.forms.Product.objects.filter") as filter_products:
            filter_products.side_effect = [Product.objects.none(), matching]
            response = self.client.post(reverse("shop:add_product"), data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "A product with this URL already exists.")
        self.assertContains(response, "Keep this description")
        self.assertEqual(Product.objects.filter(slug=self.product.slug).count(), 1)

    def test_valid_create_accepts_zero_and_long_title_with_valid_slug(self):
        title = "A" * 80
        data = {**self.form_data(), "title": title, "price": "0", "stock": "0"}
        response = self.client.post(reverse("shop:add_product"), data)
        product = Product.objects.get(title=title)
        self.assertRedirects(response, reverse("shop:edit_product", args=[product.pk]))
        self.assertEqual(len(product.slug), Product._meta.get_field("slug").max_length)
        self.assertEqual(str(product.price), "0.00")
        self.assertEqual(product.stock, 0)
        self.assertTrue(product.featured)

    def test_valid_edit_preserves_gallery_order_and_retirement(self):
        data = {**self.form_data(), "is_active": "on"}
        response = self.client.post(reverse("shop:edit_product", args=[self.product.pk]), data)
        self.assertRedirects(response, reverse("shop:edit_product", args=[self.product.pk]))
        self.product.refresh_from_db()
        self.assertEqual(self.product.title, "New artwork")
        self.assertEqual(str(self.product.price), "12.50")
        self.assertEqual(self.product.stock, 2)
        self.assertFalse(self.product.is_active)
        self.assertEqual(self.product.slug, "existing-artwork")
        self.assertEqual(list(self.product.images.values_list("pk", "image", "position")), [
            (self.image.pk, "products/existing.png", 1)
        ])
        self.assertTrue(OrderItem.objects.filter(
            pk=self.order_item.pk, order=self.order, product=self.product,
        ).exists())

    def test_save_and_return_saves_valid_edit_and_returns_to_products(self):
        response = self.client.post(
            reverse("shop:edit_product", args=[self.product.pk]),
            {**self.form_data(), "save_product": "exit"},
        )
        self.assertRedirects(response, reverse("shop:manage_products"))
        self.product.refresh_from_db()
        self.assertEqual(self.product.title, "New artwork")

    def test_save_and_return_keeps_invalid_edit_on_form(self):
        response = self.client.post(
            reverse("shop:edit_product", args=[self.product.pk]),
            {**self.form_data(), "title": "", "save_product": "exit"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("title", response.context["form"].errors)
        self.product.refresh_from_db()
        self.assertEqual(self.product.title, "Existing artwork")


class ManagementMutationSecurityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.staff = User.objects.create_user(username="manager", is_staff=True)
        cls.customer = User.objects.create_user(username="customer")
        cls.category = Category.objects.create(name="Security category")
        cls.product = Product.objects.create(
            title="Security artwork", category=cls.category, price="12.00"
        )
        cls.image = ProductImage.objects.create(
            product=cls.product, image="products/security.png", position=4
        )
        cls.variant = ProductVariant.objects.create(
            product=cls.product, name="Security variant"
        )
        cls.order = Order.objects.create(user=cls.customer, total_price="12.00")

    def setUp(self):
        self.client.force_login(self.staff)

    def mutation_requests(self):
        return [
            ("shop:add_product", [], {"title": "New", "category": self.category.pk, "price": "5", "stock": "1"}),
            ("shop:edit_product", [self.product.pk], {"title": "Changed", "category": self.category.pk, "price": "5", "stock": "1"}),
            ("shop:delete_product", [self.product.pk], {}),
            ("shop:bulk_delete", [], {"selected_products[]": [self.product.pk]}),
            ("shop:duplicate_product", [self.product.pk], {}),
            ("shop:upload_product_image", [self.product.pk], {}),
            ("shop:delete_product_image", [self.image.pk], {}),
            ("shop:update_image_order", [], {"order[]": [self.image.pk]}),
            ("shop:add_category", [], {"name": "New category"}),
            ("shop:edit_category", [self.category.pk], {"name": "Changed category"}),
            ("shop:delete_category", [self.category.pk], {}),
            ("shop:add_variant", [self.product.pk], {"name": "New variant", "stock": "1", "price_adjust": "0"}),
            ("shop:edit_variant", [self.variant.pk], {"name": "Changed variant", "stock": "1", "price_adjust": "0"}),
            ("shop:delete_variant", [self.variant.pk], {}),
            ("shop:order_detail", [self.order.pk], {"status": "shipped"}),
        ]

    def database_snapshot(self):
        return {
            model.__name__: list(model.objects.order_by("pk").values())
            for model in (Product, Category, ProductImage, ProductVariant, Order)
        }

    def test_get_cannot_delete_product(self):
        response = self.client.get(reverse("shop:delete_product", args=[self.product.pk]))
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())
        self.assertEqual(response.status_code, 405)

    def test_get_cannot_duplicate_product(self):
        before = self.database_snapshot()
        response = self.client.get(reverse("shop:duplicate_product", args=[self.product.pk]))
        self.assertEqual(self.database_snapshot(), before)
        self.assertEqual(response.status_code, 405)

    def test_get_cannot_delete_image(self):
        response = self.client.get(reverse("shop:delete_product_image", args=[self.image.pk]))
        self.assertTrue(ProductImage.objects.filter(pk=self.image.pk).exists())
        self.assertEqual(response.status_code, 405)

    def test_get_cannot_delete_category(self):
        response = self.client.get(reverse("shop:delete_category", args=[self.category.pk]))
        self.assertTrue(Category.objects.filter(pk=self.category.pk).exists())
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())
        self.assertEqual(response.status_code, 405)

    def test_get_cannot_delete_variant(self):
        response = self.client.get(reverse("shop:delete_variant", args=[self.variant.pk]))
        self.assertTrue(ProductVariant.objects.filter(pk=self.variant.pk).exists())
        self.assertEqual(response.status_code, 405)

    def test_bulk_delete_rejects_get(self):
        response = self.client.get(reverse("shop:bulk_delete"))
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())
        self.assertEqual(response.status_code, 405)

    def test_image_order_rejects_get(self):
        response = self.client.get(reverse("shop:update_image_order"))
        self.image.refresh_from_db()
        self.assertEqual(self.image.position, 4)
        self.assertEqual(response.status_code, 405)

    def test_anonymous_and_nonstaff_posts_cannot_modify_management_data(self):
        for user in (None, self.customer):
            self.client.logout()
            if user:
                self.client.force_login(user)
            for name, args, data in self.mutation_requests():
                with self.subTest(user=user, endpoint=name):
                    before = self.database_snapshot()
                    response = self.client.post(reverse(name, args=args), data)
                    self.assertIn(response.status_code, (302, 403))
                    self.assertEqual(self.database_snapshot(), before)

    def test_management_posts_require_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        for name, args, data in self.mutation_requests():
            with self.subTest(endpoint=name):
                before = self.database_snapshot()
                response = client.post(reverse(name, args=args), data)
                self.assertEqual(response.status_code, 403)
                self.assertEqual(self.database_snapshot(), before)

    def test_staff_can_delete_and_duplicate_with_valid_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        client.get(reverse("shop:manage_products"))
        token = client.cookies["csrftoken"].value
        response = client.post(
            reverse("shop:duplicate_product", args=[self.product.pk]),
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Product.objects.filter(slug=self.product.slug + "-copy").exists())
        response = client.post(
            reverse("shop:delete_product", args=[self.product.pk]),
            {"confirm_delete": "yes"},
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Product.objects.filter(pk=self.product.pk).exists())
        self.assertIn("Product deleted.", [str(m) for m in response.wsgi_request._messages])

    def test_bulk_delete_uses_selection_sent_by_form(self):
        response = self.client.post(
            reverse("shop:bulk_delete"), {"selected_products[]": [self.product.pk], "confirm_delete": "yes"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Product.objects.filter(pk=self.product.pk).exists())

    def test_purchased_product_deletion_is_blocked_in_all_management_paths(self):
        item = OrderItem.objects.create(order=self.order, product=self.product, quantity=2)
        unsold = Product.objects.create(
            title="Unsold artwork", category=self.category, price="5.00"
        )
        with self.assertRaises(ProtectedError):
            Product.objects.filter(pk=self.product.pk).delete()

        for name, args, data in (
            ("shop:delete_product", [self.product.pk], {}),
            ("shop:bulk_delete", [], {"selected_products[]": [self.product.pk, unsold.pk]}),
            ("shop:delete_category", [self.category.pk], {}),
        ):
            with self.subTest(endpoint=name):
                response = self.client.post(reverse(name, args=args), {**data, "confirm_delete": "yes"}, follow=True)
                self.assertEqual(response.status_code, 200)
                if name == "shop:delete_category":
                    self.assertContains(response, "category contains products")
                else:
                    self.assertContains(response, "referenced by orders cannot be deleted")
                item.refresh_from_db()
                self.assertEqual((item.order_id, item.product_id, item.quantity),
                                 (self.order.pk, self.product.pk, 2))
                self.assertTrue(Category.objects.filter(pk=self.category.pk).exists())
                self.assertTrue(Product.objects.filter(pk=unsold.pk).exists())

    def test_image_order_accepts_existing_javascript_payload(self):
        second = ProductImage.objects.create(
            product=self.product, image="products/second.png", position=5
        )
        response = self.client.post(
            reverse("shop:update_image_order"),
            data=json.dumps({"order": [
                {"id": str(second.pk), "position": 0},
                {"id": str(self.image.pk), "position": 1},
            ]}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.image.refresh_from_db()
        second.refresh_from_db()
        self.assertEqual((second.position, self.image.position), (0, 1))

    def test_management_buttons_submit_post_forms(self):
        products = self.client.get(reverse("shop:manage_products")).content.decode()
        category = self.client.get(reverse("shop:manage_categories")).content.decode()
        product = self.client.get(reverse("shop:edit_product", args=[self.product.pk])).content.decode()
        for html, name, pk in (
            (products, "shop:delete_product", self.product.pk),
            (products, "shop:duplicate_product", self.product.pk),
            (category, "shop:delete_category", self.category.pk),
            (product, "shop:delete_product_image", self.image.pk),
            (product, "shop:delete_variant", self.variant.pk),
        ):
            with self.subTest(endpoint=name):
                url = reverse(name, args=[pk])
                self.assertNotIn(f'href="{url}"', html)
                self.assertIn(f'formaction="{url}"', html)


class VariantManagementTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.staff = User.objects.create_user(username="variant-manager", is_staff=True)
        cls.customer = User.objects.create_user(username="variant-customer")
        cls.category = Category.objects.create(name="Variant category")
        cls.product = Product.objects.create(
            title="Variant artwork", category=cls.category, price="12.00"
        )
        cls.other_product = Product.objects.create(
            title="Other artwork", category=cls.category, price="8.00"
        )
        cls.variant = ProductVariant.objects.create(
            product=cls.product, name="Large", stock=3, price_adjust="2.00"
        )
        cls.order = Order.objects.create(user=cls.customer, total_price="12.00")
        cls.order_item = OrderItem.objects.create(
            order=cls.order, product=cls.product, quantity=2
        )

    def setUp(self):
        self.client.force_login(self.staff)
        self.add_url = reverse("shop:add_variant", args=[self.product.pk])
        self.edit_url = reverse("shop:edit_variant", args=[self.variant.pk])
        self.delete_url = reverse("shop:delete_variant", args=[self.variant.pk])

    def test_staff_can_view_create_edit_and_delete_variant(self):
        response = self.client.get(self.add_url)
        self.assertContains(response, "Add Variant to Variant artwork")
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        response = self.client.post(
            self.add_url, {"name": "Small", "stock": "0", "price_adjust": "-12.00"}
        )
        self.assertRedirects(response, reverse("shop:edit_product", args=[self.product.pk]))
        created = ProductVariant.objects.get(product=self.product, name="Small")
        self.assertEqual((created.stock, str(created.final_price)), (0, "0.00"))

        response = self.client.get(self.edit_url)
        self.assertContains(response, "Edit Variant")
        self.assertContains(response, 'value="Large"')
        response = self.client.get(reverse("shop:edit_product", args=[self.product.pk]))
        self.assertContains(response, "Large")
        self.assertContains(response, self.edit_url)
        response = self.client.post(
            self.edit_url, {"name": "Framed", "stock": "7", "stock_at_load": "3", "price_adjust": "1.25"}
        )
        self.assertRedirects(response, reverse("shop:edit_product", args=[self.product.pk]))
        self.variant.refresh_from_db()
        self.assertEqual(
            (self.variant.name, self.variant.stock, str(self.variant.price_adjust)),
            ("Framed", 7, "1.25"),
        )
        response = self.client.post(self.delete_url, {"confirm_delete": "yes"})
        self.assertRedirects(response, reverse("shop:edit_product", args=[self.product.pk]))
        self.assertFalse(ProductVariant.objects.filter(pk=self.variant.pk).exists())
        self.order_item.refresh_from_db()
        self.assertEqual(
            (self.order_item.order_id, self.order_item.product_id, self.order_item.quantity),
            (self.order.pk, self.product.pk, 2),
        )

    def test_invalid_inputs_render_errors_and_do_not_change_records(self):
        cases = [
            ("name", "", "This field is required."),
            ("name", "   ", "This field is required."),
            ("name", "x" * 101, "Ensure this value has at most"),
            ("stock", "", "This field is required."),
            ("stock", "-1", "Ensure this value is greater than or equal to 0."),
            ("stock", "1.5", "Enter a whole number."),
            ("price_adjust", "", "This field is required."),
            ("price_adjust", "abc", "Enter a number."),
            ("price_adjust", "1.234", "Ensure that there are no more than 2 decimal places."),
            ("price_adjust", "10000000.00", "Ensure that there are no more than 9 digits"),
            ("price_adjust", "-12.01", "final price"),
        ]
        for url in (self.add_url, self.edit_url):
            for field, value, error in cases:
                with self.subTest(url=url, field=field, value=value):
                    before = list(ProductVariant.objects.order_by("pk").values())
                    data = {"name": "Retained name", "stock": "4", "price_adjust": "1.25"}
                    data[field] = value
                    response = self.client.post(url, data)
                    self.assertEqual(response.status_code, 200)
                    self.assertContains(response, error)
                    self.assertTrue(response.context["form"].is_bound)
                    self.assertEqual(response.context["form"].data[field], value)
                    if field != "name":
                        self.assertContains(response, 'value="Retained name"')
                    self.assertEqual(list(ProductVariant.objects.order_by("pk").values()), before)

    def test_duplicate_name_is_rejected_for_same_product_only(self):
        for url in (self.add_url, self.edit_url):
            other = ProductVariant.objects.create(
                product=self.product, name="Duplicate", stock=1
            )
            before = list(ProductVariant.objects.order_by("pk").values())
            response = self.client.post(
                url, {"name": "Duplicate", "stock": "4", "price_adjust": "1.25"}
            )
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "already exists")
            self.assertContains(response, 'value="Duplicate"')
            self.assertEqual(list(ProductVariant.objects.order_by("pk").values()), before)
            other.delete()

        response = self.client.post(
            reverse("shop:add_variant", args=[self.other_product.pk]),
            {"name": "Large", "stock": "1", "price_adjust": "0"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(ProductVariant.objects.filter(product=self.other_product, name="Large").exists())

    def test_permissions_and_csrf_protect_variant_operations(self):
        data = {"name": "Changed", "stock": "1", "price_adjust": "0"}
        before = list(ProductVariant.objects.order_by("pk").values())
        for user in (None, self.customer):
            self.client.logout()
            if user:
                self.client.force_login(user)
            for url in (self.add_url, self.edit_url, self.delete_url):
                with self.subTest(user=user, url=url):
                    self.assertIn(self.client.get(url).status_code, (302, 403))
                    self.assertIn(self.client.post(url, data).status_code, (302, 403))
                    self.assertEqual(list(ProductVariant.objects.order_by("pk").values()), before)

        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        for url in (self.add_url, self.edit_url, self.delete_url):
            self.assertEqual(client.post(url, data).status_code, 403)
            self.assertEqual(list(ProductVariant.objects.order_by("pk").values()), before)
        self.assertEqual(client.get(self.delete_url).status_code, 405)

    def test_product_price_change_cannot_make_variant_price_negative(self):
        self.variant.price_adjust = "-10.00"
        self.variant.save()
        response = self.client.post(
            reverse("shop:edit_product", args=[self.product.pk]),
            {
                "title": self.product.title,
                "category": self.category.pk,
                "price": "9.99",
                "stock": self.product.stock,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "variant")
        self.product.refresh_from_db()
        self.variant.refresh_from_db()
        self.assertEqual(str(self.product.price), "12.00")
        self.assertEqual(str(self.variant.price_adjust), "-10.00")

    def test_duplicate_detected_at_save_is_reported_without_mutation(self):
        before = list(ProductVariant.objects.order_by("pk").values())
        with patch("shop.forms.VariantForm.clean_name", return_value="Large", create=True):
            response = self.client.post(
                self.add_url, {"name": "Large", "stock": "1", "price_adjust": "0"}
            )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already exists")
        self.assertEqual(list(ProductVariant.objects.order_by("pk").values()), before)

    def test_unrelated_integrity_errors_are_not_hidden(self):
        before = list(ProductVariant.objects.order_by("pk").values())
        with patch.object(ProductVariant, "save", side_effect=IntegrityError("unexpected")):
            with self.assertRaisesMessage(IntegrityError, "unexpected"):
                self.client.post(
                    self.add_url, {"name": "New", "stock": "1", "price_adjust": "0"}
                )
        self.assertEqual(list(ProductVariant.objects.order_by("pk").values()), before)

    def test_staff_can_submit_with_csrf_and_keep_existing_name(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        response = client.get(self.edit_url)
        self.assertEqual(response.status_code, 200)
        token = client.cookies["csrftoken"].value
        response = client.post(
            self.edit_url,
            {"name": "Large", "stock": "0", "stock_at_load": "3", "price_adjust": "-12.00"},
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 302)
        self.variant.refresh_from_db()
        self.assertEqual((self.variant.stock, str(self.variant.final_price)), (0, "0.00"))


class CartValidationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username="cart-user")
        cls.other_user = get_user_model().objects.create_user(username="other-cart-user")
        category = Category.objects.create(name="Cart validation")
        cls.product = Product.objects.create(
            title="Cart print", category=category, price="10.00", stock=5
        )
        cls.variant = ProductVariant.objects.create(
            product=cls.product, name="Framed", stock=3, price_adjust="2.50"
        )
        cls.second_variant = ProductVariant.objects.create(
            product=cls.product, name="Unframed", stock=2, price_adjust="-1.00"
        )
        cls.plain = Product.objects.create(
            title="Cart card", category=category, price="3.25", stock=2
        )

    def add(self, client, product, **data):
        return client.post(reverse("shop:add_to_cart", args=[product.pk]), data)

    def cart_items(self, client):
        response = client.get(reverse("shop:cart"))
        self.assertEqual(response.status_code, 200)
        return response.context["items"]

    def test_get_requests_never_create_or_change_carts(self):
        for user in (None, self.user):
            client = Client()
            if user:
                client.force_login(user)
            self.assertEqual(client.get(reverse("shop:cart")).status_code, 200)
            self.assertFalse(Cart.objects.filter(user=self.user).exists())
            session_before = dict(client.session.get("cart", {}))
            for name, pk in (
                ("shop:add_to_cart", self.product.pk),
                ("shop:update_cart_item", 1),
                ("shop:remove_from_cart", 1),
            ):
                self.assertEqual(client.get(reverse(name, args=[pk])).status_code, 405)
            self.assertEqual(dict(client.session.get("cart", {})), session_before)
            self.assertFalse(Cart.objects.filter(user=self.user).exists())

    def test_cart_mutations_require_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        for name, pk in (
            ("shop:add_to_cart", self.product.pk),
            ("shop:update_cart_item", 1),
            ("shop:remove_from_cart", 1),
        ):
            response = client.post(reverse(name, args=[pk]), {"quantity": 1})
            self.assertEqual(response.status_code, 403)
        self.assertFalse(Cart.objects.filter(user=self.user).exists())

    def test_product_form_submits_selected_variant_without_javascript(self):
        response = self.client.get(reverse("shop:product_detail", args=[self.product.slug]))
        html = response.content.decode()
        form_start = html.index('<form method="POST" action="' + reverse("shop:add_to_cart", args=[self.product.pk]))
        form_end = html.index("</form>", form_start)
        form = html[form_start:form_end]
        self.assertIn('name="variant_id"', form)
        self.assertIn('aria-label="Product option"', form)
        self.assertNotIn("Select Option", form)
        self.assertIn('value="%s"' % self.variant.pk, form)
        self.assertIn('name="csrfmiddlewaretoken"', form)

    def test_guest_and_user_keep_distinct_variants_and_server_prices(self):
        ProductVariant.objects.filter(pk=self.variant.pk).update(stock=4)
        for user in (None, self.user):
            with self.subTest(user=user):
                client = Client()
                if user:
                    client.force_login(user)
                self.add(client, self.product, variant_id=self.variant.pk)
                self.add(client, self.product, variant_id=self.second_variant.pk)
                self.add(client, self.product, variant_id=self.variant.pk)
                items = self.cart_items(client)
                self.assertEqual(len(items), 2)
                self.assertContains(client.get(reverse("shop:cart")), "Framed")
                self.assertEqual(sorted(str(item["total_price"]) for item in items), ["25.00", "9.00"])
                with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
                     patch("shop.views.stripe.checkout.Session.create") as create_session:
                    create_session.return_value.url = "https://checkout.example.test/"
                    create_session.return_value.id = f"cs_test_checkout_{'user' if user else 'guest'}"
                    response = client.post(reverse("shop:create_checkout_session"))
                    self.assertEqual(response.status_code, 302)
                    prices = sorted(
                        (line["price_data"]["unit_amount"], line["quantity"])
                        for line in create_session.call_args.kwargs["line_items"]
                    )
                    self.assertEqual(prices, [(350, 1), (900, 1), (1250, 2)])

    def test_invalid_variant_and_quantity_do_not_mutate_carts(self):
        for user in (None, self.user):
            for data in (
                {},
                {"variant_id": "abc"},
                {"variant_id": self.variant.pk, "quantity": "0"},
                {"variant_id": self.variant.pk, "quantity": "-1"},
                {"variant_id": self.variant.pk, "quantity": "1.5"},
                {"variant_id": self.variant.pk, "quantity": "999999999"},
                {"variant_id": self.variant.pk, "quantity": "not-a-number"},
            ):
                with self.subTest(user=user, data=data):
                    client = Client()
                    if user:
                        client.force_login(user)
                    response = self.add(client, self.product, **data)
                    self.assertEqual(response.status_code, 302)
                    self.assertTrue(list(response.wsgi_request._messages))
                    self.assertEqual(self.cart_items(client), [])
            client = Client()
            if user:
                client.force_login(user)
            response = self.add(client, self.plain, variant_id=self.variant.pk)
            self.assertTrue(list(response.wsgi_request._messages))
            self.assertEqual(self.cart_items(client), [])

    def test_update_rejects_bad_quantities_and_stock_overflow(self):
        for user in (None, self.user):
            client = Client()
            if user:
                client.force_login(user)
            self.add(client, self.product, variant_id=self.variant.pk)
            item_id = self.cart_items(client)[0]["id"]
            for quantity in ("", "abc", "-1", "0", "1.5", "4", "999999999"):
                with self.subTest(user=user, quantity=quantity):
                    response = client.post(
                        reverse("shop:update_cart_item", args=[item_id]), {"quantity": quantity}
                    )
                    self.assertEqual(response.status_code, 302)
                    self.assertTrue(list(response.wsgi_request._messages))
                    self.assertEqual(self.cart_items(client)[0]["quantity"], 1)
            client.post(reverse("shop:update_cart_item", args=[item_id]), {"quantity": "3"})
            self.assertEqual(self.cart_items(client)[0]["quantity"], 3)
            client.post(reverse("shop:remove_from_cart", args=[item_id]))
            self.assertEqual(self.cart_items(client), [])

    def test_checkout_revalidates_availability_and_stock(self):
        for user in (None, self.user):
            for state in ("product-retired", "variant-deleted", "stock-reduced"):
                with self.subTest(user=user, state=state):
                    client = Client()
                    if user:
                        client.force_login(user)
                    variant = ProductVariant.objects.create(
                        product=self.product, name=f"{user}-{state}", stock=3
                    )
                    self.add(client, self.product, variant_id=variant.pk, quantity="2")
                    if state == "product-retired":
                        Product.objects.filter(pk=self.product.pk).update(is_active=False)
                    elif state == "variant-deleted":
                        variant.delete()
                    else:
                        ProductVariant.objects.filter(pk=variant.pk).update(stock=1)
                    with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
                         patch("shop.views.stripe.checkout.Session.create") as create_session:
                        response = client.post(reverse("shop:create_checkout_session"), follow=True)
                        self.assertContains(response, "available")
                        create_session.assert_not_called()
                    Product.objects.filter(pk=self.product.pk).update(is_active=True)
                    if user:
                        Cart.objects.filter(user=user).delete()
                    ProductVariant.objects.filter(pk=variant.pk).delete()

    def test_guest_legacy_prices_are_not_trusted(self):
        session = self.client.session
        session["cart"] = {
            str(self.plain.pk): {"title": "Tampered", "price": "0.01", "quantity": 2}
        }
        session.save()
        response = self.client.get(reverse("shop:cart"))
        self.assertContains(response, "6.50")
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.create") as create_session:
            create_session.return_value.url = "https://checkout.example.test/"
            create_session.return_value.id = "cs_test_checkout"
            self.client.post(reverse("shop:create_checkout_session"))
            line = create_session.call_args.kwargs["line_items"][0]
            self.assertEqual(line["price_data"]["unit_amount"], 325)
            self.assertEqual(line["price_data"]["product_data"]["name"], self.plain.title)

    def test_user_cannot_modify_another_users_cart_item(self):
        cart = Cart.objects.create(user=self.other_user)
        item = CartItem.objects.create(cart=cart, product=self.plain, quantity=1)
        self.client.force_login(self.user)
        for name in ("shop:update_cart_item", "shop:remove_from_cart"):
            self.assertEqual(
                self.client.post(reverse(name, args=[item.pk]), {"quantity": 2}).status_code,
                404,
            )
        item.refresh_from_db()
        self.assertEqual(item.quantity, 1)

    def test_removed_variant_cannot_become_base_product_in_database_cart(self):
        only = ProductVariant.objects.create(
            product=self.plain, name="Only option", stock=2
        )
        cart = Cart.objects.create(user=self.user)
        item = CartItem.objects.create(cart=cart, product=self.plain, variant=only)
        only.delete()
        item.refresh_from_db()
        self.assertIsNone(item.variant_id)
        self.client.force_login(self.user)
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.create") as create_session:
            create_session.return_value.url = "https://checkout.example.test/"
            create_session.return_value.id = "cs_test_checkout"
            response = self.client.post(reverse("shop:create_checkout_session"))
            create_session.assert_not_called()
            self.assertContains(self.client.get(response.url), "no longer available")
        self.assertTrue(CartItem.objects.filter(pk=item.pk).exists())

    def test_duplicate_database_lines_cannot_exceed_combined_stock(self):
        cart = Cart.objects.create(user=self.user)
        for _ in range(2):
            CartItem.objects.create(cart=cart, product=self.plain, quantity=2)
        self.client.force_login(self.user)
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.create") as create_session:
            response = self.client.post(reverse("shop:create_checkout_session"), follow=True)
            self.assertContains(response, "not available in stock")
            create_session.assert_not_called()

    def test_updating_duplicate_lines_cannot_still_exceed_combined_stock(self):
        cart = Cart.objects.create(user=self.user)
        first = CartItem.objects.create(cart=cart, product=self.plain, quantity=2)
        CartItem.objects.create(cart=cart, product=self.plain, quantity=2)
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("shop:update_cart_item", args=[first.pk]), {"quantity": 1}
        )
        self.assertIn("stock", " ".join(str(m) for m in response.wsgi_request._messages))
        first.refresh_from_db()
        self.assertEqual(first.quantity, 2)

    def test_mismatched_and_malformed_guest_entries_are_blocked(self):
        for key, quantity in (
            (f"{self.plain.pk}-{self.variant.pk}", 1),
            (str(self.plain.pk), "-2"),
            (str(self.plain.pk), "999999999999999999999999"),
        ):
            with self.subTest(key=key, quantity=quantity):
                session = self.client.session
                session["cart"] = {key: {"quantity": quantity}}
                session.save()
                with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
                     patch("shop.views.stripe.checkout.Session.create") as create_session:
                    response = self.client.post(reverse("shop:create_checkout_session"), follow=True)
                    self.assertContains(response, "invalid quantity")
                    create_session.assert_not_called()

    def test_cart_and_checkout_use_current_prices_not_old_session_prices(self):
        self.add(self.client, self.product, variant_id=self.variant.pk)
        Product.objects.filter(pk=self.product.pk).update(price="15.00")
        ProductVariant.objects.filter(pk=self.variant.pk).update(price_adjust="3.00")
        self.assertContains(self.client.get(reverse("shop:cart")), "18.00")
        with patch("shop.views.settings.STRIPE_SECRET_KEY", "test-key"), \
             patch("shop.views.stripe.checkout.Session.create") as create_session:
            create_session.return_value.url = "https://checkout.example.test/"
            create_session.return_value.id = "cs_test_checkout"
            self.client.post(reverse("shop:create_checkout_session"))
            self.assertEqual(create_session.call_args.kwargs["line_items"][0]["price_data"]["unit_amount"], 1800)

    def test_csrf_protected_guest_can_add_and_remove(self):
        client = Client(enforce_csrf_checks=True)
        client.get(reverse("shop:product_detail", args=[self.plain.slug]))
        token = client.cookies["csrftoken"].value
        response = client.post(
            reverse("shop:add_to_cart", args=[self.plain.pk]), HTTP_X_CSRFTOKEN=token
        )
        self.assertEqual(response.status_code, 302)
        item = self.cart_items(client)[0]
        response = client.post(
            reverse("shop:remove_from_cart", args=[item["id"]]), HTTP_X_CSRFTOKEN=token
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.cart_items(client), [])

    def test_existing_cart_survives_variant_migration(self):
        script = """
import sys
from pathlib import Path
from django.conf import settings
settings.DATABASES["default"]["NAME"] = str(Path(sys.argv[1]) / "upgrade.sqlite3")
settings.MEDIA_ROOT = Path(sys.argv[1]) / "media"
import django
django.setup()
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
before = [("shop", "0022_product_is_active_alter_orderitem_product")]
executor = MigrationExecutor(connection)
executor.migrate(before)
apps = executor.loader.project_state(before).apps
user = apps.get_model("auth", "User").objects.create(username="cart-migration")
category = apps.get_model("shop", "Category").objects.create(name="Cart migration")
product = apps.get_model("shop", "Product").objects.create(
    title="Cart migration", slug="cart-migration", category=category, price="5.00"
)
cart = apps.get_model("shop", "Cart").objects.create(user=user)
item = apps.get_model("shop", "CartItem").objects.create(cart=cart, product=product, quantity=2)
after = [("shop", "0023_cartitem_variant_cartitem_variant_selected_and_more")]
executor = MigrationExecutor(connection)
executor.migrate(after)
apps = executor.loader.project_state(after).apps
item = apps.get_model("shop", "CartItem").objects.get(pk=item.pk)
assert (item.cart_id, item.product_id, item.quantity, item.variant_id, item.variant_selected) == (
    cart.pk, product.pk, 2, None, False
)
"""
        with tempfile.TemporaryDirectory() as root:
            result = subprocess.run(
                [sys.executable, "-c", script, root],
                capture_output=True, text=True,
                env={**os.environ, "DJANGO_SETTINGS_MODULE": "config.test_settings"},
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_signed_webhook_get_cannot_clear_a_cart(self):
        cart = Cart.objects.create(user=self.user)
        item = CartItem.objects.create(cart=cart, product=self.plain)
        event = {
            "type": "checkout.session.completed",
            "data": {"object": {"id": "test-session", "metadata": {"user_id": self.user.pk}}},
        }
        with patch("shop.views.settings.STRIPE_WEBHOOK_SECRET", "test-secret"), \
             patch("shop.views.stripe.Webhook.construct_event", return_value=event), \
             patch("shop.views.stripe.checkout.Session.list_line_items", return_value={"data": []}):
            response = self.client.get(reverse("shop:stripe_webhook"))
        self.assertTrue(CartItem.objects.filter(pk=item.pk).exists())
        self.assertEqual(response.status_code, 405)
        self.assertFalse(Order.objects.filter(stripe_session_id="test-session").exists())

    def test_signed_webhook_post_remains_csrf_exempt(self):
        client = Client(enforce_csrf_checks=True)
        with patch("shop.views.settings.STRIPE_WEBHOOK_SECRET", "test-secret"), \
             patch("shop.views.stripe.Webhook.construct_event", return_value={"type": "ignored"}):
            response = client.post(reverse("shop:stripe_webhook"), data="{}", content_type="application/json")
        self.assertEqual(response.status_code, 200)