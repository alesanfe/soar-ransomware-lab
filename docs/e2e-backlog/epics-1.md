---
id: DOC-EPICS-1
title: "Épicas E2E — oráculo, correlación, aislamiento, ejecución, tiempo"
description: "Épicas E2E prioritarias P0 (oráculo, correlación, aislamiento, ejecución, tiempo) con impacto estimado 5,6 a 6,8."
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
related: [DOC-18-E2E-SUITE-BACKLOG-9OF10, DOC-EPICS-2, DOC-KPI-QUALITY, DOC-EXECUTION-GATES, DOC-08-EXECUTION-PROFILES, DOC-22-SUBTEST-EVALUATION, DOC-26-E2E-OPS-RUNBOOK, DOC-TROUBLESHOOTING]
tags: [explanation, general, e2e-backlog]
---

## Índice

- [4. Épica E2E-ORACLE: eliminar falsos verdes](#4-épica-e2e-oracle-eliminar-falsos-verdes)
  - [E2E-ORACLE-001: inventariar todos los asserts vacuos](#e2e-oracle-001-inventariar-todos-los-asserts-vacuos)
  - [E2E-ORACLE-002: prohibir soft-fails en invariantes centrales](#e2e-oracle-002-prohibir-soft-fails-en-invariantes-centrales)
  - [E2E-ORACLE-003: crear assertions negativas reutilizables](#e2e-oracle-003-crear-assertions-negativas-reutilizables)
  - [E2E-ORACLE-004: crear assertions semánticas por dominio](#e2e-oracle-004-crear-assertions-semánticas-por-dominio)
  - [E2E-ORACLE-005: mutation testing sobre los propios tests](#e2e-oracle-005-mutation-testing-sobre-los-propios-tests)
- [5. Épica E2E-CORRELATION: selección segura de recursos](#5-épica-e2e-correlation-selección-segura-de-recursos)
  - [E2E-CORR-001: eliminar `max(caseId)` como mecanismo de selección](#e2e-corr-001-eliminar-maxcaseid-como-mecanismo-de-selección)
  - [E2E-CORR-002: estandarizar identificadores únicos](#e2e-corr-002-estandarizar-identificadores-únicos)
  - [E2E-CORR-003: crear un `TestResourceManifest`](#e2e-corr-003-crear-un-testresourcemanifest)
  - [E2E-CORR-004: comprobar propagación de IDs en todos los sistemas](#e2e-corr-004-comprobar-propagación-de-ids-en-todos-los-sistemas)
- [6. Épica E2E-ISOLATION: limpieza e independencia](#6-épica-e2e-isolation-limpieza-e-independencia)
  - [E2E-ISO-001: introducir namespaces por ejecución](#e2e-iso-001-introducir-namespaces-por-ejecución)
  - [E2E-ISO-002: implementar cleanup transaccional](#e2e-iso-002-implementar-cleanup-transaccional)
  - [E2E-ISO-003: snapshots antes y después](#e2e-iso-003-snapshots-antes-y-después)
  - [E2E-ISO-004: garantizar independencia del orden](#e2e-iso-004-garantizar-independencia-del-orden)
- [7. Épica E2E-EXECUTION: eliminar duplicaciones y mejorar la estructura pytest](#7-épica-e2e-execution-eliminar-duplicaciones-y-mejorar-la-estructura-pytest)
  - [E2E-EXEC-001: eliminar el patrón "suite llama a test"](#e2e-exec-001-eliminar-el-patrón-suite-llama-a-test)
  - [E2E-EXEC-002: definir marcadores obligatorios](#e2e-exec-002-definir-marcadores-obligatorios)
  - [E2E-EXEC-003: separar pruebas E2E de linters de configuración](#e2e-exec-003-separar-pruebas-e2e-de-linters-de-configuración)
- [8. Épica E2E-TIME: polling, tiempos y flakiness](#8-épica-e2e-time-polling-tiempos-y-flakiness)
  - [E2E-TIME-001: eliminar sleeps fijos](#e2e-time-001-eliminar-sleeps-fijos)
  - [E2E-TIME-002: establecer timeouts por clase de operación](#e2e-time-002-establecer-timeouts-por-clase-de-operación)
  - [E2E-TIME-003: medir flakiness](#e2e-time-003-medir-flakiness)

## 4. Épica E2E-ORACLE: eliminar falsos verdes

Prioridad global: P0
Impacto estimado: 5,6 → 6,8

Objetivo: garantizar que cada test falle cuando el comportamiento declarado no se cumple.

### E2E-ORACLE-001: inventariar todos los asserts vacuos

Prioridad: P0
Tamaño: M

Buscar:

- `count >= 0`.
- `len(value) >= 0`.
- `isinstance(case, dict)` como única comprobación.
- `status == 200 or status >= 400`.
- `status < 500` donde el contrato debería ser exacto.
- `value == source_value` cuando ambos proceden del mismo objeto local.
- Asserts dentro de un `if` que ya garantiza la condición.
- Asserts sobre payloads que no se han recuperado del sistema.
- Verificaciones que solo comprueban que no hubo excepción.
- `return True` después de capturar cualquier error.
- `assert disconnected` cuando el helper devuelve siempre `True`.

Criterios de aceptación:

- Existe un inventario machine-readable.
- Cada assert sospechoso tiene fichero, línea y categoría.
- Cada uno tiene decisión: corregir, eliminar o justificar.
- No queda ningún `count >= 0`.
- No se valida un payload usando únicamente la copia local.
- CI ejecuta una regla que detecta regresiones.

**Estado (2026-11-06): inventario HECHO + regla CI en marcha.**
Artefacto: `scripts/quality/e2e_oracle_audit.py` →
`reports/test-review/e2e_oracle_audit.{json,md}` (machine-readable,
fichero+línea+categoría+severidad por hallazgo). Inventario vivo:
**377 hallazgos** en 49 ficheros / 1529 asserts — `except_pass` 96,
`verify_false` 86, `swallowed_assert` 62, `hardcoded_url` 55,
`max_id_select` 24, `permissive_status` 16, `test_calls_test` 16,
`arbitrary_sleep` 12, resto <10. Regla CI: `tests/integration/test_e2e_lint.py`
(ratchet sobre baseline, ver §LINT-001). Pendiente: decisión por hallazgo
(corregir/eliminar/justificar) — trabajo de Fase 1/3.

### E2E-ORACLE-002: prohibir soft-fails en invariantes centrales

Prioridad: P0
Tamaño: L

Patrón prohibido:

```python
try:
    assert critical_condition
except AssertionError:
    logger.warning("Condition not met")
```

Patrón permitido:

```python
try:
    diagnostic = collect_optional_diagnostic()
except Exception as exc:
    diagnostic = {"collection_error": str(exc)}
assert critical_condition, format_failure(diagnostic)
```

Criterios de aceptación:

- Los asserts centrales propagan el fallo.
- Los fallos opcionales están etiquetados como diagnóstico.
- Cada test declara qué comprobaciones son obligatorias.
- Los artifacts distinguen `failed`, `warning`, `skipped` y `not_applicable`.
- Un warning nunca convierte una invariante incumplida en PASSED.
- Se corrigen TC-14 traceability, TC-16, TC-23, TC-31 compliance y TC-32 golden thread.

**Estado (2026-11-08, rev. 2): SUBSTANTIAL → 19 hallazgos.** Triaje
completo y **3 clases de defectos corregidas** esta iteración:

1. **Soft-fail real** — TC-02 `test_benign_alert_workflow` aprobaba con
   hasta `n/2` casos fallados (`pytest.fail` solo si `> len/2`); ahora
   cualquier caso fallado hace `pytest.fail`, simétrico a TC-01.
2. **`swallowed_assert` ×2** — TC-04 `test_concurrent_alerts` tenía
   `assert` dentro del `try` del worker thread (el `except Exception`
   los convertía en `ok=False`); reemplazados por `ValueError` tipado —
   el hilo padre sigue fallando vía `assert not failed_submissions` pero
   sin patrón assert-en-try. Score TC-04: 3.0 → 4.0.
3. **Hueco de oráculo de auth** — `_login_shuffle`/`_login_misp` tragaban
   el `wait_for_url` post-login, así un login realmente fallido NO
   marcaba `login_failed` y las páginas capturaban login-walls contando
   como capturadas (riesgo: cobertura inflada >90%). Ahora ambos prueban
   una **ruta protegida** (`/workflows`, `/users/index`) y lanzan
   `AssertionError` si el servidor rebota a login → `login_failed`
   marca el servicio → sus páginas cuentan como fallos. Verificado en
   vivo: `test_all_pages_captured` PASSED 586 s con 27 páginas.
4. **`hardcoded_url` ×9** — el `base` dict de TC-28 duplicaba `_PORTS`;
   ahora deriva de `_ui_url`/`_PORTS` (fuente única, respeta
   `E2E_UI_*_URL`).

Resto justificado con patrón permitido: collect-then-assert
(TC-01/TC-02/TC-18/TC-29 threads → `assert not failed` terminal),
esperas best-effort con oráculo de cobertura posterior (TC-28
`networkidle`/`ready-selector`/spinner-detach solo retrasan el
screenshot), fallback de parseo acotado (TC-KPI-01 TypeError/ValueError
→ ISO parse), cleanup best-effort (TC-KPI-03).
Baseline ratchet 30 → **19 fingerprints** (el gate `baseline_not_stale`
exigió regeneración — comportamiento correcto del ratchet);
`test_e2e_lint` 3/3 verde vía `make e2e-lint`.
Discriminador `failed|warning|skipped|not_applicable` **entregado**
(2026-11-08): `RunContextMixin` deriva `outcome` formal —
`pytest_runtest_makereport` propaga `failed`/`skipped` al artefacto,
`result.json`/TC-summary/assertions lo serializan conservando
`all_passed`+`status` legacy; precedencia verificada (failure > warning,
skipped > failures registrados, all-N/A → `not_applicable`, valores
inválidos rechazados). 16/16 tests `test_e2e_result_outcome` verdes.
Pendiente: validación end-to-end del campo en una corrida E2E real.

### E2E-ORACLE-003: crear assertions negativas reutilizables

Prioridad: P0
Tamaño: M

Helpers:

```text
assert_no_case_created(alert_id)
assert_no_containment_action(execution_id)
assert_no_duplicate_execution(idempotency_key)
assert_secret_not_persisted(secret)
assert_pii_not_present(value)
assert_node_not_executed(node_name)
assert_no_unexpected_side_effects(snapshot)
```

Criterios de aceptación:

- Los tests de rechazo comprueban ausencia de efectos.
- Los tests benignos comprueban ausencia de contención.
- Los tests de seguridad comprueban que el payload no llegó al dominio.
- Las consultas negativas están acotadas por identificador y ventana temporal.
- Existe al menos una prueba unitaria por helper.

**Estado (2026-11-06): HECHO.** `tests/e2e/base/negative_mixin.py` implementa
los 7 helpers + `assert_remains_absent` (ventana acotada de ausencia).
Regla de diseño aplicada: los fallos de consulta **propagan** (una ausencia
no verificable no es ausencia). Cobertura unitaria: 23 tests en
`tests/unit/test_negative_assertions_mixin.py` — todos verdes. Migración
inicial: TC-34 usa `assert_no_case_created`/`assert_remains_absent`/
`assert_no_unexpected_side_effects` (implícito), TC-02
(`no_blocking`/`no_isolation`) usa `assert_no_containment_action` a nivel
nodo Shuffle, el canary `secret_canary` ejerce `_loki_contains_value`.

### E2E-ORACLE-004: crear assertions semánticas por dominio

Prioridad: P1
Tamaño: L

Contratos necesarios:

- Contrato de alerta maliciosa.
- Contrato de falso positivo.
- Contrato de severidad crítica.
- Contrato de contención.
- Contrato de recuperación.
- Contrato de degradación.
- Contrato de trazabilidad.
- Contrato de custodia forense.
- Contrato de privacidad.
- Contrato de persistencia.
- Contrato de backpressure.
- Contrato de SLA.

Ejemplo:

```python
assert_malicious_decision(
    execution,
    minimum_score=80,
    required_actions={"containment"},
    forbidden_actions={"mark_false_positive"},
)
```

Criterios de aceptación:

- Los contratos verifican valores, no solo presencia.
- Los contratos distinguen ausencia de campo y valor vacío.
- Cada incumplimiento identifica la ruta exacta.
- Los contratos se reutilizan entre tests.
- No ocultan errores mediante valores predeterminados.

### E2E-ORACLE-005: mutation testing sobre los propios tests

Prioridad: P1
Tamaño: L

Mutaciones a introducir en fixtures o sistema controlado:

- Cambiar `score=90` por `score=10`.
- Eliminar `containment`.
- Duplicar un caso.
- Cambiar el `alert_id`.
- Eliminar `trace_id`.
- Alterar un hash.
- Persistir PII en claro.
- Cambiar `SUCCESS` por `FAILURE`.
- Marcar una acción como `skipped`.
- Superar el SLA.
- Omitir un observable.
- Introducir una tarea genérica no específica.

Criterios de aceptación:

- Cada mutación relevante provoca al menos un test rojo.
- Se genera una matriz mutación-test.
- El núcleo funcional mata al menos el 90 % de las mutaciones E2E seleccionadas.
- Seguridad y trazabilidad matan el 100 % de mutaciones críticas.
- Ningún test pasa cuando se elimina deliberadamente su efecto objetivo.


## 5. Épica E2E-CORRELATION: selección segura de recursos

Prioridad global: P0
Impacto estimado: 6,8 → 7,3

### E2E-CORR-001: eliminar `max(caseId)` como mecanismo de selección

Prioridad: P0
Tamaño: L

Ficheros afectados:

- TC-07.
- TC-09.
- TC-14 traceability.
- TC-16.
- TC-23.
- TC-24.
- TC-29.
- TC-31 compliance.
- TC-32 golden thread.
- TC-33.

Sustitución:

```python
case = wait_for_case_by_alert_id(
    alert_id=alert_id,
    created_after=test_start,
    timeout=CASE_TIMEOUT,
)
```

Criterios de aceptación:

- Ningún test usa `max(caseId)` para encontrar su caso.
- Cada caso se busca por `alert_id`, `trace_id` o `correlation_id`.
- La consulta se acota por tiempo.
- Si aparecen dos casos, la prueba falla.
- Si no aparece ninguno, la prueba falla con diagnóstico.
- La suite puede ejecutarse con al menos cuatro workers sin cruzar datos.

### E2E-CORR-002: estandarizar identificadores únicos

Prioridad: P0
Tamaño: M

Formato:

```text
<TC>-<run_id>-<worker_id>-<timestamp_ns>-<random_suffix>
```

Identificadores:

- `run_id`.
- `test_id`.
- `alert_id`.
- `trace_id`.
- `correlation_id`.
- `idempotency_key`.
- `resource_namespace`.

Criterios de aceptación:

- Todos los tests generan IDs únicos.
- No existen IDs fijos reutilizados.
- El prefijo corresponde al TC real.
- Se corrigen `TC31-*`, `TC33-*` y otros prefijos incorrectos.
- Los IDs aparecen en artifacts y logs.
- Los recursos se pueden localizar únicamente con el manifiesto del test.

### E2E-CORR-003: crear un `TestResourceManifest`

Prioridad: P1
Tamaño: M

Contenido:

```yaml
run_id: run-2026...
test_id: TC-18-02
alert_ids: []
execution_ids: []
case_ids: []
observable_ids: []
opensearch_documents: []
redis_keys: []
cortex_jobs: []
containers_modified: []
services_stopped: []
files_created: []
```

Criterios de aceptación:

- Cada recurso creado se registra.
- El manifiesto se actualiza durante la ejecución.
- El teardown usa el manifiesto.
- El artifact permanece si el test falla.
- Se puede auditar qué dejó un test.
- Ningún cleanup depende de buscar recursos globalmente.

### E2E-CORR-004: comprobar propagación de IDs en todos los sistemas

Prioridad: P1
Tamaño: L

Sistemas:

- API.
- Cola.
- Shuffle.
- TheHive.
- Cortex.
- MISP.
- Elasticsearch u OpenSearch.
- Loki.
- Redis.
- Tenzir.
- Network Watcher.

Criterios de aceptación:

- `trace_id` se verifica, no solo se registra.
- `alert_id` coincide en todas las fuentes aplicables.
- Se diferencia un sistema que no soporta el ID de uno que lo perdió.
- La ausencia en un sistema obligatorio hace fallar la prueba.
- TC-14 traceability y TC-32 golden thread dejan de usar placeholders.


## 6. Épica E2E-ISOLATION: limpieza e independencia

Prioridad global: P0
Impacto estimado: 7,3 → 7,8

### E2E-ISO-001: introducir namespaces por ejecución

Prioridad: P0
Tamaño: L

Aplicación:

- Prefijo Redis.
- Etiquetas en casos TheHive.
- Campos en documentos OpenSearch.
- Labels Loki.
- Directorios temporales.
- Nombres de artifacts.
- Datos de prueba de Cortex y MISP.

Criterios de aceptación:

- Cada ejecución tiene namespace.
- Los tests no consultan `ioc:*` globalmente.
- TC-12 busca exclusivamente las claves de su run.
- Las consultas históricas excluyen ejecuciones anteriores.
- Dos ejecuciones paralelas no se influyen.

**Estado (2026-11-06): MAYORÍA HECHO.** `IsolationMixin`
(`tests/e2e/base/isolation_mixin.py`) añade `run_id` (uuid-8 por
ejecución, inicializado en `create_run_context`) y `uid(prefix)` →
`{prefix}-{run_id}-{counter}`. Migración mecánica aplicada: **135**
ocurrencias de `f"…-{int(time.time())}"` → `self.uid(…)` en 33 ficheros;
los restantes `int(time.time())` son timestamps legítimos (`base_ts`,
octeto IP) o prefijos dinámicos ya resueltos. TC-12 ahora filtra
`ioc:{hash}` propio + valor con `run_id` (ya no `ioc:*` global).
Redis ya usaba prefijo `e2e:{correlation_id}:*`. Pendiente: labels Loki,
namespaces en MISP/Cortex fixtures, y verificación de paralelismo real
(`-n 2`).

### E2E-ISO-002: implementar cleanup transaccional

Prioridad: P0
Tamaño: XL

Recursos a limpiar:

- Casos TheHive.
- Observables.
- Tareas.
- Jobs Cortex.
- Objetos de prueba MISP.
- Documentos OpenSearch.
- Claves Redis.
- Artifacts temporales.
- Workflows huérfanos.
- Datos importados en Grafana.
- Contenedores o servicios modificados.

Criterios de aceptación:

- El cleanup se ejecuta en `finally`.
- El cleanup continúa aunque falle un recurso.
- Los fallos de cleanup se reportan.
- El test no se marca verde si deja recursos críticos.
- Existe un modo `--preserve-on-failure`.
- Existe un comando para limpiar runs abandonados.
- Un segundo run empieza sin depender del primero.

**Estado (2026-11-06): SUBSTANTIAL.** `CleanupMixin.cleanup_test_data`
corre en teardown, continúa ante fallos por paso (lista `errors`),
reporta a `cleanup.json`/`result.json`, `E2E_CLEANUP_ON_FAILURE` ≙
preserve-on-failure, `E2E_FAIL_ON_CLEANUP_ERROR=true` convierte residuo
crítico en fallo. `run_context.register_resource` + `manifest.resources`
rastrean casos/jobs/eventos/docs/claves por run.
`clean_shuffle_executions.py`/`clean_thehive_cases.py` cubren runs
abandonados de Shuffle/TheHive. Corregido `verify=False` residual en
`cleanup_elasticsearch` (usa `self.s`). **Cerrado (2026-11-15)**:
`scripts/maintenance/clean_run.py` + `make clean-run` — comando unificado
con `--correlation-id`/`--since`/`--dry-run`/`--all` que cubre Redis
(`e2e:{cid}:*`), jobs Cortex (paginado `GET /api/job`, delete por id),
dashboards/anotaciones Grafana (tag `e2e` + ventana temporal) y delega
TheHive/Shuffle a los scripts existentes. Verificado en vivo: dry-run
detectó 198 jobs + 1 dashboard + 54 anotaciones del run en curso.

### E2E-ISO-003: snapshots antes y después

Prioridad: P1
Tamaño: L

Snapshots:

- Casos.
- Cola.
- Ejecuciones.
- Documentos.
- Claves Redis.
- Jobs activos.
- Estado de contenedores.
- Dashboards.
- Objetos MISP.

Criterios de aceptación:

- Cada test destructivo captura estado previo.
- Se verifica la restauración del estado.
- Los tests de restart confirman que el servicio volvió a su configuración original.
- Se identifican recursos residuales.
- El diff se adjunta como artifact.

### E2E-ISO-004: garantizar independencia del orden

Prioridad: P0
Tamaño: M

Pruebas:

- Orden normal.
- Orden inverso.
- Orden aleatorio.
- Test aislado.
- Test repetido.
- Ejecución paralela.

Criterios de aceptación:

- La suite pasa con `pytest-randomly`.
- Cada test pasa aislado.
- Ningún test necesita que otro genere métricas.
- KPI-06 no depende de historia previa.
- TC-30 no depende de que 02 se ejecute antes que 03.
- Las dependencias inevitables se convierten en fixtures explícitos.


## 7. Épica E2E-EXECUTION: eliminar duplicaciones y mejorar la estructura pytest

### E2E-EXEC-001: eliminar el patrón "suite llama a test"

Prioridad: P0
Tamaño: M

Ficheros afectados:

- TC-04.
- TC-15.
- TC-16.
- TC-17.
- KPI-04.
- KPI-05.
- Cualquier otro que invoque métodos `test_*`.

Sustitución — extraer funciones auxiliares sin prefijo `test_`:

```python
def measure_service_latency(...):
    ...

def test_service_latency(...):
    result = measure_service_latency(...)
    assert_latency_contract(result)
```

Criterios de aceptación:

- Ninguna función `test_*` llama a otra función `test_*`.
- Pytest recoge cada escenario una sola vez.
- Se reduce el número de workflows duplicados.
- El tiempo se compara antes y después.
- Una regla AST impide reintroducir el patrón.

### E2E-EXEC-002: definir marcadores obligatorios

Prioridad: P1
Tamaño: M

Marcadores:

```text
e2e
critical
destructive
security
performance
resilience
integration
ui
external
malware
slow
requires_docker
requires_internet
```

Criterios de aceptación:

- Todos los tests tienen marcador.
- `--strict-markers` está activado.
- Los tests de malware no se ejecutan por defecto.
- Los destructivos requieren entorno autorizado.
- CI puede seleccionar suites por finalidad.
- El reporte muestra resultados por marcador.

### E2E-EXEC-003: separar pruebas E2E de linters de configuración

Prioridad: P1
Tamaño: S

Aplicación — mover TC-27 o dividirlo:

- Validación estática a `tests/configuration/`.
- Smoke test de configuración real en `tests/e2e/`.

Criterios de aceptación:

- Las regex YAML se sustituyen por parseo real.
- El test E2E arranca y consulta el servicio configurado.
- Los checks estáticos no inflan el número de E2E.
- Se elimina `.replace("es", "es")`.
- No quedan asserts como `es_count >= 0`.


## 8. Épica E2E-TIME: polling, tiempos y flakiness

### E2E-TIME-001: eliminar sleeps fijos

Prioridad: P0
Tamaño: XL

Casos afectados:

- `sleep(0.2)`.
- `sleep(2)`.
- `sleep(3)`.
- `sleep(10)`.
- `sleep(30)`.
- `sleep(60)`.
- `sleep(120)`.

Sustitución:

```python
wait_until(
    condition=service_is_ready,
    timeout=120,
    interval=2,
    backoff=1.2,
)
```

Criterios de aceptación:

- Los sleeps funcionales se sustituyen por polling.
- Los sleeps que representan comportamiento temporal están justificados.
- Cada polling tiene timeout.
- El diagnóstico muestra el último estado.
- El test termina antes cuando la condición se cumple.
- La suite no depende de tiempos mágicos.

**Estado (2026-11-06): PARCIAL.** `wait_until` en `IsolationMixin`
(condición, deadline, backoff, `timeout_kind` centralizado, `Last state`
en el mensaje). Eliminados todos los `sleep(30/60)` oraculares en
ORACLE-002 (TC-30, TC-05, TC-18, TC-21, TC-22, TC-26). Los ~50
`sleep(N)` restantes son intervalos de poll acotados — la auditoría del
escáner los considera legítimos (no flaggea).

**Actualización 2026-11-15 — scope documentado COMPLETO**: los 5
call-sites de TC-04/13/19 migrados a `wait_until` — `_wait_for_execution`
(TC-04, kind `workflow`), el drain de 10 ejecuciones concurrentes (TC-04,
kind `queue_drain`, preserva el assert con `sorted(pending)`), las dos
sondas Loki (TC-13, kinds `loki_ingest`=90 s y nuevo `loki_ingest_load`=
180 s para worker-spawn+ingest bajo carga) y la sonda tolerante a
EXECUTING-atascado (TC-19, kind nuevo `workflow_terminal_probe`=180 s —
mantener 300 s penalizaría cada payload inválido). Los 66 bucles manuales
restantes quedan bajo **ratchet**: `tests/e2e/poll_loop_baseline.json` +
gates `test_manual_poll_loops_do_not_grow` /
`test_poll_loop_baseline_reflects_reality` — la lista solo puede menguar,
todo bucle nuevo exige `wait_until(timeout_kind=...)`.

### E2E-TIME-002: establecer timeouts por clase de operación

Prioridad: P1
Tamaño: M

| Operación | Timeout inicial |
| --- | --- |
| API local | 5 s |
| Healthcheck | 60 s |
| Creación de caso | 120 s |
| Workflow normal | 300 s |
| Cortex analyzer | 120 s |
| MISP query | 60 s |
| Restart MISP | 600 s |
| Test de rendimiento | definido por presupuesto |
| Cleanup | 120 s |

Criterios de aceptación:

- Los timeouts están centralizados.
- No hay `900` dispersos por la suite.
- Cada timeout tiene justificación.
- El mensaje distingue timeout de fallo funcional.
- Se puede sobrescribir mediante configuración.

**Estado (2026-11-06): HECHO (infra).** `tests/e2e/base/timeouts.py`
centraliza la tabla + `timeout_for(kind)` con override por
`E2E_TIMEOUT_<KIND>`; `self.timeout(kind)` la expone en la base y
`wait_until(timeout_kind=…)` la consume. Kinds desconocidos →
`KeyError` (inventar timeouts on-the-fly es justo la deriva que se
elimina). Pendiente: adoptar `timeout_kind` en los call-sites que hoy
usan literales (`timeout=600`, `@pytest.mark.timeout(900)`).

### E2E-TIME-003: medir flakiness

Prioridad: P1
Tamaño: L

Método:

- Ejecutar cada test crítico 20 veces.
- Ejecutar cada test no crítico 5 veces.
- Ejecutar en orden aleatorio.
- Ejecutar con carga de fondo controlada.
- Registrar causa de cada fallo.

Criterios de aceptación:

- Flakiness crítica: 0 %.
- Flakiness global: inferior al 1 %.
- No se usa `rerun` para ocultar defectos.
- Cada cuarentena tiene ticket y fecha de caducidad.
- Se publica un historial por test.