"""Lectura indicativa. Una coincidencia de texto no equivale a conciliación bancaria."""
import re
from decimal import Decimal

from pypdf import PdfReader
from pypdf.errors import PyPdfError

CONVALIDACION = "convalidacion-de-cursos-demo"
PATRONES = {
    "monto": r"(?:importe|monto|total(?: pagado)?|cantidad)\s*(?:en soles)?\s*[:=-]?\s*(?:S/\.?|PEN)?\s*(\d{1,6}(?:[.,]\d{2})?)(?![\d.,])",
    "codigo": r"(?:c[oó]d(?:igo|\.)?(?: de)? (?:pago|tasa|concepto|tributo|servicio)|tasa|tributo|concepto)\s*[:=-]?\s*(\d{4,12})\b",
    "fecha": r"fecha(?: de pago)?\s*[:=-]?\s*(\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4})\b",
    "operacion": r"(?:operaci[oó]n|referencia)\s*[:=-]?\s*([\w-]{5,40})",
    "concepto": r"(?:concepto|servicio|tasa|pago por)\s*[:=-]?\s*(?:\d+\s*[-–:]?\s*)?(constancia de (?:estudios|matr[ií]cula)|convalidaci[oó]n(?: de (?:asignaturas|cursos))?)",
}


def comparar(paginas, tramite, creditos=None):
    esperado = Decimal(tramite.tarifa) * (creditos or 1)
    avisos, campos = [], {}
    for nombre, patron in PATRONES.items():
        encontrados = {}
        for pagina, texto in enumerate(paginas, 1):
            for dato in re.finditer(patron, texto, re.I):
                valor = dato[1]
                if nombre == "operacion":
                    valor = "••••" + valor[-4:]
                encontrados[valor] = pagina
        if len(encontrados) == 1:
            valor, pagina = next(iter(encontrados.items()))
            campos[nombre] = {"valor": valor, "pagina": pagina}
        elif encontrados:
            avisos.append(f"Hay varias lecturas de {nombre}. Comprueba el PDF.")
    if "monto" in campos:
        if Decimal(campos["monto"]["valor"].replace(",", ".")) != esperado:
            avisos.append(f"El importe difiere de S/ {esperado:.2f}. Consulta con Caja antes de volver a pagar.")
    else:
        avisos.append("No se pudo determinar un importe único.")
    if tramite.codigo_pago:
        if "codigo" in campos:
            if campos["codigo"]["valor"].lstrip("0") != tramite.codigo_pago.lstrip("0"):
                avisos.append(f"El código no corresponde al trámite seleccionado ({tramite.codigo_pago}).")
        elif "concepto" not in campos:
            avisos.append("No se identificó el concepto ni el código de pago.")
    if "concepto" in campos:
        concepto = campos["concepto"]["valor"].lower().replace("í", "i")
        objetivo = "convalid" if tramite.clave == CONVALIDACION else (
            "matricula" if tramite.clave == "constancia-matricula" else "estudios")
        if objetivo not in concepto:
            avisos.append("El concepto parece corresponder a otro trámite.")
    elif not tramite.codigo_pago:
        avisos.append("Revisa el concepto con la escuela. No hay código de pago confirmado.")
    return {"campos": campos, "avisos": avisos, "esperado": f"{esperado:.2f}", "codigo": tramite.codigo_pago}


def revisar_pago(archivo, tramite, creditos=None):
    try:
        lector = PdfReader(archivo)
        if lector.is_encrypted or not 1 <= len(lector.pages) <= 15:
            raise ValueError("Usa un PDF sin contraseña de hasta 15 páginas.")
        paginas = [(p.extract_text() or "")[:24000] for p in lector.pages]
    except (PyPdfError, OSError, TypeError, RecursionError, IndexError, KeyError) as error:
        raise ValueError("No se pudo leer el PDF. Exporta una copia nueva.") from error
    finally:
        archivo.seek(0)
    return comparar(paginas, tramite, creditos)
