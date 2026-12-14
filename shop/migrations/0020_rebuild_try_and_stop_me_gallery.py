"""Data migration: restore the complete Try and Stop Me T-shirt gallery order."""
from pathlib import Path

from django.db import migrations

from shop.migration_media import set_canonical_image

def rebuild_gallery(apps, schema_editor):
    Product = apps.get_model("shop", "Product")
    ProductImage = apps.get_model("shop", "ProductImage")

    product = Product.objects.filter(slug="try-and-stop-me-t-shirt").first()
    if not product or ProductImage.objects.filter(product=product).exists():
        return

    repo_root = Path(__file__).resolve().parents[2]
    image_files = [
        "tryandstopme1.webp",
        "tryandstopme2.webp",
        "tryandstopme3.webp",
        "tryandstopme4.webp",
        "tryandstopme5.webp",
    ]

    for position, image_filename in enumerate(image_files):
        image_path = repo_root / "media" / "products" / image_filename
        if not image_path.exists():
            continue

        product_image = ProductImage(product=product, position=position)
        set_canonical_image(product_image, image_path)
        product_image.save()


class Migration(migrations.Migration):

    dependencies = [
        ("shop", "0019_add_try_and_stop_me_second_image"),
    ]

    operations = [
        migrations.RunPython(rebuild_gallery, migrations.RunPython.noop),
    ]