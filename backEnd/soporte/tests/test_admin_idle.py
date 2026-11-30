from datetime import timedelta

import pytest
from django.conf import settings
from django.contrib.auth.models import User
from django.test import Client
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from auditoria.models import ActividadAcceso, Evento
from soporteya_project.sesiones import clave_acceso


pytestmark = pytest.mark.django_db(transaction=True, databases=["default", "negocio"])


def api_login(client, username, password="ClaveSegura123!"):
    csrf = client.get("/api/auth/csrf/").json()["csrfToken"]
    return client.post("/api/auth/login/", {"username": username, "password": password},
                       format="json", HTTP_X_CSRFTOKEN=csrf)


def activity_for(client):
    key = client.cookies[settings.TOKEN_COOKIE_NAME].value
    return ActividadAcceso.objects.get(clave=clave_acceso(key, "token"))


def age(activity, seconds):
    ActividadAcceso.objects.filter(pk=activity.pk).update(ultimo=timezone.now() - timedelta(seconds=seconds))


def test_api_admin_aviso_consulta_no_renueva_y_continuar_exige_csrf():
    User.objects.create_superuser("guardia", password="ClaveSegura123!")
    client = APIClient(enforce_csrf_checks=True)
    assert api_login(client, "guardia").status_code == 200
    activity = activity_for(client)
    age(activity, 541)
    before = ActividadAcceso.objects.get(pk=activity.pk).ultimo
    response = client.get("/api/auth/admin-session/")
    assert response.status_code == 200 and response.json()["protegida"]
    assert 58 <= response.json()["restantes"] <= 59 and response.json()["aviso"] == 60
    assert ActividadAcceso.objects.get(pk=activity.pk).ultimo == before
    assert client.post("/api/auth/admin-session/").status_code == 403
    assert ActividadAcceso.objects.get(pk=activity.pk).ultimo == before
    csrf = client.get("/api/auth/csrf/").json()["csrfToken"]
    response = client.post("/api/auth/admin-session/", HTTP_X_CSRFTOKEN=csrf)
    assert response.status_code == 200 and response.json()["restantes"] == 600
    assert ActividadAcceso.objects.get(pk=activity.pk).ultimo > before


def test_api_admin_expira_token_cookie_y_cabecera_y_nuevo_login_no_lo_revive():
    user = User.objects.create_superuser("guardia", password="ClaveSegura123!")
    client = APIClient(enforce_csrf_checks=True)
    assert api_login(client, "guardia").status_code == 200
    key = client.cookies[settings.TOKEN_COOKIE_NAME].value
    activity = activity_for(client)
    age(activity, 600)
    response = client.get("/api/auth/me/")
    assert response.status_code == 401 and "inactividad" in response.json()["message"]
    assert not Token.objects.filter(user=user, key=key).exists()
    assert ActividadAcceso.objects.get(pk=activity.pk).vencido
    event = Evento.objects.get(accion="SESION_VENCIDA", solicitud=response["X-Request-ID"])
    assert event.usuario == user.username and event.rol == "SUPERVISOR"
    header = APIClient(enforce_csrf_checks=True)
    assert header.get("/api/auth/me/", HTTP_AUTHORIZATION=f"Token {key}").status_code == 401
    assert api_login(client, "guardia").status_code == 200
    assert client.cookies[settings.TOKEN_COOKIE_NAME].value != key
    assert client.get("/api/auth/me/").status_code == 200
    assert header.get("/api/auth/me/", HTTP_AUTHORIZATION=f"Token {key}").status_code == 401
    assert Evento.objects.filter(accion="SESION_VENCIDA").count() == 1


def test_api_admin_peticion_activa_renueva_y_escritura_vencida_no_se_ejecuta():
    User.objects.create_superuser("guardia", password="ClaveSegura123!")
    client = APIClient(enforce_csrf_checks=True)
    api_login(client, "guardia")
    activity = activity_for(client)
    age(activity, 500)
    assert client.get("/api/auth/me/").status_code == 200
    assert (timezone.now() - ActividadAcceso.objects.get(pk=activity.pk).ultimo).total_seconds() < 2
    csrf = client.get("/api/auth/csrf/").json()["csrfToken"]
    age(activity, 601)
    response = client.post("/api/categorias/", {"nombre": "No se debe guardar", "horas_sla": 4},
                           format="json", HTTP_X_CSRFTOKEN=csrf)
    assert response.status_code == 401
    from soporte.infrastructure.models import CategoriaModel
    assert not CategoriaModel.objects.filter(nombre="No se debe guardar").exists()


@pytest.mark.parametrize("staff", [False, True])
def test_otras_cuentas_conservan_su_comportamiento(staff):
    user = User.objects.create_user("operador", password="ClaveSegura123!", is_staff=staff)
    client = APIClient(enforce_csrf_checks=True)
    assert api_login(client, user.username).status_code == 200
    assert client.get("/api/auth/admin-session/").json() == {"protegida": False}
    assert not ActividadAcceso.objects.filter(usuario=user).exists()
    assert client.get("/api/auth/me/").status_code == 200


def admin_login(client):
    User.objects.create_superuser("admin-guardia", password="ClaveSegura123!")
    response = client.get("/admin/login/")
    csrf = response.cookies[settings.CSRF_COOKIE_NAME].value
    response = client.post("/admin/login/", {"username": "admin-guardia", "password": "ClaveSegura123!",
                                           "csrfmiddlewaretoken": csrf, "next": "/admin/"})
    assert response.status_code == 302
    return ActividadAcceso.objects.get(clave=clave_acceso(client.session.session_key, "sesion"))


def test_admin_django_aviso_y_renovacion_con_csrf_y_asset():
    client = Client(enforce_csrf_checks=True)
    activity = admin_login(client)
    page = client.get("/admin/")
    assert b"auditoria/admin-session.js" in page.content and b"idle-session.css" in page.content
    age(activity, 541)
    before = ActividadAcceso.objects.get(pk=activity.pk).ultimo
    assert client.get("/admin/sesion/").json()["restantes"] <= 59
    assert ActividadAcceso.objects.get(pk=activity.pk).ultimo == before
    assert client.post("/admin/sesion/").status_code == 403
    csrf = client.cookies[settings.CSRF_COOKIE_NAME].value
    renewed = client.post("/admin/sesion/", HTTP_X_CSRFTOKEN=csrf)
    assert renewed.status_code == 200 and renewed.json()["restantes"] == 600


def test_admin_django_vencido_redirige_y_registra_una_vez():
    client = Client(enforce_csrf_checks=True)
    activity = admin_login(client)
    age(activity, 601)
    response = client.get("/admin/")
    assert response.status_code == 302 and response["Location"] == "/admin/login/?expired=1"
    assert "_auth_user_id" not in client.session
    assert Evento.objects.filter(accion="SESION_VENCIDA", origen="ADMIN", usuario="admin-guardia").count() == 1
    assert client.get("/admin/sesion/").status_code == 401
    assert b"inactividad" in client.get("/admin/login/?expired=1").content


def test_admin_django_post_rechazado_por_csrf_no_extiende_el_plazo():
    client = Client(enforce_csrf_checks=True)
    activity = admin_login(client)
    age(activity, 541)
    before = ActividadAcceso.objects.get(pk=activity.pk).ultimo
    response = client.post("/admin/auth/user/", {"action": "delete_selected"})
    assert response.status_code == 403
    assert ActividadAcceso.objects.get(pk=activity.pk).ultimo == before


def test_admin_django_consulta_de_estado_caducada_no_renueva():
    client = Client(enforce_csrf_checks=True)
    activity = admin_login(client)
    age(activity, 600)
    response = client.get("/admin/sesion/")
    assert response.status_code == 401 and "inactividad" in response.json()["message"]
    assert "_auth_user_id" not in client.session


def test_promover_cuenta_existente_inicializa_control_y_cabecera_no_lo_evade():
    user = User.objects.create_user("nuevo-admin", password="ClaveSegura123!")
    client = APIClient(enforce_csrf_checks=True)
    assert api_login(client, user.username).status_code == 200
    user.is_superuser = user.is_staff = True
    user.save()
    assert client.get("/api/auth/me/").status_code == 200
    activity = activity_for(client)
    key = client.cookies[settings.TOKEN_COOKIE_NAME].value
    age(activity, 600)
    assert APIClient().get("/api/auth/me/", HTTP_AUTHORIZATION=f"Token {key}").status_code == 401
