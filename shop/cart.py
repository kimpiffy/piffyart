import re
import logging
from collections import Counter
from decimal import Decimal
from uuid import uuid4

from django.db import transaction
from django.conf import settings
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.utils import timezone

from .models import CartItem, CheckoutCartSnapshot, Order, Product, ProductVariant


MAX_QUANTITY = 2147483647
MAX_ID = 9223372036854775807
logger = logging.getLogger(__name__)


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
             item.variant_selected or item.variant_id is not None, item.quantity,
             item.removed_quantity)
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
                yield key, product, variant, len(parts) == 2, quantity, 0

        entries = guest_entries()

    for key, product, variant, selected, raw_quantity, removed_quantity in entries:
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
            "removed_quantity": removed_quantity,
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


def checkout_cart_lines(request, items):
    lines = []
    guest_cart = request.session.get("cart", {}) if not request.user.is_authenticated else None
    for item in items:
        line = {
            "id": item["id"],
            "product": item["product"].pk,
            "variant": item["variant"].pk if item["variant"] else None,
            "quantity": item["quantity"],
            "removed": item["removed_quantity"],
            "title": item["product"].title,
            "variant_description": item["variant"].name if item["variant"] else None,
            "unit_amount": int(item["unit_price"] * 100),
        }
        if guest_cart is not None:
            data = guest_cart[item["id"]]
            if not isinstance(data.get("token"), str) or not data["token"] or (
                type(data.get("removed")) is not int or data["removed"] < 0
            ):
                data["token"] = uuid4().hex
                data["removed"] = 0
            data["quantity"] = item["quantity"]
            line["token"] = data["token"]
            line["removed"] = data["removed"]
        lines.append(line)
    if guest_cart is not None:
        request.session["cart"] = guest_cart
    return lines


def clear_purchased_cart(request, session_id, order):
    user_id = request.user.pk if request.user.is_authenticated else None
    clear_cart_snapshot(session_id, order, user_id, request.session if user_id is None else None)


def clear_stored_guest_cart(session_id, order, session_key):
    if settings.SESSION_ENGINE != "django.contrib.sessions.backends.db":
        logger.warning("Guest cart will be reconciled on the browser's next visit")
        return
    with transaction.atomic():
        snapshot = CheckoutCartSnapshot.objects.select_for_update().filter(
            stripe_session_id=session_id, user__isnull=True,
            guest_session_key=session_key, order_id=order.pk,
        ).first()
        if not snapshot:
            logger.warning("Guest cart ownership could not be verified")
            return
        session_record = Session.objects.select_for_update().filter(
            session_key=session_key, expire_date__gt=timezone.now()
        ).first()
        if not session_record:
            logger.warning("Guest checkout session is unavailable for cart reconciliation")
            return
        clear_cart_snapshot(session_id, order, None, SessionStore(session_key=session_key))


def clear_cart_snapshot(session_id, order, user_id, session=None):
    with transaction.atomic():
        snapshot = CheckoutCartSnapshot.objects.select_for_update().filter(
            stripe_session_id=session_id, user_id=user_id
        ).first()
        if not snapshot or (user_id is not None and snapshot.cleared):
            return
        if snapshot.order_id is not None and snapshot.order_id != order.pk:
            logger.warning("Checkout order does not match the persisted association")
            return
        order = Order.objects.select_for_update().filter(
            pk=order.pk, stripe_session_id=session_id,
            status__in=["paid", "shipped", "delivered"],
        ).first()
        if not order:
            return
        if user_id is not None and order.user_id != user_id:
            logger.warning("Checkout order owner does not match cart owner")
            return
        expected = Counter()
        for line in snapshot.lines:
            expected[line["product"]] += line["quantity"]
        persisted = Counter()
        for item in order.items.all():
            persisted[item.source_product_id or item.product_id] += item.quantity
        if expected != persisted:
            logger.warning("Checkout order items are not yet fully persisted")
            return

        if user_id is None:
            if snapshot.lines and all(
                "transfer_user_id" in line and "transfer_item_id" in line
                for line in snapshot.lines
            ):
                records = []
                for line in snapshot.lines:
                    if line["transfer_item_id"] is None:
                        continue
                    item = CartItem.objects.select_for_update().filter(
                        pk=line["transfer_item_id"], cart__user_id=line["transfer_user_id"],
                        product_id=line["product"], variant_id=line["variant"],
                        variant_selected=line["variant"] is not None,
                    ).first()
                    if not item:
                        continue
                    if item.removed_quantity < line["removed"]:
                        logger.warning("Cannot clear an invalid transferred guest cart line")
                        return
                    records.append((line, item))
                for line, item in records:
                    available = max(0, line["quantity"] - (item.removed_quantity - line["removed"]))
                    amount = min(item.quantity, available)
                    if amount == item.quantity:
                        item.delete()
                    elif amount:
                        item.quantity -= amount
                        item.removed_quantity += amount
                        item.save(update_fields=["quantity", "removed_quantity"])
                snapshot.cleared = True
                snapshot.save(update_fields=["cleared"])
                return
            if session is None:
                logger.warning("Cannot clear a guest cart without its browser session")
                return
            cart = session.get("cart", {})
            if not isinstance(cart, dict):
                logger.warning("Cannot clear an invalid guest cart")
                return
            cleared = session.get("cleared_checkout_snapshots", [])
            if not isinstance(cleared, list):
                logger.warning("Cannot clear a cart with invalid checkout history")
                return
            if snapshot.pk in cleared:
                return
            if any(not isinstance(line.get("token"), str) or not line["token"] for line in snapshot.lines):
                logger.warning("Cannot clear a cart without guest ownership tokens")
                return
            for line in snapshot.lines:
                data = cart.get(line["id"])
                if not isinstance(data, dict) or data.get("token") != line["token"]:
                    continue
                quantity = positive_integer(data.get("quantity"), MAX_QUANTITY)
                removed = data.get("removed")
                if quantity is None or type(removed) is not int or removed < line["removed"]:
                    logger.warning("Cannot clear an invalid guest cart line")
                    return
            for line in snapshot.lines:
                data = cart.get(line["id"])
                if not isinstance(data, dict) or data.get("token") != line["token"]:
                    continue
                quantity = positive_integer(data["quantity"], MAX_QUANTITY)
                available = max(0, line["quantity"] - (data["removed"] - line["removed"]))
                amount = min(quantity, available)
                if amount == quantity:
                    del cart[line["id"]]
                else:
                    data["quantity"] = quantity - amount
                    data["removed"] += amount
            session["cart"] = cart
            session["cleared_checkout_snapshots"] = cleared + [snapshot.pk]
            session.save()
        else:
            records = []
            for line in sorted(snapshot.lines, key=lambda value: int(value["id"])):
                item = CartItem.objects.select_for_update().filter(
                    pk=line["id"], cart__user_id=user_id, product_id=line["product"],
                    variant_id=line["variant"], variant_selected=line["variant"] is not None,
                ).first()
                if not item:
                    continue
                if item.removed_quantity < line["removed"]:
                    logger.warning("Cannot clear an invalid authenticated cart line")
                    return
                records.append((line, item))
            for line, item in records:
                available = max(0, line["quantity"] - (item.removed_quantity - line["removed"]))
                amount = min(item.quantity, available)
                if amount == item.quantity:
                    item.delete()
                elif amount:
                    item.quantity -= amount
                    item.removed_quantity += amount
                    item.save(update_fields=["quantity", "removed_quantity"])
        snapshot.cleared = True
        snapshot.save(update_fields=["cleared"])
