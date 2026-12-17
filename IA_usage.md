# Uso de IA

Prompt utilizado para guiar la instrumentación del ejemplo 6:

```text
Instrumenta el ejemplo 6 (`naoqi_pySketch/work/pubsub_payload.py`) para que mida el rendimiento de forma más completa, manteniendo la estructura y sencillez del script original.

Objetivos:
- Medir latencia real, P95 y jitter para cada tamaño de payload.
- Incluir en cada mensaje un contador y la marca temporal de emisión para calcular la latencia extremo a extremo.
- Guardar las métricas en `payload_metrics.json` y `payload_metrics.csv`.
- Mantener el funcionamiento actual del script (`pub` y `sub`) y que la ejecución termine de forma controlada con un número fijo de muestras.
- Documentar brevemente qué se ha hecho en `docs/procesoPractica.md` de forma sencilla.
- Crear `IA_usage.md` e incluir este mismo prompt completo.

No implementes todavía el workflow de GitHub Actions ni la evaluación de umbrales.
```
