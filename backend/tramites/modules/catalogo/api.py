from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Tramite


@api_view(["GET"])
def catalogo(request):
    tramites = Tramite.objects.filter(activo=True).order_by("nombre")
    return Response(list(tramites.values(
        "clave", "nombre", "indicaciones", "requisitos", "frases_orientacion", "demostracion", "tarifa", "plazo", "codigo_pago",
    )))
