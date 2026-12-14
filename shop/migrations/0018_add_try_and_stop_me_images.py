"""Data migration: add the available Try and Stop Me T-shirt images."""
from pathlib import Path

from django.db import migrations

from shop.migration_media import set_canonical_image

def add_try_and_stop_me_images(apps, schema_editor):
    Product = apps.get_model("shop", "Product")
    ProductImage = apps.get_model("shop", "ProductImage")

    product = Product.objects.filter(slug="try-and-stop-me-t-shirt").first()
    if not product:
        return

    product.description = (
        "Oh believe me, they’ll try.\n\n"
        "This cheeky Cheshire cat tshirt is for anyone who refuses to be "
        "derailed! Grin through the chaos and give those haters absolutely "
        "nothing to work with...because they really do hate to see us smilin’ "
        "and shinin’."
    )
    product.save()

    if ProductImage.objects.filter(product=product).exists():
        return

    repo_root = Path(__file__).resolve().parents[2]
    image_files = [
        "tryandstopme1.webp",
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
        ("shop", "0017_add_nature_vs_machine_fourth_image"),
    ]

    operations = [
        migrations.RunPython(
            add_try_and_stop_me_images,
            migrations.RunPython.noop,
        ),
    ]