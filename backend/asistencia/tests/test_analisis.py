import base64
import unittest
from asistencia.analisis import analizar_documento
from asistencia.clasificacion import EntradaInvalida, ProveedorNoDisponible
from pypdf import PdfWriter
import io
from unittest.mock import MagicMock, Mock, patch


class ProveedorSimulado:
    def analizar_texto(self, texto, **kwargs):
        return {"hallazgos": [
            {"requisito": "solicitud", "estado": "encontrado", "evidencia": "INVENTADA", "observacion": ""},
            {"requisito": "comprobante_de_pago", "estado": "no_identificado", "evidencia": "", "observacion": "Adjunta el comprobante."},
        ]}


class AnalisisTests(unittest.TestCase):
    def test_campos_rellenables_llegan_al_analisis(self):
        proveedor = Mock()
        proveedor.analizar_texto.side_effect = ProveedorNoDisponible("prueba")
        with patch("asistencia.analisis.PdfReader") as leer:
            lector = leer.return_value
            lector.is_encrypted = False
            lector.pages = [MagicMock()]
            lector.pages[0].extract_text.return_value = "Solicitud"
            lector.get_form_text_fields.return_value = {"motivo": "Beca", "correo": "", "extra": "ignorar"}
            with self.assertRaises(ProveedorNoDisponible):
                analizar_documento({"tramite": "constancia-de-estudios-demo",
                                    "pdf_base64": base64.b64encode(b"%PDF-1.4").decode()}, proveedor)
            texto = proveedor.analizar_texto.call_args.args[0]
            self.assertIn("Motivo: Beca", texto)
            self.assertIn("Correo: [vacío]", texto)
            self.assertNotIn("ignorar", texto)

    def test_archivo_ajeno_o_invalido(self):
        for datos in [
            {"tramite": "matricula-demo", "pdf_base64": ""},
            {"tramite": "constancia-de-estudios-demo", "pdf_base64": "no-es-base64"},
            {"tramite": "constancia-de-estudios-demo", "pdf_base64": base64.b64encode(b"texto").decode()},
        ]:
            with self.assertRaises(EntradaInvalida):
                analizar_documento(datos, ProveedorSimulado())

    def test_pdf_sin_texto_pasa_a_revision_manual(self):
        archivo = io.BytesIO()
        escritor = PdfWriter()
        escritor.add_blank_page(width=100, height=100)
        escritor.write(archivo)
        resultado = analizar_documento({
            "tramite": "constancia-de-estudios-demo",
            "pdf_base64": base64.b64encode(archivo.getvalue()).decode(),
        }, ProveedorSimulado())
        self.assertEqual(resultado["resultado"], "revision_manual")

    def test_documento_de_otro_tramite_requiere_evidencia_literal(self):
        proveedor = Mock(modelo="prueba")
        hallazgo = {
            "requisito": "solicitud", "estado": "no_corresponde",
            "evidencia": "Solicitud de convalidación de cursos", "observacion": "Otro trámite.",
        }
        proveedor.analizar_texto.return_value = {"hallazgos": [
            hallazgo,
            {"requisito": "comprobante_de_pago", "estado": "no_identificado", "evidencia": "", "observacion": ""},
        ]}
        lector = MagicMock()
        lector.is_encrypted = False
        lector.pages = [MagicMock()]
        lector.pages[0].extract_text.return_value = 'Trámite solicitado: ' + hallazgo['evidencia']
        datos = {
            "tramite": "constancia-de-estudios-demo",
            "pdf_base64": base64.b64encode(b"%PDF-1.4").decode(),
        }
        with patch("asistencia.analisis.PdfReader", return_value=lector):
            self.assertEqual(analizar_documento(datos, proveedor)["hallazgos"][0]["estado"], "no_corresponde")
            hallazgo["evidencia"] = "Otro texto"
            with self.assertRaises(ProveedorNoDisponible):
                analizar_documento(datos, proveedor)

    def test_titulo_explicito_de_otro_tramite_corrige_hallazgo_generico(self):
        proveedor = Mock(modelo="prueba")
        proveedor.analizar_texto.return_value = {"hallazgos": [
            {"requisito": "solicitud", "estado": "encontrado", "evidencia": "Solicito el trámite", "observacion": ""},
            {"requisito": "comprobante_de_pago", "estado": "no_identificado", "evidencia": "", "observacion": ""},
        ]}
        lector = MagicMock()
        lector.is_encrypted = False
        lector.pages = [MagicMock()]
        lector.pages[0].extract_text.return_value = "Solicitud de convalidación de cursos\nSolicito el trámite"
        with patch("asistencia.analisis.PdfReader", return_value=lector):
            resultado = analizar_documento({
                "tramite": "constancia-de-estudios-demo",
                "pdf_base64": base64.b64encode(b"%PDF-1.4").decode(),
            }, proveedor)
        self.assertEqual(resultado["hallazgos"][0]["estado"], "no_corresponde")
        self.assertEqual(resultado["hallazgos"][0]["evidencia"], "Solicitud de convalidación de cursos")

    def test_evidencia_que_no_esta_en_pdf_se_rechaza(self):
        lector = MagicMock()
        lector.is_encrypted = False
        lector.pages = [MagicMock()]
        lector.pages[0].extract_text.return_value = "Solicitud de constancia"
        with patch("asistencia.analisis.PdfReader", return_value=lector):
            with self.assertRaises(ProveedorNoDisponible):
                analizar_documento({
                    "tramite": "constancia-de-estudios-demo",
                    "pdf_base64": base64.b64encode(b"%PDF-1.4").decode(),
                }, ProveedorSimulado())

    def test_matricula_busca_solo_pago_con_evidencia_y_oculta_operacion(self):
        proveedor = Mock(modelo="prueba")
        proveedor.analizar_texto.return_value = {"hallazgos": [{
            "requisito": "comprobante_de_pago", "estado": "no_corresponde",
            "evidencia": "Constancia de estudios", "observacion": "Otro concepto",
        }]}
        with patch("asistencia.analisis.PdfReader") as leer:
            lector = leer.return_value
            lector.is_encrypted = False
            lector.pages = [MagicMock()]
            lector.pages[0].extract_text.return_value = "Concepto: Constancia de estudios. Operación: 123456"
            resultado = analizar_documento({"tramite": "constancia-matricula",
                                           "pdf_base64": base64.b64encode(b"%PDF-1.4").decode()}, proveedor)
        self.assertEqual(resultado["hallazgos"][0]["pagina"], 1)
        self.assertNotIn("123456", proveedor.analizar_texto.call_args.args[0])
        self.assertEqual(proveedor.analizar_texto.call_args.kwargs["requisitos"], ["comprobante_de_pago"])
