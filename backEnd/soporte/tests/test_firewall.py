import os
import subprocess
import sys
from datetime import timedelta
from ipaddress import ip_network

import pytest
from axes.models import AccessAttempt
from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from soporteya_project.firewall import parse_networks


pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("ip", ["127.0.0.1", "::1", "::ffff:127.0.0.1"])
def test_admin_disponible_desde_loopback(client, ip):
    assert client.get("/admin/login/", REMOTE_ADDR=ip).status_code == 200


def test_admin_reservado_y_api_disponible_desde_otra_red(client):
    remote = {"REMOTE_ADDR": "192.0.2.10", "HTTP_X_REAL_IP": "127.0.0.1"}
    for path in ("/admin", "/admin/", "/admin/login/"):
        response = client.get(path, **remote)
        assert response.status_code == 403
        assert response.json()["field"] is None
    assert client.get("/api/auth/csrf/", **remote).status_code == 200


def test_red_bloqueada_tiene_prioridad_incluso_en_preflight(client, settings):
    settings.FIREWALL_ADMIN_NETWORKS = (ip_network("192.0.2.0/24"),)
    settings.FIREWALL_DENY_NETWORKS = parse_networks("FIREWALL_DENY_NETWORKS", "::ffff:192.0.2.32/123")
    assert settings.FIREWALL_DENY_NETWORKS == (ip_network("192.0.2.32/27"),)
    assert client.get("/admin/login/", REMOTE_ADDR="192.0.2.31").status_code == 200
    for path in ("/admin/login/", "/api/auth/csrf/"):
        response = client.get(path, REMOTE_ADDR="::ffff:192.0.2.32")
        assert response.status_code == 403
        assert "no-store" in response["Cache-Control"]
    response = client.options("/api/tickets/", REMOTE_ADDR="192.0.2.33",
                              HTTP_ORIGIN=settings.CORS_ALLOWED_ORIGINS[0],
                              HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST")
    assert response.status_code == 403


def test_proxy_de_confianza_requiere_una_ip_y_aplica_la_red_ipv6(client, settings):
    settings.FIREWALL_TRUSTED_PROXIES = (ip_network("192.0.2.7"),)
    settings.FIREWALL_ADMIN_NETWORKS = (ip_network("2001:db8:42::/64"),)
    peer = {"REMOTE_ADDR": "192.0.2.7"}
    assert client.get("/admin/login/", HTTP_X_REAL_IP="2001:db8:42::10", **peer).status_code == 200
    assert client.get("/admin/login/", HTTP_X_REAL_IP="2001:db8:43::10", **peer).status_code == 403
    for value in ("", "invalida", "192.0.2.1, 192.0.2.2"):
        assert client.get("/api/auth/csrf/", HTTP_X_REAL_IP=value, **peer).status_code == 403


def test_direccion_ausente_y_configuracion_invalida_se_rechazan(client):
    assert client.get("/api/auth/csrf/", REMOTE_ADDR="").status_code == 403
    with pytest.raises(ImproperlyConfigured, match="FIREWALL_DENY_NETWORKS"):
        parse_networks("FIREWALL_DENY_NETWORKS", "192.0.2.0/24,red-invalida")


def test_https_directo_y_terminado_en_proxy_de_confianza(client, settings):
    settings.FIREWALL_TRUSTED_PROXIES = (ip_network("192.0.2.7"),)
    settings.SECURE_SSL_REDIRECT = settings.CSRF_COOKIE_SECURE = True
    settings.SECURE_HSTS_SECONDS = 86400
    path = "/api/auth/csrf/"
    direct = client.get(path, REMOTE_ADDR="198.51.100.7", HTTP_X_FORWARDED_PROTO="https")
    assert direct.status_code == 301
    assert direct["Location"].startswith("https://")
    tls = client.get(path, secure=True)
    via_proxy = client.get(path, REMOTE_ADDR="192.0.2.7", HTTP_X_REAL_IP="198.51.100.7",
                           HTTP_X_FORWARDED_PROTO="https")
    for response in (tls, via_proxy):
        assert response.status_code == 200
        assert response["Strict-Transport-Security"] == "max-age=86400"
        assert response.cookies[settings.CSRF_COOKIE_NAME]["secure"]
        assert "private" in response["Cache-Control"] and "no-store" in response["Cache-Control"]


def test_perfil_https_exige_clave_de_despliegue_y_protege_las_tres_cookies(settings):
    env = os.environ | {"DJANGO_SETTINGS_MODULE": "soporteya_project.settings", "DJANGO_HTTPS_ONLY": "True",
                        "DJANGO_DEBUG": "True", "DJANGO_SECRET_KEY": "solo-desarrollo"}
    probe = ("from django.conf import settings as s; assert s.SECURE_SSL_REDIRECT and not s.DEBUG; "
             "assert s.CSRF_COOKIE_SECURE and s.SESSION_COOKIE_SECURE and s.TOKEN_COOKIE_SECURE")
    command = [sys.executable, "-c", probe]
    bad = subprocess.run(command, cwd=settings.BASE_DIR, env=env, capture_output=True)
    assert bad.returncode != 0 and b"DJANGO_SECRET_KEY" in bad.stderr
    env["DJANGO_SECRET_KEY"] = get_random_secret_key()
    subprocess.run(command, cwd=settings.BASE_DIR, env=env, check=True)


def post_login(client, username, password, *, admin=False):
    token = client.get("/api/auth/csrf/").json()["csrfToken"]
    data = {"username": username, "password": password}
    if admin:
        return client.post("/admin/login/", data, HTTP_X_CSRFTOKEN=token)
    return client.post("/api/auth/login/", data, format="json", HTTP_X_CSRFTOKEN=token)


def test_cinco_fallos_comparten_bloqueo_entre_api_y_admin_y_luego_caducan(settings):
    username, password = "guardia", "ClaveTemporal1!"
    get_user_model().objects.create_user(username, password=password, is_staff=True)
    client = APIClient(enforce_csrf_checks=True)
    for _ in range(4):
        assert post_login(client, username, "incorrecta").status_code == 400
    response = post_login(client, username, "incorrecta", admin=True)
    assert response.status_code == 429
    assert response["Retry-After"] == "900"
    attempt = AccessAttempt.objects.get(username=username)
    response = post_login(client, username, password)
    assert response.status_code == 429
    assert response.json()["field"] is None
    assert "no-store" in response["Cache-Control"]
    assert AccessAttempt.objects.get(pk=attempt.pk).attempt_time == attempt.attempt_time
    assert not Token.objects.exists()
    expired = timezone.now() - settings.AXES_COOLOFF_TIME - timedelta(seconds=1)
    AccessAttempt.objects.filter(pk=attempt.pk).update(attempt_time=expired)
    assert post_login(client, username, password).status_code == 200
    assert not AccessAttempt.objects.filter(username=username).exists()


def test_bloqueo_por_cuenta_e_ip_y_exito_reinicia_el_contador(settings):
    settings.AXES_FAILURE_LIMIT = 2
    settings.FIREWALL_TRUSTED_PROXIES = (ip_network("192.0.2.7"),)
    client = APIClient(enforce_csrf_checks=True, REMOTE_ADDR="192.0.2.7", HTTP_X_REAL_IP="198.51.100.10")
    other_ip = APIClient(enforce_csrf_checks=True, REMOTE_ADDR="192.0.2.7", HTTP_X_REAL_IP="198.51.100.11")
    for name in ("turno1", "turno2"):
        get_user_model().objects.create_user(name, password="Temporal!")
    assert post_login(client, "turno1", "incorrecta").status_code == 400
    assert post_login(client, "turno1", "Temporal!").status_code == 200
    assert post_login(client, "turno1", "incorrecta").status_code == 400
    assert post_login(client, "turno1", "incorrecta").status_code == 429
    assert post_login(client, "turno2", "Temporal!").status_code == 200
    assert post_login(other_ip, "turno1", "Temporal!").status_code == 200
    assert post_login(client, "turno1", "Temporal!").status_code == 429


def test_rechazo_csrf_no_consume_intentos_y_respuestas_privadas():
    client = APIClient(enforce_csrf_checks=True)
    response = client.post("/api/auth/login/", {"username": "guardia", "password": "incorrecta"}, format="json")
    assert response.status_code == 403
    assert "no-store" in response["Cache-Control"]
    assert client.get("/api/auth/me/").status_code == 401
    assert not AccessAttempt.objects.exists()
