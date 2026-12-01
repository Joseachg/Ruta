# Evaluación de IA

La evaluación de clasificación compara Groq y las reglas locales con el mismo catálogo ficticio. Los [20 casos y sus respuestas esperadas](casos_clasificacion.json) se fijaron antes de ejecutar la comparación.

- [Informe de resultados](RESULTADOS_CLASIFICACION.md).
- [Respuestas, códigos HTTP y tiempos por caso](resultados_clasificacion.json).
- [Programa de evaluación](evaluar_clasificacion.py).

Para reproducirla, levanta Asistencia en Docker con el proveedor Groq y ejecuta desde la raíz:

```powershell
py -3.13 docs/evaluacion_ia/evaluar_clasificacion.py --modelo openai/gpt-oss-20b --salida docs/evaluacion_ia/repeticion
```

Usa en `--modelo` el modelo configurado en Asistencia. El programa hace 20 llamadas reales, separadas por cinco segundos, y ejecuta las reglas en un servidor local temporal. `--salida` permite conservar el informe anterior. Las consultas del conjunto son ficticias y el programa se conecta al endpoint local, por lo que no necesita leer la clave.

La orientación con fuentes y el análisis de PDF siguen el [plan de RUTA](../../RUTA_PLAN_PROYECTO.md) y tendrán sus propios casos cuando estén disponibles.
