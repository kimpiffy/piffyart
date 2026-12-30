import json
import logging
from decimal import Decimal

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse, HttpResponseBadRequest, Http404
from accounts.decorators import staff_required
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.db import IntegrityError, transaction
from django.db.models import Exists, OuterRef
from django.db.models.deletion import ProtectedError
from django.utils.html import strip_tags
import stripe

from config import settings
from pages.seo import build_seo, build_project_seo_title
from shop.cart import (
    MAX_ID, MAX_QUANTITY, cart_items, cart_total,
    clear_cart_snapshot, clear_purchased_cart, clear_stored_guest_cart, item_error, positive_integer,
)
from shop.forms import CategoryForm, ProductForm, VariantForm
from shop.delivery import calculate_delivery
from shop.order_email import send_order_confirmation
from shop.reservations import (
    ReservationUnavailable, create_provider_session, release_reservation, reserve_checkout,
)

from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache
from .models import ProductLike

from .models import (
    Product,
    ProductImage,
    Category,
    ProductVariant,
    Cart,
    CartItem,
    CheckoutCartSnapshot,
    Order,
    OrderItem,
)

logger = logging.getLogger(__name__)


# ===========================================================
# SESSION CART HELPERS (GUEST SUPPORT)
# ===========================================================

def save_session_cart(request, data):
    request.session["cart"] = data
    request.session.modified = True


def get_session_cart(request):
    return request.session.get("cart", {})


# ===========================================================
# PUBLIC SHOP VIEWS
# ===========================================================

def product_list(request):
    variants = ProductVariant.objects.filter(product_id=OuterRef("pk"))
    products = Product.objects.filter(is_active=True).annotate(
        has_variants=Exists(variants),
        has_stocked_variants=Exists(variants.filter(stock__gt=0)),
    ).order_by('-created_at')
    title = "Shop Artwork and Editions | Kim Piffy"
    description = (
        "Browse artworks, editions and available pieces by Kim Piffy."
    )
    return render(
        request,
        "shop/product_list.html",
        {
            "products": products,
            "seo": build_seo(
                request,
                title=title,
                description=description,
                og_title=title,
                og_description=description,
                twitter_title=title,
                twitter_description=description,
            ),
        },
    )


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    images = product.images.all()
    variants = list(product.variants.all())
    selected_variant = next(
        (variant for variant in variants if variant.stock > 0 and variant.final_price >= 0),
        None,
    )
    sold_out = all(variant.stock == 0 for variant in variants) if variants else product.stock == 0
    valid_prices = [variant.final_price for variant in variants if variant.final_price >= 0]
    sold_out_price = min(valid_prices) if variants and valid_prices else (
        product.price if not variants and product.price >= 0 else None
    )

    description = strip_tags(product.description or "Artwork by Kim Piffy")
    description = " ".join(description.split())[:240]
    title = build_project_seo_title(product.title, "Artwork")
    primary_image = images[0].image.url if images else None

    return render(request, "shop/product_detail.html", {
        "product": product,
        "images": images,
        "variants": variants,
        "selected_variant": selected_variant,
        "sold_out": sold_out,
        "sold_out_price": sold_out_price,
        "seo": build_seo(
            request,
            title=title,
            description=description,
            og_title=title,
            og_description=description,
            twitter_title=title,
            twitter_description=description,
            og_image=primary_image,
            twitter_image=primary_image,
        ),
    })


# ===========================================================
# ADD TO CART (GUEST + LOGGED-IN)
# ===========================================================

@require_POST
@transaction.atomic
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    variant_value = request.POST.get("variant_id", "")
    variant_id = positive_integer(variant_value, MAX_ID) if variant_value else None
    variant = ProductVariant.objects.filter(pk=variant_id, product=product).first() if variant_id else None
    quantity = positive_integer(request.POST.get("quantity", "1"), MAX_QUANTITY)
    if variant_value and not variant:
        error = "Please select a valid variant for this product."
    else:
        error = item_error(product, variant, bool(variant_value), quantity)
    existing = cart_items(request)
    matching = [
        item for item in existing
        if item.get("product") and item["product"].pk == product.pk
        and (item["variant"].pk if item["variant"] else None) == variant_id
    ]
    if not error and any(item["error"] for item in matching):
        error = "Please resolve the unavailable item in your cart first."
    if not error and sum(item["quantity"] for item in matching) + quantity > (
        variant.stock if variant else product.stock
    ):
        error = "The requested quantity is not available in stock."
    if error:
        messages.error(request, error)
        return redirect("shop:product_detail", slug=product.slug)

    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        item = CartItem.objects.select_for_update().filter(cart__user=request.user, product=product, variant=variant).first()
        if item:
            item.quantity += quantity
            item.save(update_fields=["quantity"])
        else:
            CartItem.objects.create(
                cart=cart, product=product, variant=variant,
                variant_selected=bool(variant), quantity=quantity,
            )
    else:
        cart = get_session_cart(request)
        if not isinstance(cart, dict):
            messages.error(request, "Cart data is invalid. Please contact the site owner.")
            return redirect("shop:cart")
        key = f"{product.pk}-{variant.pk}" if variant else str(product.pk)
        previous = positive_integer(cart[key].get("quantity"), MAX_QUANTITY) if key in cart else 0
        if key in cart:
            cart[key]["quantity"] = previous + quantity
        else:
            cart[key] = {"quantity": quantity}
        save_session_cart(request, cart)
    messages.success(request, f"{product.title} added to cart.")
    return redirect("shop:product_detail", slug=product.slug)


# ===========================================================
# SUCCESS / CANCEL
# ===========================================================

@never_cache
def success(request):
    session_id = request.GET.get("session_id")
    order = None

    if session_id and session_id in request.session.get("checkout_session_ids", []):
        if settings.STRIPE_SECRET_KEY:
            try:
                checkout = stripe.checkout.Session.retrieve(
                    session_id, api_key=settings.STRIPE_SECRET_KEY
                )
            except stripe.error.StripeError:
                logger.warning("Could not verify checkout payment with Stripe", exc_info=True)
            else:
                if checkout.payment_status == "paid":
                    orders = Order.objects.filter(
                        stripe_session_id=session_id,
                        status__in=["paid", "shipped", "delivered"],
                    ).prefetch_related("items__product")
                    snapshot = CheckoutCartSnapshot.objects.filter(
                        stripe_session_id=session_id
                    ).first()
                    if snapshot and snapshot.order_id:
                        order = orders.filter(
                            pk=snapshot.order_id, user_id=snapshot.user_id
                        ).first()
                    elif not snapshot or not snapshot.reservation_key:
                        matches = list(orders[:2])
                        if len(matches) == 1 and (
                            not snapshot or matches[0].user_id == snapshot.user_id
                        ):
                            order = matches[0]
                    if order:
                        clear_purchased_cart(request, session_id, order)
        else:
            logger.warning("Cannot verify checkout payment: Stripe is not configured")

    title = "Order Confirmation | Kim Piffy"
    response = render(
        request,
        "shop/success.html",
        {
            "order": order,
            "seo": build_seo(
                request,
                title=title,
                description="Order confirmation page.",
                robots="noindex, nofollow",
                og_title=title,
                og_description="Order confirmation page.",
                twitter_title=title,
                twitter_description="Order confirmation page.",
            ),
        },
    )
    response["Referrer-Policy"] = "no-referrer"
    return response


def cancel(request):
    title = "Payment Cancelled | Kim Piffy"
    return render(
        request,
        "shop/cancel.html",
        {
            "seo": build_seo(
                request,
                title=title,
                description="Payment cancellation page.",
                robots="noindex, nofollow",
                og_title=title,
                og_description="Payment cancellation page.",
                twitter_title=title,
                twitter_description="Payment cancellation page.",
            )
        },
    )


# ===========================================================
# CART VIEW (GUEST + LOGGED-IN)
# ===========================================================

def cart_view(request):
    items = cart_items(request)
    subtotal = cart_total(items)
    delivery = None
    delivery_error = ""
    if items and not any(item["error"] for item in items):
        try:
            delivery = Decimal(calculate_delivery(items)) / 100
        except ValueError as exc:
            logger.error("Invalid delivery configuration: %s", exc)
            delivery_error = "Delivery is unavailable for an item. Please contact the studio."
    return render(request, "shop/cart.html", {
        "items": items,
        "subtotal": subtotal,
        "delivery": delivery,
        "delivery_error": delivery_error,
        "total": subtotal + delivery if delivery is not None else None,
        "seo": build_seo(
            request,
            title="Cart | Kim Piffy",
            description="Shopping cart",
            robots="noindex, nofollow",
        ),
    })


# ===========================================================
# REMOVE FROM CART (GUEST + USER)
# ===========================================================

@require_POST
@transaction.atomic
def remove_from_cart(request, item_id):
    if request.user.is_authenticated:
        item = get_object_or_404(
            CartItem.objects.select_for_update(),
            pk=positive_integer(item_id, MAX_ID), cart__user=request.user
        )
        item.delete()
    else:
        cart = get_session_cart(request)
        if not isinstance(cart, dict) or item_id not in cart:
            raise Http404
        del cart[item_id]
        save_session_cart(request, cart)
    messages.success(request, "Item removed.")
    return redirect("shop:cart")


# ===========================================================
# UPDATE CART (GUEST + USER)
# ===========================================================

@require_POST
@transaction.atomic
def update_cart_item(request, item_id):
    if request.user.is_authenticated:
        record = get_object_or_404(
            CartItem.objects.select_for_update(),
            pk=positive_integer(item_id, MAX_ID), cart__user=request.user
        )
    else:
        cart = get_session_cart(request)
        if not isinstance(cart, dict) or item_id not in cart:
            raise Http404
        record = None
    items = cart_items(request)
    item = next((entry for entry in items if entry["id"] == item_id), None)
    if item is None:
        raise Http404
    quantity = positive_integer(request.POST.get("quantity"), MAX_QUANTITY)
    variant = item["variant"]
    selected = (record.variant_selected or record.variant_id is not None) if record else "-" in item_id
    error = item_error(item["product"], variant, selected, quantity)
    if not error:
        others = [
            other for other in items
            if other["id"] != item_id
            and other.get("product") and other["product"].pk == item["product"].pk
            and (other["variant"].pk if other["variant"] else None) == (variant.pk if variant else None)
        ]
        other_quantities = [positive_integer(other["quantity"], MAX_QUANTITY) for other in others]
        if any(value is None for value in other_quantities):
            error = "Please resolve the invalid quantity in your cart first."
        elif quantity + sum(value for value in other_quantities if value is not None) > (
            variant.stock if variant else item["product"].stock
        ):
            error = "The requested quantity is not available in stock."
    if error:
        messages.error(request, error)
        return redirect("shop:cart")
    if record:
        record.removed_quantity += max(0, record.quantity - quantity)
        record.quantity = quantity
        record.save(update_fields=["quantity", "removed_quantity"])
    else:
        data = cart[item_id]
        previous = positive_integer(data.get("quantity"), MAX_QUANTITY)
        if previous is None:
            cart[item_id] = {"quantity": quantity}
        else:
            if "token" in data:
                data["removed"] += max(0, previous - quantity)
            data["quantity"] = quantity
        save_session_cart(request, cart)
    messages.success(request, "Cart updated.")
    return redirect("shop:cart")


# ===========================================================
# STRIPE CHECKOUT SESSION (GUEST + USER)
# ===========================================================

@require_POST
def create_checkout_session(request):
    if not getattr(settings, "STRIPE_SECRET_KEY", None):
        messages.error(
            request,
            "Checkout is temporarily unavailable because Stripe is not configured. "
            "Please contact the site owner or try again later.",
        )
        return redirect("shop:cart")

    items = cart_items(request)
    if not items:
        messages.error(request, "Your cart is empty.")
        return redirect("shop:cart")
    if any(item["error"] for item in items):
        messages.error(request, "An item in your cart is no longer available or has an invalid quantity. Please review it before checkout.")
        return redirect("shop:cart")

    try:
        snapshot = reserve_checkout(request, items)
        session = create_provider_session(snapshot)
    except ReservationUnavailable as exc:
        logger.warning("Cannot start checkout: %s", exc)
        messages.error(request, str(exc))
        return redirect("shop:cart")
    except stripe.error.StripeError:
        logger.exception("Stripe checkout creation is uncertain; reservation retained for review")
        messages.error(request, "Checkout is temporarily unavailable. Please contact the studio.")
        return redirect("shop:cart")

    checkout_session_ids = request.session.get("checkout_session_ids", [])
    request.session["checkout_session_ids"] = (checkout_session_ids + [session.id])[-20:]

    return redirect(session.url)


# ===========================================================
# MANAGEMENT (ADMIN AREA)
# ===========================================================

def _save_product_form(form):
    try:
        with transaction.atomic():
            return form.save()
    except IntegrityError:
        if Product.objects.filter(slug=form.instance.slug).exclude(
            pk=form.instance.pk
        ).exists():
            form.add_error("title", ProductForm.SLUG_CONFLICT_MESSAGE)
            return None
        raise


@staff_required
def manage_products(request):
    categories = list(Category.objects.all())
    category_id = request.GET.get("category", "")
    selected_category = None
    if category_id:
        selected_category = next(
            (category for category in categories if str(category.pk) == category_id),
            None,
        )
        if selected_category is None:
            return HttpResponseBadRequest("Invalid category.")

    products = Product.objects.select_related("category").prefetch_related("images").order_by("-created_at")
    if selected_category:
        products = products.filter(category=selected_category)
    return render(
        request,
        "shop/manage/products_list.html",
        {"products": products, "categories": categories, "selected_category": selected_category}
    )


@staff_required
def add_product(request):
    if request.method == "POST":
        form = ProductForm(request.POST)
        if form.is_valid():
            product = _save_product_form(form)
            if product:
                messages.success(request, "Product created.")
                return redirect("shop:edit_product", pk=product.pk)
    else:
        form = ProductForm()

    return render(request, "shop/manage/product_form.html", {"form": form})


@staff_required
@transaction.atomic
def edit_product(request, pk):
    product = get_object_or_404(Product.objects.select_for_update(), pk=pk)

    if request.method == "POST":
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            if _save_product_form(form):
                messages.success(request, "Product updated.")
                if request.POST.get("save_product") == "exit":
                    return redirect("shop:manage_products")
                return redirect("shop:edit_product", pk=pk)
    else:
        form = ProductForm(instance=product)
    images = product.images.all()
    variants = product.variants.all()

    return render(request, "shop/manage/product_form.html", {
        "product": product,
        "form": form,
        "images": images,
        "variants": variants,
    })


@staff_required
@require_POST
def delete_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.POST.get("confirm_delete") != "yes":
        return render(request, "shop/manage/delete_confirmation.html", {
            "description": f"Delete product “{product.title}”?",
            "warning": "Its images, variants and cart entries will also be removed. Protected orders and reservations prevent deletion.",
            "cancel_url": reverse("shop:manage_products"),
        })
    try:
        product.delete()
    except ProtectedError:
        messages.error(request, "Products referenced by orders cannot be deleted. Active reservations also prevent deletion.")
        return redirect("shop:manage_products")
    messages.success(request, "Product deleted.")
    return redirect("shop:manage_products")


@staff_required
@require_POST
def bulk_delete(request):
    raw_ids = request.POST.getlist("selected_products[]")
    ids = [positive_integer(value, MAX_ID) for value in raw_ids]
    if (not ids or any(value is None or raw != str(value) for raw, value in zip(raw_ids, ids))
            or len(set(ids)) != len(ids)):
        return HttpResponseBadRequest("Invalid product selection. No products were deleted.")
    with transaction.atomic():
        existing = list(Product.objects.select_for_update().filter(pk__in=ids).order_by("pk").values_list("pk", flat=True))
        if len(existing) != len(ids):
            return HttpResponseBadRequest("A selected product no longer exists. No products were deleted.")
        if request.POST.get("confirm_delete") != "yes":
            return render(request, "shop/manage/delete_confirmation.html", {
                "description": f"Delete {len(ids)} selected product{'s' if len(ids) != 1 else ''}?",
                "warning": "Their images, variants and cart entries will also be removed. Protected orders and reservations prevent deletion.",
                "cancel_url": reverse("shop:manage_products"),
                "selected_ids": existing,
            })
        try:
            Product.objects.filter(pk__in=existing).delete()
        except ProtectedError:
            messages.error(request, "Products referenced by orders cannot be deleted. Active reservations also prevent deletion.")
            return redirect("shop:manage_products")
    messages.success(request, f"{len(ids)} product{'s' if len(ids) != 1 else ''} deleted.")
    return redirect("shop:manage_products")


@staff_required
@require_POST
def duplicate_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    product.pk = None
    product.slug = product.slug + "-copy"
    product.save()
    messages.success(request, "Product duplicated.")
    return redirect("shop:edit_product", pk=product.pk)


# ===========================================================
# IMAGE MANAGEMENT
# ===========================================================

@staff_required
@require_POST
def upload_product_image(request, product_id):
    product = get_object_or_404(Product, pk=product_id)

    if request.method == "POST" and request.FILES.getlist("images"):
        for img in request.FILES.getlist("images"):
            ProductImage.objects.create(product=product, image=img)
        messages.success(request, "Images uploaded.")
    return redirect("shop:edit_product", pk=product_id)


@staff_required
@require_POST
def delete_product_image(request, image_id):
    image = get_object_or_404(ProductImage, pk=image_id)
    product_id = image.product.id
    if request.POST.get("confirm_delete") != "yes":
        return render(request, "shop/manage/delete_confirmation.html", {
            "description": f"Delete image {image.pk} from “{image.product.title}”?",
            "warning": "This removes the image from the product and cannot be undone.",
            "cancel_url": reverse("shop:edit_product", args=[product_id]),
        })
    image.delete()
    messages.success(request, "Image deleted.")
    return redirect("shop:edit_product", pk=product_id)


@staff_required
@require_POST
def update_image_order(request):
    if request.content_type == "application/json":
        try:
            data = json.loads(request.body)
            items = data["order"]
            if not isinstance(items, list):
                raise ValueError
            order = [int(item["id"]) for item in items]
            if any(image_id <= 0 for image_id in order) or len(set(order)) != len(order):
                raise ValueError
        except (ValueError, KeyError, TypeError, UnicodeDecodeError):
            return JsonResponse({"error": "Invalid image order."}, status=400)
    else:
        order = request.POST.getlist("order[]")
    for idx, image_id in enumerate(order):
        ProductImage.objects.filter(id=image_id).update(position=idx)
    return JsonResponse({"status": "success"})


# ===========================================================
# CATEGORY MANAGEMENT
# ===========================================================

@staff_required
def manage_categories(request):
    categories = Category.objects.all()
    return render(
        request,
        "shop/manage/categories_list.html",
        {"categories": categories}
    )


@staff_required
def add_category(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Category added.")
            return redirect("shop:manage_categories")
    else:
        form = CategoryForm()

    return render(request, "shop/manage/category_form.html", {"form": form})


@staff_required
def edit_category(request, pk):
    category = get_object_or_404(Category, pk=pk)

    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, "Category updated.")
            return redirect("shop:manage_categories")
    else:
        form = CategoryForm(instance=category)

    return render(request, "shop/manage/category_form.html", {
        "form": form,
        "category": category
    })


@staff_required
@require_POST
@transaction.atomic
def delete_category(request, pk):
    category = get_object_or_404(Category.objects.select_for_update(), pk=pk)
    if request.POST.get("confirm_delete") != "yes":
        return render(request, "shop/manage/delete_confirmation.html", {
            "description": f"Delete category “{category.name}”?",
            "warning": "Categories containing products cannot be deleted. Move or remove the products first.",
            "cancel_url": reverse("shop:manage_categories"),
        })
    if Product.objects.filter(category=category).exists():
        messages.error(request, "This category contains products and cannot be deleted. Move or remove them first.")
        return redirect("shop:manage_categories")
    try:
        category.delete()
    except ProtectedError:
        messages.error(request, "Categories containing products referenced by orders cannot be deleted.")
        return redirect("shop:manage_categories")
    messages.success(request, "Category deleted.")
    return redirect("shop:manage_categories")


# ===========================================================
# VARIANT MANAGEMENT
# ===========================================================

def _save_variant_form(form):
    try:
        with transaction.atomic():
            return form.save()
    except IntegrityError:
        if ProductVariant.objects.filter(
            product=form.instance.product, name=form.instance.name
        ).exclude(pk=form.instance.pk).exists():
            form.add_error("name", VariantForm.NAME_CONFLICT_MESSAGE)
            return None
        raise


@staff_required
@transaction.atomic
def add_variant(request, product_id):
    product = get_object_or_404(Product.objects.select_for_update(), pk=product_id)

    if request.method == "POST":
        form = VariantForm(request.POST, instance=ProductVariant(product=product))
        if form.is_valid():
            if _save_variant_form(form):
                messages.success(request, "Variant added.")
                return redirect("shop:edit_product", pk=product_id)
    else:
        form = VariantForm(instance=ProductVariant(product=product))

    return render(request, "shop/manage/variant_form.html", {
        "form": form,
        "product": product,
    })


@staff_required
@transaction.atomic
def edit_variant(request, variant_id):
    product_id = get_object_or_404(ProductVariant.objects.only("product_id"), pk=variant_id).product_id
    product = get_object_or_404(Product.objects.select_for_update(), pk=product_id)
    variant = get_object_or_404(
        ProductVariant.objects.select_for_update(), pk=variant_id, product=product
    )
    variant.product = product

    if request.method == "POST":
        form = VariantForm(request.POST, instance=variant)
        if form.is_valid():
            if _save_variant_form(form):
                messages.success(request, "Variant updated.")
                return redirect("shop:edit_product", pk=product.id)
    else:
        form = VariantForm(instance=variant)

    return render(request, "shop/manage/variant_form.html", {
        "form": form,
        "variant": variant,
        "product": product,
    })


@staff_required
@require_POST
@transaction.atomic
def delete_variant(request, variant_id):
    product_id = get_object_or_404(ProductVariant.objects.only("product_id"), pk=variant_id).product_id
    product = get_object_or_404(Product.objects.select_for_update(), pk=product_id)
    variant = get_object_or_404(
        ProductVariant.objects.select_for_update(), pk=variant_id, product=product
    )
    if request.POST.get("confirm_delete") != "yes":
        return render(request, "shop/manage/delete_confirmation.html", {
            "description": f"Delete variant “{variant.name}” from “{product.title}”?",
            "warning": "Cart entries lose this variant. Active reservations prevent deletion.",
            "cancel_url": reverse("shop:edit_product", args=[product_id]),
        })
    try:
        variant.delete()
    except ProtectedError:
        messages.error(request, "Variants with active reservations cannot be deleted.")
        return redirect("shop:edit_product", pk=product_id)
    messages.success(request, "Variant deleted.")
    return redirect("shop:edit_product", pk=product_id)


# ===========================================================
# STRIPE WEBHOOK – ORDER AND EMAIL
# ===========================================================

@csrf_exempt
@require_POST
def stripe_webhook(request):
    endpoint_secret = getattr(settings, "STRIPE_WEBHOOK_SECRET", None)

    payload = request.body
    sig_header = request.META.get("HTTP_STRIPE_SIGNATURE")

    if not endpoint_secret:
        logger.error("Cannot process Stripe webhook: signing secret is not configured")
        return HttpResponse(status=503)

    try:
        event = stripe.Webhook.construct_event(
            payload=payload,
            sig_header=sig_header,
            secret=endpoint_secret,
        )
    except (ValueError, stripe.error.SignatureVerificationError):
        return HttpResponse(status=400)

    if event["type"] not in (
        "checkout.session.completed", "checkout.session.async_payment_succeeded",
        "checkout.session.async_payment_failed", "checkout.session.expired",
    ):
        return HttpResponse(status=200)

    session_id = event["data"]["object"].get("id")
    if not session_id:
        logger.error("Stripe checkout notification has no session ID")
        return HttpResponse(status=400)
    if not settings.STRIPE_SECRET_KEY:
        logger.error("Cannot verify Stripe checkout: secret key is not configured")
        return HttpResponse(status=503)
    try:
        checkout = stripe.checkout.Session.retrieve(
            session_id, api_key=settings.STRIPE_SECRET_KEY
        )
    except stripe.error.StripeError:
        logger.exception("Could not verify Stripe checkout payment")
        return HttpResponse(status=503)

    return HttpResponse(status=process_verified_checkout(session_id, checkout, event["type"]))


def process_verified_checkout(session_id, checkout, event_type):
    if checkout.get("id") != session_id:
        logger.error("Stripe checkout verification returned a different session")
        return 503
    amount = checkout.get("amount_total")
    if (
        checkout.get("mode") != "payment" or checkout.get("currency") != "gbp"
        or type(amount) is not int or amount < 0
    ):
        logger.error("Stripe checkout has incomplete payment details")
        return 503

    with transaction.atomic():
        snapshot = CheckoutCartSnapshot.objects.select_for_update().filter(
            stripe_session_id=session_id
        ).first()
        pending_association = False
        if not snapshot and checkout.get("client_reference_id"):
            snapshot = CheckoutCartSnapshot.objects.select_for_update().filter(
                reservation_key=checkout["client_reference_id"],
                stripe_session_id=f"pending_{checkout['client_reference_id']}",
                reservation_status="creating",
            ).first()
            if snapshot:
                pending_association = True
        if not snapshot:
            logger.error("Checkout has no cart snapshot")
            return 503
        if snapshot.reservation_key and checkout.get("client_reference_id") != snapshot.reservation_key:
            logger.error("Stripe checkout does not match its reservation")
            return 503
        if snapshot.reservation_key:
            delivery_amount = snapshot.delivery_amount if snapshot.delivery_amount is not None else 0
            if not valid_purchase_lines(snapshot.lines) or sum(
                line["unit_amount"] * line["quantity"] for line in snapshot.lines
            ) + delivery_amount != amount:
                logger.error("Checkout amount does not match the reservation")
                return 503
            if pending_association:
                snapshot.stripe_session_id = session_id
                snapshot.reservation_status = "open"
                snapshot.save(update_fields=["stripe_session_id", "reservation_status"])
        if checkout.get("payment_status") != "paid":
            expired = checkout.get("status") == "expired"
            failed = (
                event_type == "checkout.session.async_payment_failed"
                and checkout.get("status") == "complete"
            )
            if (
                checkout.get("payment_status") == "unpaid"
                and (expired or failed)
                and snapshot.reservation_status in ("creating", "open")
            ):
                release_reservation(snapshot)
            return 200
        if snapshot.order_id:
            return 200
        if snapshot.reservation_status == "released":
            logger.error("Paid checkout was already released; manual review required")
            return 503
        existing_orders = list(Order.objects.filter(stripe_session_id=session_id)[:2])
        if len(existing_orders) > 1:
            logger.error("Multiple existing orders match this checkout; review required")
            return 503
        existing = existing_orders[0] if existing_orders else None
        if existing:
            if existing.user_id != snapshot.user_id:
                logger.error("Existing order has a different customer from its checkout")
                return 503
            snapshot.order = existing
            snapshot.email_status = "legacy"
            snapshot.save(update_fields=["order", "email_status"])
            logger.warning("Existing order requires confirmation email review")
            return 200

        if not valid_purchase_lines(snapshot.lines):
            logger.error("Paid checkout lacks reliable purchase-time details")
            return 503
        delivery_amount = snapshot.delivery_amount if snapshot.delivery_amount is not None else 0
        if sum(line["unit_amount"] * line["quantity"] for line in snapshot.lines) + delivery_amount != amount:
            logger.error("Paid checkout amount does not match the checkout snapshot")
            return 503
        products = Product.objects.in_bulk({line["product"] for line in snapshot.lines})
        if not snapshot.lines or any(line["product"] not in products for line in snapshot.lines):
            logger.error("Paid checkout has missing product records")
            return 503
        customer_details = checkout.get("customer_details") or {}
        collected_info = checkout.get("collected_information") or {}
        shipping_details = collected_info.get("shipping_details") or checkout.get("shipping_details") or {}
        address = shipping_details.get("address") or {}
        order = Order.objects.create(
            user_id=snapshot.user_id,
            email=customer_details.get("email"),
            total_price=Decimal(amount) / 100,
            delivery_charge=Decimal(delivery_amount) / 100 if snapshot.delivery_amount is not None else None,
            stripe_session_id=session_id,
            stripe_payment_intent=checkout.get("payment_intent"),
            shipping_name=shipping_details.get("name") or customer_details.get("name"),
            shipping_address1=address.get("line1"),
            shipping_address2=address.get("line2"),
            shipping_city=address.get("city"),
            shipping_postcode=address.get("postal_code"),
            shipping_country=address.get("country"),
        )
        for line in snapshot.lines:
            OrderItem.objects.create(
                order=order, product=products[line["product"]],
                source_product_id=line["product"], product_title=line["title"],
                variant_description=line["variant_description"],
                unit_price=Decimal(line["unit_amount"]) / 100, quantity=line["quantity"],
            )
        snapshot.order = order
        snapshot.email_status = "sending"
        if snapshot.reservation_key:
            snapshot.stock_lines.all().delete()
            snapshot.reservation_status = "paid"
        snapshot.save(update_fields=["order", "email_status", "reservation_status"])
        if snapshot.user_id is not None:
            clear_cart_snapshot(session_id, order, snapshot.user_id)
        elif snapshot.guest_session_key:
            clear_stored_guest_cart(session_id, order, snapshot.guest_session_key)
            snapshot.guest_session_key = None
            snapshot.save(update_fields=["guest_session_key"])
        elif snapshot.lines and all("transfer_user_id" in line for line in snapshot.lines):
            clear_cart_snapshot(session_id, order, None)
        transaction.on_commit(lambda: send_order_confirmation(snapshot.pk))

    return 200


def valid_purchase_lines(lines):
    return isinstance(lines, list) and bool(lines) and all(
        isinstance(line, dict)
        and type(line.get("product")) is int and line["product"] > 0
        and type(line.get("unit_amount")) is int and line["unit_amount"] >= 0
        and type(line.get("quantity")) is int and line["quantity"] > 0
        and isinstance(line.get("title"), str) and bool(line["title"])
        and "variant_description" in line
        and (line["variant_description"] is None or isinstance(line["variant_description"], str))
        for line in lines
    )


# ===========================================================
# ORDER MANAGEMENT
# ===========================================================

@staff_required
def manage_orders(request):
    orders = Order.objects.all().order_by("-created_at")
    return render(request, "shop/manage/orders_list.html", {"orders": orders})


@staff_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, pk=order_id)

    if request.method == "POST":
        new_status = request.POST.get("status")
        if new_status in dict(Order.STATUS_CHOICES):
            order.status = new_status
            order.save()
            messages.success(request, "Order status updated.")
            return redirect("shop:order_detail", order_id=order.id)

    return render(request, "shop/manage/order_detail.html", {"order": order})


@require_POST
def toggle_like(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    anon = request.POST.get("anon_token", "")[:64]
    if not anon:
        return JsonResponse({"error": "missing token"}, status=400)

    like, created = ProductLike.objects.get_or_create(
        product=product,
        anon_token=anon
    )
    if not created:
        like.delete()
        liked = False
    else:
        liked = True

    count = ProductLike.objects.filter(product=product).count()
    return JsonResponse({"liked": liked, "count": count})
