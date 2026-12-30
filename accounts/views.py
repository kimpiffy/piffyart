from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model, views as auth_views
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.contrib.sessions.models import Session
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import render, get_object_or_404, redirect, resolve_url
from django.http import HttpResponse, HttpResponseBadRequest
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST, require_http_methods
import csv
import logging
import secrets
from datetime import timedelta
from smtplib import SMTPException
from urllib.parse import urlsplit

from pages.models import ContactMessage, NewsletterSubscriber
from shop.cart import MAX_ID, MAX_QUANTITY, clear_cart_snapshot, positive_integer
from shop.models import Cart, CartItem, CheckoutCartSnapshot, Order, Product, ProductVariant
from .decorators import staff_required
from .forms import CustomerPasswordResetForm, CustomerSetPasswordForm, RegistrationForm
from .models import PendingRegistration, RegistrationToken, VerifiedCustomerEmail
from .security import allow_email_request, email_key, token_hash


logger = logging.getLogger(__name__)
REGISTRATION_SESSION_KEY = "_registration_token_hash"
LEGACY_VERIFY_SESSION_KEY = "_existing_email_verification"


class ExistingEmailTokenGenerator(PasswordResetTokenGenerator):
    key_salt = "accounts.tokens.ExistingEmailTokenGenerator"


existing_email_token = ExistingEmailTokenGenerator()


def save_verified_email(user):
    key = email_key(user.email)
    if (
        not user.email
        or get_user_model().objects.filter(email__iexact=user.email).exclude(pk=user.pk).exists()
        or VerifiedCustomerEmail.objects.filter(email_key=key).exclude(user=user).exists()
    ):
        return False
    try:
        with transaction.atomic():
            verified, _ = VerifiedCustomerEmail.objects.select_for_update().get_or_create(
                user=user, defaults={"email_key": key}
            )
            if verified.email_key != key:
                verified.email_key = key
                verified.save(update_fields=["email_key"])
    except IntegrityError:
        if VerifiedCustomerEmail.objects.filter(email_key=key).exclude(user=user).exists():
            return False
        raise
    return True


class CustomerLoginView(auth_views.LoginView):
    staff_default_redirect = "customer_order_history"

    def get_default_redirect_url(self):
        if self.staff_default_redirect and self.request.user.is_staff:
            return resolve_url(self.staff_default_redirect)
        return super().get_default_redirect_url()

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
    staff_default_redirect = None

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_staff:
            return redirect("dashboard")
        return super().get(request, *args, **kwargs)


@never_cache
@login_required
def dashboard(request):
    if request.user.is_staff:
        return render(request, "accounts/dashboard.html")
    return customer_order_history(request)


@never_cache
@login_required
def customer_order_history(request):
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
def legacy_email_request(request):
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].strip()
        if allow_email_request(request, "existing-verification", email):
            users = list(CustomerPasswordResetForm().get_users(email))
            if (
                len(users) == 1
                and get_user_model().objects.filter(email__iexact=users[0].email).count() == 1
                and not VerifiedCustomerEmail.objects.filter(
                    email_key=email_key(users[0].email)
                ).exists()
            ):
                user = users[0]
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = existing_email_token.make_token(user)
                link = settings.AUTH_EMAIL_BASE_URL + resolve_url(
                    "legacy_email_verify", uidb64=uid, token=token
                )
                try:
                    send_mail(
                        "Verify your Piffy Studio account email",
                        f"Use this link to enable email login for your existing account:\n{link}\n"
                        "If you did not request this, you can ignore this email.",
                        settings.DEFAULT_FROM_EMAIL, [user.email],
                    )
                except (OSError, SMTPException):
                    logger.exception("Could not send an existing account verification email.")
        return redirect("legacy_email_done")
    return render(request, "registration/legacy_email_request.html", {"form": form})


@never_cache
def legacy_email_done(request):
    return render(request, "registration/legacy_email_done.html")


def existing_email_user(uid, token, lock=False):
    try:
        pk = force_str(urlsafe_base64_decode(uid))
        users = get_user_model().objects
        if lock:
            users = users.select_for_update()
        user = users.get(pk=pk)
    except (TypeError, ValueError, OverflowError, UnicodeDecodeError, ValidationError,
            get_user_model().DoesNotExist):
        return None
    if (
        not user.is_active
        or not user.has_usable_password()
        or not existing_email_token.check_token(user, token)
        or VerifiedCustomerEmail.objects.filter(user=user, email_key=email_key(user.email)).exists()
    ):
        return None
    return user


@never_cache
def legacy_email_verify(request, uidb64, token):
    request.session.pop(LEGACY_VERIFY_SESSION_KEY, None)
    if existing_email_user(uidb64, token) is None:
        return render(request, "registration/legacy_email_confirm.html", {"validlink": False})
    request.session[LEGACY_VERIFY_SESSION_KEY] = [uidb64, token]
    return redirect("legacy_email_confirm")


@never_cache
def legacy_email_confirm(request):
    verification = request.session.get(LEGACY_VERIFY_SESSION_KEY)
    if not isinstance(verification, list) or len(verification) != 2:
        return render(request, "registration/legacy_email_confirm.html", {"validlink": False})
    if request.method == "POST":
        with transaction.atomic():
            user = existing_email_user(*verification, lock=True)
            if user is None or not save_verified_email(user):
                return render(request, "registration/legacy_email_confirm.html", {"validlink": False})
        request.session.pop(LEGACY_VERIFY_SESSION_KEY, None)
        messages.success(request, "Your email is verified. You can now log in using your email.")
        return redirect("login")
    valid = existing_email_user(*verification) is not None
    return render(request, "registration/legacy_email_confirm.html", {"validlink": valid})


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
            had_verified_email = VerifiedCustomerEmail.objects.filter(user=user).exists()
            if not save_verified_email(user):
                if had_verified_email:
                    form.add_error(None, "We could not update this account. Please contact the studio.")
                    return self.form_invalid(form)
                messages.warning(
                    self.request,
                    "Your password was changed, but email login could not be enabled. "
                    "Please log in with your username or contact the studio.",
                )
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
@require_POST
def dashboard_messages_bulk_delete(request):
    raw_ids = [
        value
        for field in request.POST.getlist("selected_messages")
        for value in field.split(",")
    ]
    ids = [positive_integer(value, MAX_ID) for value in raw_ids]
    if not ids or any(value is None or raw != str(value) for raw, value in zip(raw_ids, ids)):
        return HttpResponseBadRequest("Invalid message selection. No messages were deleted.")
    if len(set(ids)) != len(ids):
        return HttpResponseBadRequest("Duplicate message selection. No messages were deleted.")

    with transaction.atomic():
        existing = list(
            ContactMessage.objects.select_for_update()
            .filter(pk__in=ids).order_by("pk").values_list("pk", flat=True)
        )
        if len(existing) != len(ids):
            return HttpResponseBadRequest("A selected message no longer exists. No messages were deleted.")
        ContactMessage.objects.filter(pk__in=existing).delete()

    count = len(ids)
    messages.success(request, f"{count} message{'s' if count != 1 else ''} deleted.")
    return redirect("dashboard_messages")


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
@require_http_methods(["GET", "POST"])
def dashboard_message_delete(request, pk):
    msg = get_object_or_404(ContactMessage, pk=pk)
    if request.method == "POST" and request.POST.get("confirm_delete") == "yes":
        msg.delete()
        messages.success(request, "Message deleted.")
        return redirect("dashboard_messages")
    return render(request, "accounts/dashboard_message_delete.html", {"msg": msg})


@staff_required
def dashboard_newsletter(request):
    qs = NewsletterSubscriber.objects.order_by("-created_at")
    return render(request, "accounts/dashboard_newsletter.html", {"subs_qs": qs})


@staff_required
@require_http_methods(["GET", "POST"])
def dashboard_newsletter_delete(request, pk):
    sub = get_object_or_404(NewsletterSubscriber, pk=pk)
    if request.method == "POST" and request.POST.get("confirm_delete") == "yes":
        sub.delete()
        messages.success(request, "Subscriber deleted.")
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