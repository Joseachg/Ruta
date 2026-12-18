# DEVLOG

## 13 de diciembre de 2026

Se aplicaron las migraciones de tarifas y comprobantes en Docker local. Pasaron 27 pruebas de Django, 19 de Asistencia y 4 del proxy. El frontend compiló. En Chrome se probaron el concepto equivocado, la diferencia entre S/ 8 y S/ 6 y el envío de matrícula hasta la descarga en un entorno aislado. Convalidación calculó S/ 12 para seis créditos. En una consulta real con un PDF ficticio, Groq (openai/gpt-oss-20b) identificó el concepto de estudios en la página 1 al solicitar matrícula. Este caso comprueba la integración, no mide su precisión general.

Se añadieron el espacio personal, el resumen de revisión, las fichas académicas, el archivo de documentos, la gestión de tipos y las notificaciones por cuenta. La constancia de matrícula conserva la ficha de cada presentación. Se probó una matrícula de seis asignaturas y 20 créditos en una base temporal, incluida la lectura del QR y la comparación de SHA-256. Se repitió el flujo de estudios con observación y subsanación. Se comprobaron las vistas de ambos roles en Chrome y se aplicaron las migraciones locales. Pasaron 24 pruebas de Django, 17 de Asistencia y 4 del proxy.

Se incorporaron la validación de campos de la constancia en Django, la extracción de valores rellenables en Asistencia y las confirmaciones de revisión. La aprobación genera un PDF de prueba con QR. El seguimiento permite descargarlo y comprobarlo localmente.

Pasaron 21 pruebas de Django con PostgreSQL, 17 de Asistencia y 4 del proxy. En Chrome se completó un expediente en una base temporal SQLite con observación, subsanación, aprobación y verificación. Se contrastó el QR con la huella del PDF emitido. Para probar el borrador se simularon los hallazgos del modelo. No se midió la capacidad de Groq en esta sesión.

## 4 de diciembre de 2026

Se agregó la validación local del PDF y la opción de recibir sugerencias de Groq mientras se prepara una solicitud. Constancia de estudios incluye una plantilla rellenable de RUTA, un expediente de ejemplo y un PDF de otro trámite. Los PDF usan datos ficticios.

Pasaron 16 pruebas de Asistencia. En Chrome se verificó que la opción en vivo requiere autorización, que se advierte sobre un motivo y un documento que no corresponden, y que el análisis del expediente de ejemplo se guarda al enviar en Docker. La prueba creó un expediente ficticio en la base local.

## 2 de diciembre de 2026

Se agregó el acceso común en React con vistas de estudiante y revisor. La bandeja de revisión permite buscar y filtrar expedientes, descargar sus PDF privados, iniciar revisión, registrar observaciones y aprobar. El revisor puede pedir a Asistencia un análisis del PDF guardado. Trámites verifica el resultado firmado y lo conserva en la versión correspondiente. Las decisiones de revisión usan los mismos casos de uso que Django Admin.

Pasaron 18 pruebas de Trámites y catálogo en PostgreSQL y 14 de Asistencia. En Chrome a 390 y 1440 píxeles se comprobó el acceso por rol, la descarga autorizada y el análisis real de Groq desde el panel. Una constancia ficticia pasó por observación, subsanación y aprobación con el mismo código. La verificación creó expedientes ficticios en la base local.

El resultado de IA firmado se guarda en el adjunto de cada versión al enviar o subsanar. La firma liga el resultado a la huella del PDF y al trámite. El historial muestra el modelo y los hallazgos al estudiante y en Django Admin. El envío sin análisis sigue disponible para revisión humana.

Pasaron 16 pruebas de Trámites y catálogo, incluido el rechazo de resultados manipulados, caducados o ligados a otro PDF. En Chrome se enviaron dos PDF ficticios con análisis reales de Groq, conservando el código al subsanar. Ambos resultados persistieron al recargar y se mostraron en Django Admin. La prueba dejó un expediente ficticio de verificación en la base local.

Se incorporó la revisión preliminar del PDF con Groq desde el formulario. Asistencia extrae texto y exige evidencia literal para marcar un requisito como identificado. Una prueba real con una solicitud ficticia identificó la solicitud y señaló la ausencia del comprobante. La persistencia del análisis en el expediente y su presentación al revisor quedan pendientes.

La demo local habilita únicamente Constancia de estudios. Matrícula y Convalidación permanecen inactivas y conservan sus expedientes anteriores. Se verificaron 14 pruebas de catálogo y solicitudes en PostgreSQL, incluido el rechazo de nuevos envíos de los candidatos inactivos y el acceso a sus expedientes previos.

En Chrome con una vista de 390 píxeles se verificaron la única opción del catálogo, los requisitos con cita y la clasificación real con Groq. La prueba de uso con una persona ajena al desarrollo sigue pendiente. Estos cambios quedan en local a la espera de la confirmación para publicar.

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
