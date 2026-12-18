#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Evalua las metricas del ejemplo 6 y aplica los umbrales configurados.

Devuelve 0 si todo es normal o solo hay warnings, 1 si hay un error critico
de rendimiento y 2 si hay un error funcional o de configuracion.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone

PAYLOADS = ("small", "medium", "large")
LABELS = {
    "latency_mean_ms": "latencia media",
    "latency_p95_ms": "latencia P95",
    "jitter_ms": "jitter",
}


class EvaluationError(Exception):
    pass


def load_json(path, description):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as exc:
        raise EvaluationError(
            "No se pudo leer %s (%s): %s" % (description, path, exc))


def load_thresholds(path):
    data = load_json(path, "el fichero de umbrales")
    raw = data.get("thresholds") if isinstance(data, dict) else None
    if not isinstance(raw, dict) or not raw:
        raise EvaluationError("No hay umbrales definidos en 'thresholds'")

    thresholds = {}
    for metric, spec in raw.items():
        if metric not in LABELS or not isinstance(spec, dict):
            raise EvaluationError("Umbral invalido para %s" % metric)
        warning = spec.get("warning")
        critical = spec.get("critical")
        if (isinstance(warning, bool) or not isinstance(warning, (int, float))
                or isinstance(critical, bool)
                or not isinstance(critical, (int, float))
                or warning < 0 or critical < 0 or warning > critical):
            raise EvaluationError("Umbral invalido para %s" % metric)
        thresholds[metric] = {
            "warning": float(warning),
            "critical": float(critical),
        }
    return thresholds


def load_metrics(path, thresholds):
    data = load_json(path, "el fichero de metricas")
    results = data.get("results") if isinstance(data, dict) else None
    if not isinstance(results, list) or len(results) != len(PAYLOADS):
        raise EvaluationError("Se esperaban %d resultados" % len(PAYLOADS))

    by_payload = {}
    for row in results:
        payload = row.get("payload") if isinstance(row, dict) else None
        if payload not in PAYLOADS or payload in by_payload:
            raise EvaluationError("Payload invalido o duplicado: %s" % payload)
        by_payload[payload] = row

    for payload in PAYLOADS:
        if payload not in by_payload:
            raise EvaluationError("Falta el payload %s" % payload)
        row = by_payload[payload]
        samples = row.get("samples_valid")
        if (isinstance(samples, bool) or not isinstance(samples, (int, float))
                or samples <= 0):
            raise EvaluationError(
                "El payload %s no tiene muestras validas" % payload)
        for metric in thresholds:
            value = row.get(metric)
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or value < 0):
                raise EvaluationError(
                    "La metrica %s de %s no es valida" % (metric, payload))
    return by_payload


def read_log(path, description):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError as exc:
        raise EvaluationError(
            "No se pudo leer %s (%s): %s" % (description, path, exc))


def validate_logs(pub_path, sub_path):
    pub_log = read_log(pub_path, "el log del publicador")
    sub_log = read_log(sub_path, "el log del suscriptor")

    required = []
    for payload in PAYLOADS:
        required.append(("publicador",
                         "[PUBLISHED] example/payload/%s" % payload, pub_log))
        required.append(("suscriptor",
                         "[SUSCRIBED] example/payload/%s" % payload, sub_log))
    required.append(("suscriptor",
                     "Conectado a ALMemory en 127.0.0.1:9559", sub_log))

    missing = ["%s: %s" % (source, token)
               for source, token, text in required if token not in text]
    if missing:
        raise EvaluationError(
            "Faltan evidencias en los logs: %s" % "; ".join(missing))


def annotation(severity, title, message):
    safe = (str(message).replace("%", "%25")
            .replace("\r", "%0D").replace("\n", "%0A"))
    print("::%s title=%s::%s" % (severity, title, safe))
    sys.stdout.flush()


def evaluate(by_payload, thresholds):
    evaluations = []
    for payload in PAYLOADS:
        for metric, spec in thresholds.items():
            value = float(by_payload[payload][metric])
            label = LABELS[metric]
            if value > spec["critical"]:
                severity, state = "error", "FAIL"
                detail = "supera el umbral critico (%.3f ms)" % spec["critical"]
            elif value > spec["warning"]:
                severity, state = "warning", "WARN"
                detail = ("supera el umbral de advertencia (%.3f ms) pero no "
                          "el critico (%.3f ms)" % (
                              spec["warning"], spec["critical"]))
            else:
                severity, state = "notice", "PASS"
                detail = "dentro de limites (warning %.3f ms, critico %.3f ms)" % (
                    spec["warning"], spec["critical"])

            message = "%s: %s = %.3f ms %s." % (
                payload, label, value, detail)
            annotation(
                severity, "NAOqi ejemplo 06 - %s - %s" % (payload, metric),
                message)
            evaluations.append({
                "payload": payload,
                "metric": metric,
                "metric_label": label,
                "value": value,
                "warning": spec["warning"],
                "critical": spec["critical"],
                "severity": severity,
                "state": state,
                "message": message,
            })
    return evaluations


def payload_state(evaluations, payload):
    states = [item["state"] for item in evaluations
              if item["payload"] == payload]
    if "FAIL" in states:
        return "FAIL"
    if "WARN" in states:
        return "WARN"
    return "PASS"


def build_summary(functional, performance, by_payload, evaluations,
                  thresholds, error=None):
    lines = [
        "# NAOqi Performance Report - Example 06",
        "",
        "- Functional tests: %s" % functional,
        "- Performance tests: %s" % performance,
        "",
    ]
    if error:
        lines.extend(["**Error funcional:** %s" % error, ""])

    if evaluations:
        lines.extend([
            "| Payload | Latencia media | P95 | Jitter | Estado |",
            "|---|---:|---:|---:|---|",
        ])
        for payload in PAYLOADS:
            row = by_payload[payload]
            lines.append("| %s | %.3f ms | %.3f ms | %.3f ms | %s |" % (
                payload, row["latency_mean_ms"], row["latency_p95_ms"],
                row["jitter_ms"], payload_state(evaluations, payload)))

        lines.extend([
            "",
            "## Umbrales",
            "",
            "| Metrica | Warning | Critico |",
            "|---|---:|---:|",
        ])
        for metric, spec in thresholds.items():
            lines.append("| %s | %.3f ms | %.3f ms |" % (
                LABELS[metric], spec["warning"], spec["critical"]))
        lines.extend([
            "",
            "Criterio: normal si el valor es menor o igual que warning; "
            "warning si lo supera sin superar critical; error si supera "
            "critical.",
            "",
            "## Avisos",
            "",
        ])
        for item in evaluations:
            lines.append("- **%s - %s:** %s" % (
                item["severity"].upper(), item["payload"], item["message"]))
        lines.append("")
    return "\n".join(lines)


def append_step_summary(summary):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(summary)
            if not summary.endswith("\n"):
                f.write("\n")
    except OSError as exc:
        print("WARN: no se pudo escribir GITHUB_STEP_SUMMARY: %s" % exc,
              file=sys.stderr)


def save_report(output_dir, functional, performance, exit_code, thresholds,
                evaluations, error):
    os.makedirs(output_dir, exist_ok=True)
    document = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "functional_status": functional,
        "performance_status": performance,
        "exit_code": exit_code,
        "error": error,
        "thresholds": thresholds,
        "results": evaluations,
    }
    path = os.path.join(output_dir, "performance_report.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(document, f, indent=2, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    print("[EVALUATION] %s" % path)


def main():
    parser = argparse.ArgumentParser(
        description="Evalua las metricas del ejemplo 6 de NAOqi")
    parser.add_argument(
        "--metrics", default="naoqi_pySketch/work/payload_metrics.json")
    parser.add_argument(
        "--thresholds", default="config/thresholds-example-06.json")
    parser.add_argument("--pub-log", default=None)
    parser.add_argument("--sub-log", default=None)
    parser.add_argument("--output-dir", default="artifacts")
    args = parser.parse_args()

    try:
        thresholds = load_thresholds(args.thresholds)
        if args.pub_log or args.sub_log:
            if not (args.pub_log and args.sub_log):
                raise EvaluationError(
                    "Debe indicar --pub-log y --sub-log a la vez")
            validate_logs(args.pub_log, args.sub_log)
        by_payload = load_metrics(args.metrics, thresholds)
    except EvaluationError as exc:
        message = "Error funcional: %s" % exc
        annotation("error", "NAOqi ejemplo 06 - error funcional", message)
        summary = build_summary(
            "FAILED", "NOT EVALUATED", {}, [], None, error=str(exc))
        print(summary)
        append_step_summary(summary)
        try:
            save_report(args.output_dir, "FAILED", "NOT EVALUATED", 2,
                        None, [], str(exc))
        except OSError as write_exc:
            print("ERROR: no se pudo guardar el informe: %s" % write_exc,
                  file=sys.stderr)
        return 2

    evaluations = evaluate(by_payload, thresholds)
    if any(item["severity"] == "error" for item in evaluations):
        performance, exit_code = "FAILED", 1
    elif any(item["severity"] == "warning" for item in evaluations):
        performance, exit_code = "PASSED WITH WARNINGS", 0
    else:
        performance, exit_code = "PASSED", 0

    summary = build_summary(
        "PASSED", performance, by_payload, evaluations, thresholds)
    print(summary)
    append_step_summary(summary)
    try:
        save_report(args.output_dir, "PASSED", performance, exit_code,
                    thresholds, evaluations, None)
    except OSError as exc:
        print("ERROR: no se pudo guardar el informe: %s" % exc,
              file=sys.stderr)
        return 2
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
