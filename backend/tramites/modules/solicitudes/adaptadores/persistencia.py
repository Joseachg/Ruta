from uuid import UUID

from django.db import transaction

from modules.catalogo.models import Tramite

from ..aplicacion.solicitudes import Envio, EnvioRepetido, TramiteNoDisponible
from ..dominio.solicitud import Estado, verificar_transicion
from ..models import EventoSolicitud, Solicitud


class SolicitudesDjango:
    @transaction.atomic
    def guardar_envio(self, envio: Envio) -> tuple[Solicitud, bool]:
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
                EventoSolicitud.objects.create(
                    solicitud=anterior, actor_id=envio.autor_id, estado=Estado.ENVIADA
                )
                return anterior, True

        if anterior.tramite.clave != envio.tramite or anterior.motivo != envio.motivo:
            raise EnvioRepetido("El identificador ya corresponde a otra solicitud.")
        return anterior, False

    @transaction.atomic
    def cambiar_estado(self, codigo: UUID, destino: Estado, actor_id: int) -> None:
        solicitud = Solicitud.objects.select_for_update().get(pk=codigo)
        verificar_transicion(Estado(solicitud.estado), destino)
        solicitud.estado = destino
        solicitud.save(update_fields=["estado"])
        EventoSolicitud.objects.create(solicitud=solicitud, actor_id=actor_id, estado=destino)
