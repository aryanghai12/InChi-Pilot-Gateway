import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables
load_dotenv(BASE_DIR / ".env")


def env_flag(name, default=False):
    """Read a boolean environment variable ("true", "1", "yes" are true)."""
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.strip().lower() in ("true", "1", "yes")


# Secure by default (ISSUE-041). There is no fallback secret: every environment, including
# local development, CI and Compose, must supply SECRET_KEY (backend/.env, GitHub Actions
# or the root .env through docker-compose.yml).
SECRET_KEY = os.getenv("SECRET_KEY", "").strip()
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "SECRET_KEY is not set. Add SECRET_KEY to backend/.env (see backend/.env.example) "
        "or export it before running Django."
    )

DEBUG = env_flag("DEBUG", default=False)

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",")
    if host.strip()
]

# Application definition
INSTALLED_APPS = [
    # Django core
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "drf_spectacular",
    # InChi Core Apps
    "apps.accounts.apps.AccountsConfig",
    "apps.registry.apps.RegistryConfig",
    "apps.readiness.apps.ReadinessConfig",
    "apps.demand.apps.DemandConfig",
    "apps.matching.apps.MatchingConfig",
    "apps.opportunities.apps.OpportunitiesConfig",
    "apps.audit.apps.AuditConfig",
    "apps.dashboard.apps.DashboardConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # Admin static files under gunicorn (ARCHITECTURE.md §5)
    "config.middleware.CorrelationIdMiddleware",  # InChi Request Correlation Tracking
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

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
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# Database Configuration
# PostgreSQL through DATABASE_URL is the default (the audit-immutability trigger, TD-03,
# exists only there). SQLite is an explicit local-development opt-in (USE_SQLITE=True),
# never a silent fallback (ISSUE-041).
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
USE_SQLITE = env_flag("USE_SQLITE", default=False)

if DATABASE_URL:
    import urllib.parse

    parsed_db = urllib.parse.urlparse(DATABASE_URL)
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": parsed_db.path.lstrip("/"),
            "USER": parsed_db.username,
            "PASSWORD": parsed_db.password,
            "HOST": parsed_db.hostname,
            "PORT": parsed_db.port or 5432,
        }
    }
elif USE_SQLITE:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    raise ImproperlyConfigured(
        "DATABASE_URL is not set. Point it at PostgreSQL, or set USE_SQLITE=True in "
        "backend/.env for local development only (no audit-immutability trigger on SQLite)."
    )

# Custom User Model
AUTH_USER_MODEL = "accounts.User"

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Django REST Framework (DRF)
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        # SessionAuthentication that reports CSRF failures as csrf_failed (ISSUE-011).
        "config.authentication.CsrfAwareSessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",  # Deny-by-default
    ],
    "EXCEPTION_HANDLER": "config.exceptions.custom_exception_handler",
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 25,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # Login Rate Limiting & Throttling (TD-04 / Week 5)
    # Scope throttling strictly to LoginView (no global AnonRateThrottle across shared Next.js
    # proxy IP) and ignore client-supplied X-Forwarded-For headers (NUM_PROXIES = 0).
    "NUM_PROXIES": 0,
    "DEFAULT_THROTTLE_RATES": {
        "login": os.getenv("THROTTLE_LOGIN_RATE", "5/minute"),
    },
}

# Shared cache for the login throttle (TD-04 §3.4, NEW-06). The default LocMemCache is per
# process, so 3 Gunicorn workers allowed up to 15 failed logins/minute. DatabaseCache keeps
# the attempt history in the existing database, so every worker shares one 5/minute limit.
# No new service. The table is created by `migrate` (post_migrate hook in AccountsConfig),
# by `createcachetable` in docker-entrypoint.sh, and automatically for test databases.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
    }
}

# drf-spectacular OpenAPI Settings
SPECTACULAR_SETTINGS = {
    "TITLE": "InChi Pilot Gateway API",
    "DESCRIPTION": "Private internal API for BNCS InChi Pilot Gateway (Supplier & Demand Matching)",
    "VERSION": "v0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    # The live schema and Swagger UI need a signed-in session (ISSUE-015); the committed
    # docs/api/openapi.yaml stays the public contract for frontend type generation.
    "SERVE_PERMISSIONS": ["rest_framework.permissions.IsAuthenticated"],
    "COMPONENT_SPLIT_REQUEST": True,
    # One stable name for the v2.2 §7 condition set, shared by assessment evidence
    # and the registry evidence verify action.
    "ENUM_NAME_OVERRIDES": {
        "EvidenceConditionEnum": "apps.readiness.models.EvidenceCondition",
    },
}

# Session & Cookie Security
SESSION_COOKIE_AGE = int(os.getenv("SESSION_COOKIE_AGE", "28800"))  # 8 hours
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "False").lower() in (
    "true",
    "1",
)

CSRF_COOKIE_HTTPONLY = (
    False  # Allows Next.js frontend to read token for X-CSRFToken header
)
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = os.getenv("CSRF_COOKIE_SECURE", "False").lower() in ("true", "1")
CSRF_FAILURE_VIEW = "config.exceptions.csrf_failure"

# CSRF Trusted Origins
# No CORS: the browser reaches Django only through the Next.js same-origin proxy (TD-09),
# so django-cors-headers and its credentialed allow-list are removed (ISSUE-017).
csrf_trusted = os.getenv(
    "CSRF_TRUSTED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
)
CSRF_TRUSTED_ORIGINS = [
    origin.strip() for origin in csrf_trusted.split(",") if origin.strip()
]

# Admin Path
ADMIN_URL_PATH = os.getenv("ADMIN_URL_PATH", "admin/").strip("/") + "/"
