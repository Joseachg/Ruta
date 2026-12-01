# DEVLOG

## 1 de diciembre de 2026

Se guardó el esqueleto en el commit `fb2d361`. Se implementó la constancia de estudios ficticia con inicio de sesión, confirmación de envío, código de seguimiento y revisión desde Django Admin. El estado y su historial se guardan en la misma transacción. Los adjuntos y las observaciones quedan para el siguiente flujo.

Se ejecutaron seis pruebas de integración en PostgreSQL y se compiló React. En Chrome se validó el recorrido desde una sesión de estudiante en una pantalla de 390 píxeles hasta el historial de una solicitud aprobada en una sesión revisora. Asistencia estuvo detenida durante el recorrido.

La API y Django Admin incorporaron PDF privados, observaciones y subsanación. Se verificaron diez pruebas en PostgreSQL. Cubren el ciclo de corrección sin Asistencia, los permisos para descargar, los reintentos y la reversión del envío si falla el almacenamiento. React conserva la interfaz del flujo básico.

Se cargaron tres trámites ficticios y se agregó la clasificación opcional en Asistencia. Se verificaron cinco pruebas del clasificador, incluido Groq simulado, y once pruebas de Trámites en PostgreSQL. En Docker, el catálogo de Django permitió clasificar la consulta de constancia. Se detuvo Asistencia y se verificaron el envío manual y el seguimiento en una base de pruebas. Después se restableció Asistencia. La prueba real de Groq queda pendiente de configurar una clave local.

Se probó Groq con una descripción ficticia desde Asistencia en Docker. Después de identificar al cliente como RUTA en la solicitud HTTP, el modelo respondió con una sugerencia de constancia de estudios y el servicio indicó `proveedor: groq`. Es una prueba de conexión y clasificación, previa a la evaluación de 20 casos.

Se ejecutaron 20 casos de clasificación con el mismo catálogo ficticio y etiquetas fijadas antes de probar. Groq obtuvo 20/20 y las reglas locales 12/20, sin errores de servicio. Sus medianas HTTP fueron 875,9 ms y 2,2 ms en sus respectivos entornos. El [informe](evaluacion_ia/RESULTADOS_CLASIFICACION.md) conserva los resultados por tipo y por caso.

Se revisó la ficha del servicio SE7900D550 en el anexo escaneado del TUPA de 2026. Asistencia recupera requisitos, costo, plazo, canal y código de pago desde datos verificados. Se ejecutaron diez pruebas de Asistencia y se verificó en Docker una respuesta con cita, dos abstenciones y la clasificación con Groq. [Ficha oficial](https://cdn.www.gob.pe/uploads/document/file/10260369/8338331-tupa-modificada-2026.pdf?v=1783366203#page=209)

Se integró en React la sugerencia opcional, la fuente oficial, el envío con PDF, la observación y la corrección. En Chrome, con PostgreSQL aislado y una vista de 390 píxeles, se verificaron las descargas autorizadas, el bloqueo sin sesión, la aprobación con el mismo código y el envío manual con Asistencia detenida. Se prepararon las funciones de Cloudflare Pages, el Blueprint de Render y la configuración del bucket privado de Supabase. La publicación y la prueba externa siguen pendientes hasta vincular el repositorio y las cuentas.

Después de la prueba local, se separó el acceso por rol, se documentaron direcciones locales distintas para las dos sesiones y se agregaron las acciones de revisión y aprobación al detalle de Django Admin. El portal actualiza el expediente al volver a la pestaña. Pasaron trece pruebas en PostgreSQL y se verificó en Chrome que ambas cuentas conservan sesiones independientes y que el estado avanza hasta Aprobada. Gunicorn respondió con HTTP 200 en la prueba de concurrencia que antes se bloqueaba ante una conexión ociosa.

## 26 de noviembre de 2026

Se creó la estructura de React, Trámites y Asistencia. El primer punto de integración es la consulta de salud de Trámites desde React. Los casos de uso del dominio se incorporarán a partir del primer trámite.

Verificación local: React compiló y Vite pudo consultar la API de Django. Django aplicó sus migraciones en un PostgreSQL temporal y mostró el acceso al administrador. Trámites siguió respondiendo al detener Asistencia. Se validó la configuración de Compose. La prueba del conjunto de contenedores queda registrada cuando termine el arranque completo.
