# Práctica 6 — Integración continua y evaluación del rendimiento de NAOqi

## 1. Contexto

El repositorio [Docker-virtualNao-PyNaoqi](https://github.com/fjrodl/Docker-virtualNao-PyNaoqi) proporciona ejemplos de comunicación mediante el middleware NAOqi en entornos Docker.

En esta práctica se deberá implementar un workflow de GitHub Actions para automatizar el ejemplo 6, relativo al comportamiento temporal de la comunicación con diferentes tamaños de payload. Se utilizarán los workflows existentes como referencia.

El objetivo no es únicamente automatizar la ejecución del experimento, sino construir un mecanismo de supervisión de la calidad del software capaz de detectar degradaciones de rendimiento y comunicar su gravedad al desarrollador.

## 2. Objetivos de aprendizaje

- Comprender la integración continua (CI) en sistemas robóticos distribuidos.
- Diseñar workflows de GitHub Actions basados en contenedores Docker.
- Automatizar pruebas funcionales y de rendimiento de un middleware.
- Extraer e interpretar métricas de latencia y jitter.
- Definir umbrales configurables de aceptación, advertencia y error.
- Implementar notificaciones automáticas al desarrollador y criterios de calidad (*Quality Gates*).
- Diferenciar fallos funcionales de degradaciones de rendimiento.
- Generar informes, artefactos y evidencias reproducibles.

## 3. Enunciado

Realiza un fork del repositorio y analiza los ejemplos y workflows existentes. Implementa un nuevo workflow que automatice el ejemplo 6, tomando como referencia el script `naoqi_pySketch/work/pubsub_payload.py` y comprobando su ubicación y parámetros en la versión del repositorio utilizada.

El workflow deberá almacenarse en `.github/workflows/06-pubsub-payload.yml` y admitir ejecución manual (`workflow_dispatch`) y automática (`push` y `pull_request`).

Se deberán ejecutar las pruebas con los tres tamaños de payload del ejemplo, analizar los resultados y comunicar al desarrollador si el comportamiento es normal, presenta una degradación moderada o resulta inaceptable.

## 4. Requisitos funcionales

| ID | Requisito |
|---|---|
| RF01 | Descargar el repositorio, incluyendo los binarios Git LFS cuando corresponda. |
| RF02 | Construir las imágenes Docker necesarias. |
| RF03 | Arrancar el contenedor NAO virtual. |
| RF04 | Comprobar la disponibilidad del middleware antes de iniciar las pruebas. |
| RF05 | Arrancar el suscriptor y comprobar que está preparado. |
| RF06 | Ejecutar el publicador con los tres tamaños de payload. |
| RF07 | Verificar la recepción de mensajes de los tres tamaños. |
| RF08 | Recuperar las estadísticas generadas. |
| RF09 | Conservar resultados y logs como artefactos, incluso ante fallos. |
| RF10 | Detener y eliminar los contenedores incluso cuando se produzcan errores. |
| RF11 | Extraer automáticamente las métricas de rendimiento. |
| RF12 | Cargar los umbrales desde un fichero de configuración externo. |
| RF13 | Evaluar individualmente cada métrica y tamaño de payload. |
| RF14 | Generar anotaciones `notice`, `warning` y `error`. |
| RF15 | Determinar el estado final del workflow según la gravedad detectada. |
| RF16 | Generar un informe resumen en Markdown mediante `GITHUB_STEP_SUMMARY`. |
| RF17 | Conservar las métricas en CSV o JSON. |
| RF18 | Validar los tres niveles de notificación mediante pruebas controladas. |
| RF19 | Diferenciar errores funcionales de incumplimientos de rendimiento. |

## 5. Flujo de ejecución esperado

```mermaid
flowchart TD
 A[Checkout y Git LFS] --> B[Construir imágenes Docker]
 B --> C[Arrancar NAO virtual]
 C --> D[Comprobar disponibilidad]
 D --> E[Arrancar suscriptor]
 E --> F[Ejecutar publicador con los tres payloads]
 F --> G[Validar comunicación y extraer métricas]
 G --> H[Evaluar umbrales]
 H --> I[Generar notificaciones e informe]
 I --> J[Publicar artefactos]
 J --> K[Limpiar contenedores y finalizar]
```

La publicación de evidencias y la limpieza deberán contemplar también las rutas de error.

## 6. Validación funcional y temporal

No será suficiente con comprobar que los contenedores se ejecutan correctamente. Se deberá verificar la conexión con ALMemory, la recepción de mensajes de los tres tamaños, la generación de estadísticas válidas y la ausencia de errores críticos. Una comprobación funcional obligatoria incumplida deberá provocar el fallo del workflow.

Antes de evaluar el rendimiento, identifica qué magnitudes mide realmente el código. Distingue la latencia extremo a extremo del intervalo entre llegadas de mensajes y define cómo se calcula el jitter. Si el ejemplo no proporciona alguna métrica requerida, instrumenta el código para obtenerla y documenta el método y sus limitaciones. No se debe asumir que aumentar el payload implica necesariamente aumentar la latencia o el jitter.

## 7. Niveles de notificación y Quality Gates

| Nivel | Condición | Anotación | Estado final |
|---|---|---|---|
| INFO | Métricas dentro de límites normales | `::notice::` | Correcto |
| WARNING | Alguna métrica supera el umbral de advertencia, sin superar el crítico | `::warning::` | Correcto con advertencias |
| ERROR | Alguna métrica supera el umbral crítico | `::error::` | Fallido |

Una anotación de error por sí sola no hace fallar un workflow: se deberá garantizar un código de salida distinto de cero cuando corresponda.

Cada mensaje deberá identificar la métrica, el tamaño del payload, el valor observado, el umbral aplicable y la gravedad. Se valorará que incluya una orientación útil para el desarrollador.

La evaluación será independiente para cada métrica y payload. El estado global se determinará por la mayor gravedad detectada. Se deberán conservar todos los avisos, aunque exista un error crítico.

## 8. Definición de umbrales

Los umbrales deberán ser configurables, estar separados de la lógica de evaluación y justificarse experimentalmente. La siguiente tabla contiene valores exclusivamente ilustrativos:

| Métrica | Normal | Advertencia | Crítico |
|---|---:|---:|---:|
| Latencia media | ≤ 10 ms | > 10 y ≤ 25 ms | > 25 ms |
| Latencia P95 | ≤ 20 ms | > 20 y ≤ 50 ms | > 50 ms |
| Jitter | ≤ 5 ms | > 5 y ≤ 15 ms | > 15 ms |
| Pérdida de mensajes (opcional) | 0 % | > 0 y ≤ 2 % | > 2 % |

Estos valores no proceden de mediciones del repositorio y no constituyen requisitos reales de tiempo real. El estudiante deberá establecer sus propios umbrales, como mínimo para latencia y jitter, considerando la variabilidad de los runners de GitHub Actions. Se podrán definir umbrales específicos para cada payload.

```mermaid
flowchart TD
 A[Resultados y umbrales] --> B{Datos válidos y prueba funcional correcta?}
 B -- No --> F[ERROR funcional]
 B -- Sí --> C{Supera umbral crítico?}
 C -- Sí --> G[ERROR de rendimiento]
 C -- No --> D{Supera umbral de advertencia?}
 D -- Sí --> H[WARNING]
 D -- No --> I[INFO]
 F --> J[Publicar informe y finalizar con error]
 G --> J
 H --> K[Publicar informe y finalizar correctamente]
 I --> K
```

## 9. Informe automático al desarrollador

Además de las anotaciones, el workflow deberá generar un informe mediante `GITHUB_STEP_SUMMARY` que incluya el estado funcional, el estado de rendimiento, las métricas por payload, los umbrales y los avisos correspondientes.

Ejemplo de informe con datos simulados y los umbrales ilustrativos anteriores:

### NAOqi Performance Report — Example 06

- Functional tests: PASSED
- Performance tests: FAILED

| Payload | Latencia media | Jitter | Estado |
|---|---:|---:|---|
| Small | 4.2 ms | 1.3 ms | PASS |
| Medium | 14.7 ms | 6.8 ms | WARN |
| Large | 32.4 ms | 18.2 ms | FAIL |

- **INFO — Small:** métricas dentro de los límites aceptables.
- **WARNING — Medium:** latencia y jitter superiores a los umbrales de advertencia.
- **ERROR — Large:** latencia y jitter superiores a los umbrales críticos. Revisar el comportamiento de la comunicación.

## 10. Escenarios de validación obligatorios

| Escenario | Resultado esperado |
|---|---|
| Funcionamiento normal | Ejecución correcta sin advertencias. |
| Degradación moderada | Ejecución correcta con advertencias. |
| Degradación crítica | Ejecución fallida por rendimiento. |
| Fallo de comunicación | Ejecución fallida por error funcional. |

Para reproducir los escenarios se podrán modificar de manera controlada los umbrales, introducir retardos artificiales o utilizar datos sintéticos para probar el evaluador. Los datos sintéticos deberán identificarse expresamente y no sustituirán la ejecución real del experimento. Se comprobarán también los valores exactamente iguales a los umbrales y el tratamiento de métricas ausentes o inválidas.

## 11. Cuestiones de reflexión

1. ¿Qué ventajas proporciona automatizar estas pruebas frente a ejecutarlas manualmente?
2. ¿Qué diferencias se observan entre los tres tamaños de payload?
3. ¿Por qué es importante comprobar la disponibilidad del middleware y del suscriptor?
4. ¿Qué factores afectan a la reproducibilidad de los resultados en GitHub Actions?
5. ¿Cómo detectarías regresiones de rendimiento entre versiones?
6. ¿Por qué una prueba funcional satisfactoria no garantiza que el sistema sea adecuado para una aplicación robótica?
7. ¿Qué diferencia existe entre una advertencia y un error en un pipeline de CI?
8. ¿Cómo has determinado y justificado los umbrales?
9. ¿Es suficiente la latencia media para evaluar el comportamiento temporal? ¿Qué aportan el P95 y el jitter?
10. ¿Cómo reducirías los falsos positivos provocados por la variabilidad de los runners?
11. ¿Debería bloquearse la integración de cambios ante una degradación crítica? ¿Qué configuración adicional del repositorio sería necesaria?
12. ¿Cómo utilizarías los resultados históricos para detectar regresiones?

## 12. Entrega

- URL del fork con la implementación completa.
- Fichero `06-pubsub-payload.yml` y scripts auxiliares.
- Fichero de configuración de umbrales.
- URLs o evidencias de las ejecuciones de los cuatro escenarios obligatorios.
- Informes, logs y artefactos generados, incluyendo métricas en CSV o JSON.
- `README.md` con instrucciones de reproducción, explicación del diseño, definición y justificación de métricas y umbrales, resultados y respuestas a las cuestiones de reflexión.

## 13. Criterios de evaluación

| Criterio | Peso |
|---|---:|
| Diseño y estructura del workflow | 10 % |
| Construcción y gestión de contenedores | 10 % |
| Automatización de las pruebas | 15 % |
| Extracción y tratamiento de métricas | 15 % |
| Definición y justificación de umbrales | 10 % |
| Notificaciones y Quality Gates | 20 % |
| Validación de los diferentes escenarios | 10 % |
| Informes, documentación y reflexión | 10 % |
| **Total** | **100 %** |

## 14. Ampliación voluntaria

Ejecutar el experimento repetidamente, generar un histórico de resultados y producir gráficas comparativas de las métricas por tamaño de payload. Diseñar un mecanismo de detección de regresiones respecto a una línea base, teniendo en cuenta la variabilidad experimental.

## 15. Recursos

- [Repositorio de partida](https://github.com/fjrodl/Docker-virtualNao-PyNaoqi)
- [GitHub Actions: Workflow Commands](https://docs.github.com/es/actions/reference/workflows-and-actions/workflow-commands)
- [Documentación de GitHub Actions](https://docs.github.com/es/actions)

---

**Conceptos clave:** Continuous Integration · Continuous Performance Testing · Quality Gates · Developer Feedback.
