from uuid import UUID

from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from modules.documentos.asistencia import AnalisisNoDisponible, analizar_adjunto
from modules.documentos.pdf import descargar_pdf
from modules.identidad.permisos import EsRevisor, puede_revisar

from ..aplicacion.solicitudes import SolicitudNoEncontrada, observar, revisar
from ..dominio.solicitud import Estado, TransicionInvalida
from ..models import AdjuntoSolicitud, Solicitud
from .api import SolicitudSerializer
from .persistencia import SolicitudesDjango


class ResumenRevision(serializers.ModelSerializer):
    tramite = serializers.CharField(source="tramite.nombre")
    titular = serializers.CharField(source="titular.get_username")
    estado = serializers.CharField(source="get_estado_display")
    estado_codigo = serializers.CharField(source="estado")

    class Meta:
        model = Solicitud
        fields = ["codigo", "tramite", "titular", "estado", "estado_codigo", "creada_en"]


class DetalleRevision(SolicitudSerializer):
    titular = serializers.CharField(source="titular.get_username")

    class Meta(SolicitudSerializer.Meta):
        fields = [*SolicitudSerializer.Meta.fields, "titular"]


class PaginaRevision(PageNumberPagination):
    page_size = 15


class AccionRevision(serializers.Serializer):
    accion = serializers.ChoiceField(choices=["iniciar", "observar", "aprobar"])
    observacion = serializers.CharField(max_length=500, required=False, allow_blank=True)


def detalle(codigo):
    return get_object_or_404(
        Solicitud.objects.select_related("tramite", "titular").prefetch_related("historial__adjunto"),
        pk=codigo,
    )


@never_cache
@api_view(["GET"])
@permission_classes([EsRevisor])
def bandeja_revision(request):
    solicitudes = Solicitud.objects.select_related("tramite", "titular")
    tipo = request.query_params.get("tramite")
    if tipo:
        solicitudes = solicitudes.filter(tramite__clave=tipo)
    estado = request.query_params.get("estado", "")
    if estado:
        solicitudes = solicitudes.filter(estado=estado)
    busqueda = request.query_params.get("q", "").strip()[:150]
    if busqueda:
        filtro = Q(titular__username__icontains=busqueda)
        try:
            filtro |= Q(pk=UUID(busqueda))
        except ValueError:
            pass
        solicitudes = solicitudes.filter(filtro)

    paginador = PaginaRevision()
    pagina = paginador.paginate_queryset(solicitudes, request)
    respuesta = paginador.get_paginated_response(ResumenRevision(pagina, many=True).data)
    respuesta.data["puede_revisar"] = puede_revisar(request.user)
    return respuesta


@never_cache
@api_view(["GET", "POST"])
@permission_classes([EsRevisor])
def expediente_revision(request, codigo):
    if request.method == "POST":
        datos = AccionRevision(data=request.data)
        datos.is_valid(raise_exception=True)
        accion = datos.validated_data["accion"]
        repo = SolicitudesDjango()
        try:
            if accion == "observar":
                observar(repo, codigo, request.user.pk, datos.validated_data.get("observacion", ""))
            else:
                revisar(repo, codigo, Estado.EN_REVISION if accion == "iniciar" else Estado.APROBADA, request.user.pk)
        except (SolicitudNoEncontrada, Solicitud.DoesNotExist) as error:
            raise Http404 from error
        except TransicionInvalida as error:
            return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
        except ValueError as error:
            return Response({"detail": str(error)}, status=status.HTTP_400_BAD_REQUEST)

    return Response(DetalleRevision(detalle(codigo), context={"revision": True}).data)


@never_cache
@api_view(["GET"])
@permission_classes([EsRevisor])
def descargar_revision(request, codigo, adjunto):
    documento = get_object_or_404(AdjuntoSolicitud, pk=adjunto, evento__solicitud_id=codigo)
    return descargar_pdf(documento.archivo, documento.nombre)


@never_cache
@api_view(["POST"])
@permission_classes([EsRevisor])
def analizar_revision(request, codigo, adjunto):
    documento = get_object_or_404(
        AdjuntoSolicitud.objects.select_related("evento__solicitud__tramite"),
        pk=adjunto,
        evento__solicitud_id=codigo,
    )
    if documento.analisis is None:
        try:
            analisis = analizar_adjunto(
                documento.archivo, documento.sha256, documento.evento.solicitud.tramite.clave
            )
        except AnalisisNoDisponible as error:
            return Response({"detail": str(error)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        AdjuntoSolicitud.objects.filter(pk=adjunto, analisis__isnull=True).update(analisis=analisis)

    return Response(DetalleRevision(detalle(codigo), context={"revision": True}).data)
