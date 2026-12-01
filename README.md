# RUTA

RUTA es una plataforma web de orientación, registro y seguimiento de trámites universitarios, preparada como proyecto para SLAY HACKS 2026 y el curso de Arquitectura de Software.

El repositorio incluye el primer flujo local de una constancia de estudios ficticia. El alcance, los diagramas y las decisiones están en el [plan de RUTA](RUTA_PLAN_PROYECTO.md).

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
docker compose exec tramites python manage.py cargar_catalogo_demo
```

- Web en [localhost:5173](http://localhost:5173/).
- Estado de Trámites en [localhost:8000/api/salud/](http://localhost:8000/api/salud/).
- Django Admin en [localhost:8000/admin/](http://localhost:8000/admin/). Crea una cuenta local con `docker compose exec tramites python manage.py createsuperuser`.
- Estado de Asistencia en [localhost:8001/salud](http://localhost:8001/salud).
- PostgreSQL de Compose en `127.0.0.1:5433`, para poder usar pgAdmin sin ocupar el puerto habitual de tu PostgreSQL instalado.

## Probar el primer trámite

1. Crea el superusuario local e ingresa a Django Admin. En **Usuarios**, crea una cuenta de estudiante sin acceso al administrador y asigna una contraseña de prueba.
2. En la web, inicia sesión como estudiante, elige **Constancia de estudios**, escribe un motivo ficticio y confirma el envío. Guarda el código de seguimiento.
3. En Django Admin, abre **Solicitudes**, selecciona el expediente y ejecuta **Poner en revisión**. Después ejecuta **Aprobar para la demostración**.
4. En la web del estudiante, pulsa **Actualizar estado**. El historial debe mostrar **Enviada**, **En revisión** y **Aprobada**.
5. Repite el flujo con `docker compose stop asistencia`. Para reactivar Asistencia, usa `docker compose start asistencia`.

Si quieres una cuenta revisora separada del administrador, activa el acceso al sitio de administración y concédele el permiso **Can change solicitud**, además del permiso de consulta si corresponde. Las acciones están restringidas por ese permiso y por el estado de la solicitud.

## Uso del PostgreSQL instalado

También puedes ejecutar Django directamente contra una base local que hayas creado en pgAdmin. En PowerShell, desde `backend/tramites/`, crea el entorno con `py -3.13 -m venv .venv` e instala las dependencias con `./.venv/Scripts/python.exe -m pip install -r requirements.txt`. Configura `DJANGO_DEBUG=1` para desarrollo y `DATABASE_URL` o las variables `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` y `POSTGRES_PORT`. Con Python del entorno, ejecuta `manage.py migrate`, `manage.py cargar_catalogo_demo`, `manage.py createsuperuser` y, al final, `manage.py runserver`.

Desde `frontend/`, con Node 24, ejecuta `npm ci` y `npm run dev`. El proxy local mantiene en el mismo origen la web y las peticiones a Django, como requiere el inicio de sesión con cookies y CSRF de este flujo. Para publicar la demo habrá que resolver ese requisito con un proxy de mismo origen o elegir y probar otra estrategia de autenticación.

El trámite usa un motivo y un catálogo ficticio. La gestión de adjuntos, las observaciones y la integración de IA se harán en flujos posteriores.
