from django.conf import settings
from django.shortcuts import render
from django.utils.deprecation import MiddlewareMixin
from django.views.decorators.cache import never_cache

from .models import AuthenticationThrottle
from .security import allow_attempt, client_address, throttle_key


class AuthenticationThrottleMiddleware(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):
        name = request.resolver_match.view_name
        if name in ("verify_email", "verify_email_confirm", "legacy_email_verify", "legacy_email_confirm"):
            allowed = allow_attempt(
                "verification-ip", client_address(request), settings.AUTH_VERIFY_IP_LIMIT
            )
            if not allowed:
                return never_cache(render)(request, "registration/throttled.html")
        if request.method != "POST" or name not in ("login", "staff_login", "admin:login"):
            return None
        username = request.POST.get("username", "").strip().casefold()
        ip_allowed = allow_attempt("login-ip", client_address(request), settings.AUTH_LOGIN_IP_LIMIT)
        user_allowed = allow_attempt("login-user", username, settings.AUTH_LOGIN_ATTEMPT_LIMIT)
        if not ip_allowed or not user_allowed:
            return never_cache(render)(request, "registration/throttled.html")
        request.authentication_throttle_key = throttle_key("login-user", username)
        request.authentication_was_anonymous = not request.user.is_authenticated
        return None

    def process_response(self, request, response):
        if (
            getattr(request, "authentication_throttle_key", None)
            and getattr(request, "authentication_was_anonymous", False)
            and request.user.is_authenticated
        ):
            AuthenticationThrottle.objects.filter(key=request.authentication_throttle_key).delete()
        match = getattr(request, "resolver_match", None)
        if match and match.view_name in (
            "verify_email", "verify_email_confirm", "legacy_email_verify",
            "legacy_email_confirm", "password_reset_confirm",
        ):
            tokenless_form = (
                match.view_name in ("verify_email_confirm", "legacy_email_confirm")
                or (match.view_name == "password_reset_confirm" and match.kwargs.get("token") == "set-password")
            )
            response["Referrer-Policy"] = "same-origin" if tokenless_form else "no-referrer"
        return response
