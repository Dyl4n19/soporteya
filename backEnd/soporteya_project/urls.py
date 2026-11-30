from django.contrib import admin
from django.urls import include, path
from .sesiones import admin_session_view

urlpatterns = [
    path("admin/sesion/", admin_session_view, name="admin-session"),
    path("admin/", admin.site.urls),
    path("api/", include("soporte.adapters.api.urls")),
]

