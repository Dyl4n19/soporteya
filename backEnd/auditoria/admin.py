from django.contrib import admin

from .models import Evento


@admin.register(Evento)
class EventoAdmin(admin.ModelAdmin):
    list_display = ("id", "fecha", "usuario", "accion", "entidad", "registro", "resultado", "codigo_http")
    list_filter = ("accion", "entidad", "resultado", "origen")
    search_fields = ("usuario", "registro", "solicitud", "ruta")
    readonly_fields = tuple(field.name for field in Evento._meta.fields)
    actions = None

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser
