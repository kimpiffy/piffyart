import logging
import smtplib
from email.utils import parseaddr

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.mail import BadHeaderError, EmailMultiAlternatives
from django.core.validators import validate_email
from django.template.loader import render_to_string
from django.urls import reverse

from pages.seo import canonical_base_url
from .models import CheckoutCartSnapshot


logger = logging.getLogger(__name__)


def send_order_confirmation(snapshot_id):
    snapshot = CheckoutCartSnapshot.objects.select_related("order").get(pk=snapshot_id)
    if snapshot.email_status != "sending" or not snapshot.order:
        return
    order = snapshot.order
    try:
        validate_email(order.email or "")
        validate_email(parseaddr(settings.DEFAULT_FROM_EMAIL or "")[1])
        context = {
            "order": order, "items": order.items.select_related("product"),
            "delivery_policy_url": canonical_base_url() + reverse("pages:delivery_returns"),
        }
        message = EmailMultiAlternatives(
            subject=f"Your Piffy Studio order #{order.pk}",
            body=render_to_string("emails/order_confirmation.txt", context),
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[order.email],
        )
        message.attach_alternative(
            render_to_string("emails/order_confirmation.html", context), "text/html"
        )
        sent = message.send(fail_silently=False)
        if sent != 1:
            logger.error("Confirmation email was not accepted for order %s", order.pk)
    except (ValidationError, BadHeaderError, smtplib.SMTPException, OSError):
        logger.exception("Confirmation email failed for order %s", order.pk)
        sent = 0
    CheckoutCartSnapshot.objects.filter(pk=snapshot_id, email_status="sending").update(
        email_status="sent" if sent == 1 else "failed"
    )
