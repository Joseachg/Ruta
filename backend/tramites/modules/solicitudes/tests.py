from uuid import uuid4

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import Client, TestCase
from django.urls import reverse

from modules.catalogo.models import Tramite

from .models import Solicitud


class PrimerTramiteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        usuarios = get_user_model()
        cls.estudiante = usuarios.objects.create_user(username="estudiante", password="clave-de-prueba")
        cls.otro = usuarios.objects.create_user(username="otro")
        cls.revisor = usuarios.objects.create_user(
            username="revisor", password="clave-de-revision", is_staff=True,
        )
        cls.revisor.user_permissions.add(Permission.objects.get(codename="change_solicitud"))
        cls.tramite = Tramite.objects.create(clave="constancia-demo", nombre="Constancia de estudios")

    def enviar(self, **cambios):
        datos = {
            "tramite": self.tramite.clave,
            "motivo": "Solicitud ficticia para practicar.",
            "intento": str(uuid4()),
        }
        return self.client.post(reverse("solicitudes"), datos | cambios, content_type="application/json")

    def revisar(self, codigo, accion):
        return self.client.post(
            reverse("admin:solicitudes_solicitud_changelist"),
            {"action": accion, "_selected_action": codigo, "index": "0"},
        )

    def test_sesion_y_envio_requieren_csrf(self):
        cliente = Client(enforce_csrf_checks=True)
        url = reverse("sesion")
        datos = {"usuario": "estudiante", "clave": "clave-de-prueba"}
        csrf = cliente.get(url).json()["csrf"]
        self.assertEqual(cliente.post(url, datos, content_type="application/json").status_code, 403)
        sesion = cliente.post(url, datos, content_type="application/json", HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(sesion.json()["usuario"], "estudiante")
        solicitud = {"tramite": self.tramite.clave, "motivo": "Prueba", "intento": str(uuid4())}
        self.assertEqual(
            cliente.post(reverse("solicitudes"), solicitud, content_type="application/json").status_code,
            403,
        )
        self.assertEqual(
            cliente.post(
                reverse("solicitudes"), solicitud, content_type="application/json",
                HTTP_X_CSRFTOKEN=sesion.json()["csrf"],
            ).status_code,
            201,
        )

    def test_envio_repetido_no_duplica_solicitud_ni_historial(self):
        self.client.force_login(self.estudiante)
        intento = str(uuid4())
        primero = self.enviar(intento=intento)
        repetido = self.enviar(intento=intento)
        self.assertEqual((primero.status_code, repetido.status_code), (201, 200))
        self.assertEqual(primero.json()["codigo"], repetido.json()["codigo"])
        self.assertEqual(len(repetido.json()["historial"]), 1)
        self.assertEqual(Solicitud.objects.count(), 1)
        self.assertEqual(self.enviar(intento=intento, motivo="Otro motivo").status_code, 409)

    def test_el_codigo_no_da_acceso_a_un_expediente_ajeno(self):
        self.client.force_login(self.estudiante)
        codigo = self.enviar().json()["codigo"]
        self.client.force_login(self.otro)
        self.assertEqual(self.client.get(reverse("solicitudes")).json(), [])
        self.assertEqual(self.client.get(reverse("solicitud_por_codigo", args=[codigo])).status_code, 404)

    def test_revisor_autorizado_actualiza_estado_con_historial(self):
        self.client.force_login(self.estudiante)
        codigo = self.enviar().json()["codigo"]
        self.client.force_login(self.revisor)
        self.revisar(codigo, "aprobar")
        self.assertEqual(Solicitud.objects.get(pk=codigo).estado, "enviada")
        self.assertEqual(self.revisar(codigo, "iniciar_revision").status_code, 302)
        self.assertEqual(self.revisar(codigo, "aprobar").status_code, 302)
        self.client.force_login(self.estudiante)
        detalle = self.client.get(reverse("solicitud_por_codigo", args=[codigo])).json()
        self.assertEqual(detalle["estado"], "Aprobada")
        self.assertEqual([evento["estado"] for evento in detalle["historial"]], ["Enviada", "En revisión", "Aprobada"])

    def test_staff_sin_permiso_no_puede_revisar(self):
        self.client.force_login(self.estudiante)
        codigo = self.enviar().json()["codigo"]
        cuenta = get_user_model().objects.create_user(username="staff-sin-permiso", is_staff=True)
        self.client.force_login(cuenta)
        self.assertEqual(self.revisar(codigo, "iniciar_revision").status_code, 403)
        self.assertEqual(Solicitud.objects.get(pk=codigo).estado, "enviada")

    def test_portal_y_admin_restringen_las_cuentas_por_rol(self):
        portal = Client()
        url_sesion = reverse("sesion")
        rechazo = portal.post(
            url_sesion, {"usuario": "revisor", "clave": "clave-de-revision"},
            content_type="application/json",
        )
        self.assertEqual(rechazo.status_code, 403)
        self.assertIsNone(portal.get(url_sesion).json()["usuario"])

        admin = Client()
        ingreso = admin.post(
            reverse("admin:login"), {"username": "estudiante", "password": "clave-de-prueba"},
        )
        self.assertEqual(ingreso.status_code, 200)
        self.assertNotIn("_auth_user_id", admin.session)

        portal.force_login(self.revisor)
        self.assertIsNone(portal.get(url_sesion).json()["usuario"])
        self.assertEqual(portal.get(reverse("solicitudes")).status_code, 403)
        self.assertEqual(portal.get(reverse("catalogo")).status_code, 403)

    def test_panel_exige_permiso_csrf_y_respeta_transiciones(self):
        self.client.force_login(self.estudiante)
        codigo = self.enviar().json()["codigo"]
        bandeja = reverse("bandeja_revision")
        expediente = reverse("expediente_revision", args=[codigo])
        self.assertEqual(self.client.get(bandeja).status_code, 403)

        visor = get_user_model().objects.create_user(username="visor", is_staff=True)
        visor.user_permissions.add(Permission.objects.get(codename="view_solicitud"))
        self.client.force_login(visor)
        self.assertFalse(self.client.get(bandeja).json()["puede_revisar"])
        self.assertEqual(self.client.get(expediente).status_code, 200)
        self.assertEqual(self.client.post(expediente, {"accion": "iniciar"}).status_code, 403)

        cliente = Client(enforce_csrf_checks=True)
        sesion = reverse("sesion_revision")
        token = cliente.get(sesion).json()["csrf"]
        entrada = {"usuario": "revisor", "clave": "clave-de-revision"}
        self.assertEqual(cliente.post(sesion, entrada, content_type="application/json").status_code, 403)
        acceso = cliente.post(sesion, entrada, content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(acceso.json()["usuario"], "revisor")
        self.assertEqual(cliente.get(bandeja, {"q": codigo, "estado": "enviada"}).json()["count"], 1)

        def accion(nombre, **datos):
            return cliente.post(
                expediente, {"accion": nombre, **datos},
                content_type="application/json", HTTP_X_CSRFTOKEN=acceso.json()["csrf"],
            )

        self.assertEqual(cliente.post(expediente, {"accion": "iniciar"}).status_code, 403)
        self.assertEqual(accion("aprobar").status_code, 409)
        self.assertEqual(accion("iniciar").json()["estado_codigo"], "en_revision")
        self.assertEqual(accion("observar", observacion=" ").status_code, 400)
        self.assertEqual(accion("aprobar").json()["estado_codigo"], "aprobada")

    def test_el_detalle_guia_al_revisor_hasta_la_aprobacion(self):
        self.client.force_login(self.estudiante)
        codigo = self.enviar().json()["codigo"]
        detalle = reverse("admin:solicitudes_solicitud_change", args=[codigo])
        empezar = reverse("admin:solicitudes_confirmar_accion", args=[codigo, "poner-en-revision"])
        aprobar = reverse("admin:solicitudes_confirmar_accion", args=[codigo, "aprobar"])
        self.client.force_login(self.revisor)

        vista = self.client.get(detalle)
        self.assertContains(vista, empezar)
        self.assertNotContains(vista, aprobar)
        self.assertEqual(self.client.get(empezar).status_code, 200)
        self.assertEqual(Solicitud.objects.get(pk=codigo).estado, "enviada")
        self.client.post(aprobar)
        self.assertEqual(Solicitud.objects.get(pk=codigo).estado, "enviada")
        self.assertRedirects(self.client.post(empezar), detalle)
        self.assertContains(self.client.get(detalle), aprobar)

        self.assertRedirects(self.client.post(aprobar), detalle)
        self.assertEqual(Solicitud.objects.get(pk=codigo).estado, "aprobada")
        self.assertNotContains(self.client.get(detalle), aprobar)

    def test_rechaza_motivo_sin_palabras(self):
        self.client.force_login(self.estudiante)
        respuesta = self.enviar(motivo="1234 --")
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("Describe el motivo con palabras.", respuesta.json()["motivo"])
        self.assertFalse(Solicitud.objects.exists())

    def test_rechaza_tramite_inactivo_o_motivo_vacio(self):
        self.client.force_login(self.estudiante)
        self.assertEqual(self.enviar(motivo="  ").status_code, 400)
        self.tramite.activo = False
        self.tramite.save(update_fields=["activo"])
        self.assertEqual(self.enviar().status_code, 400)
        self.assertFalse(Solicitud.objects.exists())
