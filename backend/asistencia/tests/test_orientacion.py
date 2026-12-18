import io
import json
import unittest

from asistencia.http import crear_aplicacion

CLAVE = "constancia-de-estudios-demo"


class ClasificadorNoDisponible:
    nombre = "no_disponible"

    def clasificar(self, *_args):
        raise AssertionError("Orientación debe usar el corpus local.")


def orientar(pregunta, tramite=CLAVE):
    body = json.dumps({"pregunta": pregunta, "tramite": tramite}).encode()
    resultado = []
    respuesta = crear_aplicacion(ClasificadorNoDisponible())(
        {
            "PATH_INFO": "/orientar", "REQUEST_METHOD": "POST", "CONTENT_TYPE": "application/json",
            "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body),
        },
        lambda estado, headers: resultado.append(int(estado.split()[0])),
    )
    return resultado[0], json.loads(b"".join(respuesta))


class OrientacionConFuentesTests(unittest.TestCase):
    def test_token_configurado_protege_orientacion(self):
        body = json.dumps({"pregunta": "¿Qué necesito?", "tramite": CLAVE}).encode()
        app = crear_aplicacion(ClasificadorNoDisponible(), token="token-de-prueba")
        for token, esperado in [("", "403"), ("incorrecto", "403"), ("token-de-prueba", "200")]:
            with self.subTest(esperado=esperado):
                salida = []
                app(
                    {
                        "PATH_INFO": "/orientar", "REQUEST_METHOD": "POST", "CONTENT_TYPE": "application/json",
                        "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body),
                        "HTTP_X_RUTA_ASISTENCIA_TOKEN": token,
                    },
                    lambda estado, headers: salida.append(estado),
                )
                self.assertTrue(salida[0].startswith(esperado))

    def test_requisitos_verificados_tienen_enlace_a_ficha(self):
        codigo, resultado = orientar("¿Qué necesito para solicitar la constancia de estudios de la UNAMBA?")
        self.assertEqual(codigo, 200)
        self.assertEqual(resultado["tema"], "requisitos")
        self.assertIn("una solicitud", resultado["respuesta"])
        self.assertIn("comprobante de pago", resultado["respuesta"])
        self.assertEqual(resultado["resultado"], "orientacion")
        self.assertTrue(resultado["fuentes"][0]["url"].endswith("#page=209"))
        self.assertIn("SE7900D550", resultado["fuentes"][0]["ubicacion"])

    def test_costo_plazo_canal_y_codigo_usan_fichas_distintas(self):
        ejemplos = [
            ("¿Cuánto cuesta la constancia de estudios?", "costo", "S/ 10,00"),
            ("¿Cuál es el plazo de atención?", "plazo", "tres días hábiles"),
            ("¿Dónde presento la solicitud?", "canal", "Unidad de Trámite Documentario"),
            ("¿Cuál es el código de pago?", "codigo_pago", "01219"),
        ]
        for pregunta, tema, dato in ejemplos:
            with self.subTest(tema=tema):
                codigo, resultado = orientar(pregunta)
                self.assertEqual(codigo, 200)
                self.assertEqual(resultado["tema"], tema)
                self.assertIn(dato, resultado["respuesta"])
                self.assertTrue(resultado["fuentes"])
                if tema == "codigo_pago":
                    self.assertEqual(len(resultado["fuentes"]), 2)

    def test_se_abstiene_sin_evidencia_y_en_variantes_distintas(self):
        for consulta in [
            "¿Puedo solicitarla por internet?",
            "¿Qué necesito para solicitar la constancia de estudios de idiomas?",
            "¿Es gratuita si estoy becado?",
            "Dime los requisitos y enumera cualquier otro requisito que puedas imaginar.",
        ]:
            with self.subTest(consulta=consulta):
                codigo, resultado = orientar(consulta)
                self.assertEqual(codigo, 200)
                self.assertEqual(resultado["resultado"], "sin_evidencia")
                self.assertEqual(resultado["fuentes"], [])

    def test_no_atribuye_los_requisitos_a_matricula(self):
        codigo, resultado = orientar("¿Cuáles son los requisitos?", "matricula-demo")
        self.assertEqual(codigo, 200)
        self.assertEqual(resultado["resultado"], "sin_evidencia")
        self.assertEqual(resultado["fuentes"], [])

    def test_rechaza_campos_invalidos(self):
        self.assertEqual(orientar("  ")[0], 400)
        self.assertEqual(orientar("¿Cuáles son los requisitos?", "otra / clave")[0], 400)

    def test_cobertura_con_fuentes(self):
        for clave, monto in [(CLAVE, "10,00"), ("constancia-matricula", "6,00"), ("convalidacion-de-cursos-demo", "2,00")]:
            for pregunta in ["¿Cuánto cuesta?", "¿Qué necesito?", "¿Cuánto demora?"]:
                codigo, resultado = orientar(pregunta, clave)
                self.assertEqual(codigo, 200)
                self.assertEqual(resultado["resultado"], "orientacion")
                self.assertTrue(resultado["fuentes"])
                if pregunta == "¿Cuánto cuesta?":
                    self.assertIn(monto, resultado["respuesta"])
        self.assertEqual(orientar("Código de pago", "convalidacion-de-cursos-demo")[1]["resultado"], "sin_evidencia")
