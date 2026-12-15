import json

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from accounts.decorators import staff_required
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.template.loader import render_to_string
from django.utils.html import strip_tags
import stripe

from config import settings
from pages.seo import build_seo, build_project_seo_title
from shop.forms import CategoryForm, ProductForm, VariantForm

from django.views.decorators.http import require_POST
from .models import ProductLike

from .models import (
    Product,
    ProductImage,
    Category,
    ProductVariant,
    Cart,
    CartItem,
    Order,
    OrderItem,
)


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
    products = Product.objects.filter(is_active=True).order_by('-created_at')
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
    variants = product.variants.all()

    description = strip_tags(product.description or "Artwork by Kim Piffy")
    description = " ".join(description.split())[:240]
    title = build_project_seo_title(product.title, "Artwork")
    primary_image = images[0].image.url if images else None

    return render(request, "shop/product_detail.html", {
        "product": product,
        "images": images,
        "variants": variants,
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

def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)

    # LOGGED-IN USER
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        item = CartItem.objects.filter(cart=cart, product=product).first()

        if item:
            item.quantity += 1
            item.save()
        else:
            CartItem.objects.create(cart=cart, product=product, quantity=1)

        messages.success(request, f"{product.title} added to cart.")
        return redirect(request.META.get("HTTP_REFERER", "shop:shop_index"))

    # GUEST USER - SESSION CART
    cart = get_session_cart(request)

    pid = str(product.id)

    if pid in cart:
        cart[pid]["quantity"] += 1
    else:
        cart[pid] = {
            "title": product.title,
            "price": float(product.price),
            "quantity": 1,
        }

    save_session_cart(request, cart)
    messages.success(request, f"{product.title} added to cart.")
    return redirect(request.META.get("HTTP_REFERER", "shop:shop_index"))


# ===========================================================
# SUCCESS / CANCEL
# ===========================================================

def success(request):
    session_id = request.GET.get("session_id")
    order = None

    if session_id:
        order = Order.objects.filter(stripe_session_id=session_id).first()

    title = "Order Confirmation | Kim Piffy"
    return render(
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
    # LOGGED-IN
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        items = []
        total = 0

        for item in cart.items.all():
            image_url = None
            if item.product.images.exists():
                image_url = item.product.images.first().image.url

            items.append({
                "id": item.id,
                "title": item.product.title,
                "product": item.product,
                "quantity": item.quantity,
                "total_price": item.total_price,
                "image_url": image_url,
            })
            total += item.total_price

        return render(request, "shop/cart.html", {
            "cart": cart,
            "items": items,
            "total": total,
            "seo": build_seo(
                request,
                title="Cart | Kim Piffy",
                description="Shopping cart",
                robots="noindex, nofollow",
            ),
        })

    # GUEST
    cart = get_session_cart(request)
    items = []
    total = 0

    for pid, data in cart.items():
        product = Product.objects.filter(id=int(pid)).first()
        image_url = None
        if product and product.images.exists():
            image_url = product.images.first().image.url

        total += data["price"] * data["quantity"]
        items.append({
            "id": int(pid),
            "title": product.title if product else data.get("title", "Product"),
            "product": product,
            "quantity": data["quantity"],
            "total_price": data["price"] * data["quantity"],
            "image_url": image_url,
        })

    return render(request, "shop/cart.html", {
        "cart": cart,
        "items": items,
        "total": total,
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

def remove_from_cart(request, item_id):
    # LOGGED-IN
    if request.user.is_authenticated:
        item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
        item.delete()
        messages.success(request, "Item removed.")
        return redirect("shop:cart")

    # GUEST
    cart = get_session_cart(request)
    pid = str(item_id)

    if pid in cart:
        del cart[pid]

    save_session_cart(request, cart)
    messages.success(request, "Item removed.")
    return redirect("shop:cart")


# ===========================================================
# UPDATE CART (GUEST + USER)
# ===========================================================

def update_cart_item(request, item_id):
    # LOGGED-IN
    if request.user.is_authenticated:
        item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
        qty = int(request.POST.get("quantity", 1))

        if qty > 0:
            item.quantity = qty
            item.save()
        else:
            item.delete()

        return redirect("shop:cart")

    # GUEST
    cart = get_session_cart(request)
    pid = str(item_id)
    qty = int(request.POST.get("quantity", 1))

    if pid in cart:
        if qty > 0:
            cart[pid]["quantity"] = qty
        else:
            del cart[pid]

    save_session_cart(request, cart)
    return redirect("shop:cart")


# ===========================================================
# STRIPE CHECKOUT SESSION (GUEST + USER)
# ===========================================================

def create_checkout_session(request):
    if request.method != "POST":
        return redirect("shop:cart")

    if not getattr(settings, "STRIPE_SECRET_KEY", None):
        messages.error(
            request,
            "Checkout is temporarily unavailable because Stripe is not configured. "
            "Please contact the site owner or try again later.",
        )
        return redirect("shop:cart")

    stripe.api_key = settings.STRIPE_SECRET_KEY

    # GET ITEMS
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        cart_items = cart.items.all()
    else:
        cart_items = request.session.get("cart", {})

    if not cart_items:
        messages.error(request, "Your cart is empty.")
        return redirect("shop:cart")

    if request.user.is_authenticated:
        unavailable = cart_items.filter(product__is_active=False).exists()
    else:
        unavailable = Product.objects.filter(
            pk__in=cart_items, is_active=True
        ).count() != len(cart_items)
    if unavailable:
        messages.error(request, "An item in your cart is no longer available. Please remove it before checkout.")
        return redirect("shop:cart")

    # BUILD LINE ITEMS
    line_items = []

    if request.user.is_authenticated:
        for item in cart_items:
            line_items.append({
                "price_data": {
                    "currency": "gbp",
                    "product_data": {"name": item.product.title},
                    "unit_amount": int(item.product.price * 100),
                },
                "quantity": item.quantity,
            })
    else:
        # SESSION CART
        for pid, data in cart_items.items():
            line_items.append({
                "price_data": {
                    "currency": "gbp",
                    "product_data": {"name": data["title"]},
                    "unit_amount": int(float(data["price"]) * 100),
                },
                "quantity": data["quantity"],
            })

    # METADATA
    metadata = {}
    if request.user.is_authenticated:
        metadata["user_id"] = request.user.id

    customer_email = (
        request.user.email if request.user.is_authenticated else None
    )
    session = stripe.checkout.Session.create(
        payment_method_types=["card"],
        mode="payment",
        line_items=line_items,
        customer_email=customer_email,
        billing_address_collection="required",
        shipping_address_collection={"allowed_countries": ["GB"]},
        metadata=metadata,
        success_url=request.build_absolute_uri(
            reverse("shop:success")
        ) + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=request.build_absolute_uri(reverse("shop:cancel")),
    )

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
    products = Product.objects.all().order_by('-created_at')
    return render(
        request,
        "shop/manage/products_list.html",
        {"products": products}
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
def edit_product(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == "POST":
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            if _save_product_form(form):
                messages.success(request, "Product updated.")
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
    try:
        product.delete()
    except ProtectedError:
        messages.error(request, "Products referenced by orders cannot be deleted.")
        return redirect("shop:manage_products")
    messages.success(request, "Product deleted.")
    return redirect("shop:manage_products")


@staff_required
@require_POST
def bulk_delete(request):
    ids = request.POST.getlist("selected_products[]")
    try:
        Product.objects.filter(id__in=ids).delete()
    except ProtectedError:
        messages.error(request, "Products referenced by orders cannot be deleted.")
        return redirect("shop:manage_products")
    messages.success(request, "Products deleted.")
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
def delete_category(request, pk):
    category = get_object_or_404(Category, pk=pk)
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
def add_variant(request, product_id):
    product = get_object_or_404(Product, pk=product_id)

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
def edit_variant(request, variant_id):
    variant = get_object_or_404(ProductVariant, pk=variant_id)
    product = variant.product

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
def delete_variant(request, variant_id):
    variant = get_object_or_404(ProductVariant, pk=variant_id)
    product_id = variant.product.id
    variant.delete()
    messages.success(request, "Variant deleted.")
    return redirect("shop:edit_product", pk=product_id)


# ===========================================================
# STRIPE WEBHOOK – FIXED + EMAIL + CLEAR SESSION CART
# ===========================================================

@csrf_exempt
def stripe_webhook(request):
    stripe.api_key = settings.STRIPE_SECRET_KEY
    endpoint_secret = getattr(settings, "STRIPE_WEBHOOK_SECRET", None)

    payload = request.body
    sig_header = request.META.get("HTTP_STRIPE_SIGNATURE")

    if not endpoint_secret:
        return HttpResponse(status=200)

    try:
        event = stripe.Webhook.construct_event(
            payload=payload,
            sig_header=sig_header,
            secret=endpoint_secret,
        )
    except (ValueError, stripe.error.SignatureVerificationError):
        return HttpResponse(status=400)

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]

        # USER METADATA
        User = get_user_model()
        user = None
        user_id = session.get("metadata", {}).get("user_id")

        if user_id:
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                user = None

        # CUSTOMER INFO
        total_price = (session.get("amount_total") or 0) / 100
        customer_details = session.get("customer_details") or {}
        collected_info = session.get("collected_information", {}) or {}
        shipping_details = collected_info.get("shipping_details") or {}
        address = shipping_details.get("address") or {}

        # CREATE ORDER
        order = Order.objects.create(
            user=user,
            email=customer_details.get("email"),
            total_price=total_price,
            stripe_session_id=session.get("id"),
            stripe_payment_intent=session.get("payment_intent"),

            shipping_name=(
                shipping_details.get("name") or
                customer_details.get("name")
            ),
            shipping_address1=address.get("line1"),
            shipping_address2=address.get("line2"),
            shipping_city=address.get("city"),
            shipping_postcode=address.get("postal_code"),
            shipping_country=address.get("country"),
        )

        # CREATE ORDER ITEMS
        line_items = stripe.checkout.Session.list_line_items(session["id"])
        for li in line_items["data"]:
            product = Product.objects.filter(
                title=li.get("description")
            ).first()
            if product:
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=li.get("quantity", 1),
                )

        # SEND EMAIL
        if order.email:
            subject = "Your Piffy Studio Order Confirmation"
            message = render_to_string("emails/order_confirmation.txt", {
                "order": order,
                "items": order.items.all(),
            })
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [order.email],
                fail_silently=True,
            )

        # CLEAR DB CART
        if user:
            Cart.objects.filter(user=user).delete()

        # CLEAR SESSION CART (GUEST)
        request.session["cart"] = {}
        request.session.modified = True

    return HttpResponse(status=200)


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
