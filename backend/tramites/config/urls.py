from django.contrib import admin
from django.urls import path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from modules.catalogo.api import catalogo
from modules.identidad.api import cerrar_sesion, sesion
from modules.solicitudes.adaptadores.api import (
    descargar_adjunto, solicitud_por_codigo, solicitudes, subsanar_solicitud,
)


@api_view(["GET"])
@permission_classes([AllowAny])
def salud(_request):
    return Response({"servicio": "tramites", "estado": "disponible"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/salud/", salud, name="salud"),
    path("api/sesion/", sesion, name="sesion"),
    path("api/sesion/cerrar/", cerrar_sesion, name="cerrar_sesion"),
    path("api/catalogo/", catalogo, name="catalogo"),
    path("api/solicitudes/", solicitudes, name="solicitudes"),
    path("api/solicitudes/<uuid:codigo>/", solicitud_por_codigo, name="solicitud_por_codigo"),
    path("api/solicitudes/<uuid:codigo>/subsanar/", subsanar_solicitud, name="subsanar_solicitud"),
    path(
        "api/solicitudes/<uuid:codigo>/adjuntos/<uuid:adjunto>/",
        descargar_adjunto, name="descargar_adjunto",
    ),
]
