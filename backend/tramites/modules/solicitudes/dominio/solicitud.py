from enum import StrEnum


class Estado(StrEnum):
    ENVIADA = "enviada"
    EN_REVISION = "en_revision"
    APROBADA = "aprobada"


class TransicionInvalida(ValueError):
    pass


def verificar_transicion(origen: Estado, destino: Estado) -> None:
    siguiente = {
        Estado.ENVIADA: Estado.EN_REVISION,
        Estado.EN_REVISION: Estado.APROBADA,
    }
    if siguiente.get(origen) != destino:
        raise TransicionInvalida("Esta acción no está disponible para el estado actual.")
