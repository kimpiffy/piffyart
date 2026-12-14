"""Data migration: add Tune In Hoodie product images."""
from pathlib import Path

from django.db import migrations

from shop.migration_media import set_canonical_image

def add_tune_in_hoodie_images(apps, schema_editor):
    Product = apps.get_model("shop", "Product")
    ProductImage = apps.get_model("shop", "ProductImage")

    product = Product.objects.filter(slug="tune-in-hoodie").first()
    if not product or ProductImage.objects.filter(product=product).exists():
        return

    repo_root = Path(__file__).resolve().parents[2]
    image_files = [
        "tuneinhoodie1.webp",
        "tuneinhoodie2.webp",
        "tuneinhoodie3.webp",
        "tuneinhoodie4.webp",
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
        ("shop", "0020_rebuild_try_and_stop_me_gallery"),
    ]

    operations = [
        migrations.RunPython(
            add_tune_in_hoodie_images,
            migrations.RunPython.noop,
        ),
    ]