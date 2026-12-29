from pathlib import Path
import os
from urllib.parse import urlsplit

import dj_database_url
from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured


BASE_DIR = Path(__file__).resolve().parent.parent

# Only load .env files locally (NOT on Render)
if os.getenv("RENDER") is None:
    load_dotenv(BASE_DIR / ".env")
    load_dotenv(BASE_DIR / ".env.local", override=True)

# -------------------------------
# SECURITY
# -------------------------------
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "unsafe-default-for-dev")

DEBUG = os.getenv("DEBUG", "false").strip().lower() in (
    "1",
    "true",
    "yes",
    "on",
)

if os.getenv("RENDER") is not None:
    DEBUG = False

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY") or os.getenv("SECRET_KEY")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured(
            "DJANGO_SECRET_KEY must be configured when DEBUG is disabled."
        )
    SECRET_KEY = "unsafe-default-for-dev"

raw_allowed = os.getenv(
    "ALLOWED_HOSTS",
    "localhost,127.0.0.1,.github.dev,.app.github.dev,piffystudio.onrender.com,piffy.art,www.piffy.art",
)
ALLOWED_HOSTS = [h.strip() for h in raw_allowed.split(",") if h.strip()]

SEO_CANONICAL_BASE_URL = os.getenv(
    "SEO_CANONICAL_BASE_URL",
    "https://piffy.art",
).strip().rstrip("/")

raw_production_hosts = os.getenv(
    "SEO_PRODUCTION_HOSTS",
    "piffy.art,www.piffy.art",
)
SEO_PRODUCTION_HOSTS = [
    h.strip().lower() for h in raw_production_hosts.split(",") if h.strip()
]

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

# Security defaults for production behind Render/Cloudflare
SECURE_SSL_REDIRECT = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

CSRF_TRUSTED_ORIGINS = [
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "https://piffystudio.onrender.com",
    "https://piffy.art",
    "https://www.piffy.art",
]

# -------------------------------
# APPLICATIONS
# -------------------------------
INSTALLED_APPS = [
    "whitenoise.runserver_nostatic",

    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",

    "crispy_forms",
    "crispy_bootstrap5",
    "widget_tweaks",

    "pages",
    "portfolio",
    "interactions",
    "shop",
    "accounts",
]

# -------------------------------
# MIDDLEWARE
# -------------------------------
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "pages.middleware.RobotsTagMiddleware",

    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "accounts.middleware.AuthenticationThrottleMiddleware",
    "shop.middleware.GuestCartReconciliationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
CSRF_FAILURE_VIEW = "pages.error_views.csrf_failure"

# -------------------------------
# TEMPLATES
# -------------------------------
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "pages.context_processors.seo_defaults",
                "shop.context_processors.cart_count",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# -------------------------------
# DATABASE
# -------------------------------
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

# Normalize old-style postgres scheme if present
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)


def _is_postgres(url: str) -> bool:
    return url.startswith("postgresql://") or url.startswith("postgres://")


if DATABASE_URL:
    # Parse without forcing SSL; local DATABASE_URL may be sqlite.
    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=600,
        )
    }

    # Only require SSL options when the parsed engine is Postgres
    is_pg_engine = (
        DATABASES["default"].get("ENGINE")
        == "django.db.backends.postgresql"
    )
    if is_pg_engine or _is_postgres(DATABASE_URL):
        DATABASES["default"].setdefault("OPTIONS", {})
        DATABASES["default"]["OPTIONS"]["sslmode"] = "require"
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

# -------------------------------
# PASSWORD VALIDATION
# -------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        )
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        )
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        )
    },
]

LOGIN_REDIRECT_URL = "/accounts/dashboard/"
LOGOUT_REDIRECT_URL = "/accounts/login/"
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "accounts.backends.CustomerEmailBackend",
]

AUTH_LOGIN_ATTEMPT_LIMIT = 5
AUTH_LOGIN_IP_LIMIT = 60
AUTH_EMAIL_REQUEST_LIMIT = 3
AUTH_EMAIL_IP_LIMIT = 30
AUTH_VERIFY_IP_LIMIT = 60
AUTH_RATE_LIMIT_SECONDS = 900
AUTH_VERIFICATION_TIMEOUT = 3600
AUTH_CLEANUP_EVERY = 100
PASSWORD_RESET_TIMEOUT = 3600
# Set only when an authenticated proxy overwrites this single-address header.
AUTH_CLIENT_IP_HEADER = os.getenv("AUTH_CLIENT_IP_HEADER", "").strip()
CONTACT_IP_ATTEMPT_LIMIT = int(os.getenv("CONTACT_IP_ATTEMPT_LIMIT", "2"))
CONTACT_EMAIL_ATTEMPT_LIMIT = int(os.getenv("CONTACT_EMAIL_ATTEMPT_LIMIT", "2"))
CONTACT_RATE_LIMIT_SECONDS = int(os.getenv("CONTACT_RATE_LIMIT_SECONDS", "900"))
if min(CONTACT_IP_ATTEMPT_LIMIT, CONTACT_EMAIL_ATTEMPT_LIMIT, CONTACT_RATE_LIMIT_SECONDS) < 1:
    raise ImproperlyConfigured("Contact rate limits and window must be positive.")
CONTACT_BEHIND_PROXY = os.getenv("RENDER") is not None or os.getenv(
    "CONTACT_BEHIND_PROXY", ""
).strip().lower() in ("1", "true", "yes", "on")
CONTACT_TRUSTED_IP_HEADER = os.getenv("CONTACT_TRUSTED_IP_HEADER", "").strip()
AUTH_EMAIL_BASE_URL = os.getenv("AUTH_EMAIL_BASE_URL", SEO_CANONICAL_BASE_URL).strip().rstrip("/")
_auth_email_url = urlsplit(AUTH_EMAIL_BASE_URL)
if (
    _auth_email_url.scheme not in ("http", "https")
    or (not DEBUG and _auth_email_url.scheme != "https")
    or not _auth_email_url.hostname
    or _auth_email_url.username is not None
    or _auth_email_url.password is not None
    or _auth_email_url.path
    or _auth_email_url.query
    or _auth_email_url.fragment
):
    raise ImproperlyConfigured("AUTH_EMAIL_BASE_URL must be an absolute HTTPS origin in production.")

# -------------------------------
# INTERNATIONALIZATION
# -------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# -------------------------------
# STATIC & MEDIA
# -------------------------------
STATIC_URL = "/static/"

STATICFILES_DIRS = [
    BASE_DIR / "static",
]

STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

CLOUDINARY_URL = os.getenv("CLOUDINARY_URL", "").strip()
CLOUDINARY_CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME", "").strip()
CLOUDINARY_API_KEY = os.getenv("CLOUDINARY_API_KEY", "").strip()
CLOUDINARY_API_SECRET = os.getenv("CLOUDINARY_API_SECRET", "").strip()
HAS_CLOUDINARY_CONFIG = bool(
    CLOUDINARY_URL
    or (CLOUDINARY_CLOUD_NAME and CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET)
)

STORAGES = {
    "default": {
        "BACKEND": (
            "shop.storage.OverwritingMediaCloudinaryStorage"
            if HAS_CLOUDINARY_CONFIG
            else "django.core.files.storage.FileSystemStorage"
        )
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
        if not DEBUG
        else "django.contrib.staticfiles.storage.StaticFilesStorage"
    },
}

# Cloudinary is used only when its runtime credentials are present.
# Local development and Codespaces fall back to the default filesystem media store.

# -------------------------------
# EMAIL CONFIGURATION (Gmail SMTP)
# -------------------------------
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = os.getenv("EMAIL_HOST") or "smtp.gmail.com"
EMAIL_PORT = int(os.getenv("EMAIL_PORT") or "587")
EMAIL_USE_TLS = True
EMAIL_TIMEOUT = 10

EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD")
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL") or EMAIL_HOST_USER

# -------------------------------
# OPENAI PROMPT WIDGET
# -------------------------------
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_PROMPT_MODEL = os.getenv("OPENAI_PROMPT_MODEL", "gpt-4o-mini")

# -------------------------------
# STRIPE CONFIGURATION
# -------------------------------
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY")
STRIPE_TEST_PUBLIC_KEY = os.getenv("STRIPE_TEST_PUBLIC_KEY")
STRIPE_SUCCESS_URL = os.getenv("STRIPE_SUCCESS_URL")
STRIPE_CANCEL_URL = os.getenv("STRIPE_CANCEL_URL")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")

# -------------------------------
# DEFAULT PK
# -------------------------------
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# -------------------------------
# CRISPY FORMS
# -------------------------------
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"
