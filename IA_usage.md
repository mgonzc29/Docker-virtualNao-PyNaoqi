# Uso de IA

Se reflejan aquí los promt utilizados para la realización de las diferentes partes de la práctica. Se ha utilizado DeepSeek V4.1 Flash 1214 a través de Opencode, con la siguiente dinámica de trabajo: se conversaba sobre los pasos a dar en la práctica en modo Plan hasta estar conforme y se le pedía que generase un Promt que agrupase las peticiones realizadas. Una vez revisado dicho promt se usaba el modo Plan para aplicar dicho promt.

##Prompt utilizado para guiar la instrumentación del ejemplo 6:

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

## Prompt para crear los umbrales y el evaluador

```text
Crea `config/thresholds-example-06.json` con umbrales de advertencia y crítico para latencia media, P95 y jitter, basados en las métricas reales de la última ejecución.

Crea `scripts/evaluate_example_06.py`, en una versión sencilla y sin overrides por payload, para leer las métricas y los umbrales, validar los datos, evaluar cada métrica y payload, generar anotaciones `notice`, `warning` y `error`, escribir un informe en `GITHUB_STEP_SUMMARY`, guardar un informe en JSON y devolver código de salida 0, 1 o 2 según corresponda.

Documenta este paso en `docs/procesoPractica.md` y añade este prompt a `IA_usage.md`. No integres todavía el evaluador en el workflow.
```

## Prompt para integrar el evaluador en el workflow

```text
Integra el evaluador en el workflow del ejemplo 6 y amplía `scripts/evaluate_example_06.py` para validar también los logs del publicador y del suscriptor.

El evaluador debe comprobar conexión a ALMemory, publicación y recepción de los tres payloads. Añade al workflow un paso `Evaluar funcionamiento y rendimiento` con `if: always()` que use las métricas, los umbrales y ambos logs, guarde `performance_report.json` en `artifacts/` y mantenga la publicación de artefactos y la limpieza de contenedores siempre.

Sustituye la validación separada con `grep` por el evaluador y documenta este paso en `docs/procesoPractica.md`. Añade este prompt a `IA_usage.md`.
```

## Prompt para crear fixtures sintéticos del evaluador

```text
Crea fixtures sintéticos en `tests/example-06/fixtures/` para probar `scripts/evaluate_example_06.py` sin Docker ni NAO. No modifiques el evaluador, los umbrales ni los workflows. No hagas commit.

Cada caso tendrá `payload_metrics.json`, `pub.log` y `sub.log`:
- `normal`: todo bajo los umbrales; salida 0 y `notice`.
- `warning`: una métrica por encima del warning; salida 0 y `warning`.
- `critical`: una métrica por encima del crítico y otra en warning; salida 1, `warning` y `error`.
- `exact-threshold`: valores exactamente iguales a warning y crítico; salida 0, `notice` y `warning`.
- `missing-metrics`: falta un payload; salida 2 y `error`.
- `invalid-metrics`: una métrica con valor no numérico; salida 2 y `error`.

Usa los umbrales de `config/thresholds-example-06.json`. Los logs deben contener `Conectado a ALMemory en 127.0.0.1:9559` y las líneas `[PUBLISHED]` y `[SUSCRIBED]` de `small`, `medium` y `large`. En todos los casos los logs serán válidos; solo fallarán las métricas cuando corresponda.

Crea `tests/example-06/README.md` indicando que son datos sintéticos y que no sustituyen la ejecución real. Verifica cada caso ejecutando el evaluador y documenta el paso en `docs/procesoPractica.md` y añade este promt a `IA_usage.md`.
```

## Prompt para crear el workflow de validación sintética

```text
Crea `.github/workflows/06-pubsub-payload-validation.yml` para probar `scripts/evaluate_example_06.py` con los fixtures de `tests/example-06/fixtures/`, sin Docker ni NAO. No modifiques el evaluador, los umbrales, los fixtures ni el workflow principal. No hagas commit.

El workflow se lanzará con `workflow_dispatch` y en `push` cuando cambien los fixtures, el evaluador o el propio workflow. Usa una matriz con un job por caso:

- `normal`: salida 0 y `notice`.
- `warning`: salida 0 y `warning`.
- `critical`: salida 1, `warning` y `error`.
- `exact-threshold`: salida 0, `notice` y `warning`.
- `missing-metrics`: salida 2 y `error`.
- `invalid-metrics`: salida 2 y `error`.

En cada job, ejecuta el evaluador con el `payload_metrics.json`, `pub.log` y `sub.log` de su fixture, usando `config/thresholds-example-06.json`. Comprueba el código de salida y las anotaciones esperadas. Si no coinciden, falla el job. Publica el `performance_report.json` como artefacto.

Los casos `critical`, `missing-metrics` e `invalid-metrics` mostrarán anotaciones `error` esperadas; el job debe quedar en verde si las comprobaciones pasan.

Documenta el workflow en `docs/procesoPractica.md` y añade este prompt a `IA_usage.md`.
```

## Prompt para simular el fallo de comunicación

```text
Añade al workflow `.github/workflows/06-pubsub-payload.yml` una entrada manual `simulate_communication_failure` de tipo booleano, por defecto `false`.

Cuando esté marcada como `true`, el workflow no debe arrancar NAOqi, debe mostrar un mensaje indicando que se simula el fallo y dejar que el suscriptor intente conectarse y falle. El resto de pasos deben mantenerse: el evaluador, la publicación de artefactos y la limpieza se ejecutan siempre. En ejecuciones `push`, `pull_request` o manuales sin marcar, el workflow debe funcionar igual que antes.

No modifiques el evaluador, los umbrales ni los fixtures.

Documenta este cambio en `docs/procesoPractica.md` y añade este prompt a `IA_usage.md`.
```

También se ha utilizado IA para actualizar `README.md` y `README.es.md` con el diseño, los umbrales, los resultados, las evidencias y las respuestas de reflexión.


