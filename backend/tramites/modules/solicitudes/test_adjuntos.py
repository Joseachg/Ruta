from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from modules.catalogo.models import Tramite

from .models import Solicitud


def pdf_de_prueba(texto=b"RUTA"):
    flujo = b"BT /F1 12 Tf 10 20 Td (" + texto + b") Tj ET"
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 100 100] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(flujo)).encode() + b" >>\nstream\n" + flujo + b"\nendstream",
    ]
    contenido = b"%PDF-1.4\n"
    posiciones = [0]
    for numero, objeto in enumerate(objetos, 1):
        posiciones.append(len(contenido))
        contenido += f"{numero} 0 obj\n".encode() + objeto + b"\nendobj\n"
    inicio_xref = len(contenido)
    contenido += b"xref\n0 6\n0000000000 65535 f \n"
    contenido += b"".join(f"{pos:010d} 00000 n \n".encode() for pos in posiciones[1:])
    return contenido + f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{inicio_xref}\n%%EOF\n".encode()


class AdjuntosPrivadosTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        usuarios = get_user_model()
        cls.estudiante = usuarios.objects.create_user(username="titular")
        cls.otro = usuarios.objects.create_user(username="otro")
        cls.staff = usuarios.objects.create_user(username="staff-sin-permisos", is_staff=True)
        cls.revisor = usuarios.objects.create_user(username="revisor", is_staff=True)
        cls.revisor.user_permissions.add(Permission.objects.get(codename="change_solicitud"))
        cls.tramite = Tramite.objects.create(clave="constancia", nombre="Constancia de estudios")

    def setUp(self):
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.adjuntos = Path(temporal.name)
        almacenamientos = deepcopy(settings.STORAGES)
        almacenamientos["adjuntos_privados"]["OPTIONS"]["location"] = self.adjuntos
        self.enterContext(self.settings(STORAGES=almacenamientos))
        self.client.force_login(self.estudiante)

    def archivo(self, contenido=None, nombre="constancia.pdf"):
        return SimpleUploadedFile(
            nombre, pdf_de_prueba() if contenido is None else contenido, content_type="application/pdf"
        )

    def enviar(self, adjunto, intento=None):
        return self.client.post(
            reverse("solicitudes"),
            {
                "tramite": self.tramite.clave,
                "motivo": "Validar el trámite de constancia de estudios.",
                "intento": str(intento or uuid4()),
                "adjunto": adjunto,
            },
        )

    def accion(self, codigo, accion):
        return self.client.post(
            reverse("admin:solicitudes_solicitud_changelist"),
            {"action": accion, "_selected_action": codigo, "index": "0"},
        )

    def subsanar(self, codigo, adjunto, intento=None):
        return self.client.post(
            reverse("subsanar_solicitud", args=[codigo]),
            {"intento": str(intento or uuid4()), "adjunto": adjunto},
        )

    def test_revision_subsanacion_y_descargas_autorizadas(self):
        inicial = self.enviar(self.archivo())
        self.assertEqual(inicial.status_code, 201)
        datos = inicial.json()
        codigo = datos["codigo"]
        adjunto = datos["historial"][0]["adjunto"]
        url = adjunto["descarga"]
        archivo = self.client.get(url)
        self.assertEqual(archivo.status_code, 200)
        self.assertIn("attachment", archivo["Content-Disposition"])
        self.assertIn("no-store", archivo["Cache-Control"])
        self.assertEqual(b"".join(archivo.streaming_content), pdf_de_prueba())
        self.assertEqual(self.client.get("/media/" + adjunto["id"] + ".pdf").status_code, 404)
        self.assertEqual(self.subsanar(codigo, self.archivo()).status_code, 409)

        self.client.force_login(self.otro)
        url_admin = reverse("admin:solicitudes_descargar_adjunto", args=[codigo, adjunto["id"]])
        url_observar = reverse("admin:solicitudes_observar", args=[codigo])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.subsanar(codigo, self.archivo()).status_code, 404)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(url_admin).status_code, 403)
        self.assertEqual(self.client.get(url_observar).status_code, 403)

        self.client.force_login(self.revisor)
        self.assertEqual(self.accion(codigo, "iniciar_revision").status_code, 302)
        detalle = self.client.get(reverse("admin:solicitudes_solicitud_change", args=[codigo]))
        self.assertContains(detalle, "Registrar observación")
        self.assertContains(detalle, "constancia.pdf")
        self.assertEqual(self.client.get(url_observar).status_code, 200)
        archivo_revisor = self.client.get(url_admin)
        self.assertEqual(b"".join(archivo_revisor.streaming_content), pdf_de_prueba())
        self.assertEqual(self.client.post(url_observar, {"observacion": "   "}).status_code, 200)
        self.assertEqual(Solicitud.objects.get(pk=codigo).estado, "en_revision")
        self.assertEqual(self.client.post(url_observar, {"observacion": "Falta la firma."}).status_code, 302)

        self.client.force_login(self.estudiante)
        correccion_pdf = pdf_de_prueba(b"Version corregida")
        intento = uuid4()
        corregida = self.subsanar(codigo, self.archivo(correccion_pdf, "corregida.pdf"), intento)
        self.assertEqual(corregida.status_code, 200)
        self.assertEqual(corregida.json()["codigo"], codigo)
        repetida = self.subsanar(codigo, self.archivo(correccion_pdf), intento)
        self.assertEqual(repetida.status_code, 200)
        self.assertEqual(self.subsanar(codigo, self.archivo(), intento).status_code, 409)
        self.assertEqual(len(list(self.adjuntos.iterdir())), 2)
        nuevo_url = corregida.json()["historial"][-1]["adjunto"]["descarga"]
        self.assertEqual(b"".join(self.client.get(nuevo_url).streaming_content), correccion_pdf)

        self.client.force_login(self.revisor)
        self.assertEqual(self.accion(codigo, "iniciar_revision").status_code, 302)
        self.assertEqual(self.accion(codigo, "aprobar").status_code, 302)
        self.client.force_login(self.estudiante)
        final = self.client.get(reverse("solicitud_por_codigo", args=[codigo])).json()
        historial = final["historial"]
        self.assertEqual(historial[2]["observacion"], "Falta la firma.")
        self.assertEqual(
            [evento["estado"] for evento in historial],
            ["Enviada", "En revisión", "Observada", "Subsanada", "En revisión", "Aprobada"],
        )

    def test_rechaza_archivos_invalidos_sin_crear_solicitudes(self):
        casos = [
            self.archivo(b"texto renombrado"),
            self.archivo(b"%PDF-1.4\narchivo truncado"),
            self.archivo(nombre="constancia.png"),
            self.archivo(b"x" * (5 * 1024 * 1024 + 1)),
        ]
        for invalido in casos:
            with self.subTest(nombre=invalido.name, tamano=invalido.size):
                self.assertEqual(self.enviar(invalido).status_code, 400)
        self.assertFalse(Solicitud.objects.exists())
        self.assertEqual(list(self.adjuntos.iterdir()), [])

    def test_reintentar_envio_con_pdf_conserva_un_solo_archivo(self):
        intento = uuid4()
        inicial = self.enviar(self.archivo(), intento)
        repetido = self.enviar(self.archivo(), intento)
        conflicto = self.enviar(self.archivo(pdf_de_prueba(b"Distinto")), intento)
        self.assertEqual((inicial.status_code, repetido.status_code, conflicto.status_code), (201, 200, 409))
        self.assertEqual(inicial.json()["codigo"], repetido.json()["codigo"])
        self.assertEqual(len(list(self.adjuntos.iterdir())), 1)

    def test_falla_de_almacenamiento_revierte_la_solicitud(self):
        with patch.object(storages["adjuntos_privados"], "save", side_effect=OSError("disco de prueba")):
            respuesta = self.enviar(self.archivo())
        self.assertEqual(respuesta.status_code, 503)
        self.assertFalse(Solicitud.objects.exists())
        self.assertEqual(list(self.adjuntos.iterdir()), [])

    def test_constancia_exige_archivo_y_rechaza_otro_tramite(self):
        self.tramite.clave = "constancia-de-estudios-demo"
        self.tramite.save()
        respuesta = self.client.post(reverse("solicitudes"), {
            "tramite": self.tramite.clave, "motivo": "Beca", "intento": str(uuid4()),
        })
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("adjunto", respuesta.json())
        ajeno = pdf_de_prueba(b"Solicitud de convalidacion de cursos")
        self.assertEqual(self.enviar(self.archivo(ajeno)).status_code, 400)
        self.assertFalse(Solicitud.objects.exists())

    def test_aprobar_emite_una_constancia_privada_y_verificable(self):
        import hashlib
        from io import BytesIO
        from pypdf import PdfReader

        self.tramite.clave = "constancia-de-estudios-demo"
        self.tramite.save()
        solicitud = self.enviar(self.archivo()).json()
        self.assertIsNone(solicitud["constancia"])
        url = reverse("expediente_revision", args=[solicitud["codigo"]])
        self.client.force_login(self.revisor)
        self.assertEqual(self.client.post(url, {"accion": "iniciar"}).status_code, 200)
        emitida = self.client.post(url, {"accion": "aprobar"}).json()["constancia"]
        self.assertEqual(self.client.post(url, {"accion": "aprobar"}).status_code, 409)
        self.client.force_login(self.estudiante)
        pdf = b"".join(self.client.get(emitida["descarga"]).streaming_content)
        self.assertIn("SIN VALIDEZ OFICIAL", PdfReader(BytesIO(pdf)).pages[0].extract_text())
        self.client.force_login(self.otro)
        self.assertEqual(self.client.get(emitida["descarga"]).status_code, 404)
        self.client.logout()
        self.assertIn(self.client.get(emitida["descarga"]).status_code, (401, 403))
        datos = self.client.get(reverse("verificar_constancia", args=[emitida["id"]])).json()
        self.assertEqual(set(datos), {"fecha", "sha256"})
        self.assertEqual(datos["sha256"], hashlib.sha256(pdf).hexdigest())
