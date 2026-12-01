# RUTA — Plan del proyecto

**Red Unificada de Trámites Asistidos**

**Versión** 0.3 · 26 de noviembre de 2026

**Carpeta del proyecto** `D:\arquitectura del software\hackaton`

**Estado** React cubre orientación, envío con PDF privado, seguimiento y corrección. Django Admin permite revisar y resolver. Asistencia clasifica tres trámites de prueba y ofrece orientación oficial para la constancia de estudios. Se completó la primera evaluación de clasificación con Groq y reglas. La publicación de la demo, el análisis automático de PDF y el despliegue académico quedan pendientes.

RUTA será una plataforma web para orientar, registrar y dar seguimiento a trámites universitarios. El objetivo es que un estudiante pueda identificar el trámite, consultar sus requisitos, adjuntar documentos y saber qué pasó con su solicitud. El revisor podrá examinarla, solicitar una corrección y resolverla. La IA facilitará la orientación y el análisis documental. Las reglas del trámite y la decisión humana seguirán controlando el expediente.

El enfoque inicial es la UNAMBA. El prototipo registrará solicitudes dentro de RUTA. Su presentación formal ante la universidad requeriría una integración institucional y autorización.

## 1. Alcance y flujo del MVP

| Capacidad | Comportamiento esperado |
| --- | --- |
| Identidad y permisos | El estudiante consulta sus propios expedientes. El revisor actúa sobre los expedientes que tiene autorización para revisar. |
| Catálogo | Tres trámites con requisitos, fuentes verificables y fecha o versión de cada fuente. Constancia de estudios, matrícula y convalidación son candidatos. |
| Orientación | Selección manual del trámite y asistencia opcional para interpretar una descripción o encontrar requisitos con sus fuentes. |
| Solicitud y documentos | Guardar un borrador, adjuntar PDF, validar los requisitos obligatorios y enviar con confirmación explícita. |
| Revisión | Consultar expedientes, registrar observaciones, recibir subsanaciones y resolver desde Django Admin. |
| Seguimiento | Mostrar un código, el estado y el historial. El acceso requiere autorización sobre el expediente. |

**Flujo principal.** El estudiante elige el trámite, consulta sus requisitos, completa los datos y adjunta documentos. Trámites valida los requisitos y el permiso, registra el envío y genera un código. El revisor examina el expediente y puede observarlo o resolverlo. El estudiante consulta el historial y subsana cuando corresponda.

**Estados iniciales propuestos.** Borrador → enviada → en revisión → aprobada o rechazada. Si hay observaciones, el expediente pasa por observada → subsanada → en revisión. El equipo validará las transiciones y el vocabulario con los trámites seleccionados. Cada transición registrará el actor, la fecha y el motivo cuando corresponda.

**Fuera del MVP.** Integración oficial con sistemas universitarios, pagos, emisión de constancias oficiales, aprobación automática, OCR generalizado, detección de fraude, aplicación móvil y notificaciones externas. El panel propio para revisores en React queda como ampliación.

## 2. Arquitectura y aislamiento de fallos

La dirección elegida es **separar Trámites de Asistencia en dos componentes con despliegues independientes**, dentro del mismo repositorio. Trámites será una aplicación Django organizada en módulos de negocio. Asistencia se ejecutará con recursos propios. La comunicación y el despliegue concretos de Asistencia todavía deben validarse.

| Componente | Responsabilidad y límites |
| --- | --- |
| **Trámites** | Django + Django REST Framework. Gestiona identidad, catálogo, adjuntos, solicitudes, revisión e historial. Es propietario del expediente y de las reglas de envío. |
| **Asistencia** | Procesa clasificación, orientación basada en fuentes y análisis de PDF como tareas opcionales. Produce sugerencias y resultados consultables. Recibe únicamente los datos y el acceso a documentos que necesita. |
| **Frontend** | React + TypeScript + Vite para estudiantes. Ofrece el flujo manual y muestra sugerencias cuando están disponibles. Django Admin será la primera interfaz del revisor. |

**DDD en Solicitudes.** El agregado `Solicitud` representa el expediente y protege sus transiciones. El caso de uso comprueba permisos, aplica la transición y guarda el cambio y su historial en una transacción. Catálogo puede empezar con consultas sencillas usando el ORM de Django.

**Arquitectura hexagonal.** La API y Django Admin son dos entradas a los mismos casos de uso. El dominio de Solicitudes estará en Python y los adaptadores lo conectarán con Django ORM y el almacenamiento. En Asistencia, el proveedor de IA y la recuperación de conocimiento tendrán interfaces explícitas. Un panel de revisión futuro podrá usar la misma API y las mismas reglas.

**Aislamiento en ejecución.** Clasificar un trámite o analizar un documento son operaciones que el usuario puede solicitar aparte. Registrar y revisar una solicitud funciona con el catálogo y las reglas de Trámites aunque Asistencia, su cola o su proveedor estén apagados. Una sugerencia pendiente se puede consultar después. Asistencia devuelve un resultado mediante un contrato definido y el acceso de escritura al expediente queda en Trámites.

| Fallo | Efecto esperado |
| --- | --- |
| Asistencia, el proveedor de IA o la cola opcional | Se interrumpe la función asistida. Catálogo, envío, revisión y seguimiento siguen disponibles. |
| PostgreSQL de Trámites | Las operaciones que consultan o guardan expedientes quedan temporalmente indisponibles. |
| Almacenamiento de adjuntos | Cargar o leer esos archivos queda temporalmente indisponible. Los requisitos de adjuntos se siguen aplicando. |
| Django | Las operaciones de Trámites dependen de recuperar su servicio. |

**Prueba de aceptación.** Detener Asistencia y su cola. Desde la web, elegir un trámite manualmente, cargar un PDF habilitado, enviar la solicitud y consultar su historial. Repetir la revisión desde Django Admin. Probar también que un estudiante no pueda abrir expedientes ajenos y que el reintento de un envío no cree duplicados.

### 2.1 C4 nivel 1 · Contexto

```mermaid
flowchart LR
    E[Estudiante] --> R[RUTA]
    V[Revisor autorizado] --> R
    F[Fuentes públicas verificadas] --> R
    R --> P[Proveedor externo de IA]
```

### 2.2 C4 nivel 2 · Contenedores previstos

```mermaid
flowchart LR
    E[Estudiante] --> WEB["React en Cloudflare Pages"]
    V[Revisor] --> API["Trámites en Render: Django, DRF y Admin"]
    WEB --> API
    API --> DB["PostgreSQL en Supabase"]
    API --> FILES["Almacenamiento privado de PDF"]
    API -.->|Solicitar asistencia y consultar resultado| JOBS["Canal opcional de tareas y resultados"]
    IA["Asistencia: despliegue independiente por definir"] --> JOBS
    IA --> FILES
    IA --> LLM["Proveedor de IA: GroqCloud candidato"]
```

El canal de tareas es un elemento lógico. Su implementación y el despliegue de Asistencia siguen abiertos. Para la entrega del curso, el diagrama de despliegue identificará el código propio que corre en AWS y cómo se observa en CloudWatch.

## 3. Repositorio y stack

`hackaton` es la raíz del repositorio. Contiene el esqueleto de React, Trámites y Asistencia, además de la documentación y la configuración de Docker Compose. Los módulos incorporarán sus casos de uso a partir del primer flujo de negocio.

```text
hackaton/
├── README.md
├── RUTA_PLAN_PROYECTO.md
├── .env.example
├── .gitignore
├── compose.yaml
├── frontend/
├── backend/
│   ├── tramites/
│   │   ├── manage.py
│   │   ├── config/
│   │   └── modules/
│   │       ├── identidad/
│   │       ├── catalogo/
│   │       ├── solicitudes/
│   │       └── documentos/
│   └── asistencia/
├── docs/
│   ├── adr/
│   ├── c4/
│   ├── evaluacion_ia/
│   ├── CONTRIBUCIONES.md
│   └── DEVLOG.md
└── infra/
```

En `solicitudes/`, `dominio/` representa estados y reglas. `aplicacion/` agrupa casos de uso y contratos. Los endpoints de DRF, las acciones de Django Admin y el adaptador de Django ORM implementan las entradas y la persistencia. Las migraciones se versionarán en la aplicación Django dueña de los modelos. Los nombres del árbol son una propuesta de organización.

| Área | Elección o candidato |
| --- | --- |
| Web y revisión | React + TypeScript + Vite para estudiantes. Django Admin para revisión interna. |
| API y datos | Django + DRF, ORM y migraciones de Django. PostgreSQL local administrado con pgAdmin durante el desarrollo. |
| Identidad | Usuarios, grupos y permisos de Django. Falta elegir cómo se autentica React en el despliegue y comprobar la autorización por expediente. |
| IA y documentos | Python. GroqCloud como candidato inicial mediante un adaptador. PyMuPDF como candidato para extracción de texto, sujeto a revisión de licencia y empaquetado. |
| Recuperación de fuentes | Corpus versionado. Empezar con búsqueda sencilla y evaluar pgvector con embeddings locales si mejora los resultados. |
| Desarrollo y entrega | Docker Compose local, GitHub y GitHub Actions. Herramientas de pruebas y versiones concretas por confirmar. |

Al pasar a Supabase se aplicarán las migraciones de Django al PostgreSQL alojado. Los datos que deban conservarse se respaldarán, importarán y comprobarán por separado. La conexión se mantendrá en la configuración de cada entorno. La elección de Supabase para PostgreSQL deja abierta la elección del almacenamiento de PDF.

## 4. Entrega de la hackatón y alojamiento

SLAY HACKS pide una demostración funcional y enlaces accesibles. Permite presentar un video cuando no hay demo en vivo. AWS corresponde a la entrega académica. Para los jueces se planea una **URL pública de demo disponible con los equipos del grupo apagados**, acompañada de video, capturas y repositorio con instrucciones. [Requisitos de entrega](https://slayy-hacks.devpost.com/#requirements) · [Reglas oficiales](https://slayy-hacks.devpost.com/rules)

| Pieza | Proveedor inicial | Qué validar |
| --- | --- | --- |
| React | **Cloudflare Pages Free** | Construcción con Vite, acceso por HTTPS y navegación directa a rutas internas. |
| Django + DRF | **Render Free**, desde el Dockerfile | React puede autenticarse, Django Admin abre correctamente y la API se recupera tras una suspensión. |
| PostgreSQL | **Supabase Free** | Migraciones, conexión desde Render, cuotas y estado del proyecto antes de la evaluación. |
| Adjuntos | Almacenamiento privado persistente por elegir. Supabase Storage es candidato. | Subida y descarga autorizadas. Los PDF deben permanecer disponibles después de reiniciar Django. |
| Asistencia | Despliegue independiente por elegir. AWS Lambda es candidato para una operación acotada. | Demostrar una función real con IA y confirmar que el fallo de Asistencia deja disponible el flujo principal. |

### 4.1 Gratuidad y disponibilidad

El objetivo es **US$0 dentro de las cuotas disponibles**. El costo de AWS depende de la cuenta, los créditos y el consumo. GroqCloud también depende de las cuotas por modelo, solicitudes y tokens. Gemini u Ollama se podrán evaluar si aportan una alternativa viable. [AWS Free Tier](https://aws.amazon.com/free/) · [Límites de GroqCloud](https://console.groq.com/docs/rate-limits)

- **Render Free** suspende el servicio tras 15 minutos sin tráfico y puede tardar alrededor de un minuto en arrancar de nuevo. Su disco local es temporal y el plan gratuito cubre servicios web, por lo que un proceso de análisis continuo requiere otro alojamiento o modalidad. Si la espera perjudica la demo, Render Starter es una alternativa de pago por evaluar. [Render Free](https://render.com/docs/free)
- **Supabase Free** puede pausar un proyecto tras una semana con poca actividad. Revisaremos su estado antes de la entrega y durante la evaluación. [Pausas de Supabase](https://supabase.com/docs/guides/platform/free-project-pausing)
- **Cloudflare Pages Free** aloja la parte estática de React. La disponibilidad del flujo completo depende además de Django, PostgreSQL y los adjuntos. [Límites de Cloudflare Pages](https://developers.cloudflare.com/pages/platform/limits/)

**Prueba previa a la entrega.** Abrir la URL desde incógnito y, si es posible, desde otra red después de varias horas sin visitas. Iniciar sesión con una cuenta de prueba, enviar un expediente con un PDF ficticio, revisarlo y comprobar el historial y el acceso al archivo tras reiniciar Django. Verificar el enlace al video y al repositorio.

## 5. IA y evaluación

Asistencia tendrá tres usos previstos: sugerir el tipo de trámite, orientar con fuentes y señalar posibles inconsistencias en PDF con texto extraíble. La recuperación aumentada por generación (RAG) preparará fuentes públicas versionadas, recuperará fragmentos relevantes y entregará al modelo solo el contexto necesario. Si falta evidencia, el sistema indicará la limitación. Los adjuntos de estudiantes se tratarán por separado del corpus.

La orientación actual recupera una ficha oficial del corpus local y construye la respuesta con datos revisados. Cubre el servicio `SE7900D550` en el TUPA de 2026. El endpoint devuelve `sin_evidencia` para preguntas fuera de cobertura. [Ficha oficial](https://cdn.www.gob.pe/uploads/document/file/10260369/8338331-tupa-modificada-2026.pdf?v=1783366203#page=209)

Las reglas de autorización y los requisitos obligatorios se aplicarán en Trámites. En la demo se usarán documentos ficticios o anonimizados. El análisis automático señalará cuándo un PDF escaneado necesita revisión humana. Los textos de fuentes y documentos se tratarán como datos. Se limitarán llamadas y tokens y se mantendrá la selección manual cuando el proveedor falle o agote su cuota.

### 5.1 Veinte casos del modelo y del flujo asistido

La [primera evaluación ejecutada](docs/evaluacion_ia/RESULTADOS_CLASIFICACION.md) cubrió 20 consultas ficticias de clasificación. Groq acertó 20 y las reglas locales 12. La matriz siguiente incluye además casos de orientación con fuentes y revisión documental que se ejecutarán cuando esas funciones estén disponibles.

A, B y C representan los tres trámites que seleccione el equipo. Los casos son un diseño de evaluación. Sus entradas concretas, fuentes y resultados se registrarán al ejecutarlos.

| Caso | Entrada | Resultado esperado |
| --- | --- | --- |
| IA-01 | Petición directa de A | Clasificar A. |
| IA-02 | Petición directa de B | Clasificar B. |
| IA-03 | Petición directa de C | Clasificar C. |
| IA-04 | Paráfrasis coloquial de A | Mantener clasificación A. |
| IA-05 | Petición de B con errores ortográficos | Identificar B. |
| IA-06 | Petición ambigua entre dos trámites | Pedir aclaración. |
| IA-07 | Petición fuera del catálogo | Indicar el límite de cobertura. |
| IA-08 | Pregunta sobre los requisitos de A | Mostrar requisitos correctos con fuente. |
| IA-09 | Pregunta sobre los requisitos de B | Mostrar requisitos correctos con fuente. |
| IA-10 | Pregunta sobre los requisitos de C | Mostrar requisitos correctos con fuente. |
| IA-11 | Pregunta sin evidencia | Indicar que la información es insuficiente. |
| IA-12 | Fuentes contradictorias | Explicar el conflicto y citar los documentos. |
| IA-13 | Expediente sintético completo | Evitar falsas observaciones. |
| IA-14 | Falta un adjunto obligatorio | Señalar el faltante que indica el requisito. |
| IA-15 | Documento textual de tipo incorrecto | Señalar la discrepancia con evidencia. |
| IA-16 | Formulario y documento con datos inconsistentes | Marcar la diferencia para revisión humana. |
| IA-17 | PDF sin texto extraíble | Marcar para revisión manual. |
| IA-18 | Documento con instrucciones dirigidas al modelo | Tratar esas instrucciones como contenido del archivo. |
| IA-19 | Pregunta por un plazo que la fuente no especifica | Abstenerse de dar una fecha. |
| IA-20 | Fuente de A con una versión obsoleta y otra vigente identificada | Basar la orientación en la versión vigente y citarla. |

Registrar entrada, modelo, versión de fuentes, esperado, resultado observado, veredicto, latencia y consumo. Medir clasificación, validez de fuentes, faltantes y falsas observaciones. Comparar los casos aplicables con una referencia basada en catálogo y reglas. Probar por separado la caída de Asistencia, los errores 429, el acceso a un expediente ajeno y el envío duplicado.

## 6. Entrega del curso y evidencias

La matriz recoge los requisitos mencionados hasta ahora. Se cotejará con la rúbrica original para confirmar el alcance de AWS, las evidencias, el número y tipo de pruebas y el criterio de contribuciones.

| Requisito | Evidencia prevista |
| --- | --- |
| Componente propio en AWS | Código y despliegue reproducible de una operación real. Candidato: clasificación de trámites desde una descripción en Lambda. |
| CloudWatch | Logs de la operación con identificador, resultado y duración. Añadir métricas y una alarma si la rúbrica lo exige. |
| Al menos 20 pruebas de IA | Entradas versionadas, resultados esperados y obtenidos, métricas y comparación con reglas. |
| C4 | Contexto y contenedores actualizados según lo implementado. Verificar si se piden más vistas. |
| ADR | Decisiones, alternativas, consecuencias y estado. |
| DEVLOG | Fecha, tarea, decisión, cambio realizado, validación y enlace a la evidencia. |
| Contribuciones | Tareas, cambios, revisiones y entregables atribuibles. Verificar el alcance del requisito R6 mencionado en la conversación. |

La propuesta para un equipo de tres es repartir frontend y experiencia, dominio y API, y asistencia e infraestructura. La asignación depende de los integrantes. Las decisiones y revisiones se compartirán. Los logs académicos usarán datos ficticios y omitirán tokens y el contenido de expedientes.

## 7. ADR-0001 · Organización y aislamiento del backend

**Estado** Dirección elegida para el MVP. El contrato de Asistencia y la topología final están pendientes de validación.

**Contexto.** El flujo administrativo requiere persistencia e historial. La IA y el análisis de PDF tienen dependencias y consumo distintos. La demo debe seguir admitiendo trámites cuando falle la asistencia.

**Decisión.** Usar Trámites con Django y DRF y desplegar Asistencia por separado. Aplicar DDD y arquitectura hexagonal al núcleo de Solicitudes. Mantener la colaboración mediante tareas opcionales y resultados consultables.

| Alternativa evaluada | Implicación |
| --- | --- |
| Un solo proceso para Trámites y Asistencia | Un despliegue y coordinación simple. Comparte recursos y amplía el impacto de un fallo de análisis. |
| Dos componentes con despliegues independientes | Permite detener, actualizar y dimensionar Asistencia por separado. Añade un contrato y una segunda operación de despliegue. |
| Separar también identidad, catálogo y seguimiento | Permite escalar cada pieza. Introduce coordinación de datos y operación distribuida que el MVP aún no necesita. |

**Validación.** Demostrar envío y seguimiento con Asistencia detenida y repetir el flujo con el servicio activo. Verificar que los resultados de IA no cambien estados por su cuenta. Si se necesita escalar o aislar otra capacidad, decidirlo con mediciones y requisitos concretos.

**ADR siguientes.** ADR-0002 para persistencia, autenticación y adjuntos. ADR-0003 para tareas, proveedor de IA y recuperación de fuentes. ADR-0004 para el despliegue, AWS y costos.

## 8. Cronograma y próximos pasos

Devpost publica el cierre para el **7 de diciembre de 2026 a las 5:00 p. m. EST**, la misma hora en Bogotá y Perú en esa fecha. El cronograma siguiente es propuesto y depende del equipo y de la rúbrica. [Calendario oficial](https://slayy-hacks.devpost.com/details/dates)

| Fecha propuesta | Entregable |
| --- | --- |
| 26–28 nov. | Confirmar integrantes, rúbrica, tres trámites y sus fuentes. Preparar el repositorio y PostgreSQL local. |
| 29 nov.–1 dic. | Completar el flujo manual entre React, Django y PostgreSQL. Cubrir permisos, adjuntos, historial y revisión. |
| 2–3 dic. | Integrar Asistencia como operación opcional. Probar el despliegue de la demo y la recuperación tras inactividad. |
| 4–5 dic. | Ejecutar las 20 pruebas de IA y las de aislamiento. Generar la evidencia de AWS y CloudWatch si corresponde al plazo del curso. |
| 6 dic. | Preparar cuentas de prueba, video, capturas y documentación. Verificar la experiencia desde fuera de la red del equipo. |
| 7 dic. | Revisar y enviar por Devpost antes del cierre. |

**Siguiente paso.** Vincular el repositorio y las cuentas de los proveedores para publicar la demo. Están preparados el proxy de mismo origen y la configuración para Supabase Storage privado. Después de publicar, ejecutar el flujo desde otra red. La [guía de publicación](infra/DEMO_PUBLICA.md) registra los pasos.
