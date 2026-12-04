---
id: DOC-KPI-QUALITY
title: "Backlog KPI, automatizaciones y reorganización"
description: "Backlog de KPIs de calidad, automatizaciones de control y reorganización propuesta de la suite E2E (P1)."
type: explanation
subtype: general
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-18-E2E-SUITE-BACKLOG-9OF10, DOC-EPICS-1, DOC-EPICS-2, DOC-EXECUTION-GATES]
tags: [explanation, general, e2e-backlog]
---

## Índice

- [12. Backlog específico de KPI](#12-backlog-específico-de-kpi)
- [13. Automatizaciones de control de calidad de los tests](#13-automatizaciones-de-control-de-calidad-de-los-tests)
  - [E2E-LINT-001: linter AST específico](#e2e-lint-001-linter-ast-específico)
  - [E2E-LINT-002: validar nombres y trazabilidad](#e2e-lint-002-validar-nombres-y-trazabilidad)
- [14. Reorganización propuesta de la suite](#14-reorganización-propuesta-de-la-suite)

## 12. Backlog específico de KPI

**KPI01-001: corregir MTTR**

- Definir inicio y fin del MTTR.
- No incluir esperas del propio test.
- Polling del documento.
- Comparar con timestamps del sistema.
- Reducir tolerancia de 60 s.
- Objetivo: 9,0.

**KPI02-DASH-001: dashboard determinista**

- No sobrescribir dashboards compartidos.
- Usar namespace o carpeta temporal.
- Fallar si el dashboard no existe.
- Verificar paneles y consultas.
- Verificar autenticación real.
- Limpiar dashboard temporal.
- Objetivo: 9,0.

**KPI02-PERC-001: percentiles estadísticamente útiles**

- Usar al menos 30 muestras.
- No mezclar runs si faltan muestras.
- Mantener población homogénea.
- El cross-check con analytics debe ser obligatorio.
- Publicar método de percentil usado.
- Objetivo: 9,2.

**KPI03-001: inyectar violaciones de KPI**

- Crear escenario saludable.
- Crear escenario de warning.
- Crear escenario crítico.
- Verificar alerta, severidad y mensaje.
- Verificar recuperación.
- Objetivo: 9,0.

**KPI04-PERC-001: alinear SLA y asserts**

- Elegir 120/180 o 300/1800.
- Un resultado `p50_ok=False` debe fallar.
- Permitir percentiles empatados con `<=`.
- Eliminar suite-llama-test.
- Objetivo: 9,0.

**KPI04-SVC-001: medir éxito por servicio correctamente**

- Generar tráfico propio.
- Filtrar por run.
- Definir tratamiento de cero llamadas.
- Llamar al guardado del reporte.
- Corregir cabeceras KPI.
- Objetivo: 9,0.

**KPI05-NODE-001: parametrizar timings**

- Eliminar URL hardcodeada.
- Alinear comentario y umbral.
- Exigir duración positiva para nodos ejecutados.
- Descubrir nodos críticos mediante contrato.
- Objetivo: 9,1.

**KPI05-SVC-001: controlar denominadores pequeños**

- Definir muestra mínima.
- No asumir `success=True` si falta el campo.
- Filtrar por run.
- Eliminar suite-llama-test.
- Reportar intervalo o número de observaciones.
- Objetivo: 9,0.

**KPI06-COH-001: coherencia de datos real**

- Compartir fixture por clase donde corresponda.
- Sustituir comparación OR-substring por normalización.
- Comparar timestamps.
- Verificar continuidad temporal.
- Diferenciar campos equivalentes con vocabularios distintos.
- Objetivo: 9,2.

**KPI06-HEALTH-001: funcionar en entorno limpio**

- Generar historia controlada.
- Parametrizar índices y URLs.
- Normalizar timestamps.
- Mantener job real de Cortex.
- Separar salud actual e histórico de éxito.
- Objetivo: 9,2.


## 13. Automatizaciones de control de calidad de los tests

### E2E-LINT-001: linter AST específico

Prioridad: P1
Tamaño: L

Debe detectar:

- `except AssertionError`.
- `except Exception: pass`.
- Funciones `test_*` que llaman a `test_*`.
- `count >= 0`.
- `sleep()` no autorizado.
- `max(caseId)`.
- IDs fijos.
- `verify=False`.
- `return True` dentro de un `except`.
- URLs hardcodeadas.
- Índices hardcodeados.
- `EXECUTING` dentro de estados de éxito.
- Asserts sobre variables locales sin lectura del sistema.
- `pytest.skip` dentro de rutas críticas.

Criterios de aceptación:

- Se ejecuta en CI.
- Tiene una línea base temporal.
- El código nuevo no puede incrementar infracciones.
- P0 termina con cero infracciones críticas.

**Estado (2026-11-06): EN CURSO, implementado como ratchet.**
`scripts/quality/e2e_oracle_audit.py` detecta 13 categorías
(vacuous_bound, permissive_status, tautology, swallowed_assert,
isinstance_only, none_and_type_only, executing_success, arbitrary_sleep,
test_calls_test, max_id_select, except_pass, return_true_except, fixed_id,
verify_false, hardcoded_url). Baseline: `tests/e2e/oracle_baseline.json`
(**19 fingerprints** tras la limpieza 2026-11-08; regenerar con
`--baseline … --write-baseline`; ejecución canónica `make e2e-lint`).
Guardián: `tests/integration/test_e2e_lint.py` 3/3 — falla ante hallazgos
nuevos, exige regenerar baseline si >25 % stale (demostrado en vivo: la
limpieza de 11 findings disparó el gate hasta regenerar), verificado por
mutación (sonda con 4 anti-patrones → 4 hallazgos nuevos detectados).
Cobertura actual de la lista: falta aún "índices hardcodeados",
"asserts sobre variables locales sin lectura" y "pytest.skip en ruta
crítica". Inventario vivo: 19 hallazgos en 8 ficheros, todos
`except_pass` justificados (TC-28 peor score 1,0/4 — best-effort waits
legítimos tras la mejora del oráculo de auth).

### E2E-LINT-002: validar nombres y trazabilidad

- El nombre del fichero coincide con TC.
- Los IDs generados usan el mismo TC.
- El encabezado del reporte coincide.
- El marcador corresponde a la categoría.
- No existen duplicidades ambiguas como dos TC-14 sin sufijo oficial.
- El catálogo oficial identifica cada fichero de forma única.


## 14. Reorganización propuesta de la suite

```text
tests/e2e/
  contracts/
    alert_contracts.py
    execution_contracts.py
    http_contracts.py
    integration_contracts.py
  fixtures/
    alerts/
    observables/
    stix/
    large_payloads/
  infrastructure/
    base.py
    polling.py
    resources.py
    evidence.py
    cleanup.py
    correlation.py
    fault_injection.py
  functional/
    test_tc00_workflows.py
    ...
  integrations/
    test_tc10_tenzir.py
    ...
  resilience/
    test_tc18_fault_injection.py
    test_tc30_offline.py
  security/
    test_tc19_webhook_security.py
    test_tc20_zero_trust.py
    test_tc23_privacy.py
  performance/
    test_tc04_performance.py
    test_tc26_extreme_load.py
  ui/
    test_tc28_ui.py
  kpi/
    test_kpi01_mttr.py
    ...
  static/
  configuration/
```