from contextvars import ContextVar

from django.db import transaction
from django.utils import timezone

from soporte.adapters.api.permissions import user_role


contexto = ContextVar("auditoria_solicitud", default=None)


def identidad(user):
    if user is not None and user.is_authenticated:
        return {"usuario_id": user.pk, "usuario": user.get_username(), "rol": user_role(user)}
    return {"usuario_id": None, "usuario": "Anónimo", "rol": "SIN_ROL"}


def registrar(accion, entidad="", registro="", campos=None, anterior=None, nuevo=None, *, using="default", actor=None):
    state = contexto.get()
    if state is None:
        return
    evento = {
        "fecha": timezone.now(), "accion": accion, "entidad": entidad, "registro": str(registro),
        "campos": campos or [], "anterior": anterior or {}, "nuevo": nuevo or {},
        **(actor or identidad(getattr(state["request"], "user", None))),
    }
    transaction.on_commit(lambda: state["eventos"].append(evento), using=using)
