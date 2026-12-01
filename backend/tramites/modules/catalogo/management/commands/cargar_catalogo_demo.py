from django.core.management.base import BaseCommand
from django.db import transaction

from modules.catalogo.models import Tramite

TRAMITES = {
    "constancia-de-estudios-demo": {
        "nombre": "Constancia de estudios",
        "indicaciones": "Trámite de prueba para solicitar un documento que acredite que estudias.",
        "requisitos": ["Describir el motivo de la solicitud.", "Adjuntar un PDF de práctica."],
        "frases_orientacion": [
            "acredite que estudio", "acreditar que estudio", "comprobar que soy estudiante",
            "certificado de alumno regular",
        ],
    },
    "matricula-demo": {
        "nombre": "Matrícula",
        "indicaciones": "Trámite de prueba para solicitar la inscripción en un próximo ciclo.",
        "requisitos": ["Indicar el ciclo académico ficticio.", "Indicar los cursos de prueba."],
        "frases_orientacion": ["inscribirme en el ciclo", "inscribirme en cursos", "inscribir mis materias"],
    },
    "convalidacion-de-cursos-demo": {
        "nombre": "Convalidación de cursos",
        "indicaciones": "Trámite de prueba para solicitar el reconocimiento de cursos previos.",
        "requisitos": ["Identificar los cursos de prueba.", "Adjuntar un sílabo ficticio en PDF."],
        "frases_orientacion": ["convalidar un curso", "reconocer cursos previos", "equivalencia de cursos"],
    },
}


class Command(BaseCommand):
    help = "Carga tres trámites ficticios con requisitos de demostración."

    @transaction.atomic
    def handle(self, *args, **options):
        for clave, datos in TRAMITES.items():
            tramite, creado = Tramite.objects.get_or_create(
                clave=clave, defaults={**datos, "demostracion": True}
            )
            if creado:
                continue
            cambios = {"demostracion": True} if not tramite.demostracion else {}
            for campo in ("requisitos", "frases_orientacion"):
                if not getattr(tramite, campo):
                    cambios[campo] = datos[campo]
            if cambios:
                Tramite.objects.filter(pk=tramite.pk).update(**cambios)

        self.stdout.write(self.style.SUCCESS("Catálogo de demostración listo: tres trámites."))
