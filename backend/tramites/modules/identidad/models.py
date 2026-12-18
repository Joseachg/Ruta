from django.conf import settings
from django.db import models


class PerfilAcademico(models.Model):
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil")
    nombres = models.CharField(max_length=80)
    codigo = models.CharField(max_length=20, unique=True)
    carrera = models.CharField(max_length=90)
    semestre = models.CharField(max_length=12)
    cursos = models.JSONField(default=list)
    actualizado = models.DateTimeField(auto_now=True)
