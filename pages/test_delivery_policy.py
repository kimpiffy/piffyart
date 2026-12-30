from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from shop.models import Order


class DeliveryPolicyTests(TestCase):
    def test_policy_includes_delivery_and_return_information(self):
        response = self.client.get(reverse("pages:delivery_returns"))
        for text in (
            "Royal Mail Tracked 48", "2–5 working days", "14 days",
            "HR8 1QN",
        ):
            with self.subTest(text=text):
                self.assertContains(response, text)
        self.assertContains(response, reverse("pages:contact"))

    def test_cancellation_form_copy_and_contact_links(self):
        response = self.client.get(reverse("pages:delivery_returns"))
        for price in ("£3.50", "£4.50", "£5.50"):
            self.assertNotContains(response, price)
        self.assertContains(response, "<h2>Cancellation form</h2>", html=True)
        self.assertNotContains(response, "Optional cancellation form")
        self.assertContains(
            response,
            '<p>You can copy and send the following details by '
            '<a href="mailto:piffyinfo@gmail.com">email</a> or use the '
            f'<a href="{reverse("pages:contact")}">contact form</a>:</p>',
            html=True,
        )
        for field in (
            "I wish to cancel my order for", "Ordered on / received on", "Customer name",
            "Customer address", "Signature (only if sent on paper)", "Date",
        ):
            with self.subTest(field=field):
                self.assertContains(response, f"{field}: ____________________")

    def test_policy_is_linked_from_shop_cart_footer_and_account(self):
        user = get_user_model().objects.create_user(username="policy-customer")
        order = Order.objects.create(user=user, total_price="12.00")
        self.client.force_login(user)
        for url in (
            reverse("shop:shop_index"), reverse("shop:cart"),
            reverse("customer_order_history"), reverse("customer_order_detail", args=[order.pk]),
        ):
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), reverse("pages:delivery_returns"))

    def test_order_return_link_prefills_existing_enquiry(self):
        user = get_user_model().objects.create_user(username="returns-customer")
        order = Order.objects.create(user=user, total_price="12.00")
        self.client.force_login(user)
        detail = self.client.get(reverse("customer_order_detail", args=[order.pk]))
        self.assertContains(detail, f'{reverse("pages:contact")}?return_order={order.pk}')
        response = self.client.get(reverse("pages:contact"), {"return_order": order.pk})
        self.assertContains(response, f"request a return for order #{order.pk}")

    def test_customer_login_has_policy_link_in_page_content(self):
        response = self.client.get(reverse("login"))
        self.assertContains(
            response, f'<p><a href="{reverse("pages:delivery_returns")}">Delivery &amp; Returns</a></p>',
            html=True,
        )

    def test_footer_policy_link_reads_returns(self):
        response = self.client.get(reverse("pages:about"))
        self.assertContains(
            response,
            f'<a class="footer-link" href="{reverse("pages:delivery_returns")}" '
            'aria-label="Delivery and returns">RETURNS</a>',
            html=True,
        )
