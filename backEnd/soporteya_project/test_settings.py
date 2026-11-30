from django.core.management.utils import get_random_secret_key

from .settings import *


SECRET_KEY = get_random_secret_key()
DATABASES = {
    "default": {**DATABASES["default"], "NAME": ":memory:"},
    "negocio": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"},
}
BUSINESS_DB_ENGINE = "sqlite"
BUSINESS_MODELS_MANAGED = True
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
FIREWALL_ADMIN_NETWORKS = parse_networks("FIREWALL_ADMIN_NETWORKS", LOCAL_ADMIN_NETWORKS)
FIREWALL_DENY_NETWORKS = ()
FIREWALL_TRUSTED_PROXIES = ()
HTTPS_ONLY = SECURE_SSL_REDIRECT = SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = TOKEN_COOKIE_SECURE = False
SECURE_HSTS_SECONDS = 0
