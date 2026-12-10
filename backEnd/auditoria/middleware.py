import logging
from uuid import uuid4

from django.db import transaction

from soporteya_project.firewall import parse_address

from .models import Evento
from .registro import contexto, identidad


logger = logging.getLogger("soporteya.auditoria")


class HistorialMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        state = {"request": request, "eventos": []}
        token = contexto.set(state)
        solicitud = uuid4()
        try:
            response = self.get_response(request)
            relevant = request.path_info.startswith(("/api/", "/admin/")) or request.path_info == "/admin"
            if relevant and response.status_code >= 400:
                state["eventos"].append({
                    **identidad(getattr(request, "user", None)),
                    "accion": "ACCESO_RECHAZADO" if response.status_code in (401, 403, 429) else "SOLICITUD_FALLIDA",
                })
            try:
                client_ip = str(parse_address(getattr(request, "firewall_client_ip", request.META.get("REMOTE_ADDR"))))
            except ValueError:
                client_ip = None
            eventos = []
            for event in state["eventos"]:
                resultado = "CONFIRMADO"
                if event["accion"] in ("ACCESO_RECHAZADO", "SOLICITUD_FALLIDA", "LOGIN_FALLIDO", "LOGIN_BLOQUEADO"):
                    resultado = "RECHAZADO"
                eventos.append(Evento(
                    **event, solicitud=solicitud, metodo=request.method, ruta=request.path_info[:512],
                    ip=client_ip, origen="ADMIN" if request.path_info.startswith("/admin") else "API",
                    resultado=resultado, codigo_http=response.status_code,
                ))
            if eventos:
                try:
                    with transaction.atomic(using="default"):
                        Evento.objects.using("default").bulk_create(eventos)
                except Exception:
                    logger.exception("No se pudo guardar el historial de la solicitud %s", solicitud)
            if relevant:
                response["X-Request-ID"] = str(solicitud)
            return response
        finally:
            contexto.reset(token)
