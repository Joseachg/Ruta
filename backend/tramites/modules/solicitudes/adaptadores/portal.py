from django.db.models import Count
from django.views.decorators.cache import never_cache
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import BasePermission
from rest_framework.response import Response

from modules.catalogo.models import Tramite
from modules.identidad.perfiles import MATRICULA
from modules.identidad.permisos import EsEstudiante, EsRevisor, es_revisor, puede_revisar
from modules.documentos.plantilla import CONSTANCIA
from ..models import Solicitud, EventoSolicitud


class AccesoPortal(BasePermission):
    def has_permission(self, request, view):
        return es_revisor(request.user) or EsEstudiante().has_permission(request, view)


@never_cache
@api_view(["GET", "POST"])
@permission_classes([AccesoPortal])
def portal(request):
    usuario = request.user
    revision = es_revisor(usuario)
    solicitudes = Solicitud.objects.all()
    if not revision:
        solicitudes = solicitudes.filter(titular=usuario)
    eventos = EventoSolicitud.objects.filter(solicitud__in=solicitudes).order_by("-pk")
    eventos = eventos.filter(estado__in=["enviada", "subsanada"] if revision else ["en_revision", "observada", "aprobada"])
    if request.method == "POST":
        numero = request.data.get("evento")
        if numero == "todos":
            lecturas = EventoSolicitud.leido_por.through
            lecturas.objects.bulk_create([
                lecturas(eventosolicitud_id=pk, user_id=usuario.pk)
                for pk in eventos.values_list("pk", flat=True)[:50]
            ], ignore_conflicts=True)
        elif isinstance(numero, int) and (evento := eventos.filter(pk=numero).first()):
            evento.leido_por.add(usuario)
        else:
            raise ValidationError({"detail": "Notificación no disponible."})
    recientes = eventos.select_related("solicitud__tramite")[:50]
    leidos = set(
        eventos.filter(leido_por=usuario).values_list("pk", flat=True)[:50])
    avisos = [{
        "id": e.pk, "codigo": e.solicitud_id, "tramite": e.solicitud.tramite.nombre,
        "estado": e.get_estado_display(), "fecha": e.ocurrido_en, "leido": e.pk in leidos,
    } for e in recientes]
    totales = dict(solicitudes.order_by().values_list("estado").annotate(total=Count("pk")))
    return Response({
        "avisos": avisos, "totales": totales,
        "perfiles": puede_revisar(usuario) and usuario.has_perm("identidad.change_perfilacademico"),
        "catalogo": puede_revisar(usuario) and usuario.has_perm("catalogo.change_tramite"),
    })


class ConfiguracionTramite(serializers.ModelSerializer):
    tarifa = serializers.DecimalField(max_digits=8, decimal_places=2, min_value=0)
    plazo = serializers.IntegerField(min_value=1, max_value=365)
    codigo_pago = serializers.RegexField(r"^[0-9]{1,12}$", allow_blank=True)
    requisitos = serializers.ListField(child=serializers.CharField(max_length=200), min_length=1, max_length=10)
    indicaciones = serializers.CharField(max_length=600)

    class Meta:
        model = Tramite
        fields = ["clave", "nombre", "activo", "indicaciones", "requisitos", "tarifa", "plazo", "codigo_pago"]
        read_only_fields = ["clave", "nombre"]


@never_cache
@api_view(["GET", "POST"])
@permission_classes([EsRevisor])
def gestionar_catalogo(request):
    if not puede_revisar(request.user) or not request.user.has_perm("catalogo.change_tramite"):
        raise PermissionDenied()
    tipos = Tramite.objects.filter(clave__in=[CONSTANCIA, MATRICULA, "convalidacion-de-cursos-demo"]).order_by("nombre")
    if request.method == "POST":
        tipo = tipos.filter(clave=request.data.get("clave")).first()
        if not tipo:
            raise ValidationError({"detail": "Trámite no disponible."})
        formulario = ConfiguracionTramite(tipo, data=request.data)
        if not formulario.is_valid():
            raise ValidationError({"detail": "Revisa las indicaciones y los requisitos."})
        formulario.save()
    return Response(ConfiguracionTramite(tipos, many=True).data)
