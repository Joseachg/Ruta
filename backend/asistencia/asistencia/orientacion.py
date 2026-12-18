import json
import re
from functools import lru_cache
from pathlib import Path

from .clasificacion import EntradaInvalida, PATRON_CLAVE, normalizar, texto_valido

SUFIJO = (
    r"(?: para (?:pedir|solicitar|tramitar|obtener|sacar)(?:la)?)?"
    r"(?: (?:de |para )?(?:la |mi |una )?constancia de estudios(?: de (?:la )?unamba)?)?"
)
PATRONES = {
    "requisitos": r"(?:requisitos|que (?:necesito|requisitos (?:necesito|piden)|documentos (?:necesito|piden|debo presentar))|cuales son los requisitos)",
    "costo": r"(?:costo|cuanto (?:cuesta|tengo que pagar|debo pagar)|cual es (?:el costo|el monto|la tasa))",
    "codigo_pago": r"(?:codigo de pago|cual es el codigo de pago|que codigo (?:debo usar|uso) para pagar)",
    "plazo": r"(?:plazo|plazo de atencion|cuanto (?:demora|tarda)|cuantos dias demora|cual es el plazo(?: de atencion)?)",
    "canal": r"(?:canal de atencion|donde (?:presento la solicitud|puedo solicitarla|se solicita)|como presento la solicitud)",
}


@lru_cache(maxsize=1)
def cargar_fichas():
    ruta = Path(__file__).with_name("fuentes") / "unamba.json"
    return json.loads(ruta.read_text(encoding="utf-8"))


def interpretar_pregunta(datos) -> tuple[str, str]:
    if not isinstance(datos, dict) or not texto_valido(datos.get("pregunta"), 500):
        raise EntradaInvalida("Escribe una pregunta de hasta 500 caracteres.")
    clave = datos.get("tramite")
    if not isinstance(clave, str) or len(clave) > 50 or not PATRON_CLAVE.fullmatch(clave):
        raise EntradaInvalida("Indica una clave de trámite válida.")
    return clave, datos["pregunta"].strip()


def orientar(clave: str, pregunta: str) -> dict:
    ficha = cargar_fichas().get(clave)
    sufijo = SUFIJO
    if clave == "constancia-matricula":
        sufijo = SUFIJO.replace("constancia de estudios", "constancia de matricula")
    elif clave == "convalidacion-de-cursos-demo":
        sufijo = SUFIJO.replace("constancia de estudios", "convalidacion de (?:cursos|asignaturas)")
    tema = next(
        (nombre for nombre, patron in PATRONES.items() if re.fullmatch(patron + sufijo, normalizar(pregunta))),
        None,
    )
    tramite = None
    if ficha:
        tramite = {"clave": clave, "nombre": ficha["nombre"], "alcance": ficha["alcance"]}
        if consulta := ficha["temas"].get(tema):
            return {
                "resultado": "orientacion",
                "tramite": tramite,
                "tema": tema,
                "respuesta": consulta["respuesta"],
                "fuentes": [ficha["fuentes"][id_fuente] for id_fuente in consulta["fuentes"]],
            }

    return {
        "resultado": "sin_evidencia",
        "tramite": tramite,
        "tema": tema,
        "respuesta": (
            "La información verificada no alcanza para responder esta pregunta. "
            "Consulta con Servicios Académicos de la UNAMBA."
        ),
        "fuentes": [],
    }
