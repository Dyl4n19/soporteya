import uuid

from django.core.exceptions import ValidationError
from django.conf import settings
from django.db import models
from django.utils import timezone


class ActividadAcceso(models.Model):
    clave = models.CharField(max_length=64, primary_key=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    canal = models.CharField(max_length=10)
    ultimo = models.DateTimeField(default=timezone.now)
    vencido = models.BooleanField(default=False)


class Evento(models.Model):
    fecha = models.DateTimeField(default=timezone.now, db_index=True)
    solicitud = models.UUIDField(default=uuid.uuid4, db_index=True)
    usuario_id = models.BigIntegerField(null=True, blank=True)
    usuario = models.CharField(max_length=150)
    rol = models.CharField(max_length=20)
    accion = models.CharField(max_length=32, db_index=True)
    entidad = models.CharField(max_length=64, blank=True, db_index=True)
    registro = models.CharField(max_length=150, blank=True, db_index=True)
    campos = models.JSONField(default=list)
    anterior = models.JSONField(default=dict)
    nuevo = models.JSONField(default=dict)
    metodo = models.CharField(max_length=10)
    ruta = models.CharField(max_length=512)
    ip = models.GenericIPAddressField(null=True, blank=True)
    origen = models.CharField(max_length=12)
    resultado = models.CharField(max_length=24, db_index=True)
    codigo_http = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["-fecha", "-id"]
        default_permissions = ("view",)
        indexes = [models.Index(fields=["entidad", "registro", "-fecha"], name="auditoria_registro_fecha")]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("El historial es de solo lectura.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("El historial es de solo lectura.")

    def __str__(self):
        return f"{self.usuario} · {self.accion} · {self.entidad} {self.registro}"
