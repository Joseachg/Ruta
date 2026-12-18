from django.http import Http404
from django.core.exceptions import ValidationError as ErrorDominio
from dataclasses import replace
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.decorators.cache import never_cache
from rest_framework import serializers, status
from rest_framework.decorators import api_view
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response

from modules.identidad.perfiles import MATRICULA
from modules.catalogo.models import Tramite
from modules.documentos.comprobantes import CONVALIDACION, revisar_pago
from modules.documentos.plantilla import CONSTANCIA, validar_constancia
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


def con_comparacion(pdf, tipo, creditos):
    if not pdf:
        raise serializers.ValidationError({"adjunto": ["Adjunta el comprobante en PDF."]})
    try:
        return replace(pdf, pago=revisar_pago(pdf.contenido, tipo, creditos))
    except ValueError as error:
        raise serializers.ValidationError({"adjunto": [str(error)]}) from error


class ConsultaPago(serializers.Serializer):
    tramite = serializers.SlugField(max_length=50)
    adjunto = CampoPDF(max_length=255)
    creditos = serializers.IntegerField(min_value=1, max_value=999, required=False)


@never_cache
@api_view(["POST"])
def comparar_pago(request):
    formulario = ConsultaPago(data=request.data)
    formulario.is_valid(raise_exception=True)
    datos = formulario.validated_data
    tipo = get_object_or_404(Tramite, clave=datos["tramite"])
    creditos = datos.get("creditos") if tipo.clave == CONVALIDACION else None
    if tipo.clave == CONVALIDACION and not creditos:
        raise ValidationError({"detail": "Indica cuántos créditos deseas convalidar."})
    return Response(con_comparacion(datos["adjunto"], tipo, creditos).pago)


class DatosEnvio(serializers.Serializer):
    creditos = serializers.IntegerField(min_value=1, max_value=999, required=False)
    intento = serializers.UUIDField()
    tramite = serializers.SlugField(max_length=50)
    motivo = serializers.CharField(max_length=500)
    adjunto = CampoPDF(required=False, max_length=255)
    analisis_recibo = serializers.CharField(required=False, max_length=20000, write_only=True)

    def validate_motivo(self, motivo):
        if not any(caracter.isalpha() for caracter in motivo):
            raise serializers.ValidationError("Describe el motivo con palabras.")
        return motivo

    def validate(self, datos):
        clave = datos.get("tramite", self.context.get("tramite"))
        if clave == CONVALIDACION and "tramite" not in self.context and not datos.get("creditos"):
            raise serializers.ValidationError({"detail": "Indica los créditos que solicitas convalidar."})
        if clave != CONVALIDACION and datos.get("creditos"):
            raise serializers.ValidationError({"detail": "Este trámite no se cobra por crédito."})
        if clave in (MATRICULA, CONVALIDACION, CONSTANCIA):
            tipo = get_object_or_404(Tramite, clave=clave)
            datos["adjunto"] = con_comparacion(datos.get("adjunto"), tipo, self.context.get("creditos") or datos.get("creditos"))
        if clave == CONSTANCIA:
            if not datos.get("adjunto"):
                raise serializers.ValidationError({"adjunto": ["Adjunta el expediente en PDF."]})
            try:
                validar_constancia(datos["adjunto"].contenido)
            except ValueError as error:
                raise serializers.ValidationError({"adjunto": [str(error)]}) from error
        recibo = datos.pop("analisis_recibo", "")
        if recibo and not datos.get("adjunto"):
            raise serializers.ValidationError("El análisis necesita su PDF.")
        if datos.get("adjunto"):
            datos["adjunto"] = replace(datos["adjunto"], recibo=recibo)
        return datos


class DatosSubsanacion(DatosEnvio):
    creditos = None
    tramite = None
    motivo = None
    intento = serializers.UUIDField()
    adjunto = CampoPDF(max_length=255)


class AdjuntoSerializer(serializers.ModelSerializer):
    descarga = serializers.SerializerMethodField()

    class Meta:
        model = AdjuntoSolicitud
        fields = ["id", "nombre", "descarga", "analisis", "pago"]

    def get_descarga(self, adjunto):
        ruta = "descargar_revision" if self.context.get("revision") else "descargar_adjunto"
        return reverse(ruta, args=[adjunto.evento.solicitud_id, adjunto.pk])


class EventoSerializer(serializers.ModelSerializer):
    estado = serializers.CharField(source="get_estado_display")
    adjunto = AdjuntoSerializer(read_only=True)

    class Meta:
        model = EventoSolicitud
        fields = ["estado", "ocurrido_en", "observacion", "adjunto", "ficha"]


class SolicitudSerializer(serializers.ModelSerializer):
    tramite = serializers.CharField(source="tramite.nombre")
    tramite_clave = serializers.CharField(source="tramite.clave")
    estado = serializers.CharField(source="get_estado_display")
    estado_codigo = serializers.CharField(source="estado", read_only=True)
    historial = EventoSerializer(many=True)
    constancia = serializers.SerializerMethodField()

    def get_constancia(self, solicitud):
        if solicitud.estado != "aprobada" or not hasattr(solicitud, "constancia"):
            return None
        return {
            "id": str(solicitud.constancia.token),
            "nombre": solicitud.tramite.nombre + ".pdf",
            "descarga": reverse("descargar_constancia", args=[solicitud.pk]),
            "analisis": None,
        }

    class Meta:
        model = Solicitud
        fields = ["codigo", "tramite", "tramite_clave", "motivo", "estado", "estado_codigo", "creada_en", "historial", "constancia", "creditos"]


@never_cache
@api_view(["GET", "POST"])
def solicitudes(request):
    if request.method == "GET":
        try:
            offset = min(1000000, max(0, int(request.query_params.get("offset", "0"))))
        except ValueError:
            raise ValidationError({"detail": "Página no válida."})
        limite = 51 if request.query_params.get("limite") == "51" else 50
        propias = Solicitud.objects.filter(titular=request.user)
        return Response(
            SolicitudSerializer(
                propias.select_related("tramite", "constancia").defer("constancia__pdf").prefetch_related("historial__adjunto")[offset:offset + limite], many=True
            ).data
        )

    datos = DatosEnvio(data=request.data)
    datos.is_valid(raise_exception=True)
    try:
        solicitud, creada = enviar(SolicitudesDjango(), Envio(request.user.pk, **datos.validated_data))
    except TramiteNoDisponible as error:
        raise ValidationError({"tramite": str(error), "detail": str(error)}) from error
    except EnvioRepetido as error:
        return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
    except AlmacenamientoNoDisponible as error:
        raise AlmacenamientoOcupado from error
    except ErrorDominio as error:
        raise ValidationError({"analisis_recibo": error.messages}) from error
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
    propia = get_object_or_404(Solicitud.objects.select_related("tramite"), titular=request.user, pk=codigo)
    datos = DatosSubsanacion(data=request.data, context={"tramite": propia.tramite.clave, "creditos": propia.creditos})
    datos.is_valid(raise_exception=True)
    try:
        solicitud = subsanar(SolicitudesDjango(), codigo, request.user.pk, **datos.validated_data)
    except TramiteNoDisponible as error:
        raise ValidationError({"detail": str(error)}) from error
    except SolicitudNoEncontrada as error:
        raise Http404 from error
    except (TransicionInvalida, EnvioRepetido) as error:
        return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
    except AlmacenamientoNoDisponible as error:
        raise AlmacenamientoOcupado from error
    except ErrorDominio as error:
        raise ValidationError({"analisis_recibo": error.messages}) from error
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
