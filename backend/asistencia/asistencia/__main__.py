import argparse
import json
from wsgiref.simple_server import make_server


def application(environ, start_response):
    if environ["PATH_INFO"] != "/salud":
        status = "404 Not Found"
        payload = {"error": "Ruta no encontrada"}
    elif environ["REQUEST_METHOD"] != "GET":
        status = "405 Method Not Allowed"
        payload = {"error": "Método no permitido"}
    else:
        status = "200 OK"
        payload = {"servicio": "asistencia", "estado": "disponible"}

    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = [("Content-Type", "application/json; charset=utf-8")]
    if status.startswith("405"):
        headers.append(("Allow", "GET"))
    start_response(status, headers)
    return [body]


def main() -> None:
    parser = argparse.ArgumentParser(description="Servicio local de Asistencia de RUTA")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8001, type=int)
    options = parser.parse_args()

    with make_server(options.host, options.port, application) as server:
        print(f"Asistencia escucha en {options.host}:{options.port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
