import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

PATRON_CLAVE = re.compile(r"[-a-zA-Z0-9_]+")


class Estado(StrEnum):
    SUGERENCIA = "sugerencia"
    ACLARACION = "aclaracion"
    FUERA_DEL_CATALOGO = "fuera_del_catalogo"


class EntradaInvalida(ValueError):
    pass


class ProveedorNoDisponible(RuntimeError):
    pass


@dataclass(frozen=True)
class Tramite:
    clave: str
    nombre: str
    frases_orientacion: tuple[str, ...]


@dataclass(frozen=True)
class Resultado:
    estado: Estado
    clave: str | None = None


class Clasificador(Protocol):
    nombre: str

    def clasificar(self, descripcion: str, catalogo: tuple[Tramite, ...]) -> Resultado: ...


def texto_valido(valor, limite: int) -> bool:
    return isinstance(valor, str) and 0 < len(valor.strip()) <= limite


def interpretar_entrada(datos) -> tuple[str, tuple[Tramite, ...]]:
    if not isinstance(datos, dict) or not texto_valido(datos.get("descripcion"), 500):
        raise EntradaInvalida("Escribe una descripción de hasta 500 caracteres.")
    candidatos = datos.get("catalogo")
    if not isinstance(candidatos, list) or not 1 <= len(candidatos) <= 20:
        raise EntradaInvalida("Envía entre uno y veinte trámites del catálogo.")

    tramites = []
    claves = set()
    for candidato in candidatos:
        if not isinstance(candidato, dict):
            raise EntradaInvalida("Cada trámite necesita una clave y un nombre.")
        clave = candidato.get("clave")
        nombre = candidato.get("nombre")
        frases = candidato.get("frases_orientacion", [])
        if (
            not isinstance(clave, str) or len(clave) > 50 or not PATRON_CLAVE.fullmatch(clave)
            or not texto_valido(nombre, 120) or clave in claves
        ):
            raise EntradaInvalida("Las claves del catálogo deben ser válidas y únicas.")
        if (
            not isinstance(frases, list) or len(frases) > 8
            or any(not texto_valido(frase, 100) for frase in frases)
        ):
            raise EntradaInvalida("Cada trámite admite hasta ocho frases de orientación.")
        claves.add(clave)
        tramites.append(Tramite(clave, nombre.strip(), tuple(frase.strip() for frase in frases)))
    return datos["descripcion"].strip(), tuple(tramites)


def normalizar(texto: str) -> str:
    plano = "".join(
        caracter for caracter in unicodedata.normalize("NFKD", texto.casefold())
        if not unicodedata.combining(caracter)
    )
    return " ".join(re.findall(r"[a-z0-9]+", plano))


class ClasificadorReglas:
    nombre = "reglas"

    def clasificar(self, descripcion: str, catalogo: tuple[Tramite, ...]) -> Resultado:
        texto = f" {normalizar(descripcion)} "
        candidatos = []
        for tramite in catalogo:
            frases = map(normalizar, (tramite.nombre, *tramite.frases_orientacion))
            if any(frase and f" {frase} " in texto for frase in frases):
                candidatos.append(tramite.clave)
        if len(candidatos) == 1:
            return Resultado(Estado.SUGERENCIA, candidatos[0])
        if candidatos or len(texto.split()) <= 3:
            return Resultado(Estado.ACLARACION)
        return Resultado(Estado.FUERA_DEL_CATALOGO)


def sugerir(
    clasificador: Clasificador, descripcion: str, catalogo: tuple[Tramite, ...]
) -> dict:
    resultado = clasificador.clasificar(descripcion, catalogo)
    tramite = next((item for item in catalogo if item.clave == resultado.clave), None)
    if resultado.estado == Estado.SUGERENCIA:
        if tramite is None:
            raise ProveedorNoDisponible("El proveedor devolvió un trámite desconocido.")
        mensaje = f"Sugerimos «{tramite.nombre}». Confirma el trámite antes de iniciar la solicitud."
    elif resultado.clave is not None:
        raise ProveedorNoDisponible("El proveedor devolvió una combinación inválida.")
    elif resultado.estado == Estado.ACLARACION:
        mensaje = "Describe qué documento necesitas o qué gestión quieres realizar."
    else:
        mensaje = "La descripción no coincide con los trámites del catálogo actual."

    return {
        "resultado": resultado.estado.value,
        "tramite": {"clave": tramite.clave, "nombre": tramite.nombre} if tramite else None,
        "mensaje": mensaje,
        "proveedor": clasificador.nombre,
    }
