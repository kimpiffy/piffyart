from collections import Counter


def calculate_delivery(items):
    if not items:
        return 0

    larger = Counter()
    for item in items:
        product = item["product"]
        kind = product.shipping_type
        if kind not in ("small", "tshirt", "a3", "hoodie"):
            raise ValueError(f"Unknown delivery classification for product {product.pk}")
        if type(product.shipping_units) is not int or product.shipping_units < 1:
            raise ValueError(f"Invalid delivery units for product {product.pk}")
        if kind != "small":
            larger[kind] += item["quantity"] * product.shipping_units

    if len(larger) > 1:
        return 550
    if larger.get("hoodie") or sum(larger.values()) > 1:
        return 450
    return 350
