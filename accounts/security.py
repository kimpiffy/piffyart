import hashlib
import ipaddress
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import connection, transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import AuthenticationThrottle, PendingRegistration


def email_key(email):
    return hashlib.sha256(email.strip().casefold().encode("utf-8")).hexdigest()


def token_hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def client_address(request):
    header = settings.AUTH_CLIENT_IP_HEADER
    address = request.META.get(header if header else "REMOTE_ADDR", "")
    try:
        return str(ipaddress.ip_address(address))
    except ValueError:
        return "unknown"


def throttle_key(scope, value):
    return salted_hmac("accounts.authentication-throttle", f"{scope}:{value}").hexdigest()


def allow_attempt(scope, value, limit, *, window_seconds=None):
    now = timezone.now()
    if secrets.randbelow(settings.AUTH_CLEANUP_EVERY) == 0:
        cleanup_expired_records(now)
    key = throttle_key(scope, value)
    window = settings.AUTH_RATE_LIMIT_SECONDS if window_seconds is None else window_seconds
    with transaction.atomic():
        bucket, _ = AuthenticationThrottle.objects.select_for_update().get_or_create(
            key=key, defaults={"expires_at": now + timedelta(seconds=window)}
        )
        if bucket.expires_at <= now:
            bucket.count = 0
            bucket.expires_at = now + timedelta(seconds=window)
        if bucket.count >= limit:
            return False
        bucket.count += 1
        bucket.save(update_fields=["count", "expires_at"])
        return True


def cleanup_expired_records(now):
    AuthenticationThrottle.objects.filter(expires_at__lte=now).delete()
    with transaction.atomic():
        expired = PendingRegistration.objects.select_for_update(
            skip_locked=connection.features.has_select_for_update_skip_locked
        ).filter(expires_at__lte=now).order_by("pk")
        ids = list(expired.values_list("pk", flat=True)[:100])
        PendingRegistration.objects.filter(pk__in=ids, expires_at__lte=now).delete()


def allow_email_request(request, scope, email):
    client_allowed = allow_attempt(
        f"{scope}-ip", client_address(request), settings.AUTH_EMAIL_IP_LIMIT
    )
    target_allowed = allow_attempt(
        f"{scope}-email", email_key(email), settings.AUTH_EMAIL_REQUEST_LIMIT
    )
    return client_allowed and target_allowed
