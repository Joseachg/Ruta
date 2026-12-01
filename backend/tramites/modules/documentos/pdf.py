import hashlib
import re
from pathlib import PurePath

from django.core.files.storage import storages
from django.http import FileResponse, Http404

MAX_PDF_BYTES = 5 * 1024 * 1024


def identificar_pdf(archivo) -> tuple[str, str]:
    nombre = PurePath(archivo.name.replace("\\", "/")).name
    if not nombre.lower().endswith(".pdf") or not 0 < archivo.size <= MAX_PDF_BYTES:
        raise ValueError("Adjunta un archivo PDF de hasta 5 MB.")
    try:
        if not re.match(rb"%PDF-[12]\.\d\b", archivo.read(12)):
            raise ValueError("El archivo no tiene un encabezado PDF válido.")
        archivo.seek(max(0, archivo.size - 2048))
        if not archivo.read().rstrip(b"\x00\t\n\r \f").endswith(b"%%EOF"):
            raise ValueError("El PDF parece incompleto.")
        digest = hashlib.sha256()
        for bloque in archivo.chunks():
            digest.update(bloque)
        return nombre, digest.hexdigest()
    finally:
        archivo.seek(0)


def descargar_pdf(clave: str, nombre: str) -> FileResponse:
    try:
        archivo = storages["adjuntos_privados"].open(clave, "rb")
    except FileNotFoundError as error:
        raise Http404("Archivo no encontrado.") from error
    respuesta = FileResponse(
        archivo, as_attachment=True, filename=nombre, content_type="application/pdf"
    )
    respuesta["X-Content-Type-Options"] = "nosniff"
    respuesta["Cache-Control"] = "private, no-store"
    return respuesta
