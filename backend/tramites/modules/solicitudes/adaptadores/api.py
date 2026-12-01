from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from rest_framework import serializers, status
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from modules.catalogo.models import Tramite

from ..aplicacion.solicitudes import Envio, EnvioRepetido, TramiteNoDisponible, enviar
from ..models import EventoSolicitud, Solicitud
from .persistencia import SolicitudesDjango


class DatosEnvio(serializers.Serializer):
    intento = serializers.UUIDField()
    tramite = serializers.SlugField(max_length=50)
    motivo = serializers.CharField(max_length=500)


class EventoSerializer(serializers.ModelSerializer):
    estado = serializers.CharField(source="get_estado_display")

    class Meta:
        model = EventoSolicitud
        fields = ["estado", "ocurrido_en"]


class SolicitudSerializer(serializers.ModelSerializer):
    tramite = serializers.CharField(source="tramite.nombre")
    estado = serializers.CharField(source="get_estado_display")
    historial = EventoSerializer(many=True)

    class Meta:
        model = Solicitud
        fields = ["codigo", "tramite", "motivo", "estado", "creada_en", "historial"]


@api_view(["GET"])
def catalogo(request):
    tramites = Tramite.objects.filter(activo=True).order_by("nombre")
    return Response(list(tramites.values("clave", "nombre", "indicaciones")))


@never_cache
@api_view(["GET", "POST"])
def solicitudes(request):
    if request.method == "GET":
        propias = Solicitud.objects.filter(titular=request.user)
        return Response(
            SolicitudSerializer(propias.select_related("tramite").prefetch_related("historial")[:50], many=True).data
        )

    datos = DatosEnvio(data=request.data)
    datos.is_valid(raise_exception=True)
    try:
        solicitud, creada = enviar(SolicitudesDjango(), Envio(request.user.pk, **datos.validated_data))
    except TramiteNoDisponible as error:
        raise ValidationError({"tramite": str(error)}) from error
    except EnvioRepetido as error:
        return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
    http_status = status.HTTP_201_CREATED if creada else status.HTTP_200_OK
    return Response(SolicitudSerializer(solicitud).data, status=http_status)


@never_cache
@api_view(["GET"])
def solicitud_por_codigo(request, codigo):
    solicitud = get_object_or_404(Solicitud.objects.filter(titular=request.user), pk=codigo)
    return Response(SolicitudSerializer(solicitud).data)
