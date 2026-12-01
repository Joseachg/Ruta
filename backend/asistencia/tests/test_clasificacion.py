import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from asistencia.clasificacion import ClasificadorReglas
from asistencia.http import crear_aplicacion
from asistencia.proveedores import ClasificadorGroq

CATALOGO = [
    {
        "clave": "constancia-demo",
        "nombre": "Constancia de estudios",
        "frases_orientacion": ["acredite que estudio"],
    },
    {"clave": "matricula-demo", "nombre": "Matrícula"},
    {"clave": "convalidacion-demo", "nombre": "Convalidación de cursos"},
]


def solicitar(proveedor, descripcion, catalogo=CATALOGO):
    cuerpo = json.dumps({"descripcion": descripcion, "catalogo": catalogo}).encode()
    resultado = []
    respuesta = crear_aplicacion(proveedor)(
        {
            "PATH_INFO": "/clasificar", "REQUEST_METHOD": "POST", "CONTENT_TYPE": "application/json",
            "CONTENT_LENGTH": str(len(cuerpo)), "wsgi.input": io.BytesIO(cuerpo),
        },
        lambda estado, headers: resultado.append(int(estado.split()[0])),
    )
    return resultado[0], json.loads(b"".join(respuesta))


def respuesta_groq(estado, clave):
    contenido = json.dumps({"estado": estado, "clave": clave})
    return io.BytesIO(json.dumps({"choices": [{"message": {"content": contenido}}]}).encode())


class ContratoClasificacionTests(unittest.TestCase):
    def test_sugiere_constancia_y_reconoce_tildes(self):
        proveedor = ClasificadorReglas()
        for descripcion, clave in [
            ("Necesito un documento que acredite que estudio en la universidad", "constancia-demo"),
            ("Quiero hacer la MATRICULA del ciclo", "matricula-demo"),
        ]:
            with self.subTest(clave=clave):
                codigo, respuesta = solicitar(proveedor, descripcion)
                self.assertEqual(codigo, 200)
                self.assertEqual(respuesta["resultado"], "sugerencia")
                self.assertEqual(respuesta["tramite"]["clave"], clave)
                self.assertEqual(respuesta["proveedor"], "reglas")

    def test_distingue_ambiguedad_de_un_tramite_ajeno(self):
        proveedor = ClasificadorReglas()
        for descripcion, esperado in [
            ("Necesito ayuda", "aclaracion"),
            ("Necesito matrícula y constancia de estudios", "aclaracion"),
            ("Quiero renovar mi pasaporte para viajar al extranjero", "fuera_del_catalogo"),
        ]:
            codigo, respuesta = solicitar(proveedor, descripcion)
            self.assertEqual((codigo, respuesta["resultado"], respuesta["tramite"]), (200, esperado, None))

    def test_rechaza_entradas_y_catalogos_invalidos(self):
        proveedor = ClasificadorReglas()
        for descripcion, catalogo in [
            ("  ", CATALOGO), ("x" * 501, CATALOGO), ("Consulta", []),
            ("Consulta", [CATALOGO[0]] * 2), ("Consulta", [{"clave": "indebida /", "nombre": "x"}]),
        ]:
            self.assertEqual(solicitar(proveedor, descripcion, catalogo)[0], 400)

    def test_adaptador_groq_usa_catalogo_y_valida_respuesta(self):
        proveedor = ClasificadorGroq("clave-ficticia")
        with patch(
            "asistencia.proveedores.urlopen",
            return_value=respuesta_groq("sugerencia", "matricula-demo"),
        ) as remoto:
            codigo, resultado = solicitar(proveedor, "Quiero inscribirme al próximo ciclo")
        cuerpo = json.loads(remoto.call_args.args[0].data)
        self.assertEqual(remoto.call_args.args[0].get_header("User-agent"), "RUTA-Asistencia/0.1")
        claves = cuerpo["response_format"]["json_schema"]["schema"]["properties"]["clave"]["enum"]
        self.assertEqual(claves, ["constancia-demo", "matricula-demo", "convalidacion-demo", None])
        self.assertEqual((codigo, resultado["proveedor"], resultado["tramite"]["clave"]), (200, "groq", "matricula-demo"))

    def test_groq_devuelve_503_para_cuota_o_claves_inventadas(self):
        proveedor = ClasificadorGroq("clave-ficticia")
        with patch("asistencia.proveedores.urlopen", return_value=respuesta_groq("sugerencia", "inventada")):
            self.assertEqual(solicitar(proveedor, "Necesito una constancia")[0], 503)
        with patch(
            "asistencia.proveedores.urlopen",
            side_effect=HTTPError("https://example.invalid", 429, "límite", {}, None),
        ):
            codigo, resultado = solicitar(proveedor, "Necesito una constancia")
            self.assertEqual(codigo, 503)
            self.assertIn("manualmente", resultado["error"])
