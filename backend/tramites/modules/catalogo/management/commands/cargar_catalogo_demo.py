from django.core.management.base import BaseCommand
from django.db import transaction

from modules.catalogo.models import Tramite

TRAMITES = {
    "constancia-matricula": {
        "activo": True,
        "nombre": "Constancia de matrícula", "tarifa": 6, "codigo_pago": "01220",
        "indicaciones": "Verifica el semestre y las asignaturas de tu ficha antes de solicitar la constancia.",
        "requisitos": ["Comprobante de pago."],
        "frases_orientacion": ["cursos matriculados", "constancia de matrícula", "lista de mis asignaturas y créditos"],
    },
    "constancia-de-estudios-demo": {
        "activo": True,
        "nombre": "Constancia de estudios", "tarifa": 10, "codigo_pago": "01219",
        "indicaciones": "Presenta la solicitud y el comprobante en un único PDF.",
        "requisitos": ["Describir el motivo de la solicitud.", "Adjuntar solicitud y comprobante en un PDF."],
        "frases_orientacion": [
            "acredite que estudio", "acreditar que estudio", "comprobar que soy estudiante",
            "certificado de alumno regular",
        ],
    },
    "matricula-demo": {
        "activo": False,
        "nombre": "Matrícula",
        "indicaciones": "Trámite de prueba para solicitar la inscripción en un próximo ciclo.",
        "requisitos": ["Indicar el ciclo académico ficticio.", "Indicar los cursos de prueba."],
        "frases_orientacion": ["inscribirme en el ciclo", "inscribirme en cursos", "inscribir mis materias"],
    },
    "convalidacion-de-cursos-demo": {
        "activo": False,
        "nombre": "Convalidación de cursos", "tarifa": 2,
        "indicaciones": "Indica los cursos de origen y destino. La escuela evalúa las equivalencias.",
        "requisitos": ["Solicitud de convalidación y comprobante de pago."],
        "frases_orientacion": ["convalidar un curso", "reconocer cursos previos", "equivalencia de cursos"],
    },
}


class Command(BaseCommand):
    help = "Prepara el catálogo de demo con constancias de estudios y matrícula."

    @transaction.atomic
    def handle(self, *args, **options):
        for clave, datos in TRAMITES.items():
            tramite, creado = Tramite.objects.get_or_create(
                clave=clave, defaults={**datos, "demostracion": True}
            )
            if creado:
                continue
            cambios = {"demostracion": True} if not tramite.demostracion else {}
            if clave == "constancia-de-estudios-demo":
                if tramite.indicaciones == "Trámite de prueba para solicitar un documento que acredite que estudias.":
                    cambios["indicaciones"] = datos["indicaciones"]
                if tramite.requisitos == ["Describir el motivo de la solicitud.", "Adjuntar un PDF de práctica."]:
                    cambios["requisitos"] = datos["requisitos"]
            if clave == "matricula-demo" and tramite.activo != datos["activo"]:
                cambios["activo"] = datos["activo"]
            for campo in ("requisitos", "frases_orientacion"):
                if not getattr(tramite, campo):
                    cambios[campo] = datos[campo]
            if cambios:
                Tramite.objects.filter(pk=tramite.pk).update(**cambios)

        self.stdout.write(self.style.SUCCESS("Catálogo preparado."))
