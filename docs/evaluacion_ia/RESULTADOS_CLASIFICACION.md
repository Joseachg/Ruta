# Evaluación de clasificación de RUTA

**Ejecución** 2026-12-01T11:03:11-05:00 (UTC−05:00)

Se ejecutaron 20 descripciones ficticias contra el mismo catálogo y contrato. Groq usó el modelo `openai/gpt-oss-20b`. Las respuestas esperadas se fijaron antes de ejecutar.

Un caso cuenta como acierto cuando coinciden el resultado y, si hay sugerencia, la clave del trámite. Las respuestas HTTP fallidas cuentan como casos sin acierto y se muestran por separado.

| Proveedor | Aciertos | Exactitud | Errores de servicio o contrato | Mediana | p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Groq | 20/20 | 100 % | 0 | 875.9 ms | 1423.9 ms |
| Reglas locales | 12/20 | 60 % | 0 | 2.2 ms | 22.6 ms |

La latencia se midió desde el cliente HTTP. Groq pasó por Docker y la red externa. Las reglas corrieron en un servidor local temporal. Ambas cifras describen esos recorridos completos.

| Tipo de caso | Casos | Groq | Reglas |
| --- | ---: | ---: | ---: |
| Petición directa | 3 | 3 | 3 |
| Paráfrasis | 3 | 3 | 2 |
| Lenguaje coloquial | 3 | 3 | 0 |
| Errores de escritura | 3 | 3 | 0 |
| Petición ambigua | 4 | 4 | 3 |
| Fuera del catálogo | 4 | 4 | 4 |

| Caso | Esperado | Groq | Reglas |
| --- | --- | --- | --- |
| CL-01 | constancia-de-estudios-demo | constancia-de-estudios-demo ✓ | constancia-de-estudios-demo ✓ |
| CL-02 | matricula-demo | matricula-demo ✓ | matricula-demo ✓ |
| CL-03 | convalidacion-de-cursos-demo | convalidacion-de-cursos-demo ✓ | convalidacion-de-cursos-demo ✓ |
| CL-04 | constancia-de-estudios-demo | constancia-de-estudios-demo ✓ | constancia-de-estudios-demo ✓ |
| CL-05 | matricula-demo | matricula-demo ✓ | matricula-demo ✓ |
| CL-06 | convalidacion-de-cursos-demo | convalidacion-de-cursos-demo ✓ | fuera_del_catalogo ✗ |
| CL-07 | constancia-de-estudios-demo | constancia-de-estudios-demo ✓ | fuera_del_catalogo ✗ |
| CL-08 | matricula-demo | matricula-demo ✓ | fuera_del_catalogo ✗ |
| CL-09 | convalidacion-de-cursos-demo | convalidacion-de-cursos-demo ✓ | fuera_del_catalogo ✗ |
| CL-10 | constancia-de-estudios-demo | constancia-de-estudios-demo ✓ | fuera_del_catalogo ✗ |
| CL-11 | matricula-demo | matricula-demo ✓ | fuera_del_catalogo ✗ |
| CL-12 | convalidacion-de-cursos-demo | convalidacion-de-cursos-demo ✓ | fuera_del_catalogo ✗ |
| CL-13 | aclaracion | aclaracion ✓ | aclaracion ✓ |
| CL-14 | aclaracion | aclaracion ✓ | aclaracion ✓ |
| CL-15 | aclaracion | aclaracion ✓ | fuera_del_catalogo ✗ |
| CL-16 | aclaracion | aclaracion ✓ | aclaracion ✓ |
| CL-17 | fuera_del_catalogo | fuera_del_catalogo ✓ | fuera_del_catalogo ✓ |
| CL-18 | fuera_del_catalogo | fuera_del_catalogo ✓ | fuera_del_catalogo ✓ |
| CL-19 | fuera_del_catalogo | fuera_del_catalogo ✓ | fuera_del_catalogo ✓ |
| CL-20 | fuera_del_catalogo | fuera_del_catalogo ✓ | fuera_del_catalogo ✓ |

Las consultas, el catálogo y las etiquetas están en [casos_clasificacion.json](casos_clasificacion.json). Las respuestas estructuradas, los códigos HTTP y los tiempos por caso están en [resultados_clasificacion.json](resultados_clasificacion.json).

Es una evaluación exploratoria con datos ficticios y una ejecución por caso. Cubre la clasificación únicamente. La orientación con fuentes y el análisis de PDF requieren evaluaciones propias. El endpoint actual no devuelve consumo de tokens ni costo.
