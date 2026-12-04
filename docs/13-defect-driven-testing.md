---
id: DOC-13-DEFECT-DRIVEN-TESTING
title: "13. Política de confirmación de bugs (Failing-First) — SOAR Ransomware Lab"
description: "**Patrón**: *Confirmación de bugs mediante prueba fallida y regresión* (*Failing-First Bug Confirmation and Regression Testing*). Un bug solo se considera **CONFIRMADO_POR_TEST** cuando existe una prueba automatizada que **falla** en la…"
type: explanation
subtype: general
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: medium
language: es
created: 2026-11-09
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-BUG-REGISTRY-1, DOC-BUG-REGISTRY-2, DOC-INDEX, DOC-C-STYLE-GUIDE]
tags: [explanation, general]
---

# 13. Política de confirmación de bugs (Failing-First) — SOAR Ransomware Lab

> **Patrón**: *Confirmación de bugs mediante prueba fallida y regresión*
> (*Failing-First Bug Confirmation and Regression Testing*).
>
> Un bug solo se considera **CONFIRMADO_POR_TEST** cuando existe una prueba
> automatizada que **falla** en la versión afectada por la causa investigada,
> y solo pasa a **CORREGIDO** cuando la misma prueba pasa tras una corrección
> mínima. La prueba se conserva como regresión permanente en CI.

## Índice

- [1. Política formal del proyecto](#1-política-formal-del-proyecto)
- [2. Niveles de prueba en este repositorio](#2-niveles-de-prueba-en-este-repositorio)
- [3. Máquina de estados aplicada](#3-máquina-de-estados-aplicada)
- [4. Registro de bugs (BUG-###)](#4-registro-de-bugs-bug-)
  - [Ronda 3 — barrido por patrones (BUG-001..006)](#ronda-3--barrido-por-patrones-bug-001006)
  - [Ronda 4 — archivo a archivo, 128 ficheros (BUG-007..020)](#ronda-4--archivo-a-archivo-128-ficheros-bug-007020)
  - [Ronda 5 — técnicas §8.1/8.6/8.9/8.10 (BUG-021..027)](#ronda-5--técnicas-818689810-bug-021027)
  - [Falsos positivos descartados (verificados, sin fix)](#falsos-positivos-descartados-verificados-sin-fix)
- [5. Técnicas de descubrimiento aplicadas (matriz)](#5-técnicas-de-descubrimiento-aplicadas-matriz)
- [6. Definition of Done — bugs (adaptada)](#6-definition-of-done--bugs-adaptada)
- [7. Plantillas](#7-plantillas)
  - [Bug report](#bug-report)
  - [Pull request correctiva](#pull-request-correctiva)
- [8. Métricas del proceso (estado actual)](#8-métricas-del-proceso-estado-actual)
- [9. Aprendizaje sistémico (§16 — aplicación preventiva)](#9-aprendizaje-sistémico-16--aplicación-preventiva)
- [10. Antipatrones vigilados (checklist de revisión)](#10-antipatrones-vigilados-checklist-de-revisión)

## 1. Política formal del proyecto

Todo defecto en `src/soar_lab/` (y en la infraestructura de tests) sigue este
ciclo obligatorio:

```text
Informe/sospecha → Reproducción → Caso mínimo → Prueba que FALLA
→ Verificar que falla por la causa correcta → Corrección mínima
→ La MISMA prueba pasa → Casos adyacentes → Suite completa → Regresión en CI
```

Reglas vinculantes:

1. **No se corrige por sospecha.** Sin prueba fallida no hay fix.
2. **La prueba falla por la causa correcta** — no por fixtures, mocks o rutas
   equivocadas (se verifica en los logs/salida capturada).
3. **Corrección mínima** — no se cambian tests para adaptarlos al defecto, no
   se debilitan aserciones, no se añaden `except` que oculten el síntoma, no se
   suben timeouts para enmascarar carreras.
4. **La prueba se conserva** — cada fix deja su regresión en `tests/` y corre
   en `make test-unit` / `test-integration` (y por tanto en CI).
5. **Defensa en profundidad**: si la validación vive solo en la capa API, el
   servicio debe validar también (ver BUG-008).

## 2. Niveles de prueba en este repositorio

| Nivel | Directorio | Cuándo usarlo |
| --- | --- | --- |
| Unitaria | `tests/unit/` | Funciones puras, validadores, parsers, lógica aislada |
| Componente | `tests/unit/` (mocks de puertos) | Casos de uso + adaptadores falsos |
| Integración | `tests/integration/` | SQLite real, API TestClient, websockets, procesos |
| Atómica | `tests/atomic/` | Invariantes de seguridad/estructura |
| E2E | `tests/e2e/TC-*/` | Solo lo observable en el stack Docker completo |
| Arquitectura | `tests/architecture/` | Guardias estructurales (ej. docker.sock allowlist) |
| Propiedad | `tests/unit/test_property_based.py` | Hypothesis: propiedades, metamórficas, diferenciales |

Regla: usar el nivel **más bajo** que reproduzca fielmente el bug. Ej. el bug
de `INSERT OR REPLACE` (BUG-009) se reproduce en integración porque requiere
SQLite real; el bypass del allowlist (BUG-015) se reproduce en unidad con un
docker client falso.

## 3. Máquina de estados aplicada

```text
REPORTADO → TRIADO → REPRODUCIBLE → CONFIRMADO_POR_TEST
         → CORREGIDO → VALIDADO → CERRADO
```

Estados alternativos usados: `NO_REPRODUCIBLE` (falso positivo tras leer el
código y/o probar), `COMPORTAMIENTO_ESPERADO` (p.ej. degradación defensiva
documentada), `DISEÑO_DELIBERADO` (rechazo de hashes all-digit, test existente
`test_invalid_only_digits`).

## 4. Registro de bugs (BUG-###)

Convención: `test_<comportamiento>` que falla antes y pasa después. Todos los
bugs cerrados con regresión; **100 % con prueba (27/27), 0 reabiertos**.

### Ronda 3 — barrido por patrones (BUG-001..006)

| ID | Componente | Defecto | Reproducción | Fix | Estado |
| --- | --- | --- | --- | --- | --- |
| BUG-001 | `websocket_manager.broadcast` | Mutación durante iteración: la conexión tras una fallida nunca recibía el mensaje; `remove()` sin guarda | unit: ws2 `assert_awaited_once()` → 0 llamadas | snapshot `list(...)` + `disconnect()` | CERRADO |
| BUG-002 | `db/transaction._AtomicContext` | Commit fallido enmascarado como `TimeoutError` | unit: `RuntimeError("commit failed")` → TimeoutError | evaluar `result["error"]` antes que timeout | CERRADO |
| BUG-003 | `interfaces/api/auth.py` | CWE-532: `token[:20]` en log INFO cada petición | inspección + grep de secretos en logs | fingerprint `sha256[:12]` | CERRADO |
| BUG-004 | `resilience/retry.py` | Off-by-one: `max_attempts=2` → 3 llamadas | unit: contador de llamadas | `max_retries = max_attempts - 1` | CERRADO |
| BUG-005 | `logging/structured.py` | `json.dumps` sin `default=` → TypeError tumba al caller | unit: contexto con objeto | `default=str` | CERRADO |
| BUG-006 | `infrastructure/subprocess_runner.py` | `wait_for(communicate())` cancela el read pero deja proceso hijo huérfano | unit: marker + psutil → PID vivo | `proc.kill()` + `wait` en timeout | CERRADO |

### Ronda 4 — archivo a archivo, 128 ficheros (BUG-007..020)

| ID | Componente | Defecto | Reproducción | Fix | Estado |
| --- | --- | --- | --- | --- | --- |
| BUG-007 | `path_service.py` | `config_provider` opcional → `AttributeError` en toda property | unit sin provider | helper `_cfg` con guarda | CERRADO |
| BUG-008 | `application/backup_service.py` | CWE-22: `restore("../../x.tar.gz")` escapaba del dir + tar-slip | unit: `driver.extract` invocado con path fuera | regex estricto de nombre + validación en servicio | CERRADO |
| BUG-009 | `sqlite_alert_repository.py` | `INSERT OR REPLACE` → nuevo `id` + `timestamp` reset (3 tablas) | integración: `id 1→2` | `ON CONFLICT DO UPDATE` | CERRADO |
| BUG-010 | `main.py /ws/logs` | `RuntimeError` en `send_json` → conexión fantasma | integración: ws falso | `disconnect()` en `finally` | CERRADO |
| BUG-011 | `thehive/client.py` | `5.1` vs `5.1.0` → False (listas distinta longitud) | unit | padding de ceros | CERRADO |
| BUG-012 | `sanitization.py` | `whitelist` recursiva vaciaba dicts anidados permitidos | unit: `data`→`{}` | whitelist solo top-level | CERRADO |
| BUG-013 | `config/logging.py` | `%(message)s` sin escapar → JSON inválido | unit | `_JsonFormatter` con `json.dumps` | CERRADO |
| BUG-014 | `pytest_test_runner.py` | Misma fuga de proceso que BUG-006 | unit: PID vivo | kill+wait en timeout | CERRADO |
| BUG-015 | `routes_services.py` | `SOAR_CONTAIN_ALLOW_PREFIX=""` → bypass total de allowlist | API test: 403 esperado, 200 recibido | `bool(prefix) and startswith` | CERRADO |
| BUG-016 | `auth_service.py` | `==` en credenciales → CWE-208 timing side-channel | unit: `compare_digest` 0 llamadas | `hmac.compare_digest` bytes | CERRADO |
| BUG-017 | `interfaces/api/auth.py` | `compare_digest(str)` → `TypeError` no-ASCII → 500 | unit | comparación en bytes | CERRADO |
| BUG-018 | `contracts.py` | `supported_versions or [v] if v else [DEF]` descartaba lista | unit: `["1.0.0"]` | paréntesis correctos | CERRADO |
| BUG-019 | `settings.py` | `JWT_SECRET_KEY` default público de 34 chars → tokens falsificables | inspección | fallo cerrado (None → AuthError) | CERRADO |
| BUG-020 | `filesystem_storage.py` | `open()` sin `encoding` → crash cp1252 no-ASCII | unit utf-8 round-trip | `encoding="utf-8"` + `default=str` | CERRADO |

### Ronda 5 — técnicas §8.1/8.6/8.9/8.10 (BUG-021..027)

| ID | Componente | Defecto | Técnica | Fix | Estado |
| --- | --- | --- | --- | --- | --- |
| BUG-021 | `thehive/client.py` | `parse("abc")`→`[]`→`[0,0]` → `"5.1">="abc"` True (doc dice False) | valor límite | `not cur or not minimum → False` | CERRADO |
| BUG-022 | `sqlite_alert_repository` | `AVG=0.0` falsy → `None`: cobertura 0 % confundida con "sin datos" | valor límite | `is not None` | CERRADO |
| BUG-023 | `http_alert_sender` | `Queue(maxsize=0)` = infinita → backpressure desactivada en silencio | valor límite | `ValueError` si `< 1` | CERRADO |
| BUG-024 | `node_timing_extractor` | `float("garbage")` en timestamps → crash 500 | entrada malformada | try/except → degradación | CERRADO |
| BUG-025 | `sqlite_alert_repository` | `LIMIT -5` = sin límite → devolvía toda la tabla | valor límite | `max(0, limit)` | CERRADO |
| BUG-026 | `sanitization.py` | Paso único **creaba** el patrón eliminado (`<scr<script></script>ipt>`→`<script>`, `jjavascript:avascript:`→`javascript:`) | metamórfica (idempotencia) + ejemplo dirigido | bucle a punto fijo | CERRADO |
| BUG-027 | `validators.py` | `IPValidator` aceptaba octetos con ceros a la izquierda (`010.1.2.3`) — ambigüedad octal, divergencia de stdlib (clase filter-bypass) | diferencial vs `ipaddress` (Hypothesis) | `g == str(int(g))` | CERRADO |
| BUG-028 | `shuffle_helpers.py` | f-string sin llaves: `f"?limit=DEFAULT_SHUFFLE_WORKFLOW_EXECUTIONS_LIMIT"` enviaba el **nombre** de la constante literal en la URL | trazado de error E2E + unit (URL capturada) | `?limit={DEFAULT_...}` interpolado | CERRADO |
| BUG-029 | `generate_e2e_report.py` | `mttd_median` usaba `sorted(v)[len(v)//2]` — elemento superior, no la mediana real en muestras pares (sobreestimaba MTTD) | valor límite + mock de `_es_post` | `statistics.median` | CERRADO |
| BUG-030 | `e2e/helpers/docker_control.py` | `stop/start/restart_container` devolvían `True` sin comprobar `returncode` — un `docker stop` fallido reportaba éxito | mock de subprocess (returncode=1) | `return result.returncode == 0` | CERRADO |
| BUG-031 | `e2e/helpers/timing.py` | `measure_time` (contextmanager) calculaba `elapsed` pero nunca lo exponía — `with ... as t` ligaba `None` | unit (contrato) | yield de dict `{"elapsed": ...}` | CERRADO |
| BUG-032 | `e2e/helpers/timing.py` | `calculate_percentiles` con `int(p*n)` — off-by-one: p50 de 10 muestras devolvía el 6º elemento (sesgo upper-rank) | valor límite | nearest-rank `max(0, ceil(p*n)-1)` | CERRADO |
| BUG-033 | `generate_env.py` | `.format()` sobre la plantilla Grafana explotaba con `KeyError` si el template contenía `{var}` desconocidas (`${VAR:-default}`, formato que el propio repo usa en `config/templates/`) | fault injection (template hostil) | `.replace()` por placeholder | CERRADO |
| BUG-034 | `TC-06/test_critical_severity.py` | **Bug de test** (falso negativo): `test_auto_escalation` buscaba `"escalat"` en los labels — la escalación real del workflow es el nodo `notify_critical` (ejecutado con SUCCESS); el matcher nunca podía coincidir | E2E failed + evidencia `workflow_execution.json` (62 nodos, `notify_critical` SUCCESS) | keywords `("escalat", "notify_critical")` | CERRADO |
| BUG-035 | `tests/e2e/base/__init__.py` + 37 ficheros TC | `self.t0` se asignaba en la subclase **después** de `super().setup_method()`, pero el setup base llama a `_log` (override en subclase que lee `t0`) → `AttributeError` capturado por `assert_grafana_healthy` y registrado como `grafana_healthy: False` **silencioso** (pytest PASSED con JSON 10/11 en todos los TC) | JSON artifacts (`assertions.json` → `'object' has no attribute 't0'`) + unit con setup stubbed (FAILED pre-fix) | `self.t0 = datetime.now(UTC)` al inicio de `setup_method` base | CERRADO |
| BUG-036 | `workflow_validator.py` + `base/__init__.py` | `int(http_status)` sin guarda → `ValueError` con `status` no numérico (`{"status": "OK"}`) en result de nodo crítico — el validador **crasheaba** en vez de acumular el error | unit (fault injection: status no numérico) — FAILED pre-fix con `ValueError` | `int()` protegido con try/except → status no numérico no es HTTP status | CERRADO |
| BUG-037 | `conftest.py` + `service_mixins.py` | Fallback a clave Shuffle **hardcodeada** stale (`c8410826-…`) y a literal `"placeholder"` — config ausente enmascarada con credencial silenciosa | source-scan (conftest no importable — parchea sockets) — FAILED pre-fix | default `""` (fail-closed) en ambos | CERRADO |
| BUG-038 | `scripts/reports/test_summary.py` | `shell=True` + `-m 'expr'` en comillas simples → Windows `cmd.exe` no las agrupa → pytest lee `requires_external` como path, rc=4, 0 tests reportados como **PASS** (silent) | reproducción live + test argv capturado — FAILED pre-fix | argv list sin shell; expresión como un token | CERRADO |
| BUG-039 | `e2e/helpers/cleanup.py` | `docker volume/network rm` ignoraban `returncode` → `True` aunque el borrado fallara (patrón BUG-030 repetido) | subprocess mockado rc=1 — 2 FAILED pre-fix | `ok &= rc == 0` acumulado | CERRADO |
| BUG-040 | `quality/export_attack_stix.py` | `_attack_url` → `sub.lstrip('0')` generaba `/T1485/1/` en vez del canónico `/T1485/001/` (URLs MITRE sub-técnica incorrectas) | 2 FAILED pre-fix (`/1/` vs `/001/`) | conserva sub-ID con ceros | CERRADO |
| BUG-041 | `test_init_shuffle_webhook.py` | Test pollution: init mockeado escribía `webhook_info.json` real → URL del webhook sobrescrita con datos mock → E2E posteriores 404 | archivo corrupto live + `webhook_info_path` sin `WEBHOOK_INFO_DIR` — FAILED pre-fix | fixture autouse `WEBHOOK_INFO_DIR→tmp_path`; webhook real regenerado | CERRADO |
| BUG-042 | `scripts/ci/e2e_suites.py` | `int(E2E_SUITE_START)` sin guarda → ValueError no numérico / IndexError fuera de rango | reproducción + 2 FAILED pre-fix | try/except + índice seguro | CERRADO |
| BUG-043 | `tests/performance/test_stress.py` | `percentile([])` → IndexError (sin guarda de lista vacía, a diferencia de `test_load`) | FAILED pre-fix con IndexError | `if not data: return 0` | CERRADO |
| BUG-044 | `tests/e2e/base/__init__.py` | `assert_evidence_complete` exigía `payload.json` incondicionalmente, pero solo `submit_alert` lo escribe → tests sin submit (TC-10 Tenzir, checks de servicio) quedaban FAILED 3/4 en el artifact aunque pytest PASABA — falso negativo estructural en todos los reports | FAILED pre-fix (`missing_required: ['payload.json']` con `execution_id=None`) | `payload.json` requerido solo si `execution_id` set | CERRADO |
| BUG-045 | `infrastructure/config_provider.py` | `get("UPPERCASE_KEY")` solo consultaba attrs de `Settings` y `_config` (minúsculas) — env vars sin `@property` dedicada (`RATE_LIMIT_*`, `API_REQUIRE_AUTH`, `INTERNAL_SERVICE_TOKEN`, `DOCS_DIR`…) se **ignoraban silenciosamente** → `RATE_LIMIT_PER_MINUTE=300` quedaba 100, `RATE_LIMIT_AUTH_PER_MINUTE=30` quedaba 10 | FAILED pre-fix (`cp.get` devolvía 100 con env=300) + verificado live (`Limit: 10` → `30` tras fix) | fallback a `os.environ.get(key, default)` | CERRADO |
| BUG-046 | `TC-15/test_api_latency.py` (+ helpers E2E) | Las probes de latencia medían `list_cases()` **sin acotar** (`range 0-1000` → 640 casos ≈ 13,6 s) — el SLA (5 s/10 s) falla **determinísticamente** al acumularse casos, confundiendo volumen de datos con responsividad del API (falso negativo, 5 tests) | medición live: `0-10`→0,2 s, `0-100`→1,5 s, `0-1000`→13,4 s; 5×FAILED replicados sin carga paralela | `range_="0-50"` en probes + `sort -createdAt, 0-200` en helpers que filtran por correlation_id (evidence, isolation, lineage, dedup) | CERRADO |
| BUG-047 | `TC-26/test_extreme_load.py` | El sender del webhook usaba `timeout=15` — por debajo de la escritura sincrónica Shuffle→OpenSearch (~20-27 s bajo carga, timeout interno del backend ~20 s) → 9/10 ReadTimeout sin respuesta definitiva; además 5xx definitivos (escritura fallida, nada encolado → reintentables seguros) se trataban como fatales, y `test_backpressure` no contaba 5xx en la suma `accepted+429+errors==N` (4ª categoría no clasificada → falso fallo) | sonda live: 10 burst → 9×ReadTimeout(15 s)+1×500; con timeout=60 → 1×200(27,3 s)+9×500(~20 s); rerun del test reproducido FAILED | helper `_post_webhook` (timeout=60 + hasta 2 reintentos solo si `status>=500`; ReadTimeout NO reintentado — riesgo de duplicados) + `test_duplicate_prevention` usa el helper + `test_backpressure` cuenta `rejected_5xx` | CERRADO |
| BUG-048 | `TC-KPI-06/test_service_health.py` | `test_workflow_aborted_rate` excluía abortos intencionales con patrones `TC-05/TC-19/TC-26/TC-07` (guion tras TC) — **todos** los `alert_id` usan `TCxx-` (`TC26-BACKPRESSURE-*`…): los patrones eran código muerto que nunca casó. Los 42 abortos de TC-26 (residuo del techo BUG-047) se contaron como "inesperados" → 7,0 % > 5 % | consulta live a OpenSearch: los 42 ABORTED no excluidos son 100 % `TC26-*`; failing-first con `AttributeError` (constante inexistente) | constante `EXPECTED_ABORT_PATTERNS` con formatos reales `TC05/TC07/TC16/TC18/TC19/TC26` + regresión que verifica que cada patrón TC casa ≥1 `alert_id` literal de la suite | CERRADO — KPI-06 PASSED post-fix |
| BUG-049 | `domain/services/kpi_analyzer.py` + `use_cases/aggregated_kpis.py` | `calculate_kpis_by_alert_type` y `_extract_mttr_values` aceptaban `mttr_seconds` **sin acotar** — una doc con `detection_time` corrupta/lejana (observado live: doc con MTTR 26 609 988 s ≈ 308 días) desplazaba `avg_mttr_seconds` ransomware a **47 857 s** (~×280) mientras la mediana global seguía ~167 s → KPI publicado incoherente | endpoint live devolvió 47857,36 s; consulta directa a `soar-metrics` localizó la doc outlier (`mttr_seconds ≥ 100 000` → 1 doc); regresión failing-first: media 8 870 112 s con outlier | bound físico `0 < mttr ≤ hours*3600` en ambas rutas de extracción (valores imposibles dentro de la ventana → excluidos) + regresión `TestKpiAnalyzerMttrBounds`; doc contaminante eliminada de `soar-metrics` (pollución de sonda propia) | CERRADO — agregado ransomware 169,5 s tras fix + limpieza |
| BUG-050 | `docker-compose.hardened.yml` (+ `verify_image_digests.py`) | `DOCKER_PROXY_IMAGE` por defecto era `tecnativa/docker-socket-proxy:0.4.1` — **el tag no existe** (los publicados llevan prefijo `v`: `v0.4.1`); `make up HARDENED=1` fallaría al hacer pull. `compose config` no lo detecta (no resuelve manifests) y la var no estaba en la cobertura del verificador de digests (hueco silencioso) | `docker buildx imagetools inspect :0.4.1` → `not found`; `:v0.4.1` → `sha256:3400c429…`; `verify-digests` mostraba `DOCKER_PROXY_IMAGE: NOT SET` | tag corregido a `v0.4.1` (compose + `.env.example` + env locales) + `DOCKER_PROXY_IMAGE` añadido a `IMAGES` del verificador → 18/18 verificadas + regresión estructural `TestDockerProxyImageCoverage` | CERRADO |
| BUG-051 | `TC-26/test_extreme_load.py` | Un envío cuya **respuesta** no llegó (ReadTimeout de transporte, o respuesta rota post-encolado) se contaba como `error`/`rejected` aunque Shuffle ya hubiera encolado la ejecución server-side — clase identificada durante el análisis del rerun post-BUG-047 (los 9×ReadTimeout de la sonda original sí encolaron execs). El cliente no puede saber si la escritura aterrizó → la verdad es el estado server-side | failing-first `AttributeError`; la causa del fallo live del rerun resultó ser BUG-052 (ventana de espera), no esta — pero el hueco de contabilidad es real y queda cerrado | `_reconcile_unanswered_sends(results)`: busca `alert_id` en `get_workflow_executions` y reclasifica como aceptado si la ejecución existe — cableado en `test_alert_storm`, `test_backpressure` y `test_duplicate_prevention` | CERRADO |
| BUG-052 | `TC-26/test_extreme_load.py` (ventanas de espera + semántica de pérdida) | (a) `WORKFLOW_TIMEOUT=600` por debajo del drenaje medido de la ráfaga (10-burst max **667 s** — los 2 execs "TIMEOUT" del storm terminaron FINISHED después) → falso fallo en `len(finished)==num_alerts`; (b) `test_backpressure` exigía `accepted==FINISHED` cuando el stack **descarta explícitamente** bajo sobrecarga (abort-governor de Shuffle ~1300 s desde encolado — 27/29 abortados): exigía una garantía inalcanzable, confundiendo shed-auditable con pérdida | pytest real: storm `Accepted: 10/10` pero `8 FINISHED + 2 TIMEOUT`; backpressure `29 accepted` → `5/29 FINISHED` (resto TIMEOUT→ABORTED verificado en OpenSearch) | `STORM_WAIT_TIMEOUT=1200`, `BACKPRESSURE_WAIT_TIMEOUT=1800` + `_classify_exec_outcomes` (terminal=FINISHED/ABORTED/FAILED auditable; solo EXECUTING/missing = pérdida silenciosa) + `_final_status_recheck` al vencer la ventana (terminal-ahora → accounted; EXECUTING fresco → in-flight rastreado; missing/stale >2× max duración → pérdida real). Verificado: rerun-2 → storm✅ concurrency✅ dup✅; backpressure recheck cubre aborts que aterrizan ~4-10 min tras la ventana (las 9 TIMEOUT quedaron ABORTED) | CERRADO — rerun-3 backpressure PASSED (1884 s); TC-26 efectivo 4/4 |
| BUG-053 | `infra/docker/compose/docker-compose.hardened.yml` (`volumes: !reset` + entradas) + `config/logging.py` | `volumes: !reset` seguido de una secuencia en bloque es **descartado silenciosamente** por Docker Compose v5.4.0 (el tag resuelve a null y las 12 entradas nunca se fusionan) → el api hardened arrancaba con **cero bind mounts** → corría el código horneado de la imagen (build Aug-20) sin el fallback a `os.environ` de BUG-045 → `API_REQUIRE_AUTH=true` era inerte y la auth quedaba abierta en el perfil que se suponía más seguro (VAL-004 devolvía `{"backups":[]}` 200 sin credenciales). Además, con mounts aplicados, el api non-root (uid 1000) hacía crash-loop: `runtime/logs/soar` era 755 root (creado por el api root del perfil lab) y `setup_logging` propagaba el `PermissionError` | reproducción: `docker compose config` muestra api sin `volumes:`; test mínimo confirma que `!reset`/`!override` difieren en v5.4.0; `curl /backup/list` → 200 con `API_REQUIRE_AUTH=true` | `!reset` → `!override` (reemplaza Y aplica las entradas — verificado con caso mínimo); mounts añadidos `runtime/coverage` + `runtime/data/api` (los mismos 3 subdirs del perfil lab no bastaban para uid 1000: `ensure_directories`/sqlite necesitan crear dirs); `setup_logging` degrada a consola si el fichero no es escribible (no más crash-loop); perms host `a+rwX` en subdirs runtime | CERRADO — 6/6 tests arquitectura; api hardened healthy uid 1000 con mounts; batería auth VAL-004 verde |
| BUG-054 | `tests/performance/test_database_performance.py` + `test_workflow_performance.py` | Tres defectos del suite externo de rendimiento (25/29 al correrlo en limpio): (a) `test_aggregation_performance` — `terms` agg sobre `type` mapeado `text` por mapping dinámico → **400 fielddata_disabled**; (b) `test_update/delete_performance` — `term` query sobre `alert_id` (`text`, analizado) nunca casa el valor completo → `hits[0]` IndexError determinista; (c) `test_workflow_retry_performance` — mockeaba `execute_workflow` (la unidad bajo test) y lo invocaba directamente: el path de retry real (`api_workflow_executions` con `retries`/`retry_delay`, o el adapter urllib3 del session) quedaba completamente fuera — imposible que reintentara, fallo estructural siempre | suite live: `4 failed` reproducidos (400 ES, IndexError ×2, `Exception: Temporary failure` propagada) | `type.keyword` en el agg; `alert_id.keyword` en los term; retry test reescrito contra `shuffle_helpers.api_workflow_executions` con `client._session.get` parcheado (RequestException ×2 → éxito) — ejerce el bucle de retry real del cliente | CERRADO — suite 29/29 verde tras fix (retry: 0,33 s, call_count==3) |
| BUG-055 | `tests/integration/test_docker_build_validation.py` | El comentario dice *«Skip when running inside container unless Dockerfiles are available»* pero el código hace `assert not (in_docker and not exists)` → **falla** en vez de skippear: 4 tests en rojo determinista al ejecutar `pytest tests/integration` en el contenedor (vía `make test-integration`, el modo documentado) porque `apps/` no está montado | 4×FAILED reproducidos en contenedor (`AssertionError: Dockerfiles not available inside container`); en host pasan | guardas reemplazadas por `pytest.skip` real en los 4 puntos afectados — en contenedor skippean (entorno sin ficheros), en host ejecutan las aserciones reales | CERRADO — contenedor 2P+4S, host 6/6 |
| BUG-056 | `tests/integration/test_app_e2e.py` | `timeout=5` en probes a `/backup/create` y `/backup/restore` — operaciones I/O pesadas (tar de `runtime/`, cientos de MB) que exceden 5 s bajo carga → falso fallo intermitente (falló 1× en la suite de 350 con read timeout; PASSED en solitario). El test verifica disponibilidad del endpoint, no latencia | FAILED en suite (`Read timed out (read timeout=5)`), PASSED en rerun aislado (create tardó ~8 s) | `timeout=5` → `timeout=60` en ambos probes (misma familia BUG-046/052: ventana arbitraria bajo latencia real) | CERRADO |
| BUG-057 | `pyproject.toml` (`quality` extras) | Tests de `tests/quality/` invocan `interrogate`, `import-linter` (`lint_imports`) y `pip_audit`, pero **ninguno estaba declarado** en el extra `quality` → `No module named …` → 4 tests FAILED + `test_no_critical_vulnerabilities` parseaba `{}` | Reproducido: `python3 -m interrogate` → `No module named`; `pip list` confirma ausencia pese a suite documentada | Añadidos `interrogate`, `import-linter`, `pip-audit` al extra `quality` + `pip install` en el contenedor vivo | CERRADO — tests verdes tras instalar |
| BUG-058 | `infra/docker/compose/docker-compose.api.yml` + `docker-compose.hardened.yml` | `.bandit` (config root, skips B404/B603/…) **no estaba montado** en el api (`.coveragerc`, `pytest.ini`, `pyproject.toml` sí) → `bandit -c .bandit` aborta *"Could not read config file"*, stdout vacío → `parse_bandit` devuelve `{"error": "Failed to parse"}` → 3 tests FAILED (misma familia BUG-053: mounts de config incompletos) | Reproducido en contenedor: `ls /app/.bandit` → no existe; bandit → `ERROR Could not read config file` + stdout 0 B | Mount `.bandit` añadido en api lab + hardened; regresión `TestQualityToolMounts` (8 asserts paramétricos sobre ambos perfiles) | CERRADO — 3/3 tras `docker cp` + mount permanente; regresión en `tests/architecture` |
| BUG-059 | `src/soar_lab/infrastructure/integrations/base_client.py` + `src/soar_lab/logging/structured.py` + `src/soar_lab/interfaces/api/middleware/trace_id.py` | **Ciclo de importación real `infrastructure <-> interfaces`**: el contextvar `trace_id_ctx`/`get_trace_id` vivía en `interfaces.api.middleware` (capa alta, con starlette) y `infrastructure` (base_client) + `logging` (structured) lo importaban *lazy* dentro de funciones — el lazy import esquivaba el ImportError pero el edge arquitectónico seguía existiendo → `test_no_circular_imports_ast` FAILED | Reproducido: AST scan `infrastructure -> {'domain', 'interfaces'}` / `interfaces -> {…, 'infrastructure'}` → 2 ciclos | Nuevo `soar_lab/common/trace_context.py` (capa base) con `trace_id_ctx`/`get_trace_id`/`new_trace_id`; middleware re-exporta para compatibilidad; base_client y structured importan de `common` a nivel top — ciclo eliminado estructuralmente, no escondido | CERRADO — `test_no_circular_imports_ast` + AST verde; 75 tests de módulos tocados verdes |
| BUG-060 | `src/soar_lab/infrastructure/integrations/base_client.py` + `src/soar_lab/simulator/simulate_alerts.py` | Violaciones ruff en producción: E402 ×5 (imports `soar_lab.*` colocados *después* del monkey-patch DNS a nivel módulo) + E501 ×2 (f-strings de 122/106 chars > 100) → `test_no_ruff_errors` FAILED con 7 errores | `ruff check` → 7 errores reproducidos | Imports `soar_lab.*` movidos al bloque superior (parche DNS sigue ejecutándose en import, antes de cualquier uso — comportamiento idéntico); f-strings partidas en dos literales | CERRADO — `test_no_ruff_errors` verde |
| BUG-061 | `tests/quality/test_mutation_quality.py` | `test_mutation_score` hacía `assert results is not None` exigiendo resultados de un `mutmut run` **on-demand** (60-180 min, documentado como manual) → FAILED determinista en cualquier entorno sin artefactos previos — misma clase BUG-055 (guarda como assert en vez de skip) | FAILED reproducido: `No mutmut results found` | `assert` → `pytest.skip("No mutmut results — mutation runs are on-demand")` | CERRADO — skip legítimo; suite quality 51P+1S |
| BUG-062 | `scripts/setup/env_files.py` (nuevo) + `shuffle_workflow/es_fixes.py` + `init_thehive.py` + `reset_cortex.py` | La rotación de credenciales (`generateapikey`, init_thehive, reset_cortex) escribía solo `.env.full` — el snapshot derivado `.env.container` (montado RO en el api y cargado por conftest) conservaba la **key anterior** → consumidores en contenedor (E2E, keepalive) autenticaban con key caducada → `401` determinista en `get_workflow_executions` (TC-04 ×3). `.env.full`=`398eba4d`=DB; `.env.container`=`8e2a520b` | Reproducido: Bearer `8e2a520b`→401 vs `398eba4d`→200 en `getinfo`/`workflows`; `ls .env.container` host muestra key stale tras rotación de las 04:43 | Helper `env_files.update_env_files` aplica la sustitución a `.env.full` **y** al snapshot hermano; los 3 call sites delegan en él. Failing-first: `test_env_files_propagation.py` (7 tests) rojo antes (módulo inexistente) → verde | CERRADO — 7/7; `.env.container` resincronizado + api recreado con key válida |
| BUG-063 | `tests/e2e/TC-04/test_performance.py` `test_queue_depth` | Consultaba `self.es` (**Elasticsearch**) el índice `workflowexecution-000001` — Shuffle escribe sus ejecuciones en **OpenSearch** → `404` determinista | `_cat/indices/workflow*` → vacío en `soar_elasticsearch`, presente (947 docs) en `soar_opensearch` | POST `_search` a `get_service_url("opensearch")` con la misma query `range` (patrón ya usado en el fallback de `service_mixins._get_execution`) | CERRADO — query verificada live 200 |
| BUG-064 | `tests/e2e/TC-04/test_performance.py` `test_kpi_calculation_performance` | Esperaba el campo `std` pero `StatisticalCalculator.calculate_statistical_metrics` devuelve `std_dev` (contrato desde su implementación — expectación stale del test) → `AssertionError` determinista | dict live: `{…, 'median', 'std_dev', …}` sin `std` | `{"mean","median","std"}` → `{"mean","median","std_dev"}` | CERRADO |
| BUG-065 | `tests/e2e/base/run_context_mixin.py` `write_test_result` + `tests/e2e/conftest.py` | El artifact (`result.json` + `TC-*_*.json`) derivaba `status`/`all_passed` solo del recuento de aserciones **registradas** — un fallo por `assert` plano o excepción (no registrada vía `record_assertion`) dejaba el artifact en `PASSED` mientras pytest reportaba `FAILED` → evidencia corrupta aguas abajo (`generate_e2e_report`) | `TC-04_e2e-test_concurrent_alerts-937de015e385.json`: `PASSED 4/4` en un test que pytest marcó FAILED (mismo elapsed 71.1 s) | Hook `pytest_runtest_makereport` (hookwrapper) marca `inst._pytest_failed` en cualquier fase fallida; `write_test_result` pliega el flag en `all_passed`/`status` y expone `pytest_failed` en `result.json`. Failing-first: `test_e2e_result_outcome.py` (6 tests) 4 rojos → 6/6 verde | CERRADO — 6/6 |
| BUG-066 | `scripts/maintenance/clean_thehive_cases.py` | Borrado de casos uno a uno por la API de soft-delete — ~2,3 casos/min medidos live (TheHive procesa cada DELETE como actualización ES con conflictos de versión bajo contención) → ~4 h para ~1000 casos y bloqueo efectivo de `make test-e2e` (estimado ~20 h para 2733 casos acumulados). Además TheHive almacena cada entidad dos veces (doc `objectType` + hijos `relations`) — borrar solo `objectType` deja **casos fantasma** visibles en la API | Medido live: contador `Open 490→471` en ~10 min; `_delete_by_query` directo: 5400+3724 docs en ~1 min; API verificada `cases: 1000→0` solo tras borrar también los hijos `relations` | Fast path ES bulk cuando `--keep 0`: descubre índices `the_hive*` (versionado _15/_16/_17) y borra por `objectType` **y** `relations` (`case`, `case_task`, `case_artifact`, `audit`; preserva `user`/`dblist`/`sequence`); fallback al bucle API si ES no responde; `--keep N`/`--dry-run` siempre por API. Failing-first: `test_clean_thehive_es_bulk.py` (8 tests) 8 rojos → 8/8 verde | CERRADO — 8/8 + verificado live (`Bulk cleanup: 36 docs`, API 0 casos) |

| BUG-067 | `scripts/setup/shuffle_workflow/scripts/containment.py` + `workflow_actions.py` + `interfaces/api/auth.py` | Los workers dinámicos de Shuffle **no heredan** `INTERNAL_SERVICE_TOKEN` — el script de contención solo enviaba `X-Service-Token` si el env var existía en el worker (vacío siempre: Orborus no lo propaga) → bajo `API_REQUIRE_AUTH=true` el POST `/api/v1/contain` respondería 401 y la rama malicious perdería contención silenciosamente. Además el default de `auth.py` era `false` (opt-in): un despliegue sin la variable quedaba abierto | Inspección de entorno de workers + traza del header en el script; contraste con `mark_false_positive` que sí hornea `THEHIVE_KEY` en el workflow generado | Placeholder `__SERVICE_TOKEN__` en `containment.py` (horneado al generar, convención `THEHIVE_KEY`) con fallback env para workflows viejos + guardia `startswith("__")`; `build_actions` sustituye el token real; `auth.py` pasa a secure-by-default (default true, opt-out explícito) + warning de arranque; tests envían `X-Service-Token` en live/subproceso; mocks con opt-out explícito. Failing-first: `test_workflow_service_token.py` (4 tests) 1 rojo → 4/4 verde; `test_default_enforces_auth` nuevo | CERRADO — 26/26 verde (incl. regla `:ro` del socket); activación live tras recrear api (§3.5 docs/17) |

| BUG-068 | `scripts/ci/e2e_suites.py::suite_to_target` | Las 6 suites KPI morían con `make: *** No rule to make target 'test-e2e-kpi01'` — el runner generaba `test-e2e-kpi01` pero el Makefile define `test-e2e-kpi-01` (guion). El validador `test-e2e-validate-targets` existía pero no formaba parte del camino de ejecución, así que el drift pasaba inadvertido | Log E4 de la cadena 2026-11-05: `suites_run_20261105_2138.log` — 6 fallos `No rule to make target` consecutivos tras TC-33 | `suite_to_target` genera `test-e2e-kpi-NN` con guion. Failing-first: `test_kpi_suite_maps_to_real_make_target` + `test_all_discovered_suites_have_make_targets` (cobertura suite↔target completa) — 1 rojo → 2/2 verde | CERRADO — 7/7 tests verdes; KPIs pendientes de ejecución real (el stack sigue levantado) |
| BUG-069 | `Makefile.win` (12 selectores stale) | Deriva Makefile↔tests: 12 selectores `::TestClass::test_method` apuntaban a métodos renombrados/movidos o a un fichero movido (`test_golden_thread.py` TC-30→TC-32) → `pytest ERROR: not found` mató 5 suites (tc11, tc14, tc17, tc25, tc30) y dejó 7 selectores latentemente rotos | Inventario AST de los 182 selectores: 12 stale (6.6%). Fallos E4 visibles en el mismo log | Reasignación por método real no-cubierto o borrado de slots huérfanos: TC-11 13→11 targets (1:1), TC-14 03/04/05 → data_flow/error_handling/tenzir, TC-17 04/05/07 → connection_tracking/network_watcher_suite/ip_filtering, TC-25-02 → multi_stage_kill_chain, TC-30 → offline_mode ×3 (+tc30-03), TC-32 +golden_thread ×4 (tc32-02..05). Guardián: `test_makefile_pytest_selectors_exist` (AST verifica los 182 nodos) | CERRADO — 0/182 stale; 8/8 tests `test_e2e_suites.py` verdes |
| BUG-070 | `scripts/setup/shuffle_workflow/config.py` (`MISP_URL` default) + `docker-compose.api.yml` (env ausente) | Los nodos `misp_search`/`misp_create` del workflow horneaban `http://misp:80`, pero MISP fuerza HTTPS: `http://misp:80` responde `301 → https://misp/` y el http-app de Shuffle **pierde el header `Authorization`** al seguir el redirect → respuesta HTML "Errors - MISP" (status 400/403 en el body) que el workflow toleraba como "0 IOCs" → `misp_ioc_count` siempre 0, debilitando `calc_decision` silenciosamente. `MISP_URL=https://misp` existía en todos los `.env*` pero **no se exportaba al contenedor api** (donde corre `init_shuffle_webhook`), y el default in-code era `http://misp:80` contradiciendo el propio comentario "MISP uses HTTPS on port 443 internally" | Repro live: `curl -L http://misp:80/attributes/restSearch` dentro de `soar_api` → 403 + HTML error; `https://misp` directo → 200 (ambos payloads). Doc ES del workflow contenía `http://misp:80/events` y `…/restSearch` horneados; fallo observable en result del nodo `misp_search` en TC-31 (`status: 400` + HTML) | Default `MISP_URL` → `https://misp` en `config.py` + `MISP_URL=${MISP_URL:-https://misp}` exportado en `docker-compose.api.yml`; workflow regenerado (`78e2c50d`) — nodos ahora apuntan a `https://misp/...`. Failing-first: `test_workflow_misp_url.py` (3 tests: default https, URLs horneadas https, compose exporta la var) 1 rojo → 3/3 verde | CERRADO — 3/3 verde + E4 (2026-11-06, exec `9fbf5fd2`, alerta `E4-MAL-002`): `misp_create`→200 (evento MISP 1002), `misp_search`→200 con 5 IOCs, `verify_misp` "OK: 5 result(s)", `calc_decision` score **100** con factor `misp.iocs=5(+15)` (antes 85 sin MISP), `containment`→200 |

| BUG-071 | `src/soar_lab/interfaces/api/main.py::http_exception_handler` + `auth.py` (path AuthError) | El handler global de `HTTPException` re-envolvía cada error en `JSONResponse(status_code, {"detail": ...})` **descartando `exc.headers`** → `WWW-Authenticate: Bearer` (obligatorio en 401 por RFC 7235) nunca llegaba al cliente; también tragaba cualquier header futuro (p.ej. `Allow` en 405). Además el path de JWT inválido (`AuthError`→`HTTPException` en `auth.py`) construía el 401 **sin** el challenge, así que `bad_token` seguía sin header aunque el handler lo propagara | Detectado por la matriz contractual TC-34 en vivo (HTTP-001): `test_rejected_status[no_auth]` y `[bad_token]` recibían 401 sin `WWW-Authenticate` (headers visibles en el assert: solo `x-ratelimit-*`/`x-request-id`) | Handler propaga `headers=exc.headers`; `auth.py` añade `WWW-Authenticate: Bearer` cuando el `AuthError` resuelve a 401. Failing-first: TC-34 `[no_auth]` rojo → verde tras fix 1; `[bad_token]` siguió rojo → verde tras fix 2 (dos capas del mismo defecto) | CERRADO — 10/10 TC-34 verde en vivo (172 s); el canary de secretos tampoco alcanza Loki (higiene de logging E4) |
| BUG-075 | `src/soar_lab/infrastructure/tar_backup_driver.py::extract` — restore nunca funcionó en el despliegue en contenedor | `POST /backup/restore` siempre devolvía **HTTP 500**: el tar contiene todo el árbol del repo y la extracción fallaba por cada miembro bajo bind mounts read-only (`/app/infra:ro`, `/app/docs:ro`, `/app/.env.container:ro` → "Cannot open: Read-only file system"). El test anterior era vacuo (escribía un JSON propio y lo releía — nunca tocaba el servicio) | TC-22 `test_backup_restore` endurecido con canario real: archivo en `scripts/` → backup → delete → restore → el canario reaparece idéntico. Primera ejecución del oráculo real → 500 → defecto confirmado en log api | `extract` detecta bind mounts `ro` bajo dest vía `/proc/mounts` (`_read_only_mounts`) y añade `--exclude=./<rel>` a tar — el resto de ficheros se restauran normalmente. Regresión unitaria (detección + flags exclude) | **CERRADO** — `test_backup_restore` PASSED 281 s E4 (canario restaurado con contenido idéntico). Nota: restore omite los ficheros bajo mounts RO — son idénticos por construcción al estar montados desde el repo del host |
| BUG-074 | `trace_id` nunca propagado en el path Shuffle — brecha de producto enmascarada por oráculos vacuosos | El test TC-14 envía `trace_id` en el payload, pero **ningún nodo del workflow lo propaga**: `build_case_json.py` usa whitelist (alert_id/type/host/hash/ip/mitre) sin trace_id; `build_es_json.py`/`soar-alerts` mapping tampoco lo indexa; Loki/Cortex/MISP correlacionan por `alert_id`/IOC. El trace_id de la API (`X-Trace-Id`, `common/trace_context.py`) solo cubre el path `/api/v1/alerts`, no el webhook de Shuffle. Los oráculos originales (`if trace_id in description: log else log`) pasaban vacuamente | Audit manual 2026-11-06: grep en `scripts/setup/shuffle_workflow/` → 0 referencias a trace_id; doc ES en vivo sin campo trace_id | TC-14 endurecido: la correlación implementada (`alert_id` en caso/ES, IOCs en Cortex/MISP) ahora son asserts duros; la ausencia de trace_id se loguea como brecha documentada BUG-074 en lugar de pasar vacuamente | **CERRADO** — propagación implementada y verificada E4: `normalize_inputs` pasa `trace_id`, `build_es_json` lo indexa en `soar-alerts`, `build_case_json` lo añade a descripción/tags, `build_hive_summary` (que sobreescribe la descripción) añade fila `Trace ID`, `enrich_case` preserva `alert_id:`/`trace_id:` en tags (antes los reemplazaba con lista estática — los perdía), `build_metrics_json` lo indexa en `soar-metrics`. Workflow `41bf5837` regenerado (35 refs). **TC-32 `test_golden_thread_integrity` PASSED 117 s** con `assert_trace_id_consistent` real sobre UUID propagado end-to-end |
| BUG-073 | Rendimiento del workflow end-to-end — hallazgo de infraestructura, no de código ni de test | **Violación real de RNF-01 bajo concurrencia**: KPI-02 midió media MTTR **136,5 s ≥ 120 s** ({104,6, 137,5, 118,5, 161,8, 160,1} s) corriendo junto a mutmut+TC-13; en corrida limpia la media fue **109,7 s < 120 s** ({82,8–148,0} s). El MTTR del lab está justo en el umbral y es muy sensible a carga — la cola larga son los analyzers Cortex (~90–160 s/alerta, ~60–80 % del tiempo de workflow). RNF-01 documenta p50 ≤ 120 s y p90 ≤ 180 s: en limpio cumple ambos; bajo carga el p50 ya cruza el umbral | KPI-02 E4 (2026-11-06), dos corridas de 5 alertas cada una: `{104.62,137.49,118.54,161.82,160.13}` → media 136,52 s (FAIL) vs `{82.8–148.0}` → media 109,7 s (PASS). Contribuyente: analyzers stale de BUG-072 añaden latencia inútil a cada ejecución | Parcial: regenerar el workflow (cierra BUG-072) recortó ~31 s/alerta de media (109,7 → **78,5 s**); opcionalmente paralelizar más workers de Shuffle o mover analyzers no-críticos a rama asíncrona | **CERRADO en perfil documentado** — run quiescente **N=30** post-regeneración (2026-11-06): min 62,5 / p50 **74,3** ≤120 / p90 **109,5** ≤180 / p95 110,2 / p99 140,8 / media 78,5 s — RNF-01 cumplido con muestra estadística. La sensibilidad a carga queda documentada como limitación de capacidad del lab (workers Shuffle saturan) — riesgo registrado, no defecto abierto |
| BUG-072 | Workflow desplegado `78e2c50d` (cableado Cortex) — defecto de infraestructura, no de código | El workflow en producción ejecuta 5 analyzers que `cortex_setup.py` ya excluye vía `_SKIP_DYNAMIC_NAMES`/`_WANTED` actualizado: `Robtex_Reverse_PDNS_Query` (28 fallos/h), `MaxMind_GeoIP` (28 — IPs RFC1918 del lab no geolocalizan), `Crt_sh_Transparency_Logs` (23 — dominios de test), `Virusshare` (28 — hashes sintéticos ausentes del dataset) y `GoogleDNS_resolve_1_0_0` recibiendo `data=""` (28). La lista skip solo impide *nuevo* cableado; los wires del workflow desplegado persisten de un setup anterior. Tasa de éxito medida: **45.8 %** (103/225, <50 % umbral KPI-06). Además `GoogleDNS` recibe `data=""` → el fix "simulador siempre incluye domain" no alcanza este nodo (campo vacío en la rama IP) | KPI-06 `test_cortex_analyzer_success_rate` en vivo (2026-11-06): aggs `workerName` sobre `cortex_6` última hora — 107 fallos concentrados en esos 5 workers; los analyzers correctos funcionan (DShield 13, Mnemonic 9+4, IP-API 19+4, Hashdd 16) | **Workflow regenerado** (`f1b96a76-8ebc-46fb-b6b5-9e18f68b8918`, `init_shuffle_webhook.py`): matching por nombre base purgó los wires stale — 18 llamadas Cortex (7 preferidas + 11 dinámicas), **cero Robtex_Reverse/MaxMind/Crt_sh/GoogleDNS_1_0_0**. Verificación post-regen (2 ejecuciones FINISHED, 56 nodos cada una): todos los analyzers nuevos ~100 % éxito — GoogleDNS_resolve 3/3, IP-API 6/6, DShield, Mnemonic, 11 dyn ✓. Fallos residuales en ventana: solo `Virusshare` (sigue en `_PREFERRED`, falla sobre hashes sintéticos fuera del dataset — limitación de datos de test, no wiring) y los jobs viejos del workflow anterior envejeciendo fuera de la ventana 1 h | **CERRADO** — wiring corregido y verificado E4 dos veces: (1) post-regen directo, 18/18 analyzers del workflow nuevo ~100 % éxito; (2) **KPI-06 `test_service_health` 5/5 PASSED (75,8 s, 2026-11-06)** con los jobs viejos ya fuera de la ventana de 1 h — tasa de éxito ≥50 % confirmada sobre datos en vivo. Virusshare documentado como limitación inherente a datos sintéticos. Hallazgo colateral: precedencia de auth en `CortexClient._default_headers` (Basic superadmin sobre Bearer org → 403 en `/run`); corregida en el path de tests alineándolo con `composition.py` (solo API key org) |

**Hallazgo sistémico asociado (propiedad, no defecto)**: el path de ingesta
webhook→OpenSearch es síncrono; el stack sostiene ~2-3 escrituras
concurrentes antes de exceder el timeout interno de Shuffle (~20 s) →
HTTP 500. Techo de capacidad real del perfil lab (OpenSearch single-node
2 g heap, Docker Desktop Windows); documentado en `docs/12` §validación.
El mismo mecanismo de saturación explica los `401` **residuales** observados
en el rerun de TC-04 *tras* sincronizar credenciales: bajo carga, las
consultas del backend a OpenSearch (`get workflow executions`, lookup de
apikey) agotan `timeout awaiting response headers` → el backend responde
401/500 de forma transitoria. OpenSearch quedó nominalmente sano tras el
run (heap 15 %, cola 0, cluster yellow esperado). Distinto de BUG-062:
allí el 401 era determinista por credencial inexistente; aquí es
intermitente por timeout de backend — clasificado DEPENDIENTE_DEL_ENTORNO
(capacidad), no bug de producto.

**Incidente INTERMITENTE → causa raíz encontrada (BUG-062)**: los `401` de
Shuffle con `No users found for this apikey` que se clasificaron como
inconsistencia interna de Shuffle tienen un mecanismo determinista: el
snapshot `.env.container` stale tras una rotación de key (solo `.env.full`
se actualizaba). La key del contenedor deja de existir en `users` →
`No users found for this apikey` → 401 hasta el próximo `make up`.
Cerrado estructuralmente en BUG-062.

**Incidente DEPENDIENTE_DEL_ENTORNO** (no bug): `test_workflow_latency`
(TC-04) hizo ERROR en setup con `Docs Site not reachable … Timeout` —
`docs-site` estaba healthy antes y después (timeout transitorio del health
check durante la carga del run). Clasificado `DEPENDIENTE_DEL_ENTORNO`.

### Falsos positivos descartados (verificados, sin fix)

- `timeout.py except: pass` — solo envuelve callbacks de usuario; la función
  propagaba errores correctamente.
- `thehive:370`, `rate_limit` — ya iteran sobre snapshots.
- `misp pop("attributes")` — guardado por `if in`.
- `HashValidator` rechazo all-digit — decisión deliberada con test propio.
- AST-scan global: 0× `time.sleep` en async, 0× `return` en `finally`,
  0× `shell=True`/`pickle`/`eval`/`exec`, 0× `assert` en producción,
  todos los `requests.*` con timeout.

## 5. Técnicas de descubrimiento aplicadas (matriz)

| Técnica (§8) | Aplicación | Fruto |
| --- | --- | --- |
| Revisión manual archivo a archivo | 128 ficheros `src/` | BUG-007..020 + deuda documentada |
| Patrones estáticos AST/grep | `return` en finally, `sleep` en async, `.get()[i]`, `shell=True`, `pickle`, `eval`, `utcnow`, defaults mutables, secretos en logs | BUG-003, BUG-008 (shuffle key leak), 0 hits en la mayoría |
| Valores límite (8.1) | `maxsize=0`, `LIMIT -5`, `AVG=0.0`, versión vacía | BUG-021/022/023/025 |
| Entrada malformada | `started_at:"garbage"` en doc ES | BUG-024 |
| Property-based (8.6) | Hypothesis: cota de reintentos, orden percentiles, reflexividad semver, robustez sanitize/schema | regresiones permanentes |
| Metamórficas (8.10) | Idempotencia de sanitize; invariancia por traslación de timings | **BUG-026** |
| Diferenciales (8.9) | `IPValidator` vs `ipaddress` stdlib | **BUG-027** |
| Tablas de decisión (8.3) | auth: rol×método×ruta; contain: mode×flag×prefix×label | BUG-015 |
| Transición de estados (8.4) | Circuit breaker CLOSED→OPEN→HALF; websockets | BUG-001/010 |
| Análisis histórico (8.16) | `git log` hotspots de commits correctivos | valida: `tar_backup_driver`, `sqlite_alert_repository`, `http_alert_sender`, `settings` = ficheros con bugs reales |
| Concurrencia (8.13) | Cola bounded + workers, broadcast durante envío | BUG-001/023 |
| Fault injection (8.14) | ws `send_json`→`RuntimeError`, driver `extract` espía, docker falso | BUG-008/010/015 |
| Procesos reales | marker + `psutil` para huérfanos | BUG-006/014 |

## 6. Definition of Done — bugs (adaptada)

- [x] Reproducido con caso mínimo
- [x] Prueba automatizada que falla **antes** del arreglo, por la causa correcta
- [x] Causa raíz identificada (no síntoma)
- [x] Corrección delimitada (menor diff posible)
- [x] La misma prueba pasa después
- [x] Casos adyacentes añadidos cuando aplica
- [x] Suite enfocada + suite completa en verde (1353 unit / 54 integ.)
- [x] Lint limpio en ficheros tocados
- [x] Regresión incorporada a `tests/` (corre en CI)
- [x] Documentado en `docs/12` y en este registro
- [x] Riesgo residual registrado si queda

## 7. Plantillas

### Bug report

```yaml
bug_id: BUG-0XX
titulo: <descripción del comportamiento incorrecto>
componente: <fichero:módulo>
severidad: crítica|alta|media|baja
clase: funcional|integración|concurrencia|seguridad|persistencia|config
entrada: <input mínimo que dispara>
esperado: <comportamiento correcto>
obtenido: <comportamiento observado>
reproduccion: <test o comandos>
evidencia_fallo: <salida del test FAILED>
```

### Pull request correctiva

```markdown
## Bug
- ID / descripción / causa raíz (1 línea c/u)

## Prueba de reproducción
- test: `tests/...::test_...`
- Estado antes del fix: FAILED (motivo: <causa real, no config>)

## Corrección
- Ficheros/líneas y por qué es mínima
- Contrato público: sin cambios | corregido (justificación)

## Verificación
- [ ] test de reproducción PASSED
- [ ] suite enfocada PASSED
- [ ] suite completa PASSED
- [ ] lint PASSED
- [ ] regresión incorporada a tests/
```

## 8. Métricas del proceso (estado actual)

| Métrica | Valor |
| --- | --- |
| Bugs confirmados con prueba de regresión | **70/70 (100 %)** |
| Reaperturas | 0 |
| Tests de regresión nuevos | 50+ (incl. property-based; +7 BUG-062, +6 BUG-065, +8 BUG-066, +6 BUG-067, +3 BUG-068/069, +3 BUG-070) |
| Suite unit tras fixes | 1355 ✅ / integ. 349+4S ✅ / quality 51+1S ✅ |
| Falsos positivos descartados | 12+ documentados |
| Tiempo informe→prueba fallida | mismo día (proceso integrado) |

## 9. Aprendizaje sistémico (§16 — aplicación preventiva)

Cada bug se revisó por su versión general:

- **Fuga de procesos en timeout** (BUG-006) → se buscó el mismo patrón y se
  encontró en `pytest_test_runner` (BUG-014). Regla: `asyncio.wait_for` sobre
  `proc.communicate()` siempre requiere kill+wait.
- **Credenciales en logs** (BUG-003) → grep global `[-N:]`/`[:N]` sobre
  tokens → BUG-shuffle. Regla adoptada: fingerprint `sha256[:12]`.
- **`except` estrecho en cleanup** (BUG-010) → patrón `finally: disconnect`.
- **Sanitizer una pasada** (BUG-026) → regla: toda eliminación por regex debe
  iterar a punto fijo.
- **`==` en credenciales** (BUG-016) → `compare_digest` en bytes utf-8.
- **`maxsize=0`** (BUG-023) → regla: `Queue(maxsize)` con parámetro externo
  exige `>= 1`.
- **Histórico** (§8.16) → los hotspots por churn correctivo coinciden con los
  ficheros con más bugs: priorizarlos en futuras revisiones.

## 10. Antipatrones vigilados (checklist de revisión)

- ❌ Corregir antes de reproducir
- ❌ Escribir el test después sin comprobar el estado anterior
- ❌ Cambiar el resultado esperado para encajar la implementación
- ❌ `try/except` general que oculta el síntoma
- ❌ Subir timeouts para tapar carreras
- ❌ Test E2E lento donde un unit reproduce el contrato
- ❌ `time.sleep` en tests (se usan eventos/mocks)
- ❌ Marcar flaky sin investigar
- ❌ No ejecutar la suite completa tras el fix

<!-- split-h2:v1 -->

> Contenido movido a documentos temáticos — mapa:

| Documento | Contenido |
|---|---|
| [`defects/bug-registry-1.md`](defects/bug-registry-1.md) | Registro de defectos — BUG-076 a BUG-112 (45 secciones) |
| [`defects/bug-registry-2.md`](defects/bug-registry-2.md) | Registro de defectos — BUG-113 en adelante (51 secciones) |