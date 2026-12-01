import uuid

from django.conf import settings
from django.db import models

from .dominio.solicitud import Estado

ESTADOS = [
    (Estado.ENVIADA.value, "Enviada"),
    (Estado.EN_REVISION.value, "En revisión"),
    (Estado.OBSERVADA.value, "Observada"),
    (Estado.SUBSANADA.value, "Subsanada"),
    (Estado.APROBADA.value, "Aprobada"),
]


class Solicitud(models.Model):
    codigo = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    intento = models.UUIDField(editable=False)
    titular = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    tramite = models.ForeignKey("catalogo.Tramite", on_delete=models.PROTECT)
    motivo = models.CharField(max_length=500)
    estado = models.CharField(max_length=16, choices=ESTADOS, default=Estado.ENVIADA.value)
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "solicitudes"
        constraints = [
            models.UniqueConstraint(fields=["titular", "intento"], name="solicitud_intento_titular"),
        ]
        ordering = ["-creada_en", "codigo"]

    def __str__(self):
        return f"{self.tramite} · {self.codigo}"


class EventoSolicitud(models.Model):
    solicitud = models.ForeignKey(Solicitud, related_name="historial", on_delete=models.PROTECT)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    estado = models.CharField(max_length=16, choices=ESTADOS)
    observacion = models.CharField(max_length=500, blank=True, default="")
    intento = models.UUIDField(null=True, editable=False)
    ocurrido_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "evento del historial"
        verbose_name_plural = "historial"
        ordering = ["ocurrido_en", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["solicitud", "intento"], name="evento_intento_solicitud"),
        ]


class AdjuntoSolicitud(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    evento = models.OneToOneField(EventoSolicitud, related_name="adjunto", on_delete=models.PROTECT)
    nombre = models.CharField(max_length=255)
    archivo = models.CharField(max_length=255)
    sha256 = models.CharField(max_length=64)
