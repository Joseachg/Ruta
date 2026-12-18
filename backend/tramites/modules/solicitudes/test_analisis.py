import base64
import hashlib
import hmac
import json
import os
import time
from io import BytesIO
from unittest.mock import patch
from uuid import uuid4

from django.urls import reverse
from django.test import TestCase

from . import test_adjuntos

pdf_de_prueba = test_adjuntos.pdf_de_prueba


class AnalisisPersistidoTests(TestCase):
    setUpTestData = classmethod(test_adjuntos.AdjuntosPrivadosTests.setUpTestData.__func__)
    setUp = test_adjuntos.AdjuntosPrivadosTests.setUp
    archivo = test_adjuntos.AdjuntosPrivadosTests.archivo
    accion = test_adjuntos.AdjuntosPrivadosTests.accion
    def recibo(self, archivo, fecha=None):
        datos = {
            "sha256": hashlib.sha256(archivo).hexdigest(),
            "tramite": self.tramite.clave,
            "fecha_unix": int(time.time()) if fecha is None else fecha,
            "analisis": {
                "modelo": "modelo-de-prueba",
                "hallazgos": [{"requisito": "solicitud", "observacion": "Resultado firmado de prueba"}],
            },
        }
        cuerpo = base64.urlsafe_b64encode(json.dumps(datos).encode()).decode().rstrip("=")
        firma = hmac.new(b"secreto-prueba", cuerpo.encode(), hashlib.sha256).hexdigest()
        return cuerpo + "." + firma

    def test_guarda_analisis_por_version_y_lo_muestra_al_revisor(self):
        with patch.dict(os.environ, {"RUTA_ANALISIS_SECRET": "secreto-prueba"}):
            original = pdf_de_prueba()
            recibo = self.recibo(original)
            respuesta = self.client.post(reverse("solicitudes"), {
                "tramite": self.tramite.clave, "motivo": "Prueba con IA",
                "intento": str(uuid4()), "adjunto": self.archivo(original),
                "analisis_recibo": recibo,
            })
            self.assertEqual(respuesta.status_code, 201)
            datos = respuesta.json()
            self.assertEqual(datos["historial"][0]["adjunto"]["analisis"]["sha256"], hashlib.sha256(original).hexdigest())
            codigo = datos["codigo"]
            self.client.force_login(self.revisor)
            detalle = self.client.get(reverse("admin:solicitudes_solicitud_change", args=[codigo]))
            self.assertContains(detalle, "modelo-de-prueba")
            self.accion(codigo, "iniciar_revision")
            self.client.post(reverse("admin:solicitudes_observar", args=[codigo]), {"observacion": "Corregir PDF"})
            self.client.force_login(self.estudiante)
            corregido = pdf_de_prueba(b"Corregido")
            result = self.client.post(reverse("subsanar_solicitud", args=[codigo]), {
                "intento": str(uuid4()), "adjunto": self.archivo(corregido),
                "analisis_recibo": self.recibo(corregido),
            })
            self.assertEqual(result.status_code, 200)
            versiones = [e["adjunto"]["analisis"] for e in result.json()["historial"] if e["adjunto"]]
            self.assertEqual(len(versiones), 2)
            self.assertNotEqual(versiones[0]["sha256"], versiones[1]["sha256"])
            self.assertEqual(versiones[0]["sha256"], hashlib.sha256(original).hexdigest())

    def test_revisor_analiza_version_privada_y_guarda_solo_un_recibo_valido(self):
        original = pdf_de_prueba()
        respuesta = self.client.post(reverse("solicitudes"), {
            "tramite": self.tramite.clave, "motivo": "Prueba con IA",
            "intento": str(uuid4()), "adjunto": self.archivo(original),
        })
        datos = respuesta.json()
        codigo = datos["codigo"]
        adjunto = datos["historial"][0]["adjunto"]
        analizar = reverse("analizar_revision", args=[codigo, adjunto["id"]])
        self.assertEqual(self.client.post(analizar).status_code, 403)

        self.client.force_login(self.revisor)
        descarga = self.client.get(reverse("descargar_revision", args=[codigo, adjunto["id"]]))
        self.assertEqual(b"".join(descarga.streaming_content), original)
        with patch.dict(os.environ, {
            "RUTA_ANALISIS_SECRET": "secreto-prueba", "RUTA_ASISTENCIA_URL": "http://asistencia:8001",
        }), patch("modules.documentos.asistencia.urlopen") as servicio:
            servicio.return_value = BytesIO(json.dumps({"recibo": self.recibo(pdf_de_prueba(b"Otro"))}).encode())
            self.assertEqual(self.client.post(analizar).status_code, 503)
            servicio.return_value = BytesIO(json.dumps({"recibo": self.recibo(original)}).encode())
            revisado = self.client.post(analizar)
            self.assertEqual(revisado.status_code, 200)
            peticion = json.loads(servicio.call_args.args[0].data)
            self.assertEqual(base64.b64decode(peticion["pdf_base64"]), original)
            self.assertEqual(peticion["tramite"], self.tramite.clave)
            self.assertEqual(self.client.post(analizar).status_code, 200)
            self.assertEqual(servicio.call_count, 2)

        self.assertEqual(revisado.json()["estado_codigo"], "enviada")
        resultado = revisado.json()["historial"][0]["adjunto"]["analisis"]
        self.assertEqual(resultado["sha256"], hashlib.sha256(original).hexdigest())
        self.client.force_login(self.estudiante)
        propio = self.client.get(reverse("solicitud_por_codigo", args=[codigo])).json()
        self.assertEqual(propio["historial"][0]["adjunto"]["analisis"], resultado)

    def test_rechaza_analisis_manipulado_caducado_o_de_otro_pdf(self):
        with patch.dict(os.environ, {"RUTA_ANALISIS_SECRET": "secreto-prueba"}):
            for recibo in (
                self.recibo(pdf_de_prueba()) + "x",
                self.recibo(pdf_de_prueba(b"Otro documento")),
                self.recibo(pdf_de_prueba(), fecha=1),
            ):
                respuesta = self.client.post(reverse("solicitudes"), {
                    "tramite": self.tramite.clave, "motivo": "Prueba",
                    "intento": str(uuid4()), "adjunto": self.archivo(),
                    "analisis_recibo": recibo,
                })
                self.assertEqual(respuesta.status_code, 400)
            self.assertEqual(list(self.adjuntos.iterdir()), [])
