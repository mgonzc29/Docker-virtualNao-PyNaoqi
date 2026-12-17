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

## Prompt para crear el workflow del ejemplo 6

```text
Crea el workflow `.github/workflows/06-pubsub-payload.yml` para ejecutar el ejemplo 6 en GitHub Actions, con `workflow_dispatch`, `push` y `pull_request`.

Debe descargar el repo con Git LFS, construir las imágenes, arrancar el NAO virtual, esperar al puerto 9559, arrancar el suscriptor, ejecutar el publicador con los tres payloads, validar la recepción de los tres tamaños, publicar logs y métricas JSON/CSV como artefactos incluso si falla, y limpiar los contenedores siempre.

Documenta este workflow en `docs/procesoPractica.md`. No implementes todavía los umbrales ni el evaluador.
```

