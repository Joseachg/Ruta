# RUTA

[Investigación de los tres trámites de la UNAMBA y propuesta de integración de IA](TRAMITES_UNAMBA_E_IA.md)

RUTA es una plataforma web de orientación, registro y seguimiento de trámites universitarios, preparada como proyecto para SLAY HACKS 2026 y el curso de Arquitectura de Software.

El [documento técnico](DOCUMENTO_TECNICO.md) describe la implementación y sus límites. El repositorio incluye constancias de estudios y matrícula con datos de prueba. El alcance, los diagramas y las decisiones están en el [plan de RUTA](RUTA_PLAN_PROYECTO.md).

| Carpeta | Contenido |
| --- | --- |
| `frontend/` | Aplicación React + TypeScript + Vite. |
| `backend/tramites/` | Django, Django REST Framework y Django Admin. Los módulos de negocio están en `modules/`. |
| `backend/asistencia/` | Proceso independiente con un punto de entrada local y una ruta de salud. |
| `docs/` | DEVLOG, contribuciones, [ADR-0001](adr/ADR-0001.md), [diagramas C4](c4/README.md) y evaluación de IA. |
| `docs/infra/` | Referencia para los despliegues de la demo y el curso. |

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
- La web de RUTA ofrece acceso de **Estudiante** y **Revisor** desde la misma dirección. Para alternar cuentas, cierra sesión o usa perfiles de navegador separados.
- La gestión técnica de usuarios y permisos está disponible en [Django Admin](http://127.0.0.1:8000/admin/). Crea una cuenta de administración local con `docker compose exec tramites python manage.py createsuperuser`.
- Estado de Asistencia en [localhost:8001/salud](http://localhost:8001/salud).
- PostgreSQL de Compose en `127.0.0.1:15432` para pgAdmin. Si ese puerto está ocupado, ajusta `POSTGRES_DOCKER_PORT` en `.env`. Django se conecta dentro de Docker a `postgres:5432`.

## Cuentas para la revisión local

En una instalación nueva, después de las migraciones y la carga del catálogo, ejecuta el siguiente comando en una terminal interactiva. Elige dos contraseñas distintas de al menos 14 caracteres. El comando las solicita sin mostrarlas en pantalla y crea las cuentas `estudiante-demo` y `revisor-demo`, la ficha ficticia y los permisos del revisor.

```powershell
docker compose exec tramites python manage.py shell -c "from getpass import getpass; from os import environ; from django.core.management import call_command; environ['RUTA_DEMO_ESTUDIANTE_CLAVE'] = getpass('Estudiante: '); environ['RUTA_DEMO_REVISOR_CLAVE'] = getpass('Revisor: '); call_command('crear_usuarios_demo')"
```

Para comprobar la clasificación con Groq configura `RUTA_ASISTENCIA_PROVEEDOR=groq` y tu propia `GROQ_API_KEY` en el archivo local `.env`. Para conservar los análisis firmados define también `RUTA_ANALISIS_SECRET` con un valor aleatorio privado de al menos 32 caracteres. Aplica los cambios con `docker compose up -d tramites asistencia`. Usa solo los documentos ficticios del formulario.

## Probar el primer trámite

1. Si ya creaste las cuentas de prueba, continúa en el paso 2. Para crear una cuenta manualmente, crea el superusuario local e ingresa a Django Admin. En **Usuarios**, crea una cuenta de estudiante sin acceso al administrador y asigna una contraseña de prueba.
2. En la web, inicia sesión como estudiante y abre **Nueva solicitud**. Describe lo que necesitas, usa la sugerencia o elige **Constancia de estudios** manualmente. Abre **Plantilla y documentos de ejemplo** para revisar los requisitos y descargar los PDF de práctica.
3. Escribe un motivo ficticio, adjunta un PDF de práctica y confirma el envío. Guarda el código de seguimiento.
4. En la misma web, elige **Revisor** al iniciar sesión. Busca el expediente por código completo o usuario, descarga el PDF y pulsa **Analizar PDF con IA** para buscar evidencia en esa versión. Pulsa **Iniciar revisión** para habilitar **Solicitar corrección** y **Aprobar solicitud**.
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

En el panel de revisión de RUTA, pon el expediente en revisión y abre su detalle. Desde ahí puedes descargar el PDF y pulsar **Solicitar corrección** para explicar la corrección. Cuando el estudiante subsana, retoma la revisión y aprueba. El código de seguimiento y las versiones anteriores se conservan.

Se aceptan archivos con extensión y estructura básica de PDF de hasta 5 MB. El titular y los revisores con permiso de consulta o cambio pueden descargarlos por sus rutas autenticadas. En Docker se guardan en el volumen `adjuntos_privados`. Fuera de Docker, Django usa `media/` dentro de Trámites o la carpeta configurada con `RUTA_ADJUNTOS_DIR`.

## Uso del PostgreSQL instalado

También puedes ejecutar Django directamente contra una base local que hayas creado en pgAdmin. En PowerShell, desde `backend/tramites/`, crea el entorno con `py -3.13 -m venv .venv` e instala las dependencias con `./.venv/Scripts/python.exe -m pip install -r requirements.txt`. Configura `DJANGO_DEBUG=1` para desarrollo y `DATABASE_URL` o las variables `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` y `POSTGRES_PORT`. Con Python del entorno, ejecuta `manage.py migrate`, `manage.py cargar_catalogo_demo`, `manage.py createsuperuser` y, al final, `manage.py runserver`.

Desde `frontend/`, con Node 24, ejecuta `npm ci` y `npm run dev`. El proxy de desarrollo mantiene en el mismo origen las peticiones a Django y Asistencia. La configuración de Cloudflare Pages aplica el mismo principio en el despliegue público. [Guía de publicación](infra/DEMO_PUBLICA.md)

El catálogo inicial habilita estudios y constancia de matrícula. La inscripción de matrícula es otra gestión y permanece inactiva. Para probar la convalidación, el revisor puede abrir **Trámites**, seleccionar **Convalidación de cursos**, marcar **Aceptar nuevas solicitudes** y guardar. Con seis créditos, la tarifa de referencia da S/ 12,00. Usa [este expediente ficticio](../frontend/public/tramites/constancia/convalidacion-6.pdf).

Consulta las [fichas del TUPA y los límites de la verificación](TRAMITES_UNAMBA_E_IA.md). Los importes son referencias de prueba. No hagas pagos reales.

### Prueba con otra persona

Usa las cuentas locales de estudiante y revisor con documentos ficticios. La persona que prueba deberá poder encontrar la constancia, consultar su fuente, enviarla con PDF, leer una observación, corregirla y ver la aprobación con el mismo código. Registra en el DEVLOG el paso en que necesitó ayuda, el comportamiento que esperaba y el que observó. La prueba con una persona externa al desarrollo sigue pendiente.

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

## Revisión del PDF con IA

En el formulario, activa **Sugerencias en vivo** para recibir orientación al hacer una pausa mientras escribes el motivo y análisis al seleccionar un PDF válido. Con esa opción desactivada puedes pulsar **Revisar PDF con IA** cuando quieras. Asistencia extrae el texto y Groq comprueba si identifica los dos documentos que enumera la ficha oficial: solicitud y comprobante de pago. Muestra los hallazgos, las citas literales verificadas y lo que requiere revisión. Esta revisión admite PDF con texto de hasta 5 MB, 15 páginas y 24.000 caracteres. Los PDF escaneados pasan a revisión manual. La plantilla rellenable y los ejemplos de expediente completo y archivo equivocado se descargan desde el formulario. Los tres PDF están marcados como material de práctica.

El estudiante puede revisar el PDF antes del envío. El revisor puede solicitar el análisis del documento guardado desde la ficha del expediente. El resultado firmado se vincula a la versión exacta del PDF y el historial muestra los hallazgos y sus citas. Enviar, corregir y resolver siguen disponibles si la IA falla.

Docker Compose configura la dirección interna de Asistencia. En Render, Trámites necesita `RUTA_ASISTENCIA_URL`, `RUTA_ASISTENCIA_TOKEN` y el mismo `RUTA_ANALISIS_SECRET` que Asistencia.

Asistencia y Trámites usan el mismo `RUTA_ANALISIS_SECRET` privado para comprobar los resultados. Configúralo en ambos servicios al publicar. Un resultado pendiente de envío caduca después de 24 horas; el análisis ya guardado permanece consultable. Groq recibe texto cuando el usuario habilita las sugerencias en vivo y selecciona un PDF válido o cuando solicita el análisis manualmente. La comprobación del formato y el tamaño se realiza en el navegador.

### Orientación oficial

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

## Probar la constancia de matrícula

Para actualizar instalaciones que ya cuentan con las dos cuentas de prueba, ejecuta desde la raíz del proyecto después de reconstruir los servicios.

```powershell
docker compose exec tramites python manage.py migrate
docker compose exec tramites python manage.py cargar_catalogo_demo
docker compose exec tramites python manage.py preparar_portal
```

El último comando configura exclusivamente las cuentas de prueba. Otorga al revisor permisos de gestión del catálogo y perfiles y crea una ficha ficticia si el estudiante aún no tiene una. En una instalación nueva el comando de creación de usuarios de prueba lo ejecuta automáticamente.

1. Como estudiante, abre **Mi perfil** y revisa los cursos y créditos.
2. En **Nueva solicitud**, elige **Constancia de matrícula**, escribe el motivo y adjunta un comprobante desde **Documentos de práctica**. Prueba primero [otro concepto](../frontend/public/tramites/constancia/pago-estudios.pdf), después [S/ 8](../frontend/public/tramites/constancia/matricula-8.pdf) y al final [S/ 6](../frontend/public/tramites/constancia/matricula-6.pdf). Compara los avisos, pulsa **Revisar PDF con IA** si quieres comprobar la evidencia y envía el último archivo.
3. Como revisor, abre **Notificaciones** o **Bandeja**, consulta la ficha y el comprobante e inicia la revisión.
4. Pulsa **Aprobar solicitud** y **Aprobar y emitir**. El estudiante podrá consultar **Mis documentos** y verificar el PDF.
5. Si hay errores, solicita una corrección. Tras actualizar la ficha en **Estudiantes**, el estudiante puede reenviar su matrícula desde **Mis solicitudes**.

[Vista previa de la constancia de matrícula](ejemplos/constancia-matricula.png). El QR de la captura corresponde a una base temporal ya retirada. Para verificar un PDF usa el emitido en tu entorno.
