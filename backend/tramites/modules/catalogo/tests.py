from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Tramite


class CatalogoDemostracionTests(TestCase):
    def test_carga_y_publica_los_tres_tramites_de_prueba_sin_duplicarlos(self):
        existente = Tramite.objects.create(
            clave="constancia-de-estudios-demo",
            nombre="Constancia personalizada",
            indicaciones="Indicaciones guardadas en el entorno local.",
        )
        call_command("cargar_catalogo_demo")
        call_command("cargar_catalogo_demo")
        existente.refresh_from_db()
        self.assertEqual(existente.nombre, "Constancia personalizada")
        self.assertTrue(existente.demostracion)
        self.assertEqual(Tramite.objects.count(), 3)

        cuenta = get_user_model().objects.create_user(username="estudiante-catalogo")
        self.client.force_login(cuenta)
        datos = self.client.get(reverse("catalogo")).json()
        self.assertEqual(len(datos), 3)
        self.assertTrue(all(tramite["demostracion"] and tramite["requisitos"] and tramite["frases_orientacion"] for tramite in datos))
