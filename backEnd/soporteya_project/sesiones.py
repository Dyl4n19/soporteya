from hashlib import sha256
from math import ceil

from django.conf import settings
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import redirect
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods
from rest_framework.authtoken.models import Token

from auditoria.models import ActividadAcceso
from auditoria.registro import identidad, registrar


MENSAJE_VENCIMIENTO = "Tu sesión venció por inactividad. Inicia sesión nuevamente."


def clave_acceso(credencial, canal):
    return sha256(f"{canal}:{credencial}".encode()).hexdigest()


def iniciar_acceso(user, credencial, canal):
    if user.is_superuser and credencial:
        ActividadAcceso.objects.using("default").update_or_create(
            clave=clave_acceso(credencial, canal),
            defaults={"usuario": user, "canal": canal, "ultimo": timezone.now(), "vencido": False},
        )


def comprobar_acceso(request, user, credencial, canal, *, renovar=False):
    if not user.is_superuser:
        return {"protegida": False}
    now = timezone.now()
    with transaction.atomic(using="default"):
        activity, _ = ActividadAcceso.objects.using("default").select_for_update().get_or_create(
            clave=clave_acceso(credencial, canal),
            defaults={"usuario": user, "canal": canal, "ultimo": now},
        )
        elapsed = max(0, (now - activity.ultimo).total_seconds())
        expired = activity.vencido or elapsed >= settings.ADMIN_IDLE_TIMEOUT_SECONDS
        if expired:
            if not activity.vencido:
                activity.vencido = True
                activity.save(update_fields=["vencido"], using="default")
                registrar("SESION_VENCIDA", "usuario", user.pk, actor=identidad(user))
            if canal == "token":
                Token.objects.filter(key=credencial, user=user).delete()
        elif renovar:
            activity.ultimo = now
            activity.save(update_fields=["ultimo"], using="default")
            elapsed = 0
    if expired:
        if canal == "sesion":
            request.session.flush()
        return None
    return {
        "protegida": True,
        "restantes": ceil(settings.ADMIN_IDLE_TIMEOUT_SECONDS - elapsed),
        "aviso": settings.ADMIN_IDLE_WARNING_SECONDS,
    }


class AdminIdleMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        admin_page = request.path_info.startswith("/admin/") and request.path_info != "/admin/sesion/"
        if admin_page and request.user.is_authenticated and request.user.is_superuser:
            active = comprobar_acceso(request, request.user, request.session.session_key, "sesion", renovar=True)
            if active is None:
                return redirect("/admin/login/?expired=1")
        return None


@never_cache
@csrf_protect
@require_http_methods(["GET", "POST"])
def admin_session_view(request):
    if not request.user.is_authenticated:
        return JsonResponse({"message": MENSAJE_VENCIMIENTO, "field": None}, status=401)
    state = comprobar_acceso(request, request.user, request.session.session_key, "sesion",
                             renovar=request.method == "POST")
    if state is None:
        return JsonResponse({"message": MENSAJE_VENCIMIENTO, "field": None}, status=401)
    return JsonResponse(state)
