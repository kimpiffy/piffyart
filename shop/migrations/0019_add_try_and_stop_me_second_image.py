"""Data migration: add the second Try and Stop Me T-shirt image."""
from pathlib import Path

from django.db import migrations
from django.db.models import Q

from shop.migration_media import set_canonical_image

def add_second_image(apps, schema_editor):
    Product = apps.get_model("shop", "Product")
    ProductImage = apps.get_model("shop", "ProductImage")

    product = Product.objects.filter(slug="try-and-stop-me-t-shirt").first()
    image_path = (
        Path(__file__).resolve().parents[2]
        / "media"
        / "products"
        / "tryandstopme2.webp"
    )
    if not product or not image_path.exists():
        return
    if ProductImage.objects.filter(
        Q(image__endswith="/tryandstopme2.webp")
        | Q(image__endswith="/tryandstopme2"),
        product=product,
    ).exists():
        return

    for product_image in ProductImage.objects.filter(
        product=product, position__gte=1
    ).order_by("-position"):
        product_image.position += 1
        product_image.save(update_fields=["position"])

    product_image = ProductImage(product=product, position=1)
    set_canonical_image(product_image, image_path)
    product_image.save()


class Migration(migrations.Migration):

    dependencies = [
        ("shop", "0018_add_try_and_stop_me_images"),
    ]

    operations = [
        migrations.RunPython(add_second_image, migrations.RunPython.noop),
    ]