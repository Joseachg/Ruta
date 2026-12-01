from django.db import models


class Tramite(models.Model):
    clave = models.SlugField(unique=True)
    nombre = models.CharField(max_length=120)
    indicaciones = models.TextField()
    activo = models.BooleanField(default=True)
    requisitos = models.JSONField(default=list, blank=True)
    frases_orientacion = models.JSONField(default=list, blank=True)
    demostracion = models.BooleanField(default=False)

    def __str__(self):
        return self.nombre
