#!/usr/bin/env python2.7
# -*- coding: utf-8 -*-
"""
Ejemplo 6 de Publish/Subscribe: latencia y jitter con diferentes tamanos de
payload (paquete) en ALMemory.

Se usan tres claves independientes en ALMemory, una por tamano de paquete:
  - example/payload/small
  - example/payload/medium
  - example/payload/large

El publicador escribe un string que incluye un contador y la hora de emision
(en microsegundos). El suscriptor lee ese valor, calcula la latencia real
(tiempo de recepcion - tiempo de emision), el P95 y el jitter (desviacion
estandar muestral de las latencias) para cada tamano de payload.

Al terminar, guarda las metricas en payload_metrics.json y
payload_metrics.csv en el directorio indicado por NAOQI_PAYLOAD_OUTPUT_DIR
(por defecto, el directorio del script).

NOTA: ALMemory en NAOqi 2.1 trunca enteros a 32 bits, por lo que la marca
temporal viaja como texto dentro del payload.

NOTA: el suscriptor usa polling cada 20 ms, por lo que la latencia incluye
el retardo de deteccion (hasta ~20 ms) y ruido de planificacion.

Ejecutar suscriptor:
    docker run -d --name pubsub_payload_sub --network host \
        -v $(pwd)/naoqi_pySketch/work:/app \
        -e PYTHONPATH=/app:/naoqi/pynaoqi-python2.7-2.1.4.13-linux64 \
        pynaoqi:test python2.7 /app/pubsub_payload.py sub

Ejecutar publicador:
    docker run --rm --network host \
        -v $(pwd)/naoqi_pySketch/work:/app \
        -e PYTHONPATH=/app:/naoqi/pynaoqi-python2.7-2.1.4.13-linux64 \
        pynaoqi:test python2.7 /app/pubsub_payload.py pub
"""
import os
import sys
import time
import json
import csv
import signal
import math

try:
    from naoqi import ALProxy
except ImportError as e:
    print("ERROR: no se pudo importar naoqi: %s" % e)
    print("Ejecuta este script dentro del contenedor pynaoqi:test.")
    sys.exit(1)

NAO_IP = "127.0.0.1"
NAO_PORT = 9559

# Claves por tamano de payload
KEY_SMALL = "example/payload/small"
KEY_MEDIUM = "example/payload/medium"
KEY_LARGE = "example/payload/large"

# Tamano aproximado de cada payload (en bytes de relleno)
PAD_SMALL = 10
PAD_MEDIUM = 100
PAD_LARGE = 1000

INTERVAL = 1.0    # segundos entre publicaciones de cada clave
SAMPLES = 10      # numero de muestras por clave
IDLE_TIMEOUT = 30.0  # segundos sin actividad antes de que el suscriptor pare
OUTPUT_DIR = os.environ.get(
    "NAOQI_PAYLOAD_OUTPUT_DIR",
    os.path.dirname(os.path.abspath(__file__)))

PAYLOADS = [
    (KEY_SMALL, PAD_SMALL, "pequeno"),
    (KEY_MEDIUM, PAD_MEDIUM, "mediano"),
    (KEY_LARGE, PAD_LARGE, "grande"),
]

running = [True]


def stop(signum, frame):
    running[0] = False


signal.signal(signal.SIGINT, stop)
signal.signal(signal.SIGTERM, stop)


def now_us():
    """Devuelve el tiempo actual en microsegundos."""
    return int(time.time() * 1e6)


def mean(values):
    if not values:
        return 0.0
    return sum(values) / float(len(values))


def std_dev(values):
    """Desviacion estandar muestral (jitter)."""
    n = len(values)
    if n < 2:
        return 0.0
    m = mean(values)
    var = sum((v - m) ** 2 for v in values) / float(n - 1)
    return math.sqrt(var)


def percentile(values, p):
    """Percentil por interpolacion lineal sobre valores ordenados."""
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    pos = (len(ordered) - 1) * (p / 100.0)
    lower = int(math.floor(pos))
    upper = int(math.ceil(pos))
    if lower == upper:
        return ordered[lower]
    frac = pos - lower
    return ordered[lower] * (1.0 - frac) + ordered[upper] * frac


def make_payload(pad_size, counter, sent_us):
    """Construye un string con contador, marca temporal y relleno."""
    base = "payload-%06d-%d-" % (counter, sent_us)
    if len(base) < pad_size:
        base += "x" * (pad_size - len(base))
    return base


def parse_payload(value):
    """Extrae (contador, timestamp_us); devuelve (None, None) si no es valido."""
    try:
        parts = str(value).split("-", 3)
        if len(parts) >= 3 and parts[0] == "payload":
            return int(parts[1]), int(parts[2])
    except (TypeError, ValueError):
        pass
    return None, None


def latency_metrics(latencies_us):
    """Latencia media, P95 y jitter (en ms) a partir de latencias en us."""
    if not latencies_us:
        return None, None, None
    return (
        round(mean(latencies_us) / 1000.0, 3),
        round(percentile(latencies_us, 95) / 1000.0, 3),
        round(std_dev(latencies_us) / 1000.0, 3),
    )


def write_metrics(estado):
    """Guarda las metricas por payload en JSON y CSV."""
    if not os.path.isdir(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    results = []
    for clave, pad, etiqueta in PAYLOADS:
        datos = estado[clave]
        latencies = datos["latencies"]
        avg_ms, p95_ms, jitter_ms = latency_metrics(latencies)
        results.append({
            "payload": clave.split("/")[-1],
            "label": etiqueta,
            "samples": datos["count"],
            "samples_valid": len(latencies),
            "lost": max(0, SAMPLES - datos["count"]),
            "latency_mean_ms": avg_ms,
            "latency_p95_ms": p95_ms,
            "jitter_ms": jitter_ms,
        })

    json_path = os.path.join(OUTPUT_DIR, "payload_metrics.json")
    with open(json_path, "w") as f:
        json.dump({"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                  time.gmtime()),
                   "samples_expected": SAMPLES,
                   "results": results}, f, indent=2, sort_keys=True)
        f.write("\n")
    print("[METRICS] %s" % json_path)

    fields = ["payload", "label", "samples", "samples_valid", "lost",
              "latency_mean_ms", "latency_p95_ms", "jitter_ms"]
    csv_path = os.path.join(OUTPUT_DIR, "payload_metrics.csv")
    with open(csv_path, "wb") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in results:
            writer.writerow(dict((k, "" if row[k] is None else row[k])
                                 for k in fields))
    print("[METRICS] %s" % csv_path)
    sys.stdout.flush()


def run_publisher():
    """Publica en cada clave con un payload de tamano diferente."""
    try:
        memory = ALProxy("ALMemory", NAO_IP, NAO_PORT)
        print("Conectado a ALMemory en %s:%d" % (NAO_IP, NAO_PORT))
    except Exception as e:
        print("ERROR: no se pudo conectar a ALMemory (%s:%d): %s" % (
            NAO_IP, NAO_PORT, e))
        sys.exit(1)

    counters = {KEY_SMALL: 0, KEY_MEDIUM: 0, KEY_LARGE: 0}
    print("Publicando %d muestras por clave (cada %.1f s por clave). "
          "Ctrl+C para salir.\n" % (SAMPLES, INTERVAL))
    sys.stdout.flush()

    try:
        for _ in range(SAMPLES):
            if not running[0]:
                break
            for clave, pad, etiqueta in PAYLOADS:
                counters[clave] += 1
                sent_us = now_us()
                valor = make_payload(pad, counters[clave], sent_us)
                memory.insertData(clave, valor)
                print("[PUBLISHED] %s (tamano=%s, len=%r, muestra %d)" % (
                    clave, etiqueta, len(valor), counters[clave]))
                sys.stdout.flush()
                time.sleep(INTERVAL)
    except KeyboardInterrupt:
        pass
    finally:
        print("\nPublicador de payload detenido.")
        sys.stdout.flush()


def run_subscriber():
    """Suscribe a las tres claves y mide latencia, P95 y jitter por tamano."""
    try:
        memory = ALProxy("ALMemory", NAO_IP, NAO_PORT)
        print("Conectado a ALMemory en %s:%d" % (NAO_IP, NAO_PORT))
    except Exception as e:
        print("ERROR: no se pudo conectar a ALMemory (%s:%d): %s" % (
            NAO_IP, NAO_PORT, e))
        sys.exit(1)

    estado = {}
    for clave, pad, etiqueta in PAYLOADS:
        estado[clave] = {
            "etiqueta": etiqueta,
            "latencies": [],
            "last_value": None,
            "count": 0,
        }

    try:
        for clave, pad, etiqueta in PAYLOADS:
            memory.subscribeToEvent(clave, "pubsub_payload", "on_payload_change")
        print("Suscrito a claves de payload: %s, %s, %s" % (
            KEY_SMALL, KEY_MEDIUM, KEY_LARGE))
    except Exception as e:
        print("WARN: subscribeToEvent fallo (%s), usando polling." % e)

    print("Esperando publicaciones en claves de payload. Ctrl+C para salir.\n")
    sys.stdout.flush()

    last_activity = time.time()
    try:
        while running[0]:
            got_new = False
            for clave, datos in estado.items():
                try:
                    value = memory.getData(clave)
                except Exception:
                    value = None
                if value is not None and value != datos["last_value"]:
                    datos["last_value"] = value
                    arrival_us = now_us()
                    datos["count"] += 1
                    got_new = True

                    counter, sent_us = parse_payload(value)
                    latency_us = None
                    if sent_us is not None and arrival_us >= sent_us:
                        latency_us = arrival_us - sent_us
                        datos["latencies"].append(latency_us)

                    tamano_real = len(str(value))
                    if latency_us is not None:
                        print("[SUSCRIBED] %s (tamano=%s, len=%r, muestra %d, "
                              "latencia=%.3f ms)" % (
                                  clave, datos["etiqueta"], tamano_real,
                                  datos["count"], latency_us / 1000.0))
                    else:
                        print("[SUSCRIBED] %s (tamano=%s, len=%r, muestra %d)" % (
                            clave, datos["etiqueta"], tamano_real,
                            datos["count"]))
                    sys.stdout.flush()

            if got_new:
                last_activity = time.time()

            if all(datos["count"] >= SAMPLES for datos in estado.values()):
                break

            if time.time() - last_activity >= IDLE_TIMEOUT:
                print("WARN: timeout de inactividad alcanzado.")
                break

            time.sleep(0.02)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            for clave in estado:
                memory.unsubscribeToEvent(clave, "pubsub_payload")
        except Exception:
            pass

        print("\n[RESUMEN] Latencia y jitter por tamano de payload:")
        for clave, pad, etiqueta in PAYLOADS:
            datos = estado[clave]
            avg_ms, p95_ms, jitter_ms = latency_metrics(datos["latencies"])
            if datos["latencies"]:
                print("  %s (tamano=%s): %d muestras, latencia_media=%.3f ms, "
                      "p95=%.3f ms, jitter=%.3f ms" % (
                          clave, etiqueta, len(datos["latencies"]),
                          avg_ms, p95_ms, jitter_ms))
            else:
                print("  %s (tamano=%s): sin latencias medidas" % (
                    clave, etiqueta))
        write_metrics(estado)
        print("Suscriptor de payload detenido.")
        sys.stdout.flush()


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("pub", "sub"):
        print("Uso: python2.7 pubsub_payload.py [pub|sub]")
        print("  pub : publica payloads de diferente tamano en ALMemory")
        print("  sub : mide latencia, P95 y jitter por tamano de payload")
        sys.exit(1)

    if sys.argv[1] == "pub":
        run_publisher()
    else:
        run_subscriber()


if __name__ == "__main__":
    main()
