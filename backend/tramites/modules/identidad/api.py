import json

from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods, require_POST


def datos_sesion(request):
    return {
        "usuario": request.user.get_username() if request.user.is_authenticated else None,
        "csrf": get_token(request),
    }


@never_cache
@require_http_methods(["GET", "POST"])
@csrf_protect
def sesion(request):
    if request.method == "GET":
        return JsonResponse(datos_sesion(request))

    try:
        datos = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        datos = None
    if not isinstance(datos, dict):
        return JsonResponse({"detail": "Formato de inicio de sesión inválido."}, status=400)

    usuario, clave = datos.get("usuario"), datos.get("clave")
    if not isinstance(usuario, str) or not isinstance(clave, str) or not usuario or not clave:
        return JsonResponse({"detail": "Ingresa tu usuario y contraseña."}, status=400)

    cuenta = authenticate(request, username=usuario, password=clave)
    if cuenta is None:
        return JsonResponse({"detail": "Usuario o contraseña incorrectos."}, status=401)

    login(request, cuenta)
    return JsonResponse(datos_sesion(request))


@never_cache
@require_POST
@csrf_protect
def cerrar_sesion(request):
    logout(request)
    return JsonResponse(datos_sesion(request))
