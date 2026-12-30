import logging
from collections import Counter
from datetime import timedelta
from uuid import uuid4

import stripe
from django.db import transaction
from django.db.models import F
from django.urls import reverse
from django.utils import timezone

from config import settings
from .cart import checkout_cart_lines, item_error
from .delivery import calculate_delivery
from .models import CartItem, CheckoutCartSnapshot, Product, ProductVariant, StockReservationLine


logger = logging.getLogger(__name__)


class ReservationUnavailable(Exception):
    pass


def reserve_checkout(request, items):
    key = uuid4().hex
    with transaction.atomic():
        product_ids = sorted({item["product"].pk for item in items})
        variant_ids = sorted({item["variant"].pk for item in items if item["variant"]})
        products = {
            product.pk: product for product in
            Product.objects.select_for_update().filter(pk__in=product_ids).order_by("pk")
        }
        variants = {
            variant.pk: variant for variant in
            ProductVariant.objects.select_for_update().filter(pk__in=variant_ids).order_by("pk")
        }
        if request.user.is_authenticated:
            records = {
                str(record.pk): record for record in
                CartItem.objects.select_for_update().filter(
                    cart__user=request.user, pk__in=[item["id"] for item in items]
                ).order_by("pk")
            }
        totals = Counter()
        for item in items:
            product = products.get(item["product"].pk)
            variant = variants.get(item["variant"].pk) if item["variant"] else None
            if variant and product and variant.product_id == product.pk:
                variant.product = product
            if request.user.is_authenticated:
                record = records.get(item["id"])
                if (
                    not record or record.quantity != item["quantity"]
                    or record.removed_quantity != item["removed_quantity"]
                    or record.product_id != item["product"].pk
                    or record.variant_id != (variant.pk if variant else None)
                ):
                    raise ReservationUnavailable("Your cart changed. Please review it and try again.")
            if item_error(product, variant, item["variant"] is not None, item["quantity"]):
                raise ReservationUnavailable("An item is no longer available. Please review your cart.")
            item["product"] = product
            item["variant"] = variant
            item["unit_price"] = variant.final_price if variant else product.price
            totals[(product.pk, variant.pk if variant else None)] += item["quantity"]

        if sum(item["unit_price"] * item["quantity"] for item in items) <= 0:
            raise ReservationUnavailable("A zero-total order cannot be paid online. Please contact the studio.")

        for (product_id, variant_id), quantity in sorted(totals.items()):
            model = ProductVariant if variant_id else Product
            pk = variant_id or product_id
            if not model.objects.filter(pk=pk, stock__gte=quantity).update(stock=F("stock") - quantity):
                raise ReservationUnavailable("The requested quantity is no longer available.")

        try:
            delivery_amount = calculate_delivery(items)
        except ValueError as exc:
            logger.error("Invalid delivery configuration: %s", exc)
            raise ReservationUnavailable("Delivery is unavailable for an item. Please contact the studio.") from exc

        lines = checkout_cart_lines(request, items)
        line_items = []
        for item in items:
            product_data = {"name": item["product"].title}
            if item["variant"]:
                product_data["description"] = item["variant"].name
            line_items.append({
                "price_data": {
                    "currency": "gbp", "product_data": product_data,
                    "unit_amount": int(item["unit_price"] * 100),
                },
                "quantity": item["quantity"],
            })
        line_items.append({
            "price_data": {
                "currency": "gbp",
                "product_data": {"name": "Royal Mail Tracked 48 delivery"},
                "unit_amount": delivery_amount,
            },
            "quantity": 1,
        })
        created_at = timezone.now()
        payload = {
            "payment_method_types": ["card"], "mode": "payment",
            "line_items": line_items,
            "customer_email": request.user.email if request.user.is_authenticated else None,
            "billing_address_collection": "required",
            "shipping_address_collection": {"allowed_countries": ["GB"]},
            "metadata": {"user_id": str(request.user.pk)} if request.user.is_authenticated else {},
            "client_reference_id": key,
            "expires_at": int((created_at + timedelta(minutes=31)).timestamp()),
            "success_url": request.build_absolute_uri(reverse("shop:success")) + "?session_id={CHECKOUT_SESSION_ID}",
            "cancel_url": request.build_absolute_uri(reverse("shop:cancel")),
        }
        snapshot = CheckoutCartSnapshot.objects.create(
            stripe_session_id=f"pending_{key}",
            user=request.user if request.user.is_authenticated else None,
            lines=lines, reservation_key=key, reservation_status="creating",
            stripe_request=payload, reservation_created_at=created_at,
            delivery_amount=delivery_amount,
            guest_session_key=request.session.session_key if not request.user.is_authenticated else None,
        )
        for (product_id, variant_id), quantity in sorted(totals.items()):
            StockReservationLine.objects.create(
                snapshot=snapshot, product_id=product_id,
                variant_id=variant_id, quantity=quantity,
            )
    return snapshot


def create_provider_session(snapshot):
    if not snapshot.reservation_created_at or timezone.now() >= snapshot.reservation_created_at + timedelta(hours=20):
        raise ReservationUnavailable("The creation request requires manual Stripe review.")
    session = stripe.checkout.Session.create(
        **snapshot.stripe_request, idempotency_key=snapshot.reservation_key,
        api_key=settings.STRIPE_SECRET_KEY,
    )
    with transaction.atomic():
        current = CheckoutCartSnapshot.objects.select_for_update().get(pk=snapshot.pk)
        if current.stripe_session_id not in (f"pending_{snapshot.reservation_key}", session.id):
            raise ReservationUnavailable("The reservation is linked to a different Stripe session.")
        current.stripe_session_id = session.id
        if current.reservation_status == "creating":
            current.reservation_status = "open"
        current.save(update_fields=["stripe_session_id", "reservation_status"])
    return session


def release_reservation(snapshot):
    lines = list(snapshot.stock_lines.order_by("product_id", "variant_id", "pk"))
    product_ids = sorted({line.product_id for line in lines})
    variant_ids = sorted({line.variant_id for line in lines if line.variant_id})
    list(Product.objects.select_for_update().filter(pk__in=product_ids).order_by("pk"))
    list(ProductVariant.objects.select_for_update().filter(pk__in=variant_ids).order_by("pk"))
    for line in lines:
        model = ProductVariant if line.variant_id else Product
        model.objects.filter(pk=line.variant_id or line.product_id).update(stock=F("stock") + line.quantity)
    snapshot.stock_lines.all().delete()
    snapshot.reservation_status = "released"
    snapshot.guest_session_key = None
    snapshot.save(update_fields=["reservation_status", "guest_session_key"])
