from django.db.models import Q
from rest_framework import generics, serializers
from rest_framework.permissions import IsAuthenticated

from soporte.adapters.api.pagination import ApiPagination
from soporte.adapters.api.permissions import IsSupervisor

from .models import Evento


class EventoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Evento
        fields = "__all__"
        read_only_fields = tuple(field.name for field in Evento._meta.fields)


class HistorialQuerySerializer(serializers.Serializer):
    search = serializers.CharField(required=False, default="", max_length=150)
    accion = serializers.ChoiceField(
        choices=["CREAR", "MODIFICAR", "ELIMINAR", "CAMBIAR_ESTADO", "CAMBIAR_PERMISOS",
                 "LOGIN", "LOGOUT", "LOGIN_FALLIDO", "LOGIN_BLOQUEADO", "ACCESO_RECHAZADO",
                 "SOLICITUD_FALLIDA", "SESION_VENCIDA"],
        required=False,
    )
    entidad = serializers.CharField(required=False, max_length=64)
    registro = serializers.CharField(required=False, max_length=150)
    desde = serializers.DateField(required=False)
    hasta = serializers.DateField(required=False)

    def validate(self, data):
        if data.get("desde") and data.get("hasta") and data["desde"] > data["hasta"]:
            raise serializers.ValidationError({"hasta": "Debe ser igual o posterior a la fecha inicial."})
        return data


class HistorialView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsSupervisor]
    serializer_class = EventoSerializer
    pagination_class = ApiPagination
    filter_backends = []

    def get_queryset(self):
        query = HistorialQuerySerializer(data=self.request.query_params)
        query.is_valid(raise_exception=True)
        params = query.validated_data
        rows = Evento.objects.using("default").all()
        for field in ("accion", "entidad", "registro"):
            if params.get(field):
                rows = rows.filter(**{field: params[field]})
        for field, lookup in (("desde", "fecha__date__gte"), ("hasta", "fecha__date__lte")):
            if params.get(field):
                rows = rows.filter(**{lookup: params[field]})
        if params["search"]:
            term = params["search"]
            rows = rows.filter(Q(usuario__icontains=term) | Q(entidad__icontains=term)
                               | Q(registro__icontains=term) | Q(ruta__icontains=term))
        return rows
