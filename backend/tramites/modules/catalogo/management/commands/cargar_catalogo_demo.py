from django.core.management.base import BaseCommand

from modules.catalogo.models import Tramite


class Command(BaseCommand):
    help = "Carga el trámite ficticio del primer flujo de RUTA."

    def handle(self, *args, **options):
        Tramite.objects.get_or_create(
            clave="constancia-de-estudios-demo",
            defaults={
                "nombre": "Constancia de estudios",
                "indicaciones": "Trámite de prueba. Describe para qué solicitas la constancia con datos ficticios.",
            },
        )
        self.stdout.write(self.style.SUCCESS("Catálogo de demostración disponible."))
