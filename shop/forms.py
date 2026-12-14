from django import forms
from django.utils.text import slugify
from .models import Product, ProductImage, Category, ProductVariant

# ============================
# PRODUCT FORM
# ============================
class ProductForm(forms.ModelForm):
    SLUG_CONFLICT_MESSAGE = "A product with this URL already exists."

    class Meta:
        model = Product
        fields = [
            'title',
            'category',
            'description',
            'price',
            'stock',
            'featured'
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
        price = self.cleaned_data["price"]
        if price < 0:
            raise forms.ValidationError(
                "Ensure this value is greater than or equal to 0."
            )
        return price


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
class VariantForm(forms.ModelForm):
    class Meta:
        model = ProductVariant
        fields = ['name', 'stock', 'price_adjust']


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
