---
id: DOC-SESSION-LOGS-1
title: "Registro de sesiones 2026-11-07/08 (1)"
description: "uvicorn sin `--reload` → servía código anterior a PERF-001/002/003."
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
related: [DOC-17-TECHNICAL-BACKLOG-9OF10, DOC-CONVENTIONS-BACKLOG, DOC-SESSION-LOGS-2, DOC-24-OBSERVABILITY-BACKLOG-203, ADR-0008, ADR-0009, DOC-BUG-REGISTRY-1, DOC-BUG-REGISTRY-2]
tags: [explanation, general, backlog]
---

## Índice

- [Sesión 2026-11-07 — live-hardening de la ruta de admisión + clasificación e2e](#sesión-2026-11-07--live-hardening-de-la-ruta-de-admisión--clasificación-e2e)
- [Sesión 2026-11-07 (cont.) — instrumentación de rendimiento y cuellos de botella](#sesión-2026-11-07-cont--instrumentación-de-rendimiento-y-cuellos-de-botella)
- [Sesión 2026-11-07 (cont. 2) — causa raíz de la fuga Orborus y watchdog continuo](#sesión-2026-11-07-cont-2--causa-raíz-de-la-fuga-orborus-y-watchdog-continuo)
- [Sesión 2026-11-07 (cont. 3) — scheduling-gap y paralelización del DAG](#sesión-2026-11-07-cont-3--scheduling-gap-y-paralelización-del-dag)
- [Sesión 2026-11-07 (cont. 4) — instrumentación de rendimiento por test](#sesión-2026-11-07-cont-4--instrumentación-de-rendimiento-por-test)
- [Sesión 2026-11-07 (cont. 5) — fusión prologo + mount perf + fix lifecycle](#sesión-2026-11-07-cont-5--fusión-prologo--mount-perf--fix-lifecycle)
- [Sesión 2026-11-07 (cont. 6) — join por deps reales (auditoría $ref)](#sesión-2026-11-07-cont-6--join-por-deps-reales-auditoría-ref)
- [Sesión 2026-11-07 (cont. 7) — PERF-004: latencia de dispatch a nivel infra](#sesión-2026-11-07-cont-7--perf-004-latencia-de-dispatch-a-nivel-infra)
- [Sesión 2026-11-08 — PERF-004: swarm mode desplegado (apps calientes)](#sesión-2026-11-08--perf-004-swarm-mode-desplegado-apps-calientes)
- [Sesión 2026-11-08 (cont.) — dispatch asíncrono en worker + verificación docker](#sesión-2026-11-08-cont--dispatch-asíncrono-en-worker--verificación-docker)

## Sesión 2026-11-07 — live-hardening de la ruta de admisión + clasificación e2e

**Activación del código nuevo en runtime**: `soar_api` llevaba ~19h con
uvicorn sin `--reload` → servía código anterior a PERF-001/002/003.
`docker restart` falló por el bind-mount stale `.bandit` (renombrado a
`bandit.yaml`; Docker recreó el source como directorio vacío). Workaround:
copia `.bandit`=bandit.yaml restaurada; pitfall documentado en AGENTS.md.
Tras el restart, OpenAPI expone `/api/v1/queue/{dlq,dlq/redrive,metrics}`.

**Verificación E4 post-restart**:
- `GET /api/v1/queue/metrics` → `{queue_depth: 605, dlq_size: 121,
  consumer_lag: 0, pending: 0}` (endpoint nuevo, funcional).
- Idempotencia live: 2×POST mismo `idempotency_key` → mismo
  `admission_id` (`adm-226bdcb54073`); `GET` devuelve el registro.
- Carga PERF-001 dentro del contenedor: 60 admisiones concurrentes →
  todas 202, **P50=167 ms / P95=174 ms** (<500 ms ✓), 0 timeouts, cola
  drenada (pending=0). La medición anterior "P95≈6.3 s" desde el host
  Windows era el port-proxy NAT de Docker Desktop, no la app — descartado
  con sonda interna. Script reproducible: `scripts/perf/admission_load.py`
  (aiohttp, parametrizable, escribe evidencia JSON en `reports/perf/`).

**Hallazgo DLQ**: `dlq_size=121` — la mayoría son admisiones
`perf-probe-*` de la sonda de carga que reintentaron ×4 contra el webhook
Shuffle durante contención e2e → HTTP 500 → dead-letter con payload
completo (redrivable vía `/api/v1/queue/dlq/redrive`). Comportamiento
correcto del mecanismo. **CERRADO 2026-11-15**: `dlq_size=0` — las
entradas `perf-probe-*` se drenaron en sesiones posteriores (stream
`soar:admissions` len=10, lag=0, pending=0); decisión de purge resuelta
por el flujo normal de redrive.

**Clasificación del rerun e2e (rerun-2, 11 suites)**: verificación
directa contra OpenSearch/TheHive muestra que el pipeline FUNCIONA —
ejecuciones workflow FINISHED con `act_index_metrics` last_node,
docs `soar-alerts` status `processed`, caso TheHive `TC05-CONCURRENT-4`
creado. Los fallos del rerun fueron mayormente: (a) timeouts de polling
bajo contención (TC-04/05/06), (b) preflight health-check en ventana de
presión de recursos (TC-14/17/25/27: TheHive/Cortex timeout), (c)
TC-28 `shuffle_login` 502 puntual de nginx. TC-11 y TC-30 pasaron
completos. Rerun-3 lanzado con stack calmado y logs completos por suite
(`reports/e2e-rerun3/`) para separar fallos reales de contención.

## Sesión 2026-11-07 (cont.) — instrumentación de rendimiento y cuellos de botella

**Nueva herramienta `scripts/perf/workflow_bottleneck.py`**: agrega los
timings por nodo de las últimas N ejecuciones FINISHED (OpenSearch
`workflowexecution-*`, reutilizando `NodeTimingExtractor.extract_timings`)
y produce el ranking de cuellos de botella + percentiles de workflow +
overhead de orquestación + queue-wait (submission→started_at, desde
`execution_argument.timestamp`/`detection_time`). 13 tests unitarios en
`tests/unit/test_workflow_bottleneck.py`.

**Evidencia real (40 ejecuciones)**:

- Duración workflow: **P50=266 s / P95=698 s / max=760 s** — el timeout
  e2e de 600 s queda dentro del P95 bajo contención → fallos por timing,
  no por defecto.
- **Queue-wait P50=0.007 s** (n=11): el path admisión→inicio del workflow
  es instantáneo — la cola/dispatch NO es el cuello de botella.
- **Orchestration overhead ≈0** (P50=-0.5 s): la duración del workflow se
  explica al 100 % por los runtimes de los nodos — sin overhead de Shuffle.
- Distribución plana: top nodo `thehive_add_task` 10.1 %, seguido de ~10
  nodos Cortex/MISP/TheHive/Loki al ~5 % cada uno → **el cuello de botella
  es la cadena SECUENCIAL de ~20 nodos, no un nodo lento**. Optimización
  estructural: paralelizar analyzers (trabajo en el workflow Shuffle, fuera
  del código del repo).

**Guardarraíl de disco `scripts/maintenance/check_disk_watermarks.py`**:
chequea `_cat/allocation` en ES+OpenSearch (WARN ≥88 %, CRIT ≥95 %) y
bloques `read_only_allow_delete` (flood-stage real que causó los 401 de
Shuffle). `make check-disk` nuevo target, enganchado (warn-only) en
`test-e2e` antes de las 40 suites. Live: ambos backends 94 % → WARN,
sin bloques.

**uvloop + httptools** añadidos a `pyproject.toml` (uvloop con marker
`sys_platform != 'win32'` — sin wheels Windows): uvicorn `--loop auto`
los selecciona automáticamente en el próximo rebuild (~2-4× throughput
I/O en el ASGI server, cambio drop-in sin configuración).

**Detección de cuellos en los tests**: `detect_bottlenecks(report)` en el
mismo script — reglas machine-readable (`dominant_node` ≥40% share
crítico, `slow_node_tail` P95≥30s, `queue_wait` P95≥5s, `orchestration_overhead`
P95≥15s, `workflow_p95_over_timeout` ≥600s). Sobre los datos
pre-limpieza habría disparado `workflow_p95_over_timeout`; **post-limpieza:
0 findings** (P50 workflow 266→74 s, P95 698→438 s — el disco saturado
costaba ~3,6× en latencia total). 8 tests nuevos (21/21 en el archivo).
`make perf-bottleneck` en ambos Makefiles.

**`scripts/perf/locustfile.py`**: artefacto Locust formal — dos perfiles
(`AdmissionUser`×10: POST /alerts sostenido con idempotency único;
`OpsUser`×2: queue metrics/health). 503 de backpressure cuenta como
rechazo controlado, no fallo. Pendiente: ejecución con stack ocioso.

**TC-KPI-05 mejorado**: ahora mide queue-wait por ejecución
(`payload.timestamp` vs `execution.started_at`), aserta
`data_quality.invalid_node_timings==0`, separa la aserción de extracción
(duración >0, <WORKFLOW_TIMEOUT) del SLO de latencia (300 s — se MIDE y
reporta `slo_met`, no se aserta: un stack cargado excede 300 s
legítimamente), y escribe `bottleneck_ranking` con share por nodo en el
reporte JSON. Añade findings por ejecución (dominant_node/queue_wait —
registrados, no asertados; el gate de tendencias vive en el agregador) y
un bound duro `queue_wait<60s` (>60s = dispatch roto, no perf).

## Sesión 2026-11-07 (cont. 2) — causa raíz de la fuga Orborus y watchdog continuo

**`SHUFFLE_CONTAINER_AUTO_CLEANUP`** (hipótesis de causa raíz, verificada contra
upstream): el `.env` oficial de Shuffle nombra el flag
`SHUFFLE_CONTAINER_AUTO_CLEANUP=true`; nuestro compose solo llevaba el alias
legado `CLEANUP: true`, y ~2 370 contenedores worker/analyzer se acumularon
igualmente (~10,7 GB). Añadido el nombre canónico al entorno de `orborus` en
`docker-compose.core.yml` (efectivo en el próximo `make up`). No existe env
upstream para límite de memoria de workers (`GOMEMLIMIT` es interno/helm) —
documentado como limitación upstream, no como pendiente nuestra.

**`scripts/maintenance/disk_watchdog.py` + `make disk-watchdog`**: monitor
continuo en el host (donde existe `docker` CLI). Cada 5 min: watermarks de
ambos backends vía `docker exec` (sin mapeo de puertos), bloques flood-stage,
conteo de workers parados; en CRIT auto-remedia con `container prune` (la
misma política que `clean-containers`). `--once` lo convierte en sonda CI
(exit 1 si crítico). Validado en vivo: `WARN disk[94.0%] flood=False
stopped_workers=0`.

**Evidencia e2e de la instrumentación** (rerun-3, TC-KPI-05 con código nuevo):
`workflow_duration_s=83`, `slo_met=true`, `bottleneck_ranking` real — top
`cortex_dyn_cybercrime_tracker` 8,75 %, los ~10 primeros nodos todos
`cortex_dyn_*` al 6-9 %: distribución plana, sin nodo dominante; confirma
que el cuello estructural es la cadena secuencial de analyzers. Fix de
robustez: `started_at` falta cuando la respuesta viene del fallback API de
Shuffle (no proyecta el campo) → el test re-consulta por la vía ES
(`include_results=False`).

## Sesión 2026-11-07 (cont. 3) — scheduling-gap y paralelización del DAG

**Nueva métrica `scheduling_gap`** (union-complement sobre intervalos de nodo):
el `orchestration_overhead` anterior (wall − span) quedaba ~0 porque basta un
nodo vivo para cubrir el reloj — enmascaraba el coste real. La nueva métrica
mide el tiempo **dentro del span sin ningún nodo corriendo**. Resultado:
**P50 = 40 s de idle (64,7 % del span) en 40 ejecuciones** — el cuello real
del workflow es la latencia de dispatch entre nodos dependientes (~3 s fijos
por transición, cadencia de worker↔backend), no el runtime de los nodos.
Regla `scheduling_gap` añadida al detector (warn si P95 ≥15 s o ratio ≥25 %),
7 tests (28/28), y `--gantt` para visualizar burst paralelo + gaps.

**Descomposición honesta de un workflow ~90 s**:
- ~6 s admisión→`started_at` (cola + forward + scheduling Shuffle)
- ~12 s boot del worker Orborus + app SDK antes del primer nodo (spawn por
  ejecución — palanca upstream: workers persistentes/swarm)
- ~70 s span de nodos: ~40 s idle dispatch + ~30 s trabajo real (analyzers
  ya en paralelo; caché Cortex los hace bimodales 16 s ↔ 0,5 s)

**Paralelización del tail (desplegada y verificada E4)**: análisis de
dependencias `$ref` por script probó que `notify_critical` no lee
`$update_inprogress` y `build_metrics_json` no lee `$enrich_case` →
recableado en `workflow_actions.py`: `containment → {update_inprogress ∥
notify_critical}` y `calc_mttr → {build_hive_summary→enrich_case ∥
build_metrics_json→es_index_metrics}`. `make init-webhook` regenerado,
worker apunta al nuevo webhook, gantt confirma solapamientos reales, doc
`soar-metrics` íntegro (`decision=contain`, `thehive_case_id` presente).
Tail secuencial ~17 s → ~7,5 s (**~8-10 s/ejecución, ~10 %**).

**Palancas restantes documentadas**: fundir los ~11 `verify_*` en un nodo
único (~4-6 s + una barrera join), fundir prólogo
normalize→build_case→create_case, workers persistentes (~12 s/arranque).
Cada una es reescritura de scripts de workflow — riesgo medio, separadas
del presente cambio de bajo riesgo.

**RES-02 (parcial, E4)**: `scripts/perf/chaos_lite.py` — caos acotado no
destructivo: admite una alerta, pausa `docker pause <target>` 30 s en medio
de la ejecución (por debajo de `SHUFFLE_APP_SDK_TIMEOUT=300`), y aserta
solapamiento real falla↔ejecución. Evidencia `reports/perf/chaos-b740beff.json`:
Cortex pausado T+5,5→35,7 → workflow **FINISHED en 68 s con 0 nodos fallados**
(los analyzers absorben la caída vía retry/timeout del SDK). Pasa el criterio
honesto: no es verde-por-ausencia — la ventana de fallo quedó probada dentro
de la ejecución. Pendiente para RES-02 completo: fallos más duros (stop/kill,
red particionada) y aserción de degradación medible.

**Soak mode en `admission_load.py`**: `--duration N --rate R` sostiene R req/s
durante N s, bucketing por minuto (`p50/p95` por bucket + `p50_drift_ms`) —
detecta deriva por fugas de memoria, crecimiento de índices o acumulación de
cola. 5 tests unitarios. **Ejecutado (2026-11-15)**: soak formal 1800 s,
3601 peticiones @2 r/s → 30 buckets p50/p95 estables (p50 2.6–9.7 ms),
**p50_drift_ms = −3.0** (mejora, sin fuga de memoria/índices/cola), cola
drenada `dlq=0 lag=0` verificado post-run. Evidencia:
`reports/perf/admission-load-4f853637.json`.

**Fixes e2e pendientes de re-run** (aplicados tras la ventana del loop):
TC-KPI-03 inyectaba `mttr_seconds=1e9` → el guard de calidad
(`mttr ≤ hours×3600`) lo descartaba correctamente → ahora inyecta
3000×10 docs (válidos pero violadores, media >120 umbral). TC-KPI-04 usaba
`requests.get` sin `X-Service-Token` → 401 → ahora `self.s.get`.

## Sesión 2026-11-07 (cont. 4) — instrumentación de rendimiento por test

**Objetivo**: que la propia suite detecte cuellos de botella con medidas
por-test, no por intuición.

**Implementación**:

- `tests/perf_recorder.py` — colector pytest compartido: registra
  `(nodeid, fase setup/call/teardown, duración, outcome)` desde
  `pytest_runtest_makereport` (que ya medía `rep.duration`) y vuelca JSON
  en `pytest_sessionfinish`. Cableado en `tests/conftest.py` (unit) y
  `tests/e2e/conftest.py` (e2e, dentro del contenedor). Artefactos:
  `reports/perf/test-durations-*.json` (o `PERF_REPORT_PATH`).
- `scripts/perf/test_perf_report.py` + `make perf-test-report` — agrega
  N ficheros (cada `docker exec pytest` e2e produce uno), ranking por
  duración, share por fase, share por suite y **4 reglas de bottleneck**:
  `dominant_test` (≥30% del total, ≥5 tests), `slow_test` (≥60 s),
  `slow_failure` (fallo tras ≥30 s → polling-timeout que desperdicia),
  `fixture_overhead` (setup+teardown ≥40% → el coste está en fixtures,
  no en lógica). 10 tests unitarios.

**Evidencia real medida**:

- Suite unit completa (2286 tests, 295 s wall): p50=**0.04 s**, p95=0.1 s —
  sana. `fixture_overhead` dispara: setup+teardown=41% (conftest/imports).
  Top-8 son tests de resiliencia con sleeps reales (~62 s: timeout, retry,
  circuit breaker, DLQ backoff) — coste legítimo pero concentrado.
- TC-17 e2e (8 tests, 306 s): `dominant_test` dispara —
  `test_network_watcher_real_time_updates` =132 s =**43% de la suite**;
  `fixture_overhead` 59% — los tests con `call≈0 s` pero ~15-30 s totales
  muestran que el polling vive en fixtures y se repite por test.

**Hallazgos accionables** (backlog): TC-17 podría compartir el estado del
watcher en fixture de módulo en vez de por-test (~60-90 s ahorrados);
los sleeps de resiliencia admiten `freezegun`/backoff inyectado a futuro.

## Sesión 2026-11-07 (cont. 5) — fusión prologo + mount perf + fix lifecycle

**Fusión `normalize_inputs + build_case_json`** (2ª palanca §3.10):
el caso TheHive se construye inline en `normalize_inputs` y
`act_thehive_create_case` consume `$normalize_inputs.message.case`
(substitution anidada — precedente existente en tags). −1 nodo
(56→55), −1 hop secuencial (~3-4 s) en el camino crítico que TODAS
las ejecuciones pagan. Verificado live: FINISHED 86 s, 0 nodos
fallados, `thehive_create_case` aceptó el body fusionado (caso +
observables + tarea creados). `build_case_json.py` queda como
referencia; `ACT_BUILD_CASE_JSON` marcado legacy.

**Descartado tras análisis**: fundir los ~11 `verify_*` — ya corren
EN PARALELO hacia `calc_decision`; secuencializarlos dentro de un
nodo costaría SUMA en vez de MAX y añadiría barrera join. El gap
restante (~36-39 s) es barrera de join + ~3 s×hop dependiente,
estructural de Shuffle, no eliminable por fusión de nodos paralelos.

**`/app/reports/perf` bind-mount**: añadido en `docker-compose.api.yml`
y `docker-compose.hardened.yml` (este último tiene `volumes: !override`
— pitfall: los mounts en api.yml quedan sobrescritos). Los artefactos
de perf (bottleneck, test-durations, chaos) ahora persisten al host
automáticamente; `docker cp` ya no necesario.

**Fix `main.py`** (edición paralela del usuario): llamaba a
`register_worker_lifecycle`/`register_cleanup_task` sin import →
NameError → API en crash-loop tras recreate. Añadido import desde
`interfaces.api.lifecycle`; API sana (worker + cleanup task startan).

**Regresión**: 76/76 tests (perf_report + bottleneck + api_main) verdes.

## Sesión 2026-11-07 (cont. 6) — join por deps reales (auditoría $ref)

**Auditoría sistemática de `$refs`** sobre TODOS los scripts del workflow:
`calc_decision` consume nodos CRUDOS (`$cortex_*`, `$misp_search`,
`$tenzir_serve`, `$network_watch`, `$loki_search`) — **ningún script lee
`$verify_*` ni `$cortex_dyn_*`**. Las aristas verify→decision y dyn→decision
eran ceremonia de join (~20 s de espera muerta).

**Cambios aplicados (DAG v3)**:

1. **verify→decision eliminadas** (11 aristas): sustituidas por
   raw→decision de las 6 deps reales (`cortex_hash`, `cortex_ip`,
   `misp_search`, `tenzir_serve`, `network_watch`, `loki_search`).
   Los verifies siguen ejecutándose como hojas (sus resultados llegan al
   doc de ejecución para métricas — `verify_misp` incluso corre DESPUÉS
   de decision, prueba del desacople).
2. **dyn→decision eliminadas** (13 aristas, generadas en
   `cortex_setup.py`): decision solo lee los 4 IP estáticos; los dyn son
   hojas de enriquecimiento.
3. **`misp_create→misp_search` desencadenado**: search lee `$exec.hash`,
   no `$misp_create` → paralelo desde thehive.
4. **`build_hive_summary` fusionado en `calc_mttr`**: emite
   `{"mttr_seconds", "summary"}` (escape `[1:-1]` preservado →
   `enrich_case` consume `$calc_mttr.message.summary`; `build_metrics_json`
   sigue leyendo `.mttr_seconds` sin cambios). Verificado: la descripción
   del caso llega con el markdown completo (1365 chars).

**Resultado medido (warm, 4 runs)**: 86-90 s → **50-61 s** (≈ −35%);
`scheduling_gap` P50 36-40 s → **24.9 s**; decision point 64 → 38 s.
56 nodos → 54. El gap restante es dispatch tax ~3 s/hop + boot worker
~12 s — atacados a nivel infra en §3.14.

## Sesión 2026-11-07 (cont. 7) — PERF-004: latencia de dispatch a nivel infra

Investigación upstream + lectura del código fuente del worker
(`infra/docker/images/orborus/worker_v2.2.1.go`, byte-idéntico al tag
v2.2.1 de `Shuffle/Shuffle`):

- **`sleepTime = 5` hardcodeado en `main()`** del worker — cada ciclo
  stream/init duerme 5 s. Es el origen del dispatch tax.
- `SHUFFLE_ORBORUS_PULL_TIME` (upstream, doc): poll de la cola de jobs;
  default 2 s.
- `SHUFFLE_APP_REPLICAS` (upstream): réplicas calientes de apps —
  **solo swarm/k8s**; en docker mode es no-op (verificado: 0 contenedores
  calientes tras aplicarlo).
- "Backend injection" (orquestación in-process sin workers): requiere
  backend ≥ rama con worker embebido — no disponible en backend 2.2.1.

**Cambios aplicados (PERF-004)**:

1. **`infra/docker/images/worker/`** — imagen worker parcheada con el
   mismo patrón supply-chain que orborus (commit `a106f273` pineado +
   `git apply --check`). Patch 0001: `SHUFFLE_WORKER_POLL_TIME`
   (segundos ≥1, default 5) hace configurable el intervalo de poll.
   Riesgo residual documentado: el worker upstream no tiene `go.sum`
   (`go mod tidy` en build — igual que la imagen upstream).
2. **Orborus patch 0006** — pasa `SHUFFLE_WORKER_POLL_TIME` del env de
   orborus a la whitelist fija de env del worker spawneado (docker mode).
3. **Compose** (`docker-compose.core.yml`): `SHUFFLE_WORKER_IMAGE`
   parametrizable (default `soar_shuffle-worker:2.2.1-patched`),
   `SHUFFLE_WORKER_POLL_TIME=1`, `SHUFFLE_ORBORUS_PULL_TIME=1`,
   `SHUFFLE_APP_REPLICAS=1`, `SHUFFLE_AUTO_IMAGE_DOWNLOAD=false`.
4. **`make build-worker`** en ambos Makefiles, enganchado en `make up`
   (la imagen la spawnea Orborus dinámicamente — debe existir localmente,
   no es servicio compose).

**Verificado en vivo**: worker arranca con
`[INFO] Worker poll interval set to 1s via SHUFFLE_WORKER_POLL_TIME`;
workflow FINISHED, 0 nodos fallados. submit→worker-start 14.7 s → 10.7 s.

**Resultado honesto**: el poll 1 s no colapsó el gap como se estimaba —
`scheduling_gap` se mantiene ~25-35 s porque el residual por hop es
**roundtrip resultado→backend→OpenSearch (refresh 1 s) + dispatch HTTP
a la app + boot python del script** (~4-7 s medidos), no el sleep del
worker. Los sleeps `rand.Intn(4)+1` hallados son del path swarm, no
docker. Palancas restantes: backend injection (no en 2.2.1), swarm mode
(`SHUFFLE_SWARM_CONFIG=run`, requiere `docker swarm init` — propuesta
pendiente), o menos nodos (contrato e2e valida nombres de nodo —
`es_index_metrics`, `enrich_case`, `build_metrics_json` — fusión de cola
renuncia a granularidad observada; decisión documentada: no fusionar).

## Sesión 2026-11-08 — PERF-004: swarm mode desplegado (apps calientes)

Swarm activado (`docker swarm init` + overlay attachable `soar_swarm`;
todos los servicios compose conectados). Orborus despliega
`shuffle-workers` como servicio y **apps como servicios calientes
replicados** — elimina spawn+boot por acción.

**Tres bugs de producción encontrados y corregidos**:

1. **Callback irresoluble** — los app services nacían con
   `BASE_URL=http://<worker-container-id>:33333` (hostname docker del task,
   no resuelve en overlay). Cada `send_result` pagaba ~10 s de read
   timeout × reintentos → `normalize_inputs` 18.5 s. Fix:
   `SHUFFLE_WORKER_SERVER_URL=http://shuffle-workers:33333` en el worker
   (el código upstream ya lo soporta: `webserverSetup` línea 3642).
   normalize_inputs: **18.5 → 0.0-0.5 s**.
2. **`SHUFFLE_SCALE_REPLICAS=2` rompía afinidad** — el caché de ejecución
   vive en UN task; los POST de resultados vía DNSRR caían ~50 % en el
   worker equivocado (`ExecutionId doesn't exist in cache` → decide
   corrupto → stall). Con 1 réplica, afinidad garantizada.
   `.env`: `SHUFFLE_SCALE_REPLICAS=1`. Limitación conocida: ejecuciones
   concurrentes comparten un worker (serialización parcial); multi-worker
   exigiría callback por task (`shuffle-workers.<slot>.<taskid>` —
   pendiente, requiere patch del worker).
3. **`SHUFFLE_WORKER_POLL_TIME` no llegaba a workers swarm** — el env del
   servicio es whitelist fija en `orborus.go` (patch 0006 solo cubría el
   path docker) → worker swarm quedaba con `sleepTime=5` upstream.
   Orborus patch **0007** (`0007-worker-env-passthrough-swarm.patch`)
   propaga `SHUFFLE_WORKER_POLL_TIME` + `SHUFFLE_WORKER_SERVER_URL` al
   servicio. Verificado `git apply` limpio en cadena 0001-0007 sobre el
   commit pineado `da2e2c4`.

**Mediciones** (`workflow_bottleneck.py`, ejecuciones solo):

| Métrica | Baseline docker | Swarm final |
| --- | --- | --- |
| Workflow dur P50 | 73 s | 55-76 s |
| Scheduling gap P50 | 29.2 s (45 %) | 5-16 s |
| normalize_inputs | 18.5 s | 0.0-0.5 s |
| Node span | ~70 s | 40-54 s |
| First-node delay | ~7 s | ~10 s |
| Hop dispatch residual | ~4-7 s | ~1-1.5 s |

Primer despliegue en frío (1 réplica, deploys nuevos): 157 s — peor;
tras warmup + réplicas + fixes: 55 s mejor corrida.

**`.env` nuevas**: `SHUFFLE_APP_REPLICAS=4`,
`SHUFFLE_WORKER_SERVER_URL=http://shuffle-workers:33333`,
`SHUFFLE_SCALE_REPLICAS=1`. Compose: `SHUFFLE_APP_REPLICAS` y
`SHUFFLE_WORKER_SERVER_URL` parametrizados.

**Revertido a docker mode** — evidencia de fragilidad excesiva para un
lab con restarts frecuentes:

- El startup de orborus **borra todos los app services** (cleanup) y el
  recreado perezoso falla bajo Docker Desktop: tasks en `New` >6 min
  (scheduler stall), servicios que desaparecen a mitad de update.
- Conflicto de puertos ingress: `http_1-4-0` y `shuffle-tools_1-2-0`
  asignados ambos a `PublishedPort=33336` → tasks sin arrancar → DNS
  NXDOMAIN → ejecuciones stalled en `results=0`.
- Tras cada `docker compose up -d orborus` hay que re-estabilizar a mano.

Decisión: `SHUFFLE_SWARM_CONFIG=docker` en `.env` (línea 212), servicios
swarm eliminados, overlay `soar_swarm` se mantiene (inerte, reutilizable
para un reintento con más tiempo). Post-revert verificado: ejecución
docker-mode FINISHED 56/56 (115 s con cold-start + concurrencia; baseline
73 s). El patch 0007 de orborus queda **aplicado y construido** en
`ghcr.io/shuffle/shuffle-orborus:2.2.1-patched` — el passthrough de env
estará listo si se reintenta swarm. `make build-orborus` añadido a ambos
Makefiles.

**Pendiente para reintento swarm**: (a) afinidad por-task para
multi-worker (`shuffle-workers.<slot>.<taskid>` como callback — patch de
worker); (b) pre-crear app services con puertos no conflictivos y
deshabilitar el cleanup de arranque de orborus, o aceptar el warmup en
cada restart; (c) gap residual ~10 s pickup + ~1.5 s/hop — cerca del
suelo de esta arquitectura.

## Sesión 2026-11-08 (cont.) — dispatch asíncrono en worker + verificación docker

Causa raíz de los `send_result` timeouts (44+108 por ejecución): el handler
`POST /api/v1/streams` del worker ejecuta la transacción **síncrona**
(merge → `setWorkflowExecution` → decide → dispatch de hijos → save) antes
de devolver 200. Bajo fanout paralelo cada resultado espera >10 s → el app
SDK reintenta → tormenta de retries que amplifica el scheduling gap.

**Dos patches en `soar_shuffle-worker:2.2.1-patched`** (aplicados en cadena
tras 0001, validados con `git apply --check`):

- `0002-async-swarm-dispatch.patch` — en el branch swarm de
  `runWorkflowExecutionTransaction`, tras el merge durable
  (`setWorkflowExecution`), el dispatch de hijos /
  `ValidateFinished` / `sendResult` se lanza en goroutine → el 200 sale
  inmediatamente.
- `0003-async-setexecution-dispatch.patch` — `setWorkflowExecution` también
  invocaba `handleExecutionResult` síncrono (segundo dispatch oculto por
  resultado, presente en docker mode). Ahora asíncrono → beneficia a ambos
  modos.

**Medido**: `Read timed out` en logs de apps: **44+108 → 0** en la ventana
de ejecución post-parche.

**Riesgo registrado**: dispatch asíncrono introduce carrera teórica — dos
resultados concurrentes pueden decidir el mismo hijo listo y
despacharlo dos veces (resultados duplicados, sobrescritura idempotente
por action_id) y un panic en la goroutine tumba el worker entero. En la
práctica: ejecuciones verificadas terminan con conteo exacto de
resultados; aceptado como trade-off de lab documentado, no patrón para
upstream sin mutex de decisión.

**Verificación final docker mode** (tras revert de §3.15):

- Workflow regenerado con `http` **1.4.0** (era 1.0.0 — el backend solo
  activa 1.4.0; en docker mode el worker spawnea `frikky/shuffle:http_1.4.0`
  que existe localmente, y en swarm coincide con el servicio que orborus
  mantiene desplegado).
- Ejecución `161b7b3f` FINISHED **56/56** en 107 s (cold-start de
  contenedores app incluido).
- Agregado `workflow_bottleneck.py` (30 ejecuciones, mixto):
  duración P50=77 s, **scheduling gap P50=22.98 s (ratio 0.376 — era 0.45)**,
  `normalize_inputs` P50=**0.3 s** (era 18.5-23 s),
  overhead orquestación ~0. Los `cortex_dyn_*` dominan ahora el tiempo de
  nodo (2-36 s, latencia de APIs externas — irreducible).

**Estado neto del backlog PERF-004**: baseline 86-90 s → docker mode actual
~77 s P50 con gap reducido ~37 %. Suelo de esta arquitectura alcanzado;
mejoras adicionales exigen cambios upstream (backend injection, workers
persistentes con afinidad) fuera del scope del lab.