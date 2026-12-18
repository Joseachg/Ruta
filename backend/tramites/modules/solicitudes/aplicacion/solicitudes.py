from dataclasses import dataclass
from typing import BinaryIO, Protocol, TypeVar
from uuid import UUID

from ..dominio.solicitud import Estado

ResultadoEnvio = TypeVar("ResultadoEnvio", covariant=True)


class EnvioRepetido(ValueError):
    pass


class TramiteNoDisponible(ValueError):
    pass


class SolicitudNoEncontrada(LookupError):
    pass


class AlmacenamientoNoDisponible(Exception):
    pass


@dataclass(frozen=True)
class PDFAdjunto:
    nombre: str
    contenido: BinaryIO
    sha256: str
    recibo: str = ""
    pago: dict | None = None


@dataclass(frozen=True)
class Envio:
    autor_id: int
    intento: UUID
    tramite: str
    motivo: str
    adjunto: PDFAdjunto | None = None
    creditos: int | None = None


class RepositorioSolicitudes(Protocol[ResultadoEnvio]):
    def guardar_envio(self, envio: Envio) -> tuple[ResultadoEnvio, bool]: ...
    def cambiar_estado(
        self, codigo: UUID, destino: Estado, actor_id: int, observacion: str = ""
    ) -> None: ...
    def guardar_subsanacion(
        self, codigo: UUID, titular_id: int, intento: UUID, adjunto: PDFAdjunto | None
    ) -> ResultadoEnvio: ...


def enviar(
    repo: RepositorioSolicitudes[ResultadoEnvio], envio: Envio
) -> tuple[ResultadoEnvio, bool]:
    return repo.guardar_envio(envio)


def revisar(
    repo: RepositorioSolicitudes[object], codigo: UUID, destino: Estado, revisor_id: int
) -> None:
    if destino not in (Estado.EN_REVISION, Estado.APROBADA):
        raise ValueError("Acción de revisión inválida.")
    repo.cambiar_estado(codigo, destino, revisor_id)


def observar(
    repo: RepositorioSolicitudes[object], codigo: UUID, revisor_id: int, observacion: str
) -> None:
    detalle = observacion.strip()
    if not detalle or len(detalle) > 500:
        raise ValueError("Escribe una observación de hasta 500 caracteres.")
    repo.cambiar_estado(codigo, Estado.OBSERVADA, revisor_id, detalle)


def subsanar(
    repo: RepositorioSolicitudes[ResultadoEnvio],
    codigo: UUID,
    titular_id: int,
    intento: UUID,
    adjunto: PDFAdjunto | None,
) -> ResultadoEnvio:
    return repo.guardar_subsanacion(codigo, titular_id, intento, adjunto)
