import ipaddress
import logging
import math
import re

from django.conf import settings
from django.db import transaction
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils import timezone

from accounts.models import AuthenticationThrottle
from accounts.security import allow_attempt, throttle_key

from .forms import ContactMessageForm
from .models import NewsletterSubscriber
from .seo import (
    build_seo,
    canonical_base_url,
    homepage_json_ld,
    is_indexable_environment,
)

logger = logging.getLogger(__name__)


HOME_TITLE = "Kim Piffy | Multidisciplinary Artist, Installation Artist & Web Designer"
HOME_DESCRIPTION = (
    "Kim Piffy is a UK-based multidisciplinary artist and web designer creating "
    "immersive installations, sensory and light-based artwork, creative-health "
    "projects, community workshops and distinctive digital experiences."
)

HOME_INTRO_TEXT = (
    "Kim Piffy is a multidisciplinary artist, creative practitioner and web designer "
    "based near Ledbury and working across the UK. Her practice combines immersive "
    "installation, sensory and light-based artwork, creative health, participatory "
    "projects and distinctive digital environments."
)


def home(request):
    seo = build_seo(
        request,
        title=HOME_TITLE,
        description=HOME_DESCRIPTION,
        og_title=HOME_TITLE,
        og_description=HOME_DESCRIPTION,
        twitter_title=HOME_TITLE,
        twitter_description=HOME_DESCRIPTION,
        json_ld=homepage_json_ld(),
    )
    return render(
        request,
        "pages/about.html",
        {
            "seo": seo,
            "intro_title": "Kim Piffy - Multidisciplinary Artist, Creative Practitioner and Web Designer",
            "intro_text": HOME_INTRO_TEXT,
            "show_home_intro": True,
            "section_label": "home",
        },
    )


def about(request):
    title = "About Kim Piffy | Multidisciplinary Artist & Creative Practitioner"
    description = (
        "Learn about Kim Piffy's multidisciplinary practice across immersive art, "
        "creative health, sensory work, web design, participatory projects and "
        "artist-led commissions in the UK."
    )
    seo = build_seo(
        request,
        title=title,
        description=description,
        og_title=title,
        og_description=description,
        twitter_title=title,
        twitter_description=description,
    )
    return render(
        request,
        "pages/about.html",
        {
            "seo": seo,
            "intro_title": "About Kim Piffy",
            "intro_text": (
                "I wanted to make the world a better place, but all I got was this lateral thinking."
            ),
            "show_home_intro": True,
            "section_label": "bio",
        },
    )


def delivery_returns(request):
    return render(request, "pages/delivery_returns.html", {
        "seo": build_seo(
            request, title="Delivery & Returns | Kim Piffy",
            description="UK delivery charges and returns information.",
        ),
    })


def contact_client_address(request):
    if settings.CONTACT_BEHIND_PROXY and not settings.CONTACT_TRUSTED_IP_HEADER:
        logger.warning("Contact IP rate limiting unavailable: trusted proxy header is not configured.")
        return None
    header = settings.CONTACT_TRUSTED_IP_HEADER if settings.CONTACT_BEHIND_PROXY else "REMOTE_ADDR"
    address = ipaddress.ip_address(request.META.get(header, ""))
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
        address = address.ipv4_mapped
    return str(address)


def contact_retry_after(address, email):
    limits = []
    if address is not None:
        limits.append(("contact-ip", address, settings.CONTACT_IP_ATTEMPT_LIMIT))
    limits.append(("contact-email", email.strip().casefold(), settings.CONTACT_EMAIL_ATTEMPT_LIMIT))
    with transaction.atomic():
        for scope, value, limit in limits:
            if not allow_attempt(scope, value, limit, window_seconds=settings.CONTACT_RATE_LIMIT_SECONDS):
                expires = AuthenticationThrottle.objects.get(pk=throttle_key(scope, value)).expires_at
                return max(1, math.ceil((expires - timezone.now()).total_seconds()))
    return 0


def contact(request):
    title = "Contact Kim Piffy | Art, Installation & Web Design Commissions"
    description = (
        "Contact Kim Piffy about immersive installations, artwork commissions, "
        "creative-health projects, community workshops, collaborations and "
        "distinctive web design."
    )
    seo = build_seo(
        request,
        title=title,
        description=description,
        og_title=title,
        og_description=description,
        twitter_title=title,
        twitter_description=description,
    )

    if request.method == "POST":
        form = ContactMessageForm(request.POST)
        if form.is_valid():
            try:
                address = contact_client_address(request)
            except ValueError:
                logger.error("Contact IP rate limiting unavailable: configured client address is invalid.")
                return HttpResponse("Contact form temporarily unavailable. Please try again later.", status=503)
            retry_after = contact_retry_after(address, form.cleaned_data["email"])
            if retry_after:
                minutes = math.ceil(retry_after / 60)
                form.add_error(None, f"Too many messages. Please try again in {minutes} minute{'s' if minutes != 1 else ''}.")
                response = render(request, "pages/contact.html", {"form": form, "seo": seo}, status=429)
                response["Retry-After"] = str(retry_after)
                return response

            with transaction.atomic():
                contact_message = form.save(commit=False)
                if form.cleaned_data.get("newsletter", False):
                    subscriber, _created = NewsletterSubscriber.objects.get_or_create(
                        email=contact_message.email
                    )
                    contact_message.subscriber = subscriber
                contact_message.save()

            messages.success(
                request,
                "Thanks — your message has been sent.",
                extra_tags="contact-success"
            )
            return redirect("pages:contact")
        else:
            messages.error(
                request,
                "Please check the form and try again.",
                extra_tags="contact-error"
            )
    else:
        order_number = request.GET.get("return_order")
        if order_number is not None and not re.fullmatch(r"[1-9][0-9]{0,18}", order_number):
            return HttpResponseBadRequest("Invalid order number.")
        initial = {}
        if order_number is not None:
            initial["message"] = f"Hello, I would like to request a return for order #{order_number}."
        form = ContactMessageForm(initial=initial)

    return render(
        request,
        "pages/contact.html",
        {
            "form": form,
            "seo": seo,
        },
    )


def robots_txt(request):
    lines = ["User-agent: *"]
    if is_indexable_environment(request):
        lines.extend(
            [
                "Disallow: /admin/",
                "Disallow: /accounts/",
                "Disallow: /shop/manage/",
                "Disallow: /shop/cart/",
                "Disallow: /shop/create-checkout-session/",
                "Disallow: /shop/thank-you/",
                "Disallow: /shop/cancel/",
                "Disallow: /shop/webhook/",
                "Disallow: /shop/webhooks/",
                "Disallow: /interactions/",
            ]
        )
    else:
        lines.append("Disallow: /")

    lines.append(f"Sitemap: {canonical_base_url()}/sitemap.xml")
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")