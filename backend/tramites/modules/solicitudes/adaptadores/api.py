from django.http import Http404
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.decorators.cache import never_cache
from rest_framework import serializers, status
from rest_framework.decorators import api_view
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response

from modules.documentos.pdf import descargar_pdf, identificar_pdf

from ..aplicacion.solicitudes import (
    AlmacenamientoNoDisponible, Envio, EnvioRepetido, PDFAdjunto,
    SolicitudNoEncontrada, TramiteNoDisponible, enviar, subsanar,
)
from ..dominio.solicitud import TransicionInvalida
from ..models import AdjuntoSolicitud, EventoSolicitud, Solicitud
from .persistencia import SolicitudesDjango


class AlmacenamientoOcupado(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "No pudimos guardar el PDF. Intenta de nuevo."


class CampoPDF(serializers.FileField):
    def to_internal_value(self, data):
        archivo = super().to_internal_value(data)
        try:
            nombre, sha256 = identificar_pdf(archivo)
        except ValueError as error:
            raise serializers.ValidationError(str(error)) from error
        return PDFAdjunto(nombre, archivo, sha256)


class DatosEnvio(serializers.Serializer):
    intento = serializers.UUIDField()
    tramite = serializers.SlugField(max_length=50)
    motivo = serializers.CharField(max_length=500)
    adjunto = CampoPDF(required=False, max_length=255)


class DatosSubsanacion(serializers.Serializer):
    intento = serializers.UUIDField()
    adjunto = CampoPDF(max_length=255)


class AdjuntoSerializer(serializers.ModelSerializer):
    descarga = serializers.SerializerMethodField()

    class Meta:
        model = AdjuntoSolicitud
        fields = ["id", "nombre", "descarga"]

    def get_descarga(self, adjunto):
        return reverse("descargar_adjunto", args=[adjunto.evento.solicitud_id, adjunto.pk])


class EventoSerializer(serializers.ModelSerializer):
    estado = serializers.CharField(source="get_estado_display")
    adjunto = AdjuntoSerializer(read_only=True)

    class Meta:
        model = EventoSolicitud
        fields = ["estado", "ocurrido_en", "observacion", "adjunto"]


class SolicitudSerializer(serializers.ModelSerializer):
    tramite = serializers.CharField(source="tramite.nombre")
    estado = serializers.CharField(source="get_estado_display")
    estado_codigo = serializers.CharField(source="estado", read_only=True)
    historial = EventoSerializer(many=True)

    class Meta:
        model = Solicitud
        fields = ["codigo", "tramite", "motivo", "estado", "estado_codigo", "creada_en", "historial"]


@never_cache
@api_view(["GET", "POST"])
def solicitudes(request):
    if request.method == "GET":
        propias = Solicitud.objects.filter(titular=request.user)
        return Response(
            SolicitudSerializer(
                propias.select_related("tramite").prefetch_related("historial__adjunto")[:50], many=True
            ).data
        )

    datos = DatosEnvio(data=request.data)
    datos.is_valid(raise_exception=True)
    try:
        solicitud, creada = enviar(SolicitudesDjango(), Envio(request.user.pk, **datos.validated_data))
    except TramiteNoDisponible as error:
        raise ValidationError({"tramite": str(error)}) from error
    except EnvioRepetido as error:
        return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
    except AlmacenamientoNoDisponible as error:
        raise AlmacenamientoOcupado from error
    http_status = status.HTTP_201_CREATED if creada else status.HTTP_200_OK
    return Response(SolicitudSerializer(solicitud).data, status=http_status)


@never_cache
@api_view(["GET"])
def solicitud_por_codigo(request, codigo):
    solicitud = get_object_or_404(Solicitud.objects.filter(titular=request.user), pk=codigo)
    return Response(SolicitudSerializer(solicitud).data)


@never_cache
@api_view(["POST"])
def subsanar_solicitud(request, codigo):
    datos = DatosSubsanacion(data=request.data)
    datos.is_valid(raise_exception=True)
    try:
        solicitud = subsanar(SolicitudesDjango(), codigo, request.user.pk, **datos.validated_data)
    except SolicitudNoEncontrada as error:
        raise Http404 from error
    except (TransicionInvalida, EnvioRepetido) as error:
        return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
    except AlmacenamientoNoDisponible as error:
        raise AlmacenamientoOcupado from error
    return Response(SolicitudSerializer(solicitud).data)


@never_cache
@api_view(["GET"])
def descargar_adjunto(request, codigo, adjunto):
    documento = get_object_or_404(
        AdjuntoSolicitud,
        pk=adjunto,
        evento__solicitud_id=codigo,
        evento__solicitud__titular=request.user,
    )
    return descargar_pdf(documento.archivo, documento.nombre)
