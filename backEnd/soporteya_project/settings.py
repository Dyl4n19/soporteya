import os
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

from .firewall import parse_networks

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR.parent / ".env")

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")
HTTPS_ONLY = os.getenv("DJANGO_HTTPS_ONLY", "False").lower() == "true"
DEBUG = not HTTPS_ONLY and os.getenv("DJANGO_DEBUG", "False").lower() == "true"
if HTTPS_ONLY and (len(SECRET_KEY) < 50 or len(set(SECRET_KEY)) < 5 or SECRET_KEY.startswith("django-insecure-")):
    raise ImproperlyConfigured("Configura una DJANGO_SECRET_KEY aleatoria de al menos 50 caracteres para el modo HTTPS.")
ALLOWED_HOSTS = [x.strip() for x in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]").split(",")]

LOCAL_ADMIN_NETWORKS = "127.0.0.0/8,::1/128"
FIREWALL_ADMIN_NETWORKS = parse_networks(
    "FIREWALL_ADMIN_NETWORKS", os.getenv("FIREWALL_ADMIN_NETWORKS", LOCAL_ADMIN_NETWORKS)
)
FIREWALL_DENY_NETWORKS = parse_networks("FIREWALL_DENY_NETWORKS", os.getenv("FIREWALL_DENY_NETWORKS", ""))
FIREWALL_TRUSTED_PROXIES = parse_networks("FIREWALL_TRUSTED_PROXIES", os.getenv("FIREWALL_TRUSTED_PROXIES", ""))

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "rest_framework.authtoken",
    "axes",
    "django_filters",
    "soporte",
    "auditoria",
]

MIDDLEWARE = [
    "auditoria.middleware.HistorialMiddleware",
    "soporteya_project.firewall.FirewallMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "soporteya_project.sesiones.AdminIdleMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "soporteya_project.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
WSGI_APPLICATION = "soporteya_project.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
        "OPTIONS": {"transaction_mode": "IMMEDIATE"},
    },
}

BUSINESS_DB_ENGINE = os.getenv("BUSINESS_DB_ENGINE", "oracle").lower()
FIREBASE_PROJECT_ID = os.getenv("FIREBASE_PROJECT_ID", "")
FIREBASE_SERVICE_ACCOUNT_FILE = os.getenv("FIREBASE_SERVICE_ACCOUNT_FILE", "")
if BUSINESS_DB_ENGINE == "sqlite":
    DATABASES["negocio"] = {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "negocio.sqlite3",
    }
    BUSINESS_MODELS_MANAGED = True
else:
    DATABASES["negocio"] = {
        "ENGINE": "django.db.backends.oracle",
        "NAME": os.getenv("ORACLE_DSN", ""),
        "USER": os.getenv("ORACLE_USER", ""),
        "PASSWORD": os.getenv("ORACLE_PASSWORD", ""),
        "OPTIONS": {},
    }
    BUSINESS_MODELS_MANAGED = False

DATABASE_ROUTERS = ["soporteya_project.routers.BusinessRouter"]

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=15)
AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
AXES_CLIENT_IP_CALLABLE = "soporteya_project.firewall.client_ip_for_axes"
AXES_LOCKOUT_CALLABLE = "soporte.adapters.api.authentication.login_locked"
AXES_RESET_ON_SUCCESS = True
AXES_RESET_COOL_OFF_ON_FAILURE_DURING_LOCKOUT = False
AXES_SENSITIVE_PARAMETERS = ["username", "ip_address", "csrfmiddlewaretoken", "csrfToken", "token"]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-cl"
TIME_ZONE = "America/Santiago"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "soporteya-local-cache",
    },
    "feriados": {
        "BACKEND": "django.core.cache.backends.filebased.FileBasedCache",
        "LOCATION": BASE_DIR / ".feriados_cache",
        "TIMEOUT": 7 * 24 * 60 * 60,
        "OPTIONS": {"MAX_ENTRIES": 100},
    },
}

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "soporte.adapters.api.authentication.CookieTokenAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "soporte.adapters.api.pagination.ApiPagination",
    "PAGE_SIZE": 10,
    "EXCEPTION_HANDLER": "soporte.adapters.api.exceptions.uniform_exception_handler",
}

CORS_ALLOWED_ORIGINS = [os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")]
CORS_ALLOW_CREDENTIALS = True
CORS_URLS_REGEX = r"^/api/.*$"
CSRF_TRUSTED_ORIGINS = CORS_ALLOWED_ORIGINS
TOKEN_COOKIE_NAME = "soporteya_token"
SECURE_SSL_REDIRECT = HTTPS_ONLY
SECURE_HSTS_SECONDS = 86400 if HTTPS_ONLY else 0
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = HTTPS_ONLY
CSRF_COOKIE_SECURE = HTTPS_ONLY
TOKEN_COOKIE_SECURE = HTTPS_ONLY or os.getenv("TOKEN_COOKIE_SECURE", "False").lower() == "true"
TOKEN_COOKIE_SAMESITE = "Lax"
ADMIN_IDLE_TIMEOUT_SECONDS = 600
ADMIN_IDLE_WARNING_SECONDS = 60

