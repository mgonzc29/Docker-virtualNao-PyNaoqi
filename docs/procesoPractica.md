# Proceso de la Práctica 6

En este documento se van anotando, en orden, los pasos realizados a lo largo
de la práctica.

## Paso 1 — Revisión del ejemplo 6 original

El script `naoqi_pySketch/work/pubsub_payload.py` publicaba mensajes de tres
tamaños (`small`, `medium` y `large`) en `ALMemory`. El suscriptor solo medía
el tiempo entre llegadas consecutivas de mensajes, no la latencia real desde
el envío hasta la recepción, y no guardaba ningún resultado en fichero.

## Paso 2 — Instrumentación del ejemplo 6

Se ha modificado `naoqi_pySketch/work/pubsub_payload.py` manteniendo su
estructura sencilla original.

### Qué mide ahora

- El publicador incluye en cada mensaje un contador y la hora de emisión en
  microsegundos (como texto, porque `NAOqi 2.1` trunca enteros a 32 bits).
- El suscriptor lee esa marca de tiempo y calcula la latencia real como
  `tiempo de recepción - tiempo de emisión`.
- Para cada tamaño de payload se calculan:
  - Latencia media.
  - Latencia P95 (por interpolación lineal sobre los valores ordenados).
  - Jitter, definido como la desviación estándar muestral de las latencias.
  - Número de muestras recibidas y mensajes perdidos.
- El publicador envía un número fijo de muestras por payload y termina; el
  suscriptor termina cuando ha recibido todas las muestras o tras 30 segundos
  sin actividad.
- Al terminar, el suscriptor guarda las métricas en `payload_metrics.json` y
  `payload_metrics.csv`.

El uso manual se mantiene: el script sigue aceptando `pub` y `sub` y responde
a `Ctrl+C`.

### Dónde se guardan las métricas

Por defecto, los ficheros se escriben en el mismo directorio que el script
(`/app` dentro del contenedor, que es el directorio `work` montado desde el
host). Se puede cambiar con la variable de entorno:

- `NAOQI_PAYLOAD_OUTPUT_DIR`: carpeta donde se guardan el JSON y el CSV.

### Limitaciones

- El suscriptor consulta `ALMemory` cada 20 ms, así que la latencia medida
  incluye el retardo de detección del polling (hasta unos 20 ms adicionales,
  más el ruido de planificación).
- Se asume que los relojes del publicador y del suscriptor están sincronizados.
  En el entorno Docker con `--network host` ambos comparten el reloj del
  anfitrión.
- El formato del payload incluye contador y marca temporal como texto, por lo
  que el tamaño real de los mensajes pequeños es algo mayor que el tamaño
  objetivo indicado.

## Paso 3 — Ejecución automática del ejemplo 6 con GitHub Actions

Se ha creado `.github/workflows/06-pubsub-payload.yml` para ejecutar el
ejemplo 6 automáticamente en GitHub Actions.

El workflow:

- Se puede lanzar manualmente (`workflow_dispatch`) y también se ejecuta en
  `push` y `pull_request` sobre la rama `main`.
- Descarga el repositorio con Git LFS.
- Construye las imágenes `nao:test` y `pynaoqi:test`.
- Arranca el NAO virtual y espera a que el puerto `9559` esté disponible.
- Arranca el suscriptor del ejemplo 6 y espera a que esté preparado.
- Ejecuta el publicador con los tres tamaños de payload.
- Espera a que el suscriptor termine y comprueba que se recibieron mensajes
  de `small`, `medium` y `large`.
- Valida que el JSON de métricas contiene los tres payloads con latencia
  media, P95 y jitter.
- Publica como artefactos los logs, `payload_metrics.json` y
  `payload_metrics.csv`, incluso si algo falla.
- Detiene y elimina los contenedores siempre, también en caso de error.

Los artefactos se descargan desde la ejecución del workflow en GitHub
Actions con el nombre `naoqi-example-06-artifacts`.

Esta versión del workflow todavía **no evalúa umbrales ni genera avisos**:
solo ejecuta el experimento y recoge métricas para poder definirlos después.

## Paso 4 — Umbrales y evaluador de rendimiento

### Métricas reales de partida

La primera ejecución del workflow generó estas métricas:

| Payload | Latencia media | P95 | Jitter | Pérdidas |
|---|---:|---:|---:|---:|
| small | 9.943 ms | 16.880 ms | 5.054 ms | 0 |
| medium | 10.994 ms | 19.269 ms | 6.032 ms | 0 |
| large | 9.193 ms | 15.377 ms | 5.046 ms | 0 |

En esa ejecución, el payload grande no fue más lento que el pequeño. Las
diferencias están dentro de la variabilidad normal, así que los umbrales no
asumen que aumentar el payload implique necesariamente peor rendimiento.

### Fichero de umbrales

Se ha creado `config/thresholds-example-06.json` con estos valores iniciales:

| Métrica | Warning | Crítico |
|---|---:|---:|
| Latencia media | > 20 ms | > 35 ms |
| Latencia P95 | > 30 ms | > 50 ms |
| Jitter | > 10 ms | > 20 ms |

Se aplican a los tres payloads.

Criterio aplicado:

- Normal: valor menor o igual que el umbral de advertencia.
- Warning: valor mayor que el de advertencia y menor o igual que el crítico.
- Error: valor mayor que el crítico.

Los umbrales son provisionales y se pueden ajustar después de varias
ejecuciones para reducir falsos positivos por la variabilidad de GitHub
Actions.

### Evaluador

Se ha creado `scripts/evaluate_example_06.py`. El evaluador:

- Lee las métricas y el fichero de umbrales.
- Si se le pasan los logs del publicador y del suscriptor, comprueba que hay
  conexión a `ALMemory` y que se publicaron y recibieron los tres payloads.
- Comprueba que existen los tres payloads y que las métricas son válidas.
- Distingue un error funcional de un incumplimiento de rendimiento.
- Evalúa cada métrica y payload de forma independiente.
- Genera anotaciones `::notice::`, `::warning::` y `::error::`.
- Escribe un informe Markdown en `GITHUB_STEP_SUMMARY`.
- Guarda un único informe estructurado en `performance_report.json`.
- Devuelve:
  - `0` si todo es normal o solo hay warnings.
  - `1` si hay un error crítico de rendimiento.
  - `2` si hay un error funcional o de configuración.

Ejemplo de ejecución:

```bash
python3 scripts/evaluate_example_06.py \
  --metrics naoqi_pySketch/work/payload_metrics.json \
  --thresholds config/thresholds-example-06.json \
  --output-dir artifacts
```

El evaluador se integra en el workflow en el Paso 5.

## Paso 5 — Integración del evaluador en el workflow

Se ha añadido al workflow `.github/workflows/06-pubsub-payload.yml` el paso
`Evaluar funcionamiento y rendimiento`, que ejecuta:

```bash
python3 scripts/evaluate_example_06.py \
  --metrics naoqi_pySketch/work/payload_metrics.json \
  --thresholds config/thresholds-example-06.json \
  --pub-log /tmp/pub_payload.log \
  --sub-log /tmp/sub_payload.log \
  --output-dir artifacts
```

Cambios realizados:

- El evaluador comprueba ahora también los logs del publicador y del
  suscriptor: conexión a `ALMemory`, publicación y recepción de los tres
  payloads.
- El paso del evaluador se ejecuta con `if: always()`, de modo que también
  genera informe y anotaciones cuando falla la comunicación.
- El evaluador sustituye a la validación separada que había antes con `grep`
  y un script Python dentro del workflow. Ahora es el único punto de
  evaluación funcional y de rendimiento.
- `performance_report.json` se guarda en `artifacts/` y se publica dentro del
  artefacto `naoqi-example-06-artifacts`.
- El informe Markdown se escribe automáticamente en `GITHUB_STEP_SUMMARY`.
- Los artefactos se siguen publicando y los contenedores se siguen limpiando
  con `if: always()`.

Resultado según el evaluador:

- Todo normal: anotaciones `notice`, salida `0`.
- Alguna advertencia: anotaciones `warning`, salida `0`.
- Degradación crítica: anotaciones `error`, salida `1` y workflow fallido.
- Fallo de comunicación o métricas inválidas: anotación `error`, salida `2`,
  estado funcional `FAILED` y workflow fallido.

## Paso 6 — Fixtures sintéticos para validar el evaluador

Se han creado fixtures sintéticos en `tests/example-06/fixtures/` para probar
`scripts/evaluate_example_06.py` sin Docker ni NAO. Estos datos no sustituyen
la ejecución real del experimento; la evidencia real del escenario normal es
la ejecución del workflow principal.

El enunciado permite expresamente usar datos sintéticos para probar el
evaluador, siempre que se identifiquen y no sustituyan la ejecución real.

Casos creados:

| Caso | Qué prueba | Salida | Anotaciones |
|---|---|---:|---|
| `normal` | Todas las métricas dentro de los umbrales | 0 | `notice` |
| `warning` | Una métrica entre warning y crítico | 0 | `warning` |
| `critical` | Una métrica crítica y otra en warning | 1 | `warning` y `error` |
| `exact-threshold` | Valores exactamente iguales a warning y crítico | 0 | `notice` y `warning` |
| `missing-metrics` | Falta un payload en las métricas | 2 | `error` |
| `invalid-metrics` | Una métrica no numérica | 2 | `error` |

Los logs son válidos en todos los casos. Los fallos se provocan únicamente en
las métricas cuando corresponde. La descripción de cada caso está en
`tests/example-06/README.md`.

Verificación local:

```bash
python3 scripts/evaluate_example_06.py \
  --metrics tests/example-06/fixtures/<caso>/payload_metrics.json \
  --thresholds config/thresholds-example-06.json \
  --pub-log tests/example-06/fixtures/<caso>/pub.log \
  --sub-log tests/example-06/fixtures/<caso>/sub.log \
  --output-dir /tmp/example-06-<caso>
```

Resultados obtenidos:

- `normal`: salida `0`, 9 anotaciones `notice`, rendimiento `PASSED`.
- `warning`: salida `0`, 8 `notice` y 1 `warning`, rendimiento `PASSED WITH WARNINGS`.
- `critical`: salida `1`, 7 `notice`, 1 `warning` y 1 `error`, rendimiento `FAILED`.
- `exact-threshold`: salida `0`, 6 `notice` y 3 `warning`, rendimiento `PASSED WITH WARNINGS`.
- `missing-metrics`: salida `2`, 1 `error`, estado funcional `FAILED`.
- `invalid-metrics`: salida `2`, 1 `error`, estado funcional `FAILED`.

## Paso 7 — Workflow de validación sintética

Se ha creado `.github/workflows/06-pubsub-payload-validation.yml` para ejecutar
el evaluador con los fixtures del Paso 6, sin Docker ni NAO.

El workflow:

- Se lanza manualmente con `workflow_dispatch`.
- También se ejecuta en `push` cuando cambian los fixtures, el evaluador, los
  umbrales o el propio workflow.
- Usa una matriz con un job por caso.
- Ejecuta el evaluador con el `payload_metrics.json`, `pub.log` y `sub.log` de
  cada fixture, usando `config/thresholds-example-06.json`.
- Comprueba que el código de salida coincide con el esperado.
- Comprueba que aparecen las anotaciones esperadas.
- Publica el `performance_report.json` de cada caso como artefacto.

Casos que valida:

| Caso | Salida esperada | Anotaciones esperadas |
|---|---:|---|
| `normal` | 0 | `notice` |
| `warning` | 0 | `warning` |
| `critical` | 1 | `warning` y `error` |
| `exact-threshold` | 0 | `notice` y `warning` |
| `missing-metrics` | 2 | `error` |
| `invalid-metrics` | 2 | `error` |

Los casos `critical`, `missing-metrics` e `invalid-metrics` generan anotaciones
`error` esperadas. El job de validación termina en verde si el código de salida
y las anotaciones coinciden con lo esperado.

## Paso 8 — Simulación del fallo de comunicación

Se ha añadido al workflow `.github/workflows/06-pubsub-payload.yml` una entrada
manual llamada `simulate_communication_failure`, de tipo booleano y con valor
`false` por defecto.

El funcionamiento es el siguiente:

- En ejecuciones `push`, `pull_request` o manuales sin marcar la casilla, el
  workflow funciona igual que antes: arranca NAOqi y ejecuta el experimento
  normal.
- Si se lanza manualmente y se marca `simulate_communication_failure` como
  `true`, se muestra un mensaje indicando que se simula el fallo y se omite el
  arranque de NAOqi.
- El suscriptor intenta conectarse igualmente a `127.0.0.1:9559`, pero falla al
  no encontrar NAOqi. El publicador no llega a ejecutarse.
- Como los pasos de artefactos, evaluación y limpieza tienen `if: always()`, se
  siguen ejecutando aunque el workflow falle. El evaluador devuelve el código
  `2` por error funcional y guarda `performance_report.json` en el artefacto.
- La ejecución normal lanzada por el push posterior al cambio terminó
  correctamente, por lo que el comportamiento normal no se ha visto afectado.

La ejecución manual con la simulación activada se utiliza para obtener la
evidencia del escenario obligatorio de fallo de comunicación.


