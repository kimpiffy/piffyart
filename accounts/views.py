from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model, views as auth_views
from django.contrib.sessions.models import Session
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q
from django.shortcuts import render, get_object_or_404, redirect, resolve_url
from django.http import HttpResponse, HttpResponseForbidden
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
import csv
from functools import wraps
import logging
import secrets
from datetime import timedelta
from smtplib import SMTPException
from urllib.parse import urlsplit

from pages.models import ContactMessage, NewsletterSubscriber
from shop.cart import MAX_ID, MAX_QUANTITY, clear_cart_snapshot, positive_integer
from shop.models import Cart, CartItem, CheckoutCartSnapshot, Order, Product, ProductVariant
from .forms import CustomerSetPasswordForm, RegistrationForm
from .models import PendingRegistration, RegistrationToken, VerifiedCustomerEmail
from .security import allow_email_request, email_key, token_hash


logger = logging.getLogger(__name__)
REGISTRATION_SESSION_KEY = "_registration_token_hash"


class CustomerLoginView(auth_views.LoginView):
    def form_valid(self, form):
        with transaction.atomic():
            session_key = self.request.session.session_key
            session_ids = self.request.session.get("checkout_session_ids", [])
            if not isinstance(session_ids, list):
                form.add_error(None, "Your cart could not be transferred. Please contact the studio.")
                return self.form_invalid(form)
            snapshots = list(CheckoutCartSnapshot.objects.select_for_update().filter(
                Q(guest_session_key=session_key) | Q(stripe_session_id__in=session_ids),
                user__isnull=True, cleared=False,
            ).order_by("pk")) if session_key else []
            if any(
                not isinstance(snapshot.lines, list)
                or any(not isinstance(line, dict) for line in snapshot.lines)
                for snapshot in snapshots
            ):
                form.add_error(None, "Your checkout needs review. Please contact the studio.")
                return self.form_invalid(form)
            if session_key:
                session = Session.objects.select_for_update().filter(session_key=session_key).first()
                if session is None:
                    form.add_error(None, "Your session expired. Please try again.")
                    return self.form_invalid(form)
                self.request.session.clear()
                self.request.session.update(session.get_decoded())
            guest_cart = self.request.session.get("cart", {})
            if not isinstance(guest_cart, dict):
                form.add_error(None, "Your cart is invalid. Please contact the studio before logging in.")
                return self.form_invalid(form)
            entries = []
            for key, data in guest_cart.items():
                parts = key.split("-") if isinstance(key, str) else []
                product_id = positive_integer(parts[0], MAX_ID) if parts else None
                variant_id = positive_integer(parts[1], MAX_ID) if len(parts) == 2 else None
                quantity = positive_integer(data.get("quantity"), MAX_QUANTITY) if isinstance(data, dict) else None
                removed = data.get("removed", 0) if isinstance(data, dict) else None
                if (
                    len(parts) not in (1, 2) or not product_id or parts[0] != str(product_id)
                    or (len(parts) == 2 and (not variant_id or parts[1] != str(variant_id)))
                    or not quantity or type(removed) is not int or removed < 0
                    or removed > 9223372036854775807
                ):
                    form.add_error(None, "Your cart is invalid. Please contact the studio before logging in.")
                    return self.form_invalid(form)
                product = Product.objects.filter(pk=product_id).first()
                variant = ProductVariant.objects.filter(pk=variant_id, product_id=product_id).first() if variant_id else None
                if not product:
                    form.add_error(None, "Please remove unavailable items from your cart before logging in.")
                    return self.form_invalid(form)
                entries.append((key, data, product, variant, bool(variant_id), quantity, removed))
            user = get_user_model().objects.select_for_update().get(pk=form.get_user().pk)
            cart = Cart.objects.filter(user=user).first()
            if entries and cart is None:
                cart = Cart.objects.create(user=user)
            transferred = {}
            for key, data, product, variant, selected, quantity, removed in entries:
                item = CartItem.objects.create(
                    cart=cart, product=product, variant=variant, variant_selected=selected,
                    quantity=quantity, removed_quantity=removed,
                )
                transferred[key] = (data, item)
            for snapshot in snapshots:
                for line in snapshot.lines:
                    match = transferred.get(line.get("id"))
                    item = match[1] if (
                        match and match[0].get("token") == line.get("token")
                        and isinstance(line.get("token"), str) and line["token"]
                        and match[1].product_id == line.get("product")
                        and match[1].variant_id == line.get("variant")
                    ) else None
                    line["transfer_item_id"] = item.pk if item else None
                    line["transfer_user_id"] = user.pk
                snapshot.guest_session_key = None
                snapshot.save(update_fields=["lines", "guest_session_key"])
                if snapshot.order_id:
                    clear_cart_snapshot(snapshot.stripe_session_id, snapshot.order, None)
            self.request.session.pop("cart", None)
            return super().form_valid(form)


class StaffLoginView(CustomerLoginView):
    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_staff:
            return redirect("dashboard")
        return super().get(request, *args, **kwargs)


def staff_required(view_func):
    @wraps(view_func)
    @login_required
    def wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            return HttpResponseForbidden("Staff access required.")
        return view_func(request, *args, **kwargs)
    return wrapped


@never_cache
@login_required
def dashboard(request):
    if request.user.is_staff:
        return render(request, "accounts/dashboard.html")
    orders = Order.objects.filter(user=request.user).prefetch_related("items").order_by("-created_at", "-pk")
    return render(request, "accounts/customer_dashboard.html", {"orders": orders})


@never_cache
def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].strip()
        if allow_email_request(request, "registration", email):
            send_registration_email(email)
        return redirect("registration_done")
    return render(request, "registration/register.html", {"form": form})


def send_registration_email(email):
    key = email_key(email)
    if get_user_model().objects.filter(email__iexact=email).exists():
        return
    with transaction.atomic():
        expires_at = timezone.now() + timedelta(seconds=settings.AUTH_VERIFICATION_TIMEOUT)
        pending, _ = PendingRegistration.objects.select_for_update().get_or_create(
            email_key=key, defaults={"email": email, "expires_at": expires_at}
        )
        if get_user_model().objects.filter(email__iexact=email).exists():
            return
        pending.expires_at = max(pending.expires_at, expires_at)
        pending.save(update_fields=["expires_at"])
        token = secrets.token_urlsafe(32)
        RegistrationToken.objects.create(
            pending=pending, token_hash=token_hash(token),
            expires_at=expires_at,
        )
    link = settings.AUTH_EMAIL_BASE_URL + resolve_url("verify_email", token=token)
    try:
        send_mail(
            "Verify your Piffy Studio email",
            f"Use this link to verify your email and choose a password:\n{link}\n"
            "If you did not request an account, you can ignore this email.",
            settings.DEFAULT_FROM_EMAIL, [pending.email],
        )
    except (OSError, SMTPException):
        logger.exception("Could not send a registration verification email.")


@never_cache
def registration_done(request):
    return render(request, "registration/registration_done.html")


@never_cache
def verify_email(request, token):
    digest = token_hash(token) if len(token) <= 128 else ""
    valid = RegistrationToken.objects.filter(token_hash=digest, expires_at__gt=timezone.now()).exists()
    request.session.pop(REGISTRATION_SESSION_KEY, None)
    if not valid:
        return render(request, "registration/verify_email.html", {"validlink": False})
    request.session[REGISTRATION_SESSION_KEY] = digest
    return redirect("verify_email_confirm")


@sensitive_post_parameters()
@never_cache
def verify_email_confirm(request):
    digest = request.session.get(REGISTRATION_SESSION_KEY, "")
    token = RegistrationToken.objects.select_related("pending").filter(
        token_hash=digest, expires_at__gt=timezone.now()
    ).first()
    if token is None:
        return render(request, "registration/verify_email.html", {"validlink": False})

    user = get_user_model()(email=token.pending.email, username=f"customer_{secrets.token_hex(16)}")
    form = CustomerSetPasswordForm(user, request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            pending = PendingRegistration.objects.select_for_update().filter(pk=token.pending_id).first()
            if (
                pending is None
                or not RegistrationToken.objects.filter(
                    pending=pending, token_hash=digest, expires_at__gt=timezone.now()
                ).exists()
                or get_user_model().objects.filter(email__iexact=token.pending.email).exists()
            ):
                return render(request, "registration/verify_email.html", {"validlink": False})
            form.save()
            VerifiedCustomerEmail.objects.create(user=user, email_key=pending.email_key)
            pending.delete()
        request.session.pop(REGISTRATION_SESSION_KEY, None)
        messages.success(request, "Your email is verified and your account is ready. Please log in.")
        return redirect("login")
    return render(request, "registration/verify_email.html", {"validlink": True, "form": form})


class CustomerPasswordResetView(auth_views.PasswordResetView):
    def form_valid(self, form):
        email = form.cleaned_data["email"].strip()
        if allow_email_request(self.request, "reset", email):
            origin = urlsplit(settings.AUTH_EMAIL_BASE_URL)
            form.save(
                use_https=origin.scheme == "https",
                domain_override=origin.netloc,
                token_generator=self.token_generator,
                from_email=self.from_email,
                email_template_name=self.email_template_name,
                subject_template_name=self.subject_template_name,
                request=self.request,
                html_email_template_name=self.html_email_template_name,
                extra_email_context=self.extra_email_context,
            )
        return redirect(self.get_success_url())


class CustomerPasswordResetConfirmView(auth_views.PasswordResetConfirmView):
    form_class = CustomerSetPasswordForm

    def form_valid(self, form):
        with transaction.atomic():
            user = get_user_model().objects.select_for_update().get(pk=self.user.pk)
            token = self.request.session.get(auth_views.INTERNAL_RESET_SESSION_TOKEN)
            if not self.token_generator.check_token(user, token):
                self.validlink = False
                return self.render_to_response(self.get_context_data())
            verified = VerifiedCustomerEmail.objects.select_for_update().filter(user=user).first()
            if verified:
                key = email_key(user.email)
                if (
                    get_user_model().objects.filter(email__iexact=user.email).exclude(pk=user.pk).exists()
                    or VerifiedCustomerEmail.objects.filter(email_key=key).exclude(user=user).exists()
                ):
                    form.add_error(None, "We could not update this account. Please contact the studio.")
                    return self.form_invalid(form)
                verified.email_key = key
                verified.save(update_fields=["email_key"])
            form.user = user
            self.user = user
            return super().form_valid(form)


@never_cache
@login_required
def customer_order_detail(request, pk):
    order = get_object_or_404(
        Order.objects.filter(user=request.user).prefetch_related("items"), pk=pk
    )
    return render(request, "accounts/customer_order_detail.html", {"order": order})


@staff_required
def dashboard_messages(request):
    qs = ContactMessage.objects.order_by("-created_at")
    return render(request, "accounts/dashboard_messages.html", {"messages_qs": qs})


@staff_required
def dashboard_message_detail(request, pk):
    msg = get_object_or_404(ContactMessage, pk=pk)

    if request.method == "POST":
        if not msg.is_read:
            msg.is_read = True
            msg.save(update_fields=["is_read"])

        if request.POST.get("action") == "open":
            return redirect("dashboard_message_detail", pk=msg.pk)

        msg.admin_notes = request.POST.get("admin_notes", "")

        # checkbox returns "1" if checked
        mark_replied = request.POST.get("mark_replied") == "1"
        if mark_replied and not msg.is_replied:
            msg.is_replied = True
            msg.replied_at = timezone.now()

        msg.save()
        return redirect("dashboard_message_detail", pk=msg.pk)

    return render(request, "accounts/dashboard_message_detail.html", {"msg": msg})


@staff_required
def dashboard_message_delete(request, pk):
    msg = get_object_or_404(ContactMessage, pk=pk)
    if request.method == "POST":
        msg.delete()
        return redirect("dashboard_messages")
    return render(request, "accounts/dashboard_message_delete.html", {"msg": msg})


@staff_required
def dashboard_newsletter(request):
    qs = NewsletterSubscriber.objects.order_by("-created_at")
    return render(request, "accounts/dashboard_newsletter.html", {"subs_qs": qs})


@staff_required
def dashboard_newsletter_delete(request, pk):
    sub = get_object_or_404(NewsletterSubscriber, pk=pk)
    if request.method == "POST":
        sub.delete()
        return redirect("dashboard_newsletter")
    return render(request, "accounts/dashboard_newsletter_delete.html", {"sub": sub})


@staff_required
def dashboard_newsletter_export_csv(request):
    """
    CSV export to upload to Mailchimp.
    """
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="newsletter_subscribers.csv"'

    writer = csv.writer(response)
    writer.writerow(["email", "created_at", "is_active"])

    for sub in NewsletterSubscriber.objects.order_by("-created_at"):
        writer.writerow([sub.email, sub.created_at.isoformat(), sub.is_active])

    return response