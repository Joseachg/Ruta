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

- Web en [localhost:15173](http://localhost:15173/). Ajusta `RUTA_WEB_PORT` en `.env` si está ocupado.
- Estado de Trámites en [localhost:8000/api/salud/](http://localhost:8000/api/salud/).
- Django Admin en [127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/). Usa esa dirección para revisar y `localhost:15173` para el estudiante. Así el navegador conserva las dos sesiones por separado. Crea una cuenta de administración local con `docker compose exec tramites python manage.py createsuperuser`.
- Estado de Asistencia en [localhost:8001/salud](http://localhost:8001/salud).
- PostgreSQL de Compose en `127.0.0.1:15432` para pgAdmin. Si ese puerto está ocupado, ajusta `POSTGRES_DOCKER_PORT` en `.env`. Django se conecta dentro de Docker a `postgres:5432`.

## Probar el primer trámite

1. Crea el superusuario local e ingresa a Django Admin. En **Usuarios**, crea una cuenta de estudiante sin acceso al administrador y asigna una contraseña de prueba.
2. En la web, inicia sesión como estudiante. Describe lo que necesitas, usa la sugerencia o elige **Constancia de estudios** manualmente. Consulta los requisitos y abre el enlace oficial al TUPA.
3. Escribe un motivo ficticio, adjunta un PDF de práctica y confirma el envío. Guarda el código de seguimiento.
4. En Django Admin, abre **Solicitudes** y entra al expediente. Pulsa **Poner en revisión** y confirma. El detalle mostrará **Registrar observación** y **Aprobar solicitud**.
5. En la web del estudiante, pulsa **Actualizar estado**, lee la observación y envía otro PDF desde **Entrega la corrección**. Comprueba que el código se mantiene.
6. Pon el expediente otra vez en revisión y pulsa **Aprobar solicitud** en el detalle. Al volver a la pestaña del estudiante se actualizará el seguimiento. También puedes pulsar **Actualizar estado**.
7. Para probar el flujo manual, detén Asistencia con `docker compose stop asistencia` y envía una solicitud seleccionando el trámite. Reactiva el servicio con `docker compose start asistencia`.

Si quieres una cuenta revisora separada del administrador, activa el acceso al sitio de administración y concédele el permiso **Can change solicitud**, además del permiso de consulta si corresponde. Las acciones están restringidas por ese permiso y por el estado de la solicitud.

## Adjuntos y subsanación por API

Con la sesión del estudiante y su token CSRF, usa estas rutas:

| Operación | Petición |
| --- | --- |
| Enviar con PDF | `POST /api/solicitudes/` en multipart con `tramite`, `motivo`, `intento` como UUID y `adjunto`. |
| Consultar observaciones y PDF | `GET /api/solicitudes/<codigo>/`. El historial incluye la observación y la ruta de descarga de cada versión. |
| Entregar corrección | `POST /api/solicitudes/<codigo>/subsanar/` en multipart con un UUID nuevo en `intento` y el PDF corregido en `adjunto`. Usa el mismo UUID al reintentar esa corrección. |

En Django Admin, pon el expediente en revisión y abre su detalle. Desde ahí puedes descargar el PDF y pulsar **Registrar observación** para explicar la corrección. Cuando el estudiante subsana, retoma la revisión y aprueba. El código de seguimiento y las versiones anteriores se conservan.

Se aceptan archivos con extensión y estructura básica de PDF de hasta 5 MB. El titular y los revisores con permiso de consulta o cambio pueden descargarlos por sus rutas autenticadas. En Docker se guardan en el volumen `adjuntos_privados`. Fuera de Docker, Django usa `media/` dentro de Trámites o la carpeta configurada con `RUTA_ADJUNTOS_DIR`.

## Uso del PostgreSQL instalado

También puedes ejecutar Django directamente contra una base local que hayas creado en pgAdmin. En PowerShell, desde `backend/tramites/`, crea el entorno con `py -3.13 -m venv .venv` e instala las dependencias con `./.venv/Scripts/python.exe -m pip install -r requirements.txt`. Configura `DJANGO_DEBUG=1` para desarrollo y `DATABASE_URL` o las variables `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` y `POSTGRES_PORT`. Con Python del entorno, ejecuta `manage.py migrate`, `manage.py cargar_catalogo_demo`, `manage.py createsuperuser` y, al final, `manage.py runserver`.

Desde `frontend/`, con Node 24, ejecuta `npm ci` y `npm run dev`. El proxy de desarrollo mantiene en el mismo origen las peticiones a Django y Asistencia. La configuración de Cloudflare Pages aplica el mismo principio en el despliegue público. [Guía de publicación](infra/DEMO_PUBLICA.md)

El catálogo de demostración contiene **Constancia de estudios**, **Matrícula** y **Convalidación de cursos**. Los registros del catálogo se identifican con `demostracion: true`. La constancia también tiene orientación oficial separada. El análisis automático de PDF queda para una fase posterior.

## Clasificar una descripción en Asistencia

1. Con la sesión de estudiante, consulta `GET /api/catalogo/` en Trámites.
2. Envía el catálogo devuelto y una descripción ficticia a `POST http://127.0.0.1:8001/clasificar` con `Content-Type: application/json`. Asistencia solo necesita `clave`, `nombre` y, cuando existan, `frases_orientacion` de cada candidato.
3. Lee `resultado`. Puede ser `sugerencia` con la clave y el nombre, `aclaracion` o `fuera_del_catalogo`. Confirma el trámite antes de enviar una solicitud por la API de Trámites.

```json
{
  "descripcion": "Necesito un documento que acredite que estudio en la universidad",
  "catalogo": [
    {
      "clave": "constancia-de-estudios-demo",
      "nombre": "Constancia de estudios",
      "frases_orientacion": ["acredite que estudio"]
    }
  ]
}
```

Por defecto, el servicio usa reglas locales y responde con `proveedor: "reglas"`. Para probar la integración con Groq, configura `RUTA_ASISTENCIA_PROVEEDOR=groq` y tu `GROQ_API_KEY` en el `.env` ignorado por Git. El modelo predeterminado es `openai/gpt-oss-20b`. Si cambias el modelo, debe admitir salida estructurada estricta. Reinicia solo Asistencia con `docker compose up -d asistencia`. Usa descripciones ficticias: el proveedor externo recibe la descripción y los datos mínimos del catálogo.

La ruta de salud comprueba que Asistencia arrancó. Una respuesta `503` en clasificación indica que la asistencia está indisponible. El envío manual sigue disponible en Trámites. La API de Asistencia está enlazada a la interfaz local de Docker para esta fase de desarrollo.

## Consultar la orientación oficial

La primera ficha cubre la **Constancia de estudios** del servicio `SE7900D550`. Asistencia responde con datos revisados y sus enlaces. Los requisitos ficticios del catálogo siguen separados del contenido oficial.

```powershell
$consulta = @{
    tramite = 'constancia-de-estudios-demo'
    pregunta = '¿Qué necesito para solicitarla?'
} | ConvertTo-Json -Compress
Invoke-RestMethod 'http://127.0.0.1:8001/orientar' -Method Post `
    -ContentType 'application/json; charset=utf-8' `
    -Body ([Text.Encoding]::UTF8.GetBytes($consulta))
```

Las preguntas cubiertas sobre requisitos, costo, plazo, canal y código de pago devuelven `orientacion` y `fuentes`. Si no hay respaldo para la pregunta o el trámite, la API devuelve `sin_evidencia`. Esta ruta recupera datos del corpus local. [TUPA de la UNAMBA, ficha en la página 209 del PDF](https://cdn.www.gob.pe/uploads/document/file/10260369/8338331-tupa-modificada-2026.pdf?v=1783366203#page=209)
