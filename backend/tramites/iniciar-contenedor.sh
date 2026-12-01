#!/bin/sh
set -eu

if [ "${RUTA_MIGRAR_AL_ARRANCAR:-0}" = "1" ]; then
    python manage.py migrate --noinput
fi

if [ "${RUTA_CARGAR_DEMO:-0}" = "1" ]; then
    python manage.py cargar_catalogo_demo
    python manage.py crear_usuarios_demo
fi

exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-8000}" --worker-class gthread --threads 4
