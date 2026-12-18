import base64
import hashlib
import json
import os
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from botocore.exceptions import BotoCoreError, ClientError
from django.core.exceptions import ValidationError
from django.core.files.storage import storages

from .analisis import verificar_analisis
from .pdf import MAX_PDF_BYTES


class AnalisisNoDisponible(Exception):
    pass


def analizar_adjunto(clave, sha256, tramite):
    url = os.getenv("RUTA_ASISTENCIA_URL", "").rstrip("/")
    if not url or not os.getenv("RUTA_ANALISIS_SECRET"):
        raise AnalisisNoDisponible("El análisis de IA todavía no está habilitado.")

    try:
        with storages["adjuntos_privados"].open(clave, "rb") as archivo:
            pdf = archivo.read(MAX_PDF_BYTES + 1)
    except (OSError, BotoCoreError, ClientError) as error:
        raise AnalisisNoDisponible("No se pudo leer el PDF del expediente.") from error

    if not 0 < len(pdf) <= MAX_PDF_BYTES or hashlib.sha256(pdf).hexdigest() != sha256:
        raise AnalisisNoDisponible("El PDF guardado no coincide con el expediente.")

    solicitud = Request(
        url + "/analizar",
        data=json.dumps({"tramite": tramite, "pdf_base64": base64.b64encode(pdf).decode()}).encode(),
        headers={
            "Content-Type": "application/json",
            "X-Ruta-Asistencia-Token": os.getenv("RUTA_ASISTENCIA_TOKEN", ""),
        },
        method="POST",
    )
    try:
        with urlopen(solicitud, timeout=28) as respuesta:
            datos = json.loads(respuesta.read(64 * 1024))
        recibo = datos.get("recibo")
        if not recibo:
            raise AnalisisNoDisponible(datos.get("mensaje") or "La IA no pudo analizar este PDF.")
        return verificar_analisis(recibo, sha256, tramite)
    except HTTPError as error:
        try:
            with error:
                mensaje = json.loads(error.read(4096)).get("error")
        except (OSError, ValueError, AttributeError):
            mensaje = None
        if error.code == 400 and isinstance(mensaje, str) and mensaje:
            raise AnalisisNoDisponible(mensaje) from error
        raise AnalisisNoDisponible("El análisis de IA no está disponible en este momento.") from error
    except (URLError, OSError, HTTPException, ValueError, AttributeError, ValidationError) as error:
        raise AnalisisNoDisponible("El análisis de IA no está disponible en este momento.") from error
