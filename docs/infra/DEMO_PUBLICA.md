# Publicar la demo de RUTA

La web de React se publica en Cloudflare Pages. Render ejecuta Trámites y Asistencia como servicios separados. Supabase aloja PostgreSQL y el bucket privado. Esta configuración está preparada para vincular un repositorio y las cuentas del equipo.

## 1. Supabase

1. Crea un proyecto dedicado a la demo. Conserva la cadena PostgreSQL de **Session pooler** y usa TLS.
2. Crea un bucket **privado** para los PDF. Configura su límite en 5 MB y el tipo permitido `application/pdf`.
3. Habilita S3 y genera credenciales de almacenamiento. Conserva el endpoint HTTPS y la región que indica Supabase. Guarda las credenciales solo en las variables secretas de Render. [Autenticación S3 de Supabase](https://supabase.com/docs/guides/storage/s3/authentication)

El bucket se configura aparte de PostgreSQL. Django autoriza y sirve las descargas después de revisar quién tiene acceso al expediente.

## 2. Render

1. Conecta el repositorio del equipo y usa el Blueprint de la raíz. Render crea dos servicios. Asegúrate de que los nombres y las URLs sean los que usarás en los siguientes pasos. [Blueprints de Render](https://render.com/docs/blueprint-spec)
2. Configura `DATABASE_URL` con la cadena del Session pooler. Completa las variables `RUTA_S3_*` con los datos del bucket privado.
3. Define `DJANGO_ALLOWED_HOSTS` con el host asignado a Trámites, sin protocolo. Define `DJANGO_CSRF_TRUSTED_ORIGINS` con la URL HTTPS exacta asignada a Cloudflare Pages.
4. Completa en Asistencia `GROQ_API_KEY` y `RUTA_ASISTENCIA_TOKEN`. Configura el mismo token como secreto en Trámites y Cloudflare Pages. En Trámites, indica la URL HTTPS de Asistencia en `RUTA_ASISTENCIA_URL`. Configura el mismo `RUTA_ANALISIS_SECRET` en Trámites y Asistencia para firmar y verificar los análisis por versión.
5. Confirma que Trámites ejecute las migraciones y cargue el catálogo. El Blueprint genera dos contraseñas distintas para `estudiante-demo` y `revisor-demo`. Compártelas solo con quienes prueben la demo. El revisor elige **Revisor** en la web de RUTA, en la misma dirección pública que usa el estudiante. Django Admin queda disponible para gestión técnica. Las cuentas demo requieren una base dedicada y el arranque conserva las contraseñas existentes.

En Render Free ambos servicios pueden dormir por inactividad y comparten las horas mensuales gratuitas del espacio de trabajo. Comprueba la cuota disponible y el arranque en frío antes de compartir la URL. [Servicios gratuitos de Render](https://render.com/docs/free)

## 3. Cloudflare Pages

Crea un proyecto conectado al mismo repositorio. Configura `frontend` como directorio raíz, `npm run build` como comando y `dist` como salida. Usa Node 24. Deja `VITE_API_BASE_URL` sin definir para que el navegador use el mismo origen.

| Variable de Pages | Valor |
| --- | --- |
| `RUTA_TRAMITES_URL` | URL HTTPS de Trámites en Render. |
| `RUTA_ASISTENCIA_URL` | URL HTTPS de Asistencia en Render. |
| `RUTA_ASISTENCIA_TOKEN` | Secreto compartido con Asistencia en Render. |

Las funciones de Pages reenvían la API y las descargas. La ruta de Asistencia exige una sesión de RUTA y usa el token únicamente en el servidor. [Funciones de Cloudflare Pages](https://developers.cloudflare.com/pages/functions/routing/)

## 4. Prueba externa

1. Abre la URL pública en un navegador privado y desde otra red. Comprueba que el formulario se recupera después del primer arranque.
2. Con `estudiante-demo`, pide una sugerencia, confirma Constancia de estudios y abre la ficha del TUPA.
3. Envía un PDF ficticio. Con `revisor-demo`, abre el expediente, visualiza el PDF y registra una observación. Comprueba también que puedes analizar una versión guardada desde ese panel.
4. Desde el navegador del estudiante, actualiza el estado, sube otro PDF y verifica que el código se mantiene. Vuelve a revisión y aprueba. Comprueba que los dos PDF siguen disponibles tras reiniciar Trámites.
5. Abre una URL de descarga sin sesión para verificar que se exige autenticación. Comprueba también que el trámite manual sigue disponible cuando la API opcional de Asistencia no responde.
