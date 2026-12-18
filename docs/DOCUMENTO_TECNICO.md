# Documento técnico de RUTA

**Fecha** 7 de diciembre de 2026

**Estado** Desarrollo local

**Sistema** Red Unificada de Trámites Asistidos

## 1. Propósito y alcance

RUTA permite orientar al estudiante, registrar una solicitud universitaria y consultar su seguimiento. El revisor examina el expediente, solicita correcciones y toma una decisión. El catálogo de prueba habilita constancias de estudios y de matrícula. Convalidación puede habilitarse para revisión manual. La inscripción de matrícula permanece desactivada.

La plataforma guarda solicitudes propias de RUTA. Su uso como canal oficial requeriría acuerdos e integración institucional. Los documentos de ejemplo contienen datos ficticios.

## 2. Actores y funciones

| Actor | Funciones |
| --- | --- |
| Estudiante | Iniciar sesión, consultar el catálogo, adjuntar un PDF, enviar, consultar historial y subsanar observaciones. |
| Revisor autorizado | Consultar expedientes, visualizar y descargar documentos, iniciar revisión, observar y aprobar. |
| Administrador técnico | Gestionar usuarios y permisos en Django Admin. |

Ambos roles acceden a la misma aplicación web. La sesión y los permisos se comprueban en Trámites. La visualización de un PDF usa la ruta protegida de descarga.

## 3. Arquitectura

Trámites se ejecuta como aplicación Django modular. Solicitudes organiza reglas de dominio, casos de uso y adaptadores de entrada y persistencia. Asistencia se ejecuta como servicio Python independiente y ofrece clasificación, orientación y análisis documental. La comunicación es HTTP y el uso de IA es opcional.

| Elemento | Tecnología y responsabilidad |
| --- | --- |
| Frontend | React, TypeScript y Vite. PDF.js representa los documentos en el navegador. |
| Trámites | Django y Django REST Framework. Gestiona identidad, catálogo, solicitudes, historial y documentos. |
| Asistencia | Python, pypdf y proveedor Groq configurado por entorno. |
| Persistencia | PostgreSQL para datos y almacenamiento privado para versiones PDF. |
| Entorno local | Docker Compose con servicios frontend, tramites, asistencia y postgres. |

El [ADR-0001](adr/ADR-0001.md) explica las decisiones y sus consecuencias. Las vistas de contexto, contenedores, componentes y despliegue están en los [diagramas C4](c4/README.md).

### Límites de fallo

La selección manual, el envío, la subsanación y la revisión pueden realizarse sin usar Asistencia. Una caída de Trámites afecta a sus módulos. PostgreSQL y el almacenamiento de adjuntos son dependencias del expediente. La disponibilidad de Groq condiciona las funciones que lo consultan.

## 4. Organización del repositorio

```text
hackaton/
├── backend/
│   ├── tramites/       Django, módulos y migraciones
│   └── asistencia/     Clasificación, orientación y análisis de PDF
├── frontend/           Aplicación web y funciones de proxy
├── docs/               Plan, guía, ADR, C4, evaluación y documento técnico
├── infra/              Directorio reservado para infraestructura
├── compose.yaml        Servicios y volúmenes locales
└── render.yaml         Configuración prevista para la demo pública
```

En Solicitudes, `dominio/solicitud.py` define transiciones. `aplicacion/solicitudes.py` reúne casos de uso y el contrato del repositorio. `adaptadores/` contiene las API y la persistencia Django. Identidad comprueba los roles y Documentos gestiona los PDF privados y recibos de análisis.

## 5. Flujo de la solicitud

1. El estudiante inicia sesión, elige el trámite y completa el motivo.
2. Puede descargar la plantilla de práctica y adjuntar un PDF. El navegador comprueba estructura básica y campos editables de la plantilla reconocida.
3. Tras la confirmación, Trámites guarda la solicitud, su historial y el adjunto. El código identifica el expediente.
4. El revisor inicia la revisión. Puede aprobar u observar. Una observación permite al estudiante enviar una corrección con el mismo código.
5. El revisor vuelve a iniciar la revisión de la versión subsanada y registra la decisión.

Las transiciones implementadas son `enviada → en_revision → aprobada` y `en_revision → observada → subsanada → en_revision`. Cada cambio se registra en el historial. El dominio rechaza transiciones no permitidas.

## 6. Datos y documentos

`Solicitud` relaciona titular, trámite, motivo, estado y código. `EventoSolicitud` conserva actor, estado, fecha y observación. `AdjuntoSolicitud` relaciona cada versión con el evento, el nombre, la clave de almacenamiento, la huella SHA-256 y el análisis opcional.

El PDF admite hasta 5 MB. Trámites comprueba su extensión y estructura básica. Los archivos se guardan en un volumen privado local y se entregan después de comprobar los permisos. El código de seguimiento por sí solo no concede acceso.

Para constancia de estudios, la API exige el PDF en el envío y en la subsanación. El navegador y Django validan la plantilla editable, el límite de 15 páginas y determinados títulos de otros trámites. Esta comprobación reconoce los campos editables de la plantilla de RUTA. Un PDF escaneado o sin esos campos requiere revisión adicional.

### Emisión y comprobación de la constancia

Desde la migración `0004_constancia_emitida`, aprobar una nueva solicitud de constancia genera el PDF de prueba con ReportLab dentro de la misma transacción. Se conserva el estado aprobado. `ConstanciaEmitida` guarda una copia binaria única en PostgreSQL, su fecha, un identificador aleatorio independiente y la huella SHA-256. Las aprobaciones anteriores no se convierten automáticamente. El PDF acredita la aprobación de prueba, sin validez universitaria.

Para el QR, define `RUTA_PUBLIC_URL` con la dirección HTTPS del frontend antes de emitir. Compose usa por defecto `http://localhost:15173`, válido únicamente en el mismo equipo. La dirección queda fijada en el documento. El QR abre `/?verificar=<token>`. El navegador consulta la fecha y la huella, calcula SHA-256 del archivo elegido localmente y compara ambas huellas. Una copia modificada o reexportada puede diferir aunque se vea igual. La comparación no sustituye una firma digital.

### Portal y matrícula

La ficha académica contiene nombres, código, carrera, semestre y entre una y veinte asignaturas. La oficina gestiona estos datos con permisos específicos. La constancia de matrícula usa la ficha registrada al enviar o subsanar. Cada evento conserva la versión presentada. La aprobación suma los créditos y genera un PDF horizontal de hasta diez cursos por página. El estudiante consulta la ficha sin adjuntos desde su perfil. Al solicitar o subsanar una constancia debe adjuntar el comprobante en PDF. La emisión tras aprobación funciona sin consultar a Groq.

### Tarifas y revisión de comprobantes

El catálogo guarda tarifa, plazo en días hábiles, código y requisitos editables por personal autorizado. Los requisitos visibles orientan al usuario. Las reglas obligatorias de archivo, perfil y créditos se validan en el servidor. La [investigación institucional](TRAMITES_UNAMBA_E_IA.md) identifica las fuentes por trámite. Las ediciones del catálogo local no actualizan el TUPA ni el corpus de Asistencia.

El navegador consulta `POST /api/comparar-pago/` al seleccionar el PDF. Django usa pypdf y patrones de texto para buscar importe, concepto, código, fecha y referencia, con número de página. La lectura muestra solo los últimos cuatro caracteres de la operación. Se comparan importes decimales y códigos sin ceros iniciales. En convalidación, el importe esperado es la tarifa multiplicada por los créditos declarados. El servidor repite la lectura al presentar el archivo y guarda el resultado asociado al adjunto. Una diferencia requiere revisión de Caja y no justifica cobrar de nuevo.

La consulta previa funciona sin Groq. La revisión con IA busca evidencia del trámite elegido y permite al revisor contrastar las citas con el PDF. Una coincidencia de importe no demuestra autenticidad, titularidad ni abono bancario. Los documentos sin texto extraíble requieren revisión humana.

El portal consulta los últimos 50 eventos relevantes por rol cada 30 segundos mientras la página esté visible y al recuperar el foco. La lectura se registra por cuenta. Las notificaciones son internas. El estudiante ve las versiones de sus adjuntos y las constancias disponibles en Mis documentos. El personal autorizado puede pausar nuevas solicitudes y editar requisitos informativos. Las reglas documentales se aplican en el servidor.

## 7. Asistencia con IA

El estudiante puede activar sugerencias mientras escribe o solicitar manualmente la revisión del PDF. El revisor puede analizar un documento guardado. La aplicación informa que el texto se envía a Groq cuando se utiliza esta función.

Asistencia extrae texto de las páginas y los seis campos conocidos de la plantilla con pypdf. Al usar Groq se incluye ese contenido en la consulta. El modelo recibe los datos como contenido del documento y se le solicitan hallazgos según el trámite seleccionado. Se comprueba que las citas devueltas aparezcan en el texto. Un recibo firmado vincula el resultado con el trámite y la huella del archivo. Trámites verifica el recibo antes de guardarlo con la versión correspondiente.

Si el análisis del último adjunto marca requisitos ausentes o de otro trámite, el revisor puede insertar un borrador editable construido con frases locales a partir de esos hallazgos. La acción requiere confirmación. Los resultados son orientativos y la decisión corresponde al revisor. Los PDF sin texto extraíble se derivan a revisión manual. La evaluación de clasificación y sus 20 casos están en [resultados de IA](evaluacion_ia/RESULTADOS_CLASIFICACION.md).

## 8. Interfaces principales

| Ruta | Uso |
| --- | --- |
| `/api/portal/` | Resumen y notificaciones por rol. POST registra la lectura individual o del conjunto visible. |
| `GET /api/perfil/` | Ficha del estudiante autenticado. |
| `/api/revision/estudiantes/` | Consulta y edición con permisos de revisión y cambio de perfil académico. |
| `/api/revision/catalogo/` | Configuración de tipos disponibles con permisos de revisión y cambio de trámite. |
| `GET /api/constancias/<codigo>/` | PDF emitido, restringido al titular o revisor. |
| `GET /api/verificar/<token>/` | Fecha y huella públicas del registro sin información del titular. |
| `GET /api/salud/` | Estado del servicio Trámites. |
| `/api/sesion/` y `/api/revision/sesion/` | Sesiones de estudiante y revisor. |
| `/api/catalogo/` | Consulta de trámites habilitados. |
| `/api/solicitudes/` | Listado propio y envío del estudiante. |
| `/api/solicitudes/<codigo>/subsanar/` | Envío de una corrección. |
| `/api/revision/solicitudes/` | Bandeja de revisión. |
| `/api/revision/solicitudes/<codigo>/` | Consulta y acciones sobre un expediente. |
| `/api/revision/solicitudes/<codigo>/adjuntos/<adjunto>/analizar/` | Solicitud de análisis del documento guardado. |
| `/asistencia/clasificar`, `/asistencia/orientar`, `/asistencia/analizar` | Operaciones opcionales de Asistencia a través del proxy. |

Las operaciones de escritura usan sesión y protección CSRF según la ruta. Las descargas se restringen al titular o al revisor autorizado. Los ejemplos y pasos de ejecución se encuentran en la [guía del proyecto](README.md).

## 9. Ejecución local y configuración

Desde la raíz del proyecto, configurar `.env` a partir de `.env.example` y ejecutar `docker compose up --build -d`. La web usa el puerto predeterminado 15173, Trámites el 8000, Asistencia el 8001 y PostgreSQL el 15432 en el equipo. Los volúmenes de Compose conservan la base y los PDF.

Las claves se configuran en el entorno. Para Groq se requiere su clave y el proveedor configurado. La firma de análisis requiere `RUTA_ANALISIS_SECRET` compartido por Trámites y Asistencia. Las instrucciones completas están en [arranque local](README.md#arranque-con-docker-compose).

## 10. Verificación y pendientes

El [DEVLOG](DEVLOG.md) registra pruebas locales de permisos, transiciones, adjuntos, análisis y recorrido por navegador. La ejecución registrada más reciente incluye 19 pruebas de Trámites y catálogo y 16 de Asistencia. Los resultados son evidencia de esas ejecuciones.

El despliegue público mediante Cloudflare Pages, Render y Supabase está documentado como previsto. AWS y CloudWatch corresponden a la entrega del curso y quedan pendientes según la decisión del equipo. La rúbrica original debe cotejarse para confirmar el formato y los apartados exigidos del documento técnico.

## 11. Especificación técnica de IA

### 11.1 Proveedor, modelo y configuración

| Parámetro | Valor observado en el código |
| --- | --- |
| Proveedor de inferencia | GroqCloud mediante HTTPS |
| Modelo predeterminado | `openai/gpt-oss-20b`, configurable mediante `GROQ_MODELO` |
| Tipo de modelo | GPT-OSS 20B de OpenAI, distribuido con pesos abiertos y ejecutado por Groq |
| Entrada y salida | Texto y respuesta estructurada JSON |
| Temperatura | 0 en clasificación y análisis documental |
| Razonamiento | `low` para modelos cuyo nombre empieza por `openai/gpt-oss-` |
| Salida máxima solicitada | 1.024 tokens para clasificación y 2.048 para análisis |
| Tiempo máximo de la llamada al proveedor | 15 segundos para clasificación y 25 segundos para análisis |
| Transporte Trámites → Asistencia | HTTP con espera máxima de 28 segundos para análisis del revisor |

El valor efectivo de `GROQ_MODELO` puede sustituir al predeterminado. La clave reside en `GROQ_API_KEY`. Estas variables se consultan al iniciar Asistencia. Groq describe el modelo y sus capacidades en la [ficha oficial](https://console.groq.com/docs/model/openai/gpt-oss-20b).

### 11.2 Funciones y tratamiento

| Función | Entrada | Tratamiento | Resultado |
| --- | --- | --- | --- |
| Clasificación | Descripción de hasta 500 caracteres y catálogo de 1 a 20 trámites | Groq recibe descripción, nombres y frases de orientación. El servidor valida que la clave devuelta pertenezca al catálogo | Sugerencia, solicitud de aclaración o fuera del catálogo |
| Orientación | Trámite y pregunta | Consulta de fichas locales verificadas | Respuesta y fuente, o indicación de que no hay evidencia |
| Revisión documental | Trámite y PDF | pypdf extrae texto. Groq busca el comprobante y, en estudios y convalidación, también la solicitud. El servidor verifica sus citas | Solicitud y comprobante encontrados, no identificados o posible documento de otro trámite |
| Campos de la plantilla | PDF seleccionable en el navegador | PDF.js lee los campos editables reconocidos y aplica validaciones de formato | Lista local de campos vacíos o con formato incorrecto |

La orientación basada en fichas y la validación local de campos no requieren una llamada al modelo. Con sugerencias en vivo habilitadas, el frontend espera 850 ms después de la última modificación antes de clasificar. Una nueva escritura cancela la consulta anterior en el navegador, aunque una petición ya recibida por el proveedor puede haber consumido recursos.

La revisión documental acepta hasta 5 MB, 15 páginas y 24.000 caracteres extraídos. Un PDF cifrado se rechaza para análisis. Un PDF sin texto extraíble pasa a revisión manual. El análisis no comprueba autenticidad documental ni acredita un pago.

### 11.3 Evidencia, firma y persistencia

La respuesta del modelo debe contener exactamente los requisitos previstos para el trámite. En matrícula se busca solo el comprobante. Para marcar una cita como encontrada o asociada a otro trámite, el servidor comprueba que exista en el texto extraído. El código también identifica algunos títulos explícitos de otros trámites. El recibo incorpora trámite, huella SHA-256, fecha y hallazgos, y usa HMAC con `RUTA_ANALISIS_SECRET`. Trámites valida firma, archivo, trámite y vigencia de 24 horas al asociarlo al expediente.

Al cambiar el documento o el trámite se necesita un análisis correspondiente a esa versión. La aprobación y la observación requieren la acción de un revisor autorizado.

### 11.4 Evaluación disponible

El 1 de diciembre se evaluaron 20 descripciones ficticias sobre un catálogo de tres trámites de prueba. Groq obtuvo 20/20 y las reglas 12/20. Las medianas HTTP fueron 875,9 ms y 2,2 ms, respectivamente, con entornos de ejecución diferentes. Ese conjunto evalúa clasificación y no establece una tasa de exactitud general para la revisión documental. [Resultados y casos](evaluacion_ia/RESULTADOS_CLASIFICACION.md).

## 12. Consumo y costos

**Consulta de precios y límites** 7 de diciembre de 2026. Los precios, cuotas y condiciones pueden variar. La consola de cada cuenta es la referencia para su consumo y facturación efectivos.

### 12.1 Groq

La ficha de Groq para `openai/gpt-oss-20b` publica las siguientes tarifas por cada millón de tokens para su servicio tarifado. El plan, la elegibilidad y las cuotas aplicables deben verificarse en la organización de Groq del equipo.

| Concepto | Tarifa publicada |
| --- | ---: |
| Tokens de entrada | US$ 0,075 por millón |
| Entrada servida desde caché | US$ 0,037 por millón |
| Tokens de salida | US$ 0,30 por millón |

[Ficha del modelo y tarifas](https://console.groq.com/docs/model/openai/gpt-oss-20b).

El costo estimado sin caché se calcula así:

```text
costo en USD = tokens de entrada / 1.000.000 × 0,075
             + tokens de salida / 1.000.000 × 0,30
```

| Escenario ilustrativo | Entrada | Salida | Cálculo estimado |
| --- | ---: | ---: | ---: |
| Una clasificación hipotética | 1.000 tokens | 200 tokens | US$ 0,000135 |
| 1.000 clasificaciones de ese tamaño | 1.000.000 tokens | 200.000 tokens | US$ 0,135 |
| Un análisis hipotético | 5.000 tokens | 500 tokens | US$ 0,000525 |
| 1.000 análisis de ese tamaño | 5.000.000 tokens | 500.000 tokens | US$ 0,525 |

Los tamaños anteriores son supuestos para explicar el cálculo. El máximo configurado de salida es un límite por petición, no la cantidad que necesariamente se consume. El prompt, catálogo, texto extraído, respuesta y posibles tokens de razonamiento influyen en el consumo. Esta estimación no incluye impuestos, infraestructura ni descuentos.

RUTA actualmente no almacena el campo de uso de tokens de las respuestas de Groq. Por tanto, no hay una medición de tokens por operación ni un gasto real verificable en el repositorio. El equipo puede consultar el consumo y facturación en la consola de Groq y comparar la cantidad de solicitudes por modelo. La página de límites identifica RPM, RPD, TPM y TPD y señala que los valores exactos dependen de la organización. Ante un límite, el proveedor puede devolver HTTP 429. [Límites de Groq](https://console.groq.com/docs/rate-limits).

### 12.2 Infraestructura local y demo pública prevista

| Recurso | Estado y consumo relevante |
| --- | --- |
| Docker local | Corre en el equipo del equipo. Consume CPU, memoria, disco y electricidad locales. No hay un costo de nube asociado a esos contenedores por sí mismos. |
| Cloudflare Pages | Previsto para frontend y funciones de proxy. Las peticiones a Pages Functions cuentan contra la cuota de Workers Free. La documentación indica 100.000 solicitudes diarias compartidas con Workers Free. [Precios de Pages Functions](https://developers.cloudflare.com/pages/functions/pricing/) |
| Render Free | Previsto para dos servicios independientes. El espacio de trabajo dispone de 750 horas mensuales gratuitas compartidas. Se suspende por inactividad tras 15 minutos y el siguiente arranque puede tardar alrededor de un minuto. El sistema de archivos es efímero. [Límites de Render Free](https://render.com/docs/free) |
| Supabase | Previsto para PostgreSQL y almacenamiento privado. El importe depende del plan, capacidad, transferencia y consumo de la organización. Consultar los valores y el uso antes de desplegar. [Facturación de Supabase](https://supabase.com/docs/guides/platform/billing-on-supabase) |
| AWS y CloudWatch | Pendientes para el curso. No existe consumo de RUTA medido en AWS dentro de este repositorio. |

Si ambos servicios de Render estuvieran activos 24 horas durante 30 días, sumarían aproximadamente 1.440 horas de instancia, frente a 750 horas gratuitas compartidas. El consumo real depende del tiempo activo de cada servicio y de otros servicios del mismo espacio. El despliegue público aún debe probarse.

### 12.3 Seguimiento propuesto del consumo

Para una medición reproducible, registrar durante una prueba la fecha, el modelo, el tipo de operación, el número de solicitudes, los tokens de entrada y salida, los errores y el costo mostrado por el proveedor. Usar identificadores técnicos y datos ficticios, sin guardar claves ni texto de documentos en las métricas. Esta instrumentación queda pendiente de implementación.
