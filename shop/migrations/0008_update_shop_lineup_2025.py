"""Data migration: replace placeholder dev catalogue with the real 2025 product lineup.

The image manifest is fixed so fresh migrations do not discover or copy
generated files from the local media directory.
"""
import json
from pathlib import Path

from django.db import migrations
from django.utils.text import slugify

from shop.migration_media import set_canonical_image

GALLERY_FILES = {
    "tune-in-hoodie": ("tuneinhoodie1.webp", "tuneinhoodie2.webp", "tuneinhoodie3.webp", "tuneinhoodie4.webp"),
    "try-and-stop-me-t-shirt": ("tryandstopme1.webp", "tryandstopme2.webp", "tryandstopme3.webp", "tryandstopme4.webp", "tryandstopme5.webp"),
    "nature-vs-machine-diptych": ("naturevsmachine1.webp", "naturevsmachine2.webp", "naturevsmachine3.webp", "naturevsmachine4.webp"),
    "manifesto-zine": ("manifestozine11.webp", "manifestozine22.webp", "manifestozine33.webp", "manifestozine44.webp", "manifestozine55.webp"),
    "polycephalic-postcard": ("polycephalicpostcard1.webp", "polycephalicpostcard2.webp", "polycephalicpostcard3.webp", "polycephalicpostcard4.webp", "polycephalicpostcard5.webp"),
    "goldberry-a4-print": ("goldberrya4print1.webp", "goldberrya4print2.webp", "goldberrya4print3.webp"),
    "mudra-mandala-square-postcard": ("mudramandalasquarepostcard1.webp", "mudramandalasquarepostcard2.webp", "mudramandalasquarepostcard3.webp"),
    "tantra-mandala-square-postcard": ("tantramandalasquarepostcard1.webp", "tantramandalasquarepostcard2.webp", "tantramandalasquarepostcard3.webp"),
    "dragon-a3-print": ("dragona3print1.webp", "dragona3print2.webp", "dragona3print3.webp"),
    "heads-sticker-pack": ("headsstickerpack1.png", "headsstickerpack2.png", "headsstickerpack3.png", "headsstickerpack4.png", "headsstickerpack5.png", "headsstickerpack6.png"),
    "absolute-creatures-sticker-pack": ("absolutecreaturesstickerpack1.png", "absolutecreaturesstickerpack2.png", "absolutecreaturesstickerpack3.png", "absolutecreaturesstickerpack4.png", "absolutecreaturesstickerpack5.png", "absolutecreaturesstickerpack6.png"),
    "mandala-sticker-pack": ("mandalastickerpack1.webp", "mandalastickerpack2.webp", "mandalastickerpack3.webp", "mandalastickerpack4.webp", "mandalastickerpack5.webp", "mandalastickerpack6.webp"),
    "grumpy-green-man-sticker": ("grumpygreenmansticker1.webp", "grumpygreenmansticker2.webp"),
}

# Slugs of the old dummy/placeholder dev fixture products being retired.
OLD_PLACEHOLDER_SLUGS = [
    "harbour-light-study",
    "moss-window",
    "tidal-echoes",
    "cinder-bloom",
    "stone-and-salt",
    "field-notes-no-4",
    "river-room",
    "wren-arch",
    "soft-horizon",
    "glass-meadow",
    "evening-quarry",
    "dune-mark",
    "night-garden-fold",
    "salt-line",
    "signal-bloom",
    "liminal-study",
]


def load_lineup(apps, schema_editor):
    Category = apps.get_model("shop", "Category")
    Product = apps.get_model("shop", "Product")
    ProductImage = apps.get_model("shop", "ProductImage")

    shop_dir = Path(__file__).resolve().parents[1]
    project_root = shop_dir.parent
    seed_file = shop_dir / "seed_data" / "shop_products.json"
    placeholder_source = shop_dir / "seed_data" / "placeholder-product.svg"

    def resolve_image_source(image_value):
        if not image_value:
            return placeholder_source

        candidate = Path(image_value)
        if candidate.is_absolute():
            return candidate if candidate.exists() else placeholder_source

        candidate_str = str(candidate)
        options = [
            project_root / candidate,
            project_root / "static" / candidate.relative_to("static") if candidate_str.startswith("static/") else None,
            project_root / candidate_str.lstrip("/"),
        ]
        for option in options:
            if option is not None and option.exists():
                return option
        return placeholder_source

    if not seed_file.exists():
        return

    # Preserve products referenced by orders until the retirement migration runs.
    Product.objects.filter(
        slug__in=OLD_PLACEHOLDER_SLUGS, orderitem__isnull=True
    ).delete()

    with seed_file.open("r", encoding="utf-8") as fh:
        items = json.load(fh)

    for item in items:
        slug = (item.get("slug") or slugify(item["title"])).strip()
        category_name = item.get("category") or "Uncategorized"
        category, _ = Category.objects.get_or_create(
            name=category_name,
            defaults={"slug": slugify(category_name), "description": ""},
        )

        product, _ = Product.objects.update_or_create(
            slug=slug,
            defaults={
                "title": item["title"],
                "category": category,
                "description": item.get("description", ""),
                "price": item["price"],
                "stock": item.get("stock", 1),
                "featured": bool(item.get("featured", False)),
            },
        )

        if ProductImage.objects.filter(product=product).exclude(
            image__icontains="placeholder-product"
        ).exists():
            continue

        gallery_paths = [
            project_root / "media" / "products" / name
            for name in GALLERY_FILES.get(slug, ())
            if (project_root / "media" / "products" / name).is_file()
        ]
        if gallery_paths:
            ProductImage.objects.filter(product=product).delete()
            for position, image_path in enumerate(gallery_paths):
                product_image = ProductImage(product=product, position=position)
                set_canonical_image(product_image, image_path)
                product_image.save()
            continue

        image_source = resolve_image_source(item.get("image"))
        if not image_source.exists():
            continue

        placeholder_images = ProductImage.objects.filter(
            product=product,
            image__icontains="placeholder-product",
        )
        if placeholder_images.exists():
            placeholder_images.delete()

        primary_image = ProductImage.objects.filter(product=product).order_by(
            "position"
        ).first()
        if primary_image is None:
            primary_image = ProductImage(product=product, position=0)
        set_canonical_image(primary_image, image_source)
        primary_image.position = 0
        primary_image.save()


class Migration(migrations.Migration):

    dependencies = [
        ("shop", "0007_product_category"),
    ]

    operations = [
        migrations.RunPython(load_lineup, migrations.RunPython.noop),
    ]
