import logging
from contextlib import contextmanager
from uuid import UUID, uuid4

from django.core.files.storage import storages
from django.db import transaction

from modules.catalogo.models import Tramite

from ..aplicacion.solicitudes import (
    AlmacenamientoNoDisponible, Envio, EnvioRepetido, PDFAdjunto,
    SolicitudNoEncontrada, TramiteNoDisponible,
)
from ..dominio.solicitud import Estado, verificar_transicion
from ..models import AdjuntoSolicitud, EventoSolicitud, Solicitud

logger = logging.getLogger(__name__)


@contextmanager
def operacion_con_archivos():
    guardados = []
    try:
        with transaction.atomic():
            yield guardados
    except Exception:
        for clave in guardados:
            try:
                storages["adjuntos_privados"].delete(clave)
            except OSError:
                logger.exception("No se pudo retirar un adjunto cuya operación se revirtió.")
        raise


def guardar_adjunto(evento: EventoSolicitud, pdf: PDFAdjunto, guardados: list[str]) -> None:
    clave = f"{uuid4().hex}.pdf"
    guardados.append(clave)
    try:
        clave = storages["adjuntos_privados"].save(clave, pdf.contenido)
    except OSError as error:
        raise AlmacenamientoNoDisponible from error
    guardados[-1] = clave
    AdjuntoSolicitud.objects.create(evento=evento, nombre=pdf.nombre, archivo=clave, sha256=pdf.sha256)


def misma_version(evento: EventoSolicitud, pdf: PDFAdjunto | None) -> bool:
    adjunto = getattr(evento, "adjunto", None)
    return (adjunto.sha256 if adjunto else None) == (pdf.sha256 if pdf else None)


def cambiar_estado(
    solicitud: Solicitud,
    destino: Estado,
    actor_id: int,
    observacion: str = "",
    intento: UUID | None = None,
) -> EventoSolicitud:
    verificar_transicion(Estado(solicitud.estado), destino)
    solicitud.estado = destino.value
    solicitud.save(update_fields=["estado"])
    return EventoSolicitud.objects.create(
        solicitud=solicitud, actor_id=actor_id, estado=destino.value,
        observacion=observacion, intento=intento,
    )


class SolicitudesDjango:
    def guardar_envio(self, envio: Envio) -> tuple[Solicitud, bool]:
        with operacion_con_archivos() as guardados:
            anterior = Solicitud.objects.filter(titular_id=envio.autor_id, intento=envio.intento).first()
            if anterior is None:
                try:
                    tramite = Tramite.objects.get(clave=envio.tramite, activo=True)
                except Tramite.DoesNotExist as error:
                    raise TramiteNoDisponible("Este trámite no está disponible.") from error
                anterior, creada = Solicitud.objects.get_or_create(
                    titular_id=envio.autor_id,
                    intento=envio.intento,
                    defaults={"tramite": tramite, "motivo": envio.motivo},
                )
                if creada:
                    evento = EventoSolicitud.objects.create(
                        solicitud=anterior, actor_id=envio.autor_id, estado=Estado.ENVIADA.value
                    )
                    if envio.adjunto:
                        guardar_adjunto(evento, envio.adjunto, guardados)
                    return anterior, True

            inicial = anterior.historial.select_related("adjunto").get(estado=Estado.ENVIADA.value)
            if (
                anterior.tramite.clave != envio.tramite
                or anterior.motivo != envio.motivo
                or not misma_version(inicial, envio.adjunto)
            ):
                raise EnvioRepetido("El identificador ya corresponde a otra solicitud.")
            return anterior, False

    @transaction.atomic
    def cambiar_estado(
        self, codigo: UUID, destino: Estado, actor_id: int, observacion: str = ""
    ) -> None:
        solicitud = Solicitud.objects.select_for_update().get(pk=codigo)
        cambiar_estado(solicitud, destino, actor_id, observacion)

    def guardar_subsanacion(
        self, codigo: UUID, titular_id: int, intento: UUID, adjunto: PDFAdjunto
    ) -> Solicitud:
        with operacion_con_archivos() as guardados:
            try:
                solicitud = Solicitud.objects.select_for_update().get(pk=codigo, titular_id=titular_id)
            except Solicitud.DoesNotExist as error:
                raise SolicitudNoEncontrada from error

            previa = solicitud.historial.select_related("adjunto").filter(intento=intento).first()
            if previa:
                if not misma_version(previa, adjunto):
                    raise EnvioRepetido("El identificador ya corresponde a otro archivo.")
                return solicitud

            evento = cambiar_estado(solicitud, Estado.SUBSANADA, titular_id, intento=intento)
            guardar_adjunto(evento, adjunto, guardados)
            return solicitud
