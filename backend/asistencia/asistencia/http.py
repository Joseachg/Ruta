import hmac
import json
import logging

from .clasificacion import (
    Clasificador, EntradaInvalida, ProveedorNoDisponible, interpretar_entrada, sugerir,
)
from .orientacion import interpretar_pregunta, orientar
from .analisis import analizar_documento

MAX_CUERPO = 48 * 1024
logger = logging.getLogger(__name__)


def responder(start_response, status, payload, headers=()):
    cuerpo = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    start_response(status, [
        ("Content-Type", "application/json; charset=utf-8"),
        ("Content-Length", str(len(cuerpo))),
        ("Cache-Control", "no-store"),
        *headers,
    ])
    return [cuerpo]


class PeticionInvalida(ValueError):
    def __init__(self, status: str, mensaje: str):
        super().__init__(mensaje)
        self.status = status


def leer_json(environ, limite=MAX_CUERPO):
    tipo = environ.get("CONTENT_TYPE", "").split(";", 1)[0].strip().lower()
    if tipo != "application/json":
        raise PeticionInvalida("415 Unsupported Media Type", "Envía application/json.")

    try:
        longitud = int(environ.get("CONTENT_LENGTH") or 0)
    except ValueError:
        longitud = 0
    if longitud > limite:
        raise PeticionInvalida("413 Payload Too Large", "La petición supera el tamaño permitido.")
    if longitud <= 0:
        raise PeticionInvalida("400 Bad Request", "La petición necesita un cuerpo JSON.")

    try:
        return json.loads(environ["wsgi.input"].read(longitud))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as error:
        raise PeticionInvalida("400 Bad Request", "El cuerpo JSON no es válido.") from error


def crear_aplicacion(clasificador: Clasificador, token: str = ""):
    def application(environ, start_response):
        ruta = environ["PATH_INFO"]
        metodo = environ["REQUEST_METHOD"]
        permitido = {"/salud": "GET", "/clasificar": "POST", "/orientar": "POST", "/analizar": "POST"}.get(ruta)
        if permitido is None:
            return responder(start_response, "404 Not Found", {"error": "Ruta no encontrada."})
        if metodo != permitido:
            return responder(start_response, "405 Method Not Allowed", {"error": "Método no permitido."}, [("Allow", permitido)])
        if ruta == "/salud":
            return responder(start_response, "200 OK", {"servicio": "asistencia", "estado": "disponible"})
        if token and not hmac.compare_digest(
            environ.get("HTTP_X_RUTA_ASISTENCIA_TOKEN", "").encode(), token.encode()
        ):
            return responder(start_response, "403 Forbidden", {"error": "La consulta no está autorizada."})
        try:
            datos = leer_json(environ, 7_100_000 if ruta == "/analizar" else MAX_CUERPO)
            if ruta == "/analizar":
                respuesta = analizar_documento(datos, clasificador)
            elif ruta == "/orientar":
                respuesta = orientar(*interpretar_pregunta(datos))
            else:
                respuesta = sugerir(clasificador, *interpretar_entrada(datos))
        except PeticionInvalida as error:
            return responder(start_response, error.status, {"error": str(error)})
        except EntradaInvalida as error:
            return responder(start_response, "400 Bad Request", {"error": str(error)})
        except ProveedorNoDisponible as error:
            logger.warning("Clasificación no disponible (%s): %s", clasificador.nombre, error)
            return responder(start_response, "503 Service Unavailable", {
                "error": "La asistencia no está disponible. Selecciona el trámite manualmente.",
            })
        return responder(start_response, "200 OK", respuesta)

    return application
