import re
from decimal import Decimal

from .models import CartItem, Product, ProductVariant


MAX_QUANTITY = 2147483647
MAX_ID = 9223372036854775807


def positive_integer(value, maximum):
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        return None
    text = str(value)
    if len(text) > 19 or not re.fullmatch(r"[0-9]+", text):
        return None
    number = int(text)
    return number if 0 < number <= maximum else None


def item_error(product, variant, variant_selected, quantity):
    if not product or not product.is_active:
        return "This product is no longer available. Please remove it."
    if variant_selected and not variant:
        return "This variant is no longer available. Please remove it."
    if variant and variant.product_id != product.pk:
        return "This variant does not belong to this product. Please remove it."
    if not variant and product.variants.exists():
        return "Please remove this item and select a variant."
    if quantity is None:
        return "Enter a valid quantity of at least 1."
    if (variant.final_price if variant else product.price) < 0:
        return "This item's price is unavailable. Please remove it."
    if quantity > (variant.stock if variant else product.stock):
        return "The requested quantity is not available in stock."
    return ""


def cart_items(request):
    items = []
    if request.user.is_authenticated:
        records = CartItem.objects.filter(cart__user=request.user).select_related(
            "product", "variant"
        )
        entries = (
            (str(item.pk), item.product, item.variant,
             item.variant_selected or item.variant_id is not None, item.quantity)
            for item in records
        )
    else:
        cart = request.session.get("cart", {})
        if not isinstance(cart, dict):
            return [{
                "id": None, "title": "Cart", "quantity": "", "total_price": None,
                "error": "Cart data is invalid. Please contact the site owner.",
            }]

        def guest_entries():
            for key, data in cart.items():
                parts = key.split("-") if isinstance(key, str) else []
                product_id = positive_integer(parts[0], MAX_ID) if parts else None
                variant_id = positive_integer(parts[1], MAX_ID) if len(parts) == 2 else None
                valid_key = (
                    len(parts) in (1, 2) and product_id
                    and parts[0] == str(product_id)
                    and (len(parts) == 1 or (variant_id and parts[1] == str(variant_id)))
                )
                product = Product.objects.filter(pk=product_id).first() if valid_key else None
                variant = ProductVariant.objects.filter(pk=variant_id).first() if variant_id else None
                quantity = data.get("quantity") if isinstance(data, dict) else None
                yield key, product, variant, len(parts) == 2, quantity

        entries = guest_entries()

    for key, product, variant, selected, raw_quantity in entries:
        quantity = positive_integer(raw_quantity, MAX_QUANTITY)
        error = item_error(product, variant, selected, quantity)
        unit_price = variant.final_price if variant and product else (
            product.price if product else None
        )
        image = product.images.first() if product else None
        items.append({
            "id": key if isinstance(key, str) and "/" not in key else None,
            "product": product,
            "variant": variant,
            "title": product.title if product else "Unavailable product",
            "quantity": quantity if quantity is not None else raw_quantity,
            "total_price": unit_price * quantity if unit_price is not None and quantity else None,
            "image_url": image.image.url if image else None,
            "error": error,
            "unit_price": unit_price,
        })

    totals = {}
    for item in items:
        if not item["error"]:
            key = (item["product"].pk, item["variant"].pk if item["variant"] else None)
            totals[key] = totals.get(key, 0) + item["quantity"]
    for item in items:
        if not item["error"]:
            variant = item["variant"]
            key = (item["product"].pk, variant.pk if variant else None)
            if totals[key] > (variant.stock if variant else item["product"].stock):
                item["error"] = "The requested quantity is not available in stock."
    return items


def cart_total(items):
    return sum(
        (item["total_price"] for item in items if item["total_price"] is not None),
        Decimal("0.00"),
    )
