from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Tramite


class CatalogoDemostracionTests(TestCase):
    def test_habilita_ambas_constancias_y_conserva_los_demas_registros(self):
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
        self.assertEqual(Tramite.objects.count(), 4)

        cuenta = get_user_model().objects.create_user(username="estudiante-catalogo")
        self.client.force_login(cuenta)
        datos = self.client.get(reverse("catalogo")).json()
        self.assertEqual(len(datos), 2)
        self.assertEqual({t["clave"] for t in datos}, {"constancia-matricula", "constancia-de-estudios-demo"})
        self.assertFalse(Tramite.objects.get(clave="matricula-demo").activo)
        self.assertFalse(Tramite.objects.get(clave="convalidacion-de-cursos-demo").activo)
        self.assertTrue(all(tramite["demostracion"] and tramite["requisitos"] and tramite["frases_orientacion"] for tramite in datos))

    def test_desactiva_los_candidatos_sin_borrar_expedientes_previos(self):
        from uuid import uuid4
        from modules.solicitudes.models import Solicitud

        cuenta = get_user_model().objects.create_user(username="titular-historico")
        matricula = Tramite.objects.create(
            clave="matricula-demo", nombre="Matrícula anterior", indicaciones="Información guardada.",
        )
        solicitud = Solicitud.objects.create(
            titular=cuenta, tramite=matricula, motivo="Expediente previo.", intento=uuid4(),
        )
        call_command("cargar_catalogo_demo")
        self.client.force_login(cuenta)
        respuesta = self.client.get(reverse("solicitud_por_codigo", args=[solicitud.pk]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json()["tramite"], "Matrícula anterior")
        nuevo_envio = self.client.post(reverse("solicitudes"), {
            "tramite": "matricula-demo", "motivo": "Otro envío.", "intento": str(uuid4()),
        }, content_type="application/json")
        self.assertEqual(nuevo_envio.status_code, 400)
        matricula.refresh_from_db()
        self.assertEqual(matricula.indicaciones, "Información guardada.")
