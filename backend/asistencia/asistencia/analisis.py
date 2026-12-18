import base64
import binascii
import io
import json
import hashlib
import hmac
import os
import re
import time

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from .clasificacion import EntradaInvalida, ProveedorNoDisponible
from .orientacion import cargar_fichas


TITULO_CONSTANCIA = re.compile(r"^solicitud de constancia de estudios\b", re.I | re.M)
TITULO_OTRO_TRAMITE = re.compile(r"^solicitud de (?:convalidaci[oó]n(?: de cursos)?|matr[ií]cula(?: regular)?|retiro(?: de cursos)?)\b", re.I | re.M)


def ajustar_titulo(hallazgos, texto):
    if TITULO_CONSTANCIA.search(texto):
        return
    titulo = TITULO_OTRO_TRAMITE.search(texto)
    if titulo is None:
        return
    for indice, hallazgo in enumerate(hallazgos):
        if isinstance(hallazgo, dict) and hallazgo.get("requisito") == "solicitud":
            hallazgos[indice] = {
                "requisito": "solicitud", "estado": "no_corresponde",
                "evidencia": titulo.group(),
                "observacion": "El título identifica una solicitud de otro trámite.",
            }


def cita_en_pdf(evidencia, texto):
    if not isinstance(evidencia, str) or not 0 < len(evidencia) <= 500:
        return None
    palabras = evidencia.split()
    if not palabras:
        return None
    coincidencia = re.search(r"\s+".join(map(re.escape, palabras)), texto, re.I)
    return coincidencia.group() if coincidencia and len(coincidencia.group()) <= 500 else None


def analizar_documento(datos, proveedor):
    if not isinstance(datos, dict):
        raise EntradaInvalida("Envía un PDF y el trámite seleccionado.")
    clave = datos.get("tramite")
    ficha = cargar_fichas().get(clave) if isinstance(clave, str) else None
    if ficha is None:
        raise EntradaInvalida("Este trámite todavía no tiene requisitos verificados.")
    contenido = datos.get("pdf_base64")
    if not isinstance(contenido, str) or len(contenido) > 7_000_000:
        raise EntradaInvalida("Selecciona un PDF de hasta 5 MB.")
    try:
        pdf = base64.b64decode(contenido, validate=True)
        if not pdf or len(pdf) > 5 * 1024 * 1024 or not pdf.startswith(b"%PDF-"):
            raise ValueError
        lector = PdfReader(io.BytesIO(pdf))
        if lector.is_encrypted or len(lector.pages) > 15:
            raise EntradaInvalida("Usa un PDF sin contraseña de hasta 15 páginas.")
        paginas = [pagina.extract_text() or "" for pagina in lector.pages]
        campos = lector.get_form_text_fields() or {}
        etiquetas = {
            "nombres": "Nombres y apellidos", "codigo": "Código de estudiante",
            "programa": "Programa y ciclo", "correo": "Correo", "fecha": "Fecha", "motivo": "Motivo",
        }
        valores = [
            f"{etiqueta}: {str(campos.get(clave) or '').strip() or '[vacío]'}"
            for clave, etiqueta in etiquetas.items() if clave in campos
        ]
        texto = "\n".join(paginas).strip()
        if valores:
            texto += "\nCampos rellenables de la solicitud (datos del PDF)\n" + "\n".join(valores)
    except EntradaInvalida:
        raise
    except (binascii.Error, ValueError, PdfReadError, OSError, RecursionError) as error:
        raise EntradaInvalida("No se pudo leer el PDF.") from error
    if not texto:
        return {"resultado": "revision_manual", "mensaje": "El PDF no contiene texto extraíble. Solicita revisión manual.", "hallazgos": [], "fuentes": []}
    if len(texto) > 24000:
        raise EntradaInvalida("El PDF contiene demasiado texto para esta revisión. Usa un expediente más breve.")
    if not hasattr(proveedor, "analizar_texto"):
        raise ProveedorNoDisponible("Configura Groq para analizar el documento.")

    requisitos = ["comprobante_de_pago"]
    if clave != "constancia-matricula":
        requisitos.insert(0, "solicitud")
    # Ocultar referencias bancarias etiquetadas antes de consultar al proveedor.
    texto = re.sub(r"(?i)((?:operaci[oó]n|referencia)\s*[:=-]?\s*)[\w-]{5,40}", r"\1[omitido]", texto)
    resultado = proveedor.analizar_texto(texto, tramite=ficha["nombre"], requisitos=requisitos)
    if not isinstance(resultado, dict):
        raise ProveedorNoDisponible("No hay un análisis válido.")
    hallazgos = resultado.get("hallazgos")
    if not isinstance(hallazgos, list) or len(hallazgos) != len(requisitos):
        raise ProveedorNoDisponible("El análisis no respeta los requisitos verificados.")
    if clave == "constancia-de-estudios-demo":
        ajustar_titulo(hallazgos, texto)
    nombres = set()
    for hallazgo in hallazgos:
        if not isinstance(hallazgo, dict):
            raise ProveedorNoDisponible("Hallazgo inválido.")
        nombre = hallazgo.get("requisito")
        evidencia = hallazgo.get("evidencia")
        observacion = hallazgo.get("observacion")
        estado = hallazgo.get("estado")
        cita = cita_en_pdf(evidencia, texto) if estado in ("encontrado", "no_corresponde") else None
        if (
            nombre not in requisitos or nombre in nombres
            or estado not in ("encontrado", "no_identificado", "no_corresponde")
            or not isinstance(evidencia, str) or len(evidencia) > 500
            or not isinstance(observacion, str) or len(observacion) > 500
            or (estado in ("encontrado", "no_corresponde") and cita is None)
            or (estado == "no_identificado" and evidencia != "")
        ):
            raise ProveedorNoDisponible("La evidencia del análisis no coincide con el PDF.")
        if cita is not None:
            hallazgo["evidencia"] = cita
            hallazgo["pagina"] = next((i for i, pagina in enumerate(paginas, 1)
                                         if cita_en_pdf(cita, pagina)), None)
        nombres.add(nombre)
    respuesta = {
        "resultado": "analisis_ia", "proveedor": "groq",
        "mensaje": "Revisión preliminar del texto. El revisor comprobará la validez de los documentos.",
        "hallazgos": hallazgos, "fuentes": [ficha["fuentes"]["tupa2026"]],
    }
    respuesta["modelo"] = proveedor.modelo
    secreto = os.getenv("RUTA_ANALISIS_SECRET", "")
    if secreto:
        datos = {
            "sha256": hashlib.sha256(pdf).hexdigest(),
            "tramite": datos["tramite"],
            "fecha_unix": int(time.time()),
            "analisis": respuesta.copy(),
        }
        cuerpo = base64.urlsafe_b64encode(json.dumps(datos, ensure_ascii=False).encode()).decode().rstrip("=")
        firma = hmac.new(secreto.encode(), cuerpo.encode(), hashlib.sha256).hexdigest()
        respuesta["recibo"] = cuerpo + "." + firma
    return respuesta
