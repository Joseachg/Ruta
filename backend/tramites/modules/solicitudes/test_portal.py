from io import BytesIO
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from pypdf import PdfReader

from modules.identidad.models import PerfilAcademico
from modules.identidad.perfiles import MATRICULA
from .models import Solicitud
from .test_adjuntos import pdf_de_prueba
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings


def recibo():
    return SimpleUploadedFile("pago.pdf", pdf_de_prueba(b"Codigo de pago: 01220  Monto: S/ 6.00"))


@override_settings(STORAGES={"adjuntos_privados": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
                             "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}})
class PortalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alumno = get_user_model().objects.create_user("estudiante-demo")
        cls.otro = get_user_model().objects.create_user("otro")
        cls.admin = get_user_model().objects.create_user("revisor-demo", is_staff=True)
        cls.lector = get_user_model().objects.create_user("lector", is_staff=True)
        from django.contrib.auth.models import Permission
        cls.lector.user_permissions.add(Permission.objects.get(codename="view_solicitud"))
        cls.admin.user_permissions.add(Permission.objects.get(codename="change_solicitud"))
        call_command("cargar_catalogo_demo")
        call_command("preparar_portal")

    def enviar(self):
        return self.client.post("/api/solicitudes/", {
            "adjunto": recibo(), "intento": uuid4(), "motivo": "Postulación a beca", "tramite": MATRICULA,
        })

    def test_permisos_y_datos(self):
        for usuario in [self.alumno, self.lector]:
            self.client.force_login(usuario)
            for url in ["/api/revision/catalogo/", "/api/revision/estudiantes/"]:
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url, {}).status_code, 403)
        self.client.force_login(self.otro)
        self.assertIsNone(self.client.get("/api/perfil/").json()["ficha"])
        self.assertEqual(self.enviar().status_code, 400)
        self.assertFalse(Solicitud.objects.exists())

    def test_gestion_catalogo_y_ficha(self):
        self.client.force_login(self.admin)
        url = "/api/revision/estudiantes/"
        alumno = next(a for a in self.client.get(url).json() if a["id"] == self.alumno.pk)
        alumno["ficha"]["semestre"] = "2027-1"
        self.assertEqual(self.client.post(url, alumno, content_type="application/json").status_code, 200)
        alumno["ficha"]["cursos"] *= 2
        self.assertEqual(self.client.post(url, alumno, content_type="application/json").status_code, 400)
        url = "/api/revision/catalogo/"
        tipo = next(t for t in self.client.get(url).json() if t["clave"] == MATRICULA)
        tipo["activo"] = False
        self.assertEqual(self.client.post(url, tipo, content_type="application/json").status_code, 200)
        call_command("cargar_catalogo_demo")
        self.client.force_login(self.alumno)
        self.assertEqual(self.enviar().status_code, 400)

    def test_matricula_historial_y_avisos(self):
        self.client.force_login(self.alumno)
        inicial = self.enviar().json()
        self.assertEqual(len(inicial["historial"][0]["ficha"]["cursos"]), 6)
        self.client.force_login(self.admin)
        aviso = self.client.get("/api/portal/").json()["avisos"][0]
        self.assertFalse(aviso["leido"])
        self.assertTrue(self.client.post("/api/portal/", {"evento": aviso["id"]},
                                         content_type="application/json").json()["avisos"][0]["leido"])
        url = f"/api/revision/solicitudes/{inicial['codigo']}/"
        self.client.post(url, {"accion": "iniciar"})
        self.client.post(url, {"accion": "observar", "observacion": "Revisar el semestre"})
        PerfilAcademico.objects.filter(usuario=self.alumno).update(semestre="2027-1")
        self.client.force_login(self.alumno)
        correccion = self.client.post(f"/api/solicitudes/{inicial['codigo']}/subsanar/", {"intento": uuid4(), "adjunto": recibo()})
        self.assertEqual(correccion.status_code, 200)
        self.assertEqual(correccion.json()["historial"][-1]["ficha"]["semestre"], "2027-1")
        PerfilAcademico.objects.filter(usuario=self.alumno).update(semestre="2027-2")
        self.client.force_login(self.admin)
        self.client.post(url, {"accion": "iniciar"})
        doc = self.client.post(url, {"accion": "aprobar"}).json()["constancia"]
        self.client.force_login(self.alumno)
        contenido = b"".join(self.client.get(doc["descarga"]).streaming_content)
        texto = PdfReader(BytesIO(contenido)).pages[0].extract_text()
        self.assertIn("2027-1", texto)
        self.assertNotIn("2027-2", texto)
        self.assertIn("Total de créditos\n20", texto)
        evento = self.client.get("/api/portal/").json()["avisos"][0]
        self.assertEqual(evento["estado"], "Aprobada")
        avisos = self.client.post("/api/portal/", {"evento": "todos"}, content_type="application/json")
        self.assertTrue(all(a["leido"] for a in avisos.json()["avisos"]))
        self.client.force_login(self.otro)
        self.assertFalse(self.client.get("/api/portal/").json()["avisos"])
        self.assertEqual(self.client.post("/api/portal/", {"evento": evento["id"]},
                                          content_type="application/json").status_code, 400)

    def test_matricula_exige_comprobante_y_conserva_tarifa(self):
        self.client.force_login(self.alumno)
        datos = {"intento": uuid4(), "motivo": "Beca", "tramite": MATRICULA}
        self.assertEqual(self.client.post("/api/solicitudes/", datos).status_code, 400)
        resultado = self.enviar().json()
        pago = resultado["historial"][0]["adjunto"]["pago"]
        self.assertEqual(pago["esperado"], "6.00")
        self.assertEqual(pago["avisos"], [])
        self.assertEqual(pago["campos"]["codigo"]["valor"], "01220")

    def test_previa_sin_guardar_detecta_diferencias_y_no_pide_otro_pago(self):
        self.client.force_login(self.alumno)
        for codigo, monto, alertas in [("1220", "6,00", 0), ("01219", "10.00", 2), ("01220", "8.00", 1)]:
            pdf = pdf_de_prueba(f"Codigo de pago: {codigo}  Importe: S/ {monto}".encode())
            r = self.client.post("/api/comparar-pago/", {
                "tramite": MATRICULA, "adjunto": SimpleUploadedFile("prueba.pdf", pdf),
            })
            self.assertEqual(len(r.json()["avisos"]), alertas)
            if alertas:
                self.assertIn("Caja", r.json()["avisos"][0])
        self.assertFalse(Solicitud.objects.exists())

    def test_total_creditos_y_cambios_no_alteran_pago_presentado(self):
        from modules.catalogo.models import Tramite
        from modules.documentos.comprobantes import CONVALIDACION
        tipo = Tramite.objects.get(clave=CONVALIDACION)
        tipo.activo = True
        tipo.save()
        self.client.force_login(self.alumno)
        datos = {"intento": uuid4(), "motivo": "Curso", "tramite": CONVALIDACION}
        self.assertEqual(self.client.post("/api/solicitudes/", dict(datos, adjunto=recibo())).status_code, 400)
        r = self.client.post("/api/solicitudes/", dict(datos, adjunto=recibo(), creditos=6))
        self.assertEqual(r.status_code, 201)
        tipo.tarifa = 4
        tipo.save()
        doc = self.client.get("/api/solicitudes/").json()[0]
        self.assertEqual(doc["creditos"], 6)
        self.assertEqual(doc["historial"][0]["adjunto"]["pago"]["esperado"], "12.00")
