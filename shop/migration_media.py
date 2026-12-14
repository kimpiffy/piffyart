"""Stable storage helper used by historical product-image migrations."""
from django.core.files import File


def set_canonical_image(product_image, image_path):
    image = product_image.image
    name = image.field.generate_filename(product_image, image_path.name)
    if not image.storage.exists(name):
        with image_path.open("rb") as source:
            name = image.storage.save(
                name, File(source), max_length=image.field.max_length
            )
    image.name = name
