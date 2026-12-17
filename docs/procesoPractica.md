# Proceso de instrumentación del ejemplo 6

## Qué había antes

El script `naoqi_pySketch/work/pubsub_payload.py` publicaba mensajes de tres
tamaños (`small`, `medium` y `large`) en `ALMemory`. El suscriptor solo medía
el tiempo entre llegadas consecutivas de mensajes, no la latencia real desde
el envío hasta la recepción, y no guardaba ningún resultado en fichero.

## Qué se ha cambiado

Se ha modificado `naoqi_pySketch/work/pubsub_payload.py` manteniendo su
estructura sencilla original:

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

## Dónde se guardan las métricas

Por defecto, los ficheros se escriben en el mismo directorio que el script
(`/app` dentro del contenedor, que es el directorio `work` montado desde el
host). Se puede cambiar con la variable de entorno:

- `NAOQI_PAYLOAD_OUTPUT_DIR`: carpeta donde se guardan el JSON y el CSV.

## Limitaciones

- El suscriptor consulta `ALMemory` cada 20 ms, así que la latencia medida
  incluye el retardo de detección del polling (hasta unos 20 ms adicionales,
  más el ruido de planificación).
- Se asume que los relojes del publicador y del suscriptor están sincronizados.
  En el entorno Docker con `--network host` ambos comparten el reloj del
  anfitrión.
- El formato del payload incluye contador y marca temporal como texto, por lo
  que el tamaño real de los mensajes pequeños es algo mayor que el tamaño
  objetivo indicado.
