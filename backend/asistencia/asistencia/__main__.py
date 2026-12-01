import argparse
import os
from wsgiref.simple_server import make_server


from .clasificacion import ClasificadorReglas
from .http import crear_aplicacion
from .proveedores import MODELO_PREDETERMINADO, ClasificadorGroq


def main() -> None:
    parser = argparse.ArgumentParser(description="Servicio local de Asistencia de RUTA")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=os.getenv("PORT", "8001"), type=int)
    parser.add_argument(
        "--proveedor", choices=["reglas", "groq"],
        default=os.getenv("RUTA_ASISTENCIA_PROVEEDOR", "reglas"),
    )
    options = parser.parse_args()
    if options.proveedor not in ("reglas", "groq"):
        parser.error("RUTA_ASISTENCIA_PROVEEDOR debe ser reglas o groq.")

    if options.proveedor == "groq":
        try:
            clasificador = ClasificadorGroq(
                os.getenv("GROQ_API_KEY", ""),
                os.getenv("GROQ_MODELO") or MODELO_PREDETERMINADO,
            )
        except ValueError as error:
            parser.error(str(error))
    else:
        clasificador = ClasificadorReglas()
    application = crear_aplicacion(clasificador, os.getenv("RUTA_ASISTENCIA_TOKEN", ""))

    with make_server(options.host, options.port, application) as server:
        print(f"Asistencia escucha en {options.host}:{options.port} ({clasificador.nombre})", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
