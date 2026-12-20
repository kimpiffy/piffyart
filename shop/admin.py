from django.contrib import admin
from .forms import StockSafeModelForm
from .models import Product, Category, ProductImage, ProductVariant, StockReservationLine


class ProductAdminForm(StockSafeModelForm):
    class Meta:
        model = Product
        fields = "__all__"


class VariantAdminForm(StockSafeModelForm):
    class Meta:
        model = ProductVariant
        fields = "__all__"

    def clean(self):
        cleaned = super().clean()
        product = cleaned.get("product")
        if (
            self.instance.pk and product and product.pk != self.instance.product_id
            and StockReservationLine.objects.filter(variant_id=self.instance.pk).exists()
        ):
            self.add_error("product", "Variants with active reservations cannot be moved.")
        return cleaned


class StockSafeAdmin(admin.ModelAdmin):
    def get_object(self, request, object_id, from_field=None):
        instance = super().get_object(request, object_id, from_field)
        if instance is not None and request.method == "POST":
            if isinstance(instance, ProductVariant):
                Product.objects.select_for_update().get(pk=instance.product_id)
            instance = self.model.objects.select_for_update().get(pk=instance.pk)
        return instance


@admin.register(Product)
class ProductAdmin(StockSafeAdmin):
    form = ProductAdminForm
    list_display = ('title', 'category', 'price', 'stock', 'featured')
    prepopulated_fields = {'slug': ('title',)}
    search_fields = ('title', 'description')
    list_filter = ('category', 'featured')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ('product', 'image')


@admin.register(ProductVariant)
class ProductVariantAdmin(StockSafeAdmin):
    form = VariantAdminForm
    list_display = ('product', 'name', 'stock', 'price_adjust')
