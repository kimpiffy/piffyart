from django.test import TestCase
from django.urls import reverse

from .models import Category, Product, ProductImage, ProductVariant


class ProductCarouselPresentationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name="Carousel test category")
        cls.product = Product.objects.create(
            title="Fictional carousel item", category=category, price="12.00",
            description="Fictional description",
        )
        ProductVariant.objects.create(product=cls.product, name="Test option", stock=2)
        for index in range(5):
            ProductImage.objects.create(
                product=cls.product, position=index, image=f"products/fixture-{index}.png"
            )

    def test_product_page_contains_scoped_dialog_and_carousel(self):
        response = self.client.get(reverse("shop:product_detail", args=[self.product.slug]))
        self.assertContains(response, 'css/product-image-overlay.css')
        self.assertContains(response, '<dialog class="product-image-overlay"')
        self.assertContains(response, 'aria-label="Enlarged product image"')
        self.assertContains(response, 'class="carousel-dots"')
        self.assertContains(response, 'data-carousel-item', count=5)
        self.assertContains(response, "Fictional description")
        self.assertContains(response, "Test option")
        self.assertContains(response, "Add to Cart")

    def test_single_image_omits_indicators(self):
        self.product.images.exclude(position=0).delete()
        response = self.client.get(reverse("shop:product_detail", args=[self.product.slug]))
        self.assertNotContains(response, 'class="carousel-dots"')
        self.assertContains(response, 'aria-label="Open product image"')

    def test_product_without_images_does_not_render_empty_enlargement(self):
        self.product.images.all().delete()
        response = self.client.get(reverse("shop:product_detail", args=[self.product.slug]))
        self.assertNotContains(response, 'id="productImageOverlay"')
        self.assertNotContains(response, 'class="carousel-dots"')
