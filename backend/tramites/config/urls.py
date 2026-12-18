from django.contrib import admin
from django.urls import path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from modules.catalogo.api import catalogo
from modules.identidad.perfiles import mi_perfil, estudiantes
from modules.solicitudes.adaptadores.portal import portal, gestionar_catalogo
from modules.solicitudes.adaptadores.emision import descargar_constancia, verificar_constancia
from modules.identidad.api import cerrar_sesion, cerrar_sesion_revision, sesion, sesion_revision
from modules.solicitudes.adaptadores.revision import (
    analizar_revision, bandeja_revision, descargar_revision, expediente_revision,
)
from modules.solicitudes.adaptadores.api import (
    comparar_pago, descargar_adjunto, solicitud_por_codigo, solicitudes, subsanar_solicitud,
)


@api_view(["GET"])
@permission_classes([AllowAny])
def salud(_request):
    return Response({"servicio": "tramites", "estado": "disponible"})


urlpatterns = [
    path("api/comparar-pago/", comparar_pago, name="comparar_pago"),
    path("api/portal/", portal, name="portal"),
    path("api/perfil/", mi_perfil, name="mi_perfil"),
    path("api/revision/estudiantes/", estudiantes, name="estudiantes"),
    path("api/revision/catalogo/", gestionar_catalogo, name="gestionar_catalogo"),
    path("api/constancias/<uuid:codigo>/", descargar_constancia, name="descargar_constancia"),
    path("api/verificar/<uuid:token>/", verificar_constancia, name="verificar_constancia"),
    path("admin/", admin.site.urls),
    path("api/salud/", salud, name="salud"),
    path("api/sesion/", sesion, name="sesion"),
    path("api/sesion/cerrar/", cerrar_sesion, name="cerrar_sesion"),
    path("api/revision/sesion/", sesion_revision, name="sesion_revision"),
    path("api/revision/sesion/cerrar/", cerrar_sesion_revision, name="cerrar_sesion_revision"),
    path("api/revision/solicitudes/", bandeja_revision, name="bandeja_revision"),
    path("api/revision/solicitudes/<uuid:codigo>/", expediente_revision, name="expediente_revision"),
    path("api/revision/solicitudes/<uuid:codigo>/adjuntos/<uuid:adjunto>/", descargar_revision, name="descargar_revision"),
    path("api/revision/solicitudes/<uuid:codigo>/adjuntos/<uuid:adjunto>/analizar/", analizar_revision, name="analizar_revision"),
    path("api/catalogo/", catalogo, name="catalogo"),
    path("api/solicitudes/", solicitudes, name="solicitudes"),
    path("api/solicitudes/<uuid:codigo>/", solicitud_por_codigo, name="solicitud_por_codigo"),
    path("api/solicitudes/<uuid:codigo>/subsanar/", subsanar_solicitud, name="subsanar_solicitud"),
    path(
        "api/solicitudes/<uuid:codigo>/adjuntos/<uuid:adjunto>/",
        descargar_adjunto, name="descargar_adjunto",
    ),
]
