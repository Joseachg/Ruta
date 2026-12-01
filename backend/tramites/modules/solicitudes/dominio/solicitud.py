from enum import StrEnum


class Estado(StrEnum):
    ENVIADA = "enviada"
    EN_REVISION = "en_revision"
    OBSERVADA = "observada"
    SUBSANADA = "subsanada"
    APROBADA = "aprobada"


class TransicionInvalida(ValueError):
    pass


def verificar_transicion(origen: Estado, destino: Estado) -> None:
    siguiente = {
        Estado.ENVIADA: {Estado.EN_REVISION},
        Estado.EN_REVISION: {Estado.OBSERVADA, Estado.APROBADA},
        Estado.OBSERVADA: {Estado.SUBSANADA},
        Estado.SUBSANADA: {Estado.EN_REVISION},
    }
    if destino not in siguiente.get(origen, ()):
        raise TransicionInvalida("Esta acción no está disponible para el estado actual.")
