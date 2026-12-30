from django.db import models
from django.core.validators import MinValueValidator
from django.utils.text import slugify
from django.contrib.auth.models import User


def protect_legacy_order_items(collector, field, sub_objs, using):
    legacy = sub_objs.filter(
        models.Q(product_title__isnull=True) | models.Q(unit_price__isnull=True)
    )
    if legacy.exists():
        raise models.ProtectedError(
            "Products with incomplete historical order details cannot be deleted.",
            legacy,
        )
    collector.add_field_update(field, None, sub_objs)

# ============================
# CATEGORY
# ============================


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


# ============================
# PRODUCT
# ============================
class Product(models.Model):
    SHIPPING_TYPES = [
        ("small", "Small item (stickers, postcards, zines or A4 prints)"),
        ("tshirt", "T-shirt"),
        ("a3", "A3 print"),
        ("hoodie", "Hoodie"),
    ]
    title = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, blank=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='products'
    )
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=9, decimal_places=2)
    stock = models.PositiveIntegerField(default=10)
    featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    shipping_type = models.CharField(max_length=16, choices=SHIPPING_TYPES, default="small")
    shipping_units = models.PositiveIntegerField(
        default=1, validators=[MinValueValidator(1)],
        help_text="Number of larger items included in one product (for example, 2 for an A3 diptych).",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


# ============================
# PRODUCT IMAGE
# ============================
class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='images'
    )
    image = models.ImageField(upload_to='products/')
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['position']

    def __str__(self):
        return f"{self.product.title} image"


# ============================
# PRODUCT VARIANT
# ============================
class ProductVariant(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='variants'
    )
    # "Small", "A3 print", "Framed", etc.
    name = models.CharField(max_length=100)
    stock = models.PositiveIntegerField(default=0)
    price_adjust = models.DecimalField(
        max_digits=9,
        decimal_places=2,
        default=0.00
    )

    class Meta:
        unique_together = ('product', 'name')
        ordering = ['name']

    def __str__(self):
        return f"{self.product.title} - {self.name}"

    @property
    def final_price(self):
        return self.product.price + self.price_adjust


# ============================
# CART
# ============================
class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)


class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart,
        related_name='items',
        on_delete=models.CASCADE
    )
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    variant = models.ForeignKey(
        ProductVariant, on_delete=models.SET_NULL, null=True, blank=True
    )
    variant_selected = models.BooleanField(default=False)
    quantity = models.PositiveIntegerField(default=1)
    removed_quantity = models.PositiveBigIntegerField(default=0)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(variant__isnull=True) | models.Q(variant_selected=True),
                name="cart_variant_selection_marked",
            )
        ]

    def save(self, *args, **kwargs):
        if self.variant_id:
            self.variant_selected = True
            update_fields = kwargs.get("update_fields")
            if update_fields is not None and {"variant", "variant_id"} & set(update_fields):
                kwargs["update_fields"] = set(update_fields) | {"variant_selected"}
        super().save(*args, **kwargs)

    @property
    def total_price(self):
        price = self.variant.final_price if self.variant_id else self.product.price
        return price * self.quantity


class CheckoutCartSnapshot(models.Model):
    stripe_session_id = models.CharField(max_length=255, unique=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    lines = models.JSONField()
    cleared = models.BooleanField(default=False)
    order = models.OneToOneField(
        "Order", on_delete=models.CASCADE, null=True, blank=True,
        related_name="checkout_snapshot",
    )
    EMAIL_STATUS_CHOICES = [
        ("pending", "Pending"),
        ("sending", "Sending - review if stuck"),
        ("sent", "Accepted by mail server"),
        ("failed", "Failed - review required"),
        ("legacy", "Existing order - review required"),
    ]
    email_status = models.CharField(
        max_length=16, choices=EMAIL_STATUS_CHOICES, default="pending"
    )
    reservation_key = models.CharField(max_length=32, unique=True, null=True, blank=True)
    reservation_status = models.CharField(max_length=16, default="legacy")
    stripe_request = models.JSONField(null=True, blank=True)
    reservation_created_at = models.DateTimeField(null=True, blank=True)
    guest_session_key = models.CharField(max_length=40, null=True, blank=True)
    delivery_amount = models.PositiveIntegerField(null=True, blank=True)


class StockReservationLine(models.Model):
    snapshot = models.ForeignKey(
        CheckoutCartSnapshot, related_name="stock_lines", on_delete=models.PROTECT
    )
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    variant = models.ForeignKey(
        ProductVariant, on_delete=models.PROTECT, null=True, blank=True
    )
    quantity = models.PositiveIntegerField()


# ============================
# ORDER
# ============================


class Order(models.Model):
    user = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True)
    email = models.EmailField(blank=True, null=True)

    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    delivery_charge = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    stripe_session_id = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )
    stripe_payment_intent = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    STATUS_CHOICES = [
        ("paid", "Paid"),
        ("shipped", "Shipped"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    ]
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="paid"
    )

    # shipping info collected from Stripe Checkout
    shipping_name = models.CharField(max_length=255, blank=True, null=True)
    shipping_address1 = models.CharField(max_length=255, blank=True, null=True)
    shipping_address2 = models.CharField(max_length=255, blank=True, null=True)
    shipping_city = models.CharField(max_length=255, blank=True, null=True)
    shipping_postcode = models.CharField(max_length=50, blank=True, null=True)
    shipping_country = models.CharField(max_length=2, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order #{self.id}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        related_name='items',
        on_delete=models.CASCADE
    )
    product = models.ForeignKey(
        'shop.Product', on_delete=protect_legacy_order_items, null=True, blank=True
    )
    source_product_id = models.PositiveBigIntegerField(null=True, blank=True)
    product_title = models.CharField(max_length=255, null=True, blank=True)
    variant_description = models.CharField(max_length=100, null=True, blank=True)
    unit_price = models.DecimalField(max_digits=9, decimal_places=2, null=True, blank=True)
    quantity = models.PositiveIntegerField()

    def __str__(self):
        title = self.product_title or (
            self.product.title if self.product_id else "Unavailable product"
        )
        return f"{self.quantity} x {title}"


# Like model for anonymous users
class ProductLike(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="likes"
    )
    anon_token = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["product", "anon_token"],
                name="uniq_like_per_anon"
            )
        ]
