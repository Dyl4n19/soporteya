from unittest.mock import patch

import pytest
from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.db import transaction
from django.test import RequestFactory
from rest_framework.test import APIClient

from auditoria.models import Evento
from auditoria.registro import contexto
from soporte.application.exceptions import RuleViolationError
from soporte.container import comentario_repository
from soporte.infrastructure.models import TicketModel


pytestmark = pytest.mark.django_db(transaction=True, databases=["default", "negocio"])


def test_ticket_detalle_cambios_y_borrado_con_actor_y_solicitud(api, business_data):
    created = api.post("/api/tickets/", business_data | {"tecnico_id": None,
                       "comentarios": [{"texto": "Información privada de prueba"}]}, format="json")
    assert created.status_code == 201
    pk = created.json()["id_ticket"]
    events = Evento.objects.filter(solicitud=created["X-Request-ID"])
    assert set(events.values_list("entidad", flat=True)) == {"ticket", "comentario"}
    assert set(events.values_list("usuario", flat=True)) == {"supervisor"}
    assert all(event.rol == "SUPERVISOR" and event.resultado == "CONFIRMADO" for event in events)
    assert "Información privada" not in str(list(events.values()))
    url = f"/api/tickets/{pk}/"
    edited = api.patch(url, {"titulo": "Nuevo título de revisión"}, format="json")
    event = Evento.objects.get(solicitud=edited["X-Request-ID"], entidad="ticket")
    assert event.accion == "MODIFICAR" and "titulo" in event.campos
    assigned = api.patch(url, {"tecnico_id": business_data["tecnico_id"]}, format="json")
    state = Evento.objects.get(solicitud=assigned["X-Request-ID"], accion="CAMBIAR_ESTADO")
    assert state.anterior["estado"] == "ABIERTO" and state.nuevo["estado"] == "ASIGNADO"
    disposable = api.post("/api/tickets/", business_data | {"tecnico_id": None}, format="json").json()["id_ticket"]
    response = api.delete(f"/api/tickets/{disposable}/")
    event = Evento.objects.get(solicitud=response["X-Request-ID"], accion="ELIMINAR")
    assert event.registro == str(disposable) and not TicketModel.objects.filter(pk=disposable).exists()


def test_fallo_segundo_comentario_revierte_eventos_y_registros(api, business_data):
    original = comentario_repository.add
    calls = []

    def fail_second(*args):
        calls.append(args)
        if len(calls) == 2:
            raise RuleViolationError("Fallo controlado")
        return original(*args)

    with patch.object(comentario_repository, "add", side_effect=fail_second):
        response = api.post("/api/tickets/", business_data | {"comentarios": [
            {"texto": "Primero"}, {"texto": "Segundo"}]}, format="json")
    assert response.status_code == 409 and not TicketModel.objects.exists()
    events = Evento.objects.filter(solicitud=response["X-Request-ID"])
    assert list(events.values_list("accion", flat=True)) == ["SOLICITUD_FALLIDA"]


def test_historial_solo_lectura_filtros_paginacion_y_tecnico(api, business_data):
    for name in ("Accesos", "Equipos", "Redes"):
        assert api.post("/api/categorias/", {"nombre": name, "horas_sla": 4}, format="json").status_code == 201
    response = api.get("/api/historial/?entidad=categoria&accion=CREAR&page_size=1")
    assert response.status_code == 200 and response.json()["count"] == 3 and response.json()["next"]
    row = response.json()["results"][0]
    filtered = api.get(f"/api/historial/?entidad=categoria&registro={row['registro']}&search=supervisor")
    assert filtered.json()["count"] == 1
    assert api.get("/api/historial/?desde=2026-12-20&hasta=2026-01-01").status_code == 400
    assert api.get("/api/historial/?accion=INEXISTENTE").status_code == 400
    assert api.post("/api/historial/", {}, format="json").status_code == 405
    assert api.delete(f"/api/historial/{row['id']}/").status_code == 404
    tech = User.objects.create_user("tecnico-auditoria")
    tech.groups.add(Group.objects.create(name="TECNICO"))
    api.force_authenticate(tech)
    forbidden = api.get("/api/historial/")
    assert forbidden.status_code == 403
    event = Evento.objects.get(solicitud=forbidden["X-Request-ID"])
    assert event.usuario == tech.username and event.accion == "ACCESO_RECHAZADO"
    api.force_authenticate(None)
    assert api.get("/api/historial/").status_code == 401


def test_login_logout_y_denegacion_de_red_sin_secretos():
    User.objects.create_user("auditor-login", password="Privada123!")
    client = APIClient(enforce_csrf_checks=True)
    csrf = client.get("/api/auth/csrf/").json()["csrfToken"]
    bad = client.post("/api/auth/login/", {"username": "auditor-login", "password": "SecretoIncorrecto"},
                      format="json", HTTP_X_CSRFTOKEN=csrf)
    assert bad.status_code == 400
    assert Evento.objects.filter(solicitud=bad["X-Request-ID"], accion="LOGIN_FALLIDO").exists()
    good = client.post("/api/auth/login/", {"username": "auditor-login", "password": "Privada123!"},
                       format="json", HTTP_X_CSRFTOKEN=csrf)
    assert good.status_code == 200
    assert Evento.objects.get(solicitud=good["X-Request-ID"], accion="LOGIN").usuario == "auditor-login"
    csrf = client.get("/api/auth/csrf/").json()["csrfToken"]
    out = client.post("/api/auth/logout/", HTTP_X_CSRFTOKEN=csrf)
    assert out.status_code == 204
    assert Evento.objects.get(solicitud=out["X-Request-ID"], accion="LOGOUT").usuario == "auditor-login"
    denied = client.get("/admin/login/", REMOTE_ADDR="198.51.100.7")
    assert denied.status_code == 403
    assert Evento.objects.get(solicitud=denied["X-Request-ID"]).ip == "198.51.100.7"
    logs = str(list(Evento.objects.values()))
    assert "Privada123!" not in logs and "SecretoIncorrecto" not in logs and csrf not in logs


def test_admin_registra_y_protege_eventos(client):
    call_command("setup_demo", verbosity=0)
    client.force_login(User.objects.get(username="admin"))
    response = client.post("/admin/soporte/categoriamodel/add/", {"nombre": "Categoría de admin",
                           "horas_sla": 8, "activo": "on", "_save": "Guardar"})
    assert response.status_code == 302
    event = Evento.objects.get(solicitud=response["X-Request-ID"], entidad="categoria")
    assert event.usuario == "admin" and event.origen == "ADMIN"
    assert client.get("/admin/auditoria/evento/").status_code == 200
    assert client.post(f"/admin/auditoria/evento/{event.pk}/delete/", {"post": "yes"}).status_code == 403


def test_roles_guardan_valores_anteriores_y_nuevos_y_rollback():
    actor = User.objects.create_superuser("auditor", password="Auditor123!")
    group = Group.objects.create(name="SUPERVISOR")
    user = User.objects.create_user("destinatario")
    request = RequestFactory().post("/admin/auth/user/")
    request.user = actor
    state = {"request": request, "eventos": []}
    token = contexto.set(state)
    try:
        user.groups.add(group)
        user.groups.clear()
        assert state["eventos"][0]["anterior"] == {"ids": []}
        assert state["eventos"][0]["nuevo"] == {"ids": [group.pk]}
        assert state["eventos"][1]["anterior"] == {"ids": [group.pk]}
        assert state["eventos"][1]["nuevo"] == {"ids": []}
        count = len(state["eventos"])
        with transaction.atomic():
            user.groups.add(group)
            transaction.set_rollback(True)
        assert len(state["eventos"]) == count
    finally:
        contexto.reset(token)
