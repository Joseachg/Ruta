from dataclasses import dataclass
from typing import Protocol, TypeVar
from uuid import UUID

from ..dominio.solicitud import Estado

ResultadoEnvio = TypeVar("ResultadoEnvio", covariant=True)


class EnvioRepetido(ValueError):
    pass


class TramiteNoDisponible(ValueError):
    pass


@dataclass(frozen=True)
class Envio:
    autor_id: int
    intento: UUID
    tramite: str
    motivo: str


class RepositorioSolicitudes(Protocol[ResultadoEnvio]):
    def guardar_envio(self, envio: Envio) -> tuple[ResultadoEnvio, bool]: ...
    def cambiar_estado(self, codigo: UUID, destino: Estado, actor_id: int) -> None: ...


def enviar(
    repo: RepositorioSolicitudes[ResultadoEnvio], envio: Envio
) -> tuple[ResultadoEnvio, bool]:
    return repo.guardar_envio(envio)


def revisar(
    repo: RepositorioSolicitudes[object], codigo: UUID, destino: Estado, revisor_id: int
) -> None:
    repo.cambiar_estado(codigo, destino, revisor_id)
