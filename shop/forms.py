from django import forms
from django.utils.text import slugify
from .models import Product, ProductImage, Category, ProductVariant

# ============================
# PRODUCT FORM
# ============================
class StockSafeModelForm(forms.ModelForm):
    stock_at_load = forms.IntegerField(min_value=0, widget=forms.HiddenInput, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["stock_at_load"].required = True
            self.initial["stock_at_load"] = self.instance.stock
        else:
            self.fields.pop("stock_at_load", None)

    def clean(self):
        cleaned = super().clean()
        if (
            self.instance.pk and "stock_at_load" in cleaned
            and cleaned["stock_at_load"] != self.instance.stock
        ):
            self.add_error("stock", "Stock changed since this form was opened. Reload and try again.")
        return cleaned


def validate_product_price(price, product):
    if price < 0:
        raise forms.ValidationError(
            "Ensure this value is greater than or equal to 0."
        )
    if product.pk and product.variants.filter(price_adjust__lt=-price).exists():
        raise forms.ValidationError(
            "This price would make a variant's final price negative."
        )
    return price


def validate_variant_price_adjustment(adjustment, product):
    if product.price + adjustment < 0:
        raise forms.ValidationError("The final price cannot be negative.")
    return adjustment


class ProductForm(StockSafeModelForm):
    SLUG_CONFLICT_MESSAGE = "A product with this URL already exists."

    class Meta:
        model = Product
        fields = [
            'title',
            'category',
            'description',
            'price',
            'stock',
            'featured',
            'shipping_type',
            'shipping_units',
        ]

    def clean_title(self):
        title = self.cleaned_data["title"]
        if not self.instance.slug:
            max_length = Product._meta.get_field("slug").max_length
            slug = slugify(title)[:max_length].rstrip("-_")
            if not slug:
                raise forms.ValidationError(
                    "Enter a title containing letters or numbers."
                )
            if Product.objects.filter(slug=slug).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError(self.SLUG_CONFLICT_MESSAGE)
            self.instance.slug = slug
        return title

    def clean_price(self):
        return validate_product_price(self.cleaned_data["price"], self.instance)


# ============================
# SINGLE IMAGE FORM
# ============================
class ProductImageForm(forms.ModelForm):
    class Meta:
        model = ProductImage
        fields = ['image']


# ============================
# MULTI-IMAGE UPLOADER
# ============================
class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultiImageUploadForm(forms.Form):
    images = forms.FileField(
        widget=MultipleFileInput(attrs={'multiple': True}),
        required=False
    )

    def clean_images(self):
        # ALWAYS return a list of uploaded files.
        # This bypasses Django's single-file validation.
        return self.files.getlist('images')


# ============================
# CATEGORY FORM
# ============================
class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description']


# ============================
# VARIANT FORM
# ============================
class VariantForm(StockSafeModelForm):
    NAME_CONFLICT_MESSAGE = "A variant with this name already exists for this product."

    class Meta:
        model = ProductVariant
        fields = ['name', 'stock', 'price_adjust']

    def clean_name(self):
        name = self.cleaned_data["name"]
        if ProductVariant.objects.filter(
            product=self.instance.product, name=name
        ).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(self.NAME_CONFLICT_MESSAGE)
        return name

    def clean_price_adjust(self):
        return validate_variant_price_adjustment(
            self.cleaned_data["price_adjust"], self.instance.product,
        )


# ============================
# CHECKOUT FORM
# ============================
class CheckoutForm(forms.Form):
    name = forms.CharField(max_length=100)
    address = forms.CharField(widget=forms.Textarea)
    payment_method = forms.ChoiceField(choices=[('card', 'Credit Card'), ('paypal', 'PayPal')])

    def clean(self):
        # You can add any custom validation logic for the checkout form here
        cleaned_data = super().clean()
        # Example of custom validation:
        # if not cleaned_data.get("payment_method"):
        #     raise forms.ValidationError("Please select a payment method.")
        return cleaned_data
