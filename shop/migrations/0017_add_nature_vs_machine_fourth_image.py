"""Data migration: add the fourth Nature vs Machine Diptych image."""
from pathlib import Path

from django.db import migrations
from django.db.models import Q

from shop.migration_media import set_canonical_image

def add_fourth_image(apps, schema_editor):
    Product = apps.get_model("shop", "Product")
    ProductImage = apps.get_model("shop", "ProductImage")

    product = Product.objects.filter(slug="nature-vs-machine-diptych").first()
    image_path = Path(__file__).resolve().parents[2] / "media" / "products" / "naturevsmachine4.webp"
    if not product or not image_path.exists():
        return
    if ProductImage.objects.filter(product=product, position=3).exists():
        return
    if ProductImage.objects.filter(
        Q(image__endswith="/naturevsmachine4.webp")
        | Q(image__endswith="/naturevsmachine4"),
        product=product,
    ).exists():
        return

    product_image = ProductImage(product=product, position=3)
    set_canonical_image(product_image, image_path)
    product_image.save()


class Migration(migrations.Migration):

    dependencies = [
        ("shop", "0016_add_nature_vs_machine_images"),
    ]

    operations = [
        migrations.RunPython(add_fourth_image, migrations.RunPython.noop),
    ]