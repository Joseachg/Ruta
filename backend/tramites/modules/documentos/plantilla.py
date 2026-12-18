import re
from datetime import date

from pypdf import PdfReader
from pypdf.errors import PyPdfError

CONSTANCIA = "constancia-de-estudios-demo"
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()


def fecha_valida(texto):
    valor = texto.lower().replace("setiembre", "septiembre").split(",")[-1].strip()
    try:
        if " de " in valor:
            dia, mes, anio = valor.split(" de ")
            date(int(anio), MESES.index(mes) + 1, int(dia))
        elif re.fullmatch(r"\d{1,2}[./-]\d{1,2}[./-]\d{4}", valor):
            dia, mes, anio = map(int, re.split(r"[./-]", valor))
            date(anio, mes, dia)
        else:
            date.fromisoformat(valor)
        return True
    except (ValueError, OverflowError):
        return False


def validar_constancia(archivo):
    try:
        lector = PdfReader(archivo)
        if lector.is_encrypted or not lector.pages or len(lector.pages) > 15:
            raise ValueError("Adjunta un PDF sin contraseña de hasta 15 páginas.")
        portada = lector.pages[0].extract_text() or ""
        if re.search(r"^solicitud de (convalidaci[oó]n|matr[ií]cula|retiro)\b", portada, re.I | re.M):
            raise ValueError("El PDF corresponde a otro trámite. Adjunta la solicitud de constancia.")
        if "PLANTILLA RELLENABLE RUTA" not in portada:
            return
        datos = lector.get_form_text_fields() or {}
    except (PyPdfError, OSError, RecursionError, KeyError, TypeError, IndexError) as error:
        raise ValueError("No se pudo leer el PDF. Exporta una copia nueva.") from error
    finally:
        archivo.seek(0)

    # Las copias aplanadas se revisan visualmente como cualquier otro documento sin campos.
    if not datos:
        return
    campos = {
        "nombres": ("nombres y apellidos", lambda s: any(c.isalpha() for c in s)),
        "programa": ("programa y ciclo", lambda s: any(c.isalpha() for c in s)),
        "motivo": ("motivo", lambda s: len(s) <= 500 and any(c.isalpha() for c in s)),
        "codigo": ("código", lambda s: re.fullmatch(r"[^\W_][\w.-]{2,29}", s)),
        "correo": ("correo", lambda s: re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", s)),
        "fecha": ("fecha", fecha_valida),
    }
    errores = [nombre for clave, (nombre, validar) in campos.items()
               if not validar(str(datos.get(clave) or "").strip())]
    if errores:
        raise ValueError("Corrige estos campos de la plantilla: " + ", ".join(errores) + ".")
