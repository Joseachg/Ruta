import argparse
import json
import math
import statistics
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from wsgiref.simple_server import WSGIRequestHandler, make_server

CARPETA = Path(__file__).resolve().parent
sys.path.insert(0, str(CARPETA.parents[1] / "backend" / "asistencia"))

from asistencia.clasificacion import ClasificadorReglas
from asistencia.http import crear_aplicacion

RELOJ_LOCAL = timezone(timedelta(hours=-5))
ESTADOS = {"sugerencia", "aclaracion", "fuera_del_catalogo"}
TIPOS = {
    "directa": "Petición directa",
    "parafrasis": "Paráfrasis",
    "coloquial": "Lenguaje coloquial",
    "ortografia": "Errores de escritura",
    "ambigua": "Petición ambigua",
    "fuera_del_catalogo": "Fuera del catálogo",
}


class RegistroSilencioso(WSGIRequestHandler):
    def log_message(self, *_args):
        pass


def medir(url, proveedor, consulta, esperado, claves):
    inicio = time.perf_counter()
    peticion = Request(
        url,
        data=json.dumps(consulta, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    salida = {"http": None, "respuesta": None, "acierto": False, "error": None}
    try:
        with urlopen(peticion, timeout=25) as respuesta:
            salida["http"] = respuesta.status
            datos = json.loads(respuesta.read(65536))
        resultado, tramite = datos["resultado"], datos["tramite"]
        clave = tramite["clave"] if tramite is not None else None
        if (
            datos["proveedor"] != proveedor or resultado not in ESTADOS
            or (resultado == "sugerencia" and clave not in claves)
            or (resultado != "sugerencia" and clave is not None)
        ):
            raise ValueError("La respuesta no corresponde al proveedor o al contrato.")
        salida["respuesta"] = {"resultado": resultado, "clave": clave}
        salida["acierto"] = salida["respuesta"] == esperado
    except HTTPError as error:
        salida["http"] = error.code
        salida["error"] = f"HTTP {error.code}"
    except (URLError, OSError) as error:
        salida["error"] = type(error).__name__
    except (ValueError, KeyError, TypeError):
        salida["error"] = "Respuesta fuera de contrato"
    salida["latencia_ms"] = round((time.perf_counter() - inicio) * 1000, 1)
    return salida


def resumen(rows, proveedor):
    respuestas = [item[proveedor] for item in rows]
    validas = sorted(r["latencia_ms"] for r in respuestas if r["error"] is None)
    return {
        "total": len(respuestas),
        "aciertos": sum(r["acierto"] for r in respuestas),
        "errores": sum(r["error"] is not None for r in respuestas),
        "mediana_ms": round(statistics.median(validas), 1) if validas else None,
        "p95_ms": validas[math.ceil(len(validas) * 0.95) - 1] if validas else None,
    }


def etiqueta(observado):
    if observado["error"]:
        return observado["error"]
    resultado = observado["respuesta"]
    return resultado["clave"] or resultado["resultado"]


def informe(datos):
    total = len(datos["casos"])
    lineas = [
        "# Evaluación de clasificación de RUTA",
        "",
        f"**Ejecución** {datos['ejecutada_en']} (UTC−05:00)",
        "",
        f"Se ejecutaron {total} descripciones ficticias contra el mismo catálogo y contrato. "
        f"Groq usó el modelo `{datos['modelo_groq']}`. Las respuestas esperadas se fijaron antes de ejecutar.",
        "",
        "Un caso cuenta como acierto cuando coinciden el resultado y, si hay sugerencia, la clave del trámite. "
        "Las respuestas HTTP fallidas cuentan como casos sin acierto y se muestran por separado.",
        "",
        "| Proveedor | Aciertos | Exactitud | Errores de servicio o contrato | Mediana | p95 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for proveedor, etiqueta_proveedor in [("groq", "Groq"), ("reglas", "Reglas locales")]:
        metricas = datos["resumen"][proveedor]
        mediana = metricas["mediana_ms"]
        p95 = metricas["p95_ms"]
        lineas.append(
            f"| {etiqueta_proveedor} | {metricas['aciertos']}/{total} "
            f"| {100 * metricas['aciertos'] / total:.0f} % | {metricas['errores']} "
            f"| {f'{mediana:.1f} ms' if mediana is not None else '—'} "
            f"| {f'{p95:.1f} ms' if p95 is not None else '—'} |"
        )

    lineas += [
        "",
        "La latencia se midió desde el cliente HTTP. Groq pasó por Docker y la red externa. "
        "Las reglas corrieron en un servidor local temporal. Ambas cifras describen esos recorridos completos.",
        "",
        "| Tipo de caso | Casos | Groq | Reglas |",
        "| --- | ---: | ---: | ---: |",
    ]
    for tipo in dict.fromkeys(row["tipo"] for row in datos["casos"]):
        grupo = [row for row in datos["casos"] if row["tipo"] == tipo]
        lineas.append(
            f"| {TIPOS.get(tipo, tipo)} | {len(grupo)} "
            f"| {resumen(grupo, 'groq')['aciertos']} | {resumen(grupo, 'reglas')['aciertos']} |"
        )
    lineas += [
        "",
        "| Caso | Esperado | Groq | Reglas |",
        "| --- | --- | --- | --- |",
    ]
    for row in datos["casos"]:
        esperado = row["esperado"]["clave"] or row["esperado"]["resultado"]
        lineas.append(
            f"| {row['id']} | {esperado} "
            + "".join(
                f"| {etiqueta(row[proveedor])} {'✓' if row[proveedor]['acierto'] else '✗'} "
                for proveedor in ("groq", "reglas")
            )
            + "|"
        )
    lineas += [
        "",
        "Las consultas, el catálogo y las etiquetas están en [casos_clasificacion.json](casos_clasificacion.json). "
        "Las respuestas estructuradas, los códigos HTTP y los tiempos por caso están en "
        "[resultados_clasificacion.json](resultados_clasificacion.json).",
        "",
        "Es una evaluación exploratoria con datos ficticios y una ejecución por caso. "
        "Cubre la clasificación únicamente. La orientación con fuentes y el análisis de PDF requieren evaluaciones propias. "
        "El endpoint actual no devuelve consumo de tokens ni costo.",
    ]
    return "\n".join(lineas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Compara Groq con las reglas locales de RUTA.")
    parser.add_argument("--url", default="http://127.0.0.1:8001/clasificar")
    parser.add_argument("--modelo", required=True, help="Modelo configurado en la instancia de Asistencia.")
    parser.add_argument("--pausa", type=float, default=5.0, help="Segundos entre llamadas al proveedor.")
    parser.add_argument("--salida", type=Path, default=CARPETA)
    args = parser.parse_args()
    if not math.isfinite(args.pausa) or args.pausa < 0:
        parser.error("--pausa debe ser un número no negativo.")

    datos = json.loads((CARPETA / "casos_clasificacion.json").read_text(encoding="utf-8"))
    catalogo = datos["catalogo"]
    claves = {tramite["clave"] for tramite in catalogo}
    registros = []
    inicio = datetime.now(RELOJ_LOCAL).isoformat(timespec="seconds")

    with make_server(
        "127.0.0.1", 0, crear_aplicacion(ClasificadorReglas()), handler_class=RegistroSilencioso,
    ) as servidor:
        hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
        hilo.start()
        try:
            local = f"http://127.0.0.1:{servidor.server_port}/clasificar"
            for numero, caso in enumerate(datos["casos"], 1):
                consulta = {"descripcion": caso["descripcion"], "catalogo": catalogo}
                esperado = caso["esperado"]
                reglas = medir(local, "reglas", consulta, esperado, claves)
                groq = medir(args.url, "groq", consulta, esperado, claves)
                registros.append({**caso, "reglas": reglas, "groq": groq})
                print(
                    f"{numero:02}/{len(datos['casos'])} {caso['id']} "
                    f"Groq: {etiqueta(groq)} | reglas: {etiqueta(reglas)}",
                    flush=True,
                )
                if numero < len(datos["casos"]):
                    time.sleep(args.pausa)
        finally:
            servidor.shutdown()
            hilo.join()

    resultado = {
        "ejecutada_en": inicio,
        "version_casos": datos["version"],
        "modelo_groq": args.modelo,
        "pausa_entre_peticion_groq_s": args.pausa,
        "resumen": {nombre: resumen(registros, nombre) for nombre in ("groq", "reglas")},
        "casos": registros,
    }
    args.salida.mkdir(parents=True, exist_ok=True)
    (args.salida / "resultados_clasificacion.json").write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    (args.salida / "RESULTADOS_CLASIFICACION.md").write_text(informe(resultado), encoding="utf-8")
    print(json.dumps(resultado["resumen"], ensure_ascii=False))


if __name__ == "__main__":
    main()
