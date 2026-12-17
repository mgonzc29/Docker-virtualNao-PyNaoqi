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
