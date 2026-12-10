from django.contrib.auth.models import Group, User
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.db.models.signals import m2m_changed, post_delete, post_save, pre_save
from django.dispatch import receiver

from soporte.infrastructure.models import CategoriaModel, ComentarioModel, EmpresaModel, TecnicoModel, TicketModel

from .registro import contexto, identidad, registrar


ENTIDADES = {
    EmpresaModel: "empresa", CategoriaModel: "categoria", TecnicoModel: "tecnico",
    TicketModel: "ticket", ComentarioModel: "comentario", User: "usuario", Group: "grupo",
}
CAMPOS_CONTROL = {
    "empresa_id", "categoria_id", "tecnico_id", "ticket_id", "numero", "estado", "prioridad",
    "fecha_cierre", "plan", "activo", "horas_sla", "username", "name", "is_active", "is_staff", "is_superuser",
}


def datos(instance):
    return {field.attname: field.value_from_object(instance) for field in instance._meta.concrete_fields}


def referencia(instance):
    if isinstance(instance, ComentarioModel):
        return f"{instance.ticket_id}/{instance.numero}"
    return str(instance.pk)


def controles(values):
    return {key: str(value) if key == "fecha_cierre" and value is not None else value
            for key, value in values.items() if key in CAMPOS_CONTROL}


@receiver(pre_save, dispatch_uid="auditoria_antes")
def antes(sender, instance, using, raw=False, **kwargs):
    if contexto.get() is None or sender not in ENTIDADES or raw:
        return
    original = sender.objects.using(using).filter(pk=instance.pk).first() if instance.pk else None
    instance._auditoria_anterior = datos(original) if original else {}


@receiver(post_save, dispatch_uid="auditoria_guardado")
def guardado(sender, instance, using, created, raw=False, **kwargs):
    if contexto.get() is None or sender not in ENTIDADES or raw:
        return
    old = getattr(instance, "_auditoria_anterior", {})
    new = datos(instance)
    changed = [key for key in new if old.get(key) != new[key] and key != instance._meta.pk.attname]
    if not created and not changed:
        return
    action = "CREAR" if created else "MODIFICAR"
    if not created and sender is TicketModel and "estado" in changed:
        action = "CAMBIAR_ESTADO"
    registrar(action, ENTIDADES[sender], referencia(instance), changed, controles(old), controles(new), using=using)


@receiver(post_delete, dispatch_uid="auditoria_eliminado")
def eliminado(sender, instance, using, **kwargs):
    if sender in ENTIDADES:
        registrar("ELIMINAR", ENTIDADES[sender], referencia(instance), anterior=controles(datos(instance)), using=using)


@receiver(user_logged_in, dispatch_uid="auditoria_login")
def acceso(sender, request, user, **kwargs):
    from soporteya_project.sesiones import iniciar_acceso

    iniciar_acceso(user, request.session.session_key, "sesion")
    registrar("LOGIN", "usuario", user.pk, actor=identidad(user))


@receiver(user_logged_out, dispatch_uid="auditoria_logout")
def salida(sender, request, user, **kwargs):
    registrar("LOGOUT", "usuario", user.pk if user else "", actor=identidad(user))


@receiver(user_login_failed, dispatch_uid="auditoria_login_fallido")
def acceso_fallido(sender, credentials, request, **kwargs):
    username = str(credentials.get("username") or credentials.get("user") or "")[:150]
    registrar("LOGIN_FALLIDO", "usuario", actor={
        "usuario_id": None, "usuario": username or "Anónimo", "rol": "SIN_ROL",
    })


@receiver(m2m_changed, sender=User.groups.through, dispatch_uid="auditoria_roles")
@receiver(m2m_changed, sender=User.user_permissions.through, dispatch_uid="auditoria_permisos_usuario")
@receiver(m2m_changed, sender=Group.permissions.through, dispatch_uid="auditoria_permisos_grupo")
def permisos(sender, instance, action, reverse, model, pk_set, using, **kwargs):
    if contexto.get() is None:
        return
    fields = [field for field in sender._meta.fields if field.related_model]
    source = next(field.attname for field in fields if field.related_model is type(instance))
    target = next(field.attname for field in fields if field.related_model is model)
    current = sorted(sender.objects.using(using).filter(**{source: instance.pk}).values_list(target, flat=True))
    if action.startswith("pre_"):
        instance._auditoria_relaciones = current
    if action not in ("post_add", "post_remove", "post_clear"):
        return
    previous = getattr(instance, "_auditoria_relaciones", [])
    if previous != current:
        registrar("CAMBIAR_PERMISOS", ENTIDADES.get(type(instance), instance._meta.model_name), instance.pk,
                  campos=[model._meta.label_lower], anterior={"ids": previous}, nuevo={"ids": current}, using=using)
