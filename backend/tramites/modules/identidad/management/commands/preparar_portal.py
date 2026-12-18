from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.management.base import BaseCommand
from django.db import transaction

from modules.identidad.models import PerfilAcademico


class Command(BaseCommand):
    help = "Prepara exclusivamente la ficha y los permisos de las cuentas de prueba de RUTA."

    @transaction.atomic
    def handle(self, *args, **options):
        usuarios = get_user_model().objects
        estudiante = usuarios.get(username="estudiante-demo", is_staff=False)
        revisor = usuarios.get(username="revisor-demo", is_staff=True)
        revisor.user_permissions.add(
            Permission.objects.get(content_type__app_label="identidad", codename="change_perfilacademico"),
            Permission.objects.get(content_type__app_label="catalogo", codename="change_tramite"),
        )
        cursos = [
            ("AGG20 B", "Física I", "AFG", 4),
            ("AIS52", "Incubadoras de empresas tecnológicas", "AFPO", 3),
            ("AIS53 A", "Desarrollo de software I", "AFPE", 2),
            ("AIS54 A", "Análisis y complejidad de algoritmos", "AFPE", 4),
            ("AIS75 A", "Redes de computadoras", "AFPE", 4),
            ("AIS86", "Arquitectura de software", "AFPE", 3),
        ]
        PerfilAcademico.objects.get_or_create(usuario=estudiante, defaults={
            "nombres": "Valeria Quispe Rivera", "codigo": "RUTA-001", "semestre": "2026-2",
            "carrera": "Ingeniería Informática y Sistemas",
            "cursos": [dict(codigo=c, nombre=n, categoria=a, creditos=k) for c, n, a, k in cursos],
        })
