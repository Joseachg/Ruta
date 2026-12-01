# RUTA

RUTA es una plataforma web de orientación, registro y seguimiento de trámites universitarios, preparada como proyecto para SLAY HACKS 2026 y el curso de Arquitectura de Software.

El repositorio incluye el esqueleto de la web, la API de Trámites y el proceso de Asistencia. El alcance, los diagramas y las decisiones están en el [plan de RUTA](RUTA_PLAN_PROYECTO.md).

| Carpeta | Contenido |
| --- | --- |
| `frontend/` | Aplicación React + TypeScript + Vite. |
| `backend/tramites/` | Django, Django REST Framework y Django Admin. Los módulos de negocio están en `modules/`. |
| `backend/asistencia/` | Proceso independiente con un punto de entrada local y una ruta de salud. |
| `docs/` | DEVLOG, contribuciones, decisiones, C4 y evaluación de IA. |
| `infra/` | Referencia para los despliegues de la demo y el curso. |

## Arranque con Docker Compose

Desde la raíz, en PowerShell, crea `.env` a partir del ejemplo si todavía no existe. Las credenciales del ejemplo son para desarrollo local.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
docker compose up --build -d
docker compose exec tramites python manage.py migrate
```

- Web en [localhost:5173](http://localhost:5173/).
- Estado de Trámites en [localhost:8000/api/salud/](http://localhost:8000/api/salud/).
- Django Admin en [localhost:8000/admin/](http://localhost:8000/admin/). Crea una cuenta local con `docker compose exec tramites python manage.py createsuperuser`.
- Estado de Asistencia en [localhost:8001/salud](http://localhost:8001/salud).
- PostgreSQL de Compose en `127.0.0.1:5433`, para poder usar pgAdmin sin ocupar el puerto habitual de tu PostgreSQL instalado.

Para comprobar la separación, ejecuta `docker compose stop asistencia` y consulta la salud de Trámites desde la web. Para reactivar Asistencia, usa `docker compose start asistencia`.

## Uso del PostgreSQL instalado

También puedes ejecutar Django directamente contra una base local que hayas creado en pgAdmin. En PowerShell, desde `backend/tramites/`, crea el entorno con `py -3.13 -m venv .venv` e instala las dependencias con `./.venv/Scripts/python.exe -m pip install -r requirements.txt`. Configura `DJANGO_DEBUG=1` para desarrollo y `DATABASE_URL` o las variables `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` y `POSTGRES_PORT`. Luego ejecuta `manage.py migrate` y `manage.py runserver` con Python del entorno.

Desde `frontend/`, con Node 24, ejecuta `npm ci` y `npm run dev`. El proxy local conecta React con Django en el puerto 8000. Para una compilación que apunte a una API remota, define `VITE_API_BASE_URL` antes de compilar y configura el origen de React en Django.

El esqueleto comprueba que la web y los servicios arrancan. El primer caso de uso será guardar una solicitud en PostgreSQL, generar su código y revisarla en Django Admin.
