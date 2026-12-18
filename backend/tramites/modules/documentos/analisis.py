import base64
import hashlib
import hmac
import json
import os
import time

from django.core.exceptions import ValidationError


def verificar_analisis(recibo, sha256, tramite):
    if not recibo:
        return None
    secreto = os.getenv("RUTA_ANALISIS_SECRET", "")
    try:
        cuerpo, firma = recibo.split(".")
        if not secreto or not hmac.compare_digest(
            hmac.new(secreto.encode(), cuerpo.encode(), hashlib.sha256).hexdigest(), firma
        ):
            raise ValueError
        datos = json.loads(base64.urlsafe_b64decode(cuerpo + "=" * (-len(cuerpo) % 4)))
        if (
            datos["sha256"] != sha256 or datos["tramite"] != tramite
            or not 0 <= time.time() - datos["fecha_unix"] <= 86400
        ):
            raise ValueError
        return datos
    except (ValueError, KeyError, TypeError, UnicodeError):
        raise ValidationError("El análisis no corresponde al PDF o caducó. Repite la revisión.")
