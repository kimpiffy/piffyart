from unittest.mock import patch

from django.core.exceptions import PermissionDenied
from django.db import DatabaseError
from django.test import Client, TestCase, override_settings
from django.urls import path

from config.urls import urlpatterns as site_urlpatterns


def permission_error(request):
    raise PermissionDenied("SECRET_PERMISSION_DETAIL")


def server_error(request):
    raise RuntimeError("SECRET_INTERNAL_DETAIL")


urlpatterns = [
    path("__test_permission__/", permission_error),
    path("__test_server_error__/", server_error),
    *site_urlpatterns,
]


@override_settings(DEBUG=False, ROOT_URLCONF=__name__)
class ErrorPageTests(TestCase):
    def assert_error_page(self, response, status, message):
        self.assertEqual(response.status_code, status)
        self.assertContains(response, f'<h1 class="contact-title">{status}</h1>', status_code=status, html=True)
        self.assertContains(response, message, status_code=status)
        self.assertContains(response, 'class="contact-btn error-home"', status_code=status)
        self.assertContains(response, '>home</a>', status_code=status)
        self.assertContains(response, 'href="/"', status_code=status)
        for secret in ("SECRET_PERMISSION_DETAIL", "SECRET_INTERNAL_DETAIL", "Traceback", "settings.py"):
            self.assertNotContains(response, secret, status_code=status)

    def test_not_found(self):
        response = self.client.get("/__missing_page__/")
        self.assertTemplateUsed(response, "404.html")
        self.assert_error_page(response, 404, "page could not be found")

    def test_permission_denied(self):
        response = self.client.get("/__test_permission__/")
        self.assertTemplateUsed(response, "403.html")
        self.assert_error_page(response, 403, "permission")

    def test_csrf_failure_does_not_expose_reason(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post("/contact/", {"message": "fictional"})
        self.assertTemplateUsed(response, "403_csrf.html")
        self.assert_error_page(response, 403, "security check")
        self.assertNotContains(response, "CSRF cookie not set", status_code=403)

    def test_server_error_works_without_database_or_context_processors(self):
        client = Client(raise_request_exception=False)
        with (
            patch("django.db.backends.utils.CursorWrapper.execute", side_effect=DatabaseError("offline")),
            patch("pages.context_processors.seo_defaults", side_effect=RuntimeError("unavailable")),
            patch("shop.context_processors.cart_count", side_effect=RuntimeError("unavailable")),
        ):
            response = client.get("/__test_server_error__/")
        self.assertTemplateUsed(response, "500.html")
        self.assert_error_page(response, 500, "Something went wrong")
