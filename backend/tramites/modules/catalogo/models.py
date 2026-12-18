from django.db import models


class Tramite(models.Model):
    clave = models.SlugField(unique=True)
    nombre = models.CharField(max_length=120)
    indicaciones = models.TextField()
    tarifa = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    plazo = models.PositiveSmallIntegerField(default=3)
    codigo_pago = models.CharField(max_length=12, blank=True)
    activo = models.BooleanField(default=True)
    requisitos = models.JSONField(default=list, blank=True)
    frases_orientacion = models.JSONField(default=list, blank=True)
    demostracion = models.BooleanField(default=False)

    def __str__(self):
        return self.nombre
