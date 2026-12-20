# Fixtures sintéticos del ejemplo 6

Estos datos son sintéticos y sirven únicamente para probar
`scripts/evaluate_example_06.py` sin Docker ni NAO.

No sustituyen la ejecución real del experimento. La evidencia real del
escenario normal es la ejecución del workflow principal.

## Casos

| Caso | Qué prueba | Salida | Anotaciones |
|---|---|---:|---|
| `normal` | Todas las métricas dentro de los umbrales | 0 | `notice` |
| `warning` | Una métrica entre warning y crítico | 0 | `warning` |
| `critical` | Una métrica crítica y otra en warning | 1 | `warning` y `error` |
| `exact-threshold` | Valores exactamente iguales a warning y crítico | 0 | `notice` y `warning` |
| `missing-metrics` | Falta un payload en las métricas | 2 | `error` |
| `invalid-metrics` | Una métrica no numérica | 2 | `error` |

Los logs son válidos en todos los casos. Los fallos se provocan únicamente
en las métricas cuando corresponde.

## Verificación

```bash
python3 scripts/evaluate_example_06.py \
  --metrics tests/example-06/fixtures/<caso>/payload_metrics.json \
  --thresholds config/thresholds-example-06.json \
  --pub-log tests/example-06/fixtures/<caso>/pub.log \
  --sub-log tests/example-06/fixtures/<caso>/sub.log \
  --output-dir /tmp/example-06-<caso>
```
